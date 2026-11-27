import fcntl
import json
import os
from contextlib import contextmanager
from datetime import datetime
import Utils.Commons as cm
from Queue.QueueItem import RUNNABLE
from Queue.QueueItem import QueueItem

QUEUE_DIR = "data/Queue"
QUEUE_FILE = f"{QUEUE_DIR}/queue.json"
QUEUE_LOCK = f"{QUEUE_DIR}/queue.lock"


def now() -> str:
    return datetime.now().isoformat(sep=" ", timespec="seconds")


class Queue:
    """
    Class: Queue

    Experiment queue stored in data/Queue/queue.json (items run in list order, one at a time).
    Every change is a locked read-modify-write followed by an atomic replace, so the runner, the CLI and the GUI
    can change the queue at the same time.
    """

    @staticmethod
    def load() -> list[QueueItem]:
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
    def add(domain: str, window: int, models: list[str]) -> QueueItem:
        domains = [signal.name for signal in cm.signals()]
        architectures = [model.name for model in cm.models()]
        if domain not in domains:
            raise ValueError(f"unknown representation {domain} (options: {', '.join(domains)})")
        if window not in cm.windows():
            raise ValueError(f"unknown window {window} (options: {', '.join(map(str, cm.windows()))})")
        for model in models:
            if model not in architectures:
                raise ValueError(f"unknown model {model} (options: {', '.join(architectures)})")

        with Queue.edit() as items:
            item = QueueItem(id=max((i.id for i in items), default=0) + 1, domain=domain, window=window, models=list(models), added=now())
            item.history.append(f"{item.added} added")
            items.append(item)
        return item

    @staticmethod
    def remove(item_id: int) -> QueueItem:
        with Queue.edit() as items:
            item = Queue.find(items, item_id)
            if item.status == "running":
                raise ValueError(f"item {item_id} is running: stop or skip it first")
            items.remove(item)
        return item

    @staticmethod
    def find(items: list[QueueItem], item_id: int) -> QueueItem:
        for item in items:
            if item.id == item_id:
                return item
        raise ValueError(f"no queue item with id {item_id}")

    @staticmethod
    def get(item_id: int) -> QueueItem:
        return Queue.find(Queue.load(), item_id)

    @staticmethod
    def running() -> QueueItem | None:
        return next((item for item in Queue.load() if item.status == "running"), None)

    @staticmethod
    def next_runnable() -> QueueItem | None:
        return next((item for item in Queue.load() if item.status in RUNNABLE), None)

    @staticmethod
    def update(item_id: int, event: str | None = None, **values) -> QueueItem:
        with Queue.edit() as items:
            item = Queue.find(items, item_id)
            for name, value in values.items():
                setattr(item, name, value)
            if event:
                item.history.append(f"{now()} {event}")
        return item

    @staticmethod
    def move_to_end(item_id: int):
        with Queue.edit() as items:
            item = Queue.find(items, item_id)
            items.remove(item)
            items.append(item)
