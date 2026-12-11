import fcntl
import json
import os
from contextlib import contextmanager
from datetime import datetime

import Engine.Utils.Commons as cm
import Engine.Utils.Paths as Paths
from Engine.Queue.QueueItem import DEFAULT_DATASET
from Engine.Queue.QueueItem import RUNNABLE
from Engine.Queue.QueueItem import QueueItem

QUEUE_DIR = Paths.QUEUE
QUEUE_FILE = f"{QUEUE_DIR}/queue.json"
QUEUE_LOCK = f"{QUEUE_DIR}/queue.lock"


def now() -> str:
    """
    Current local time as "YYYY-MM-DD HH:MM:SS".
    """
    return datetime.now().isoformat(sep=" ", timespec="seconds")


class Queue:
    """
    Experiment queue stored in data/Queue/queue.json (items run in list order, one at a time).
    Every change is a locked read-modify-write followed by an atomic replace, so the runner, the CLI and the GUI
    can change the queue at the same time.
    """

    @staticmethod
    def load() -> list[QueueItem]:
        """
        Items of the queue, in order (empty when there is no queue file).
        """
        if not os.path.exists(QUEUE_FILE):
            return []

        with open(QUEUE_FILE) as f:
            return [QueueItem.from_dict(values) for values in json.load(f)["items"]]

    @staticmethod
    @contextmanager
    def edit():
        """
        Locked access to the item list; the list is saved when the block ends without an error.
        """
        os.makedirs(QUEUE_DIR, exist_ok=True)
        with open(QUEUE_LOCK, "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            items = Queue.load()
            yield items

            temporary = f"{QUEUE_FILE}.tmp"
            with open(temporary, "w") as f:
                json.dump({"items": [item.to_dict() for item in items]}, f, indent=2)
            os.replace(temporary, QUEUE_FILE)

    @staticmethod
    def add(domain: str, window: int, models: list[str], dataset: str = DEFAULT_DATASET) -> list[QueueItem]:
        """
        Validate the configuration and append one pending item per model, so each architecture runs in its own
        training process (its memory is released before the next one starts).
        """
        domains = [signal.name for signal in cm.signals()]
        architectures = [model.name for model in cm.models()]

        if dataset not in cm.dataset_names():
            raise ValueError(f"unknown dataset {dataset} (options: {', '.join(cm.dataset_names())})")
        if domain not in domains:
            raise ValueError(f"unknown representation {domain} (options: {', '.join(domains)})")
        if window not in cm.windows():
            raise ValueError(f"unknown window {window} (options: {', '.join(map(str, cm.windows()))})")
        for model in models:
            if model not in architectures:
                raise ValueError(f"unknown model {model} (options: {', '.join(architectures)})")

        added = []

        with Queue.edit() as items:
            for model in models:
                item = QueueItem(id=max((i.id for i in items), default=0) + 1, domain=domain, window=window, models=[model], dataset=dataset, added=now())
                item.history.append(f"{item.added} added")
                items.append(item)
                added.append(item)

        for item in added:
            Queue.log_event(f"added item {item.id} ({item.label()})")

        return added

    @staticmethod
    def remove(item_id: int) -> QueueItem:
        """
        Remove an item that is not running.
        """
        with Queue.edit() as items:
            item = Queue.find(items, item_id)
            if item.status == "running":
                raise ValueError(f"item {item_id} is running: stop or skip it first")

            items.remove(item)

        Queue.log_event(f"removed item {item.id} ({item.label()}, {item.status})")

        return item

    @staticmethod
    def move(item_id: int, offset: int) -> QueueItem:
        """
        Move an item that is waiting to run up (offset -1) or down (offset 1) among the items waiting to run
        (running and done items keep their places).
        """
        with Queue.edit() as items:
            item = Queue.find(items, item_id)
            if item.status not in RUNNABLE:
                raise ValueError(f"item {item_id} is {item.status}: only items waiting to run can be moved")

            waiting = [i for i in items if i.status in RUNNABLE]
            position = waiting.index(item) + offset
            if not 0 <= position < len(waiting):
                raise ValueError(f"item {item_id} is already the {'first' if offset < 0 else 'last'} item waiting to run")

            neighbor = waiting[position]
            a, b = items.index(item), items.index(neighbor)
            items[a], items[b] = neighbor, item

        Queue.log_event(f"moved item {item.id} ({item.label()}) {'up' if offset < 0 else 'down'}")

        return item

    @staticmethod
    def log_event(message: str):
        """
        Record a queue event in data/logs/queue.log (QueueRunner imports Queue, so it is imported here).
        """
        from Engine.Queue.QueueRunner import QueueRunner

        QueueRunner.log(message)

    @staticmethod
    def find(items: list[QueueItem], item_id: int) -> QueueItem:
        """
        Item with the given id in a list of items.
        """
        for item in items:
            if item.id == item_id:
                return item

        raise ValueError(f"no queue item with id {item_id}")

    @staticmethod
    def get(item_id: int) -> QueueItem:
        """
        Item with the given id, read from the queue file.
        """
        return Queue.find(Queue.load(), item_id)

    @staticmethod
    def running() -> QueueItem | None:
        """
        The running item, if any.
        """
        return next((item for item in Queue.load() if item.status == "running"), None)

    @staticmethod
    def next_runnable() -> QueueItem | None:
        """
        First item that can run (pending, interrupted or failed).
        """
        return next((item for item in Queue.load() if item.status in RUNNABLE), None)

    @staticmethod
    def update(item_id: int, event: str | None = None, **values) -> QueueItem:
        """
        Set fields of an item and optionally record an event in its history.
        """
        with Queue.edit() as items:
            item = Queue.find(items, item_id)
            for name, value in values.items():
                setattr(item, name, value)

            if event:
                item.history.append(f"{now()} {event}")

        return item

    @staticmethod
    def move_to_end(item_id: int):
        """
        Move an item to the end of the queue.
        """
        with Queue.edit() as items:
            item = Queue.find(items, item_id)
            items.remove(item)
            items.append(item)
