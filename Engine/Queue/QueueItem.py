from dataclasses import asdict
from dataclasses import dataclass
from dataclasses import field

RUNNABLE = ("pending", "interrupted", "failed")
DEFAULT_DATASET = "CHBMIT"


@dataclass
class QueueItem:
    """
    One queue entry: a representation x window trained with one or more architectures on a dataset (one training
    process). Items saved before the dataset field existed are CHBMIT items.

    Status: pending (waiting), running (being trained), done (finished with exit code 0), failed (finished with an
    error) or interrupted (stopped, skipped or cut off, e.g. the machine was turned off). Failed and interrupted items
    run again (completed trials, tuning and folds are skipped). stop_request is "stop" or "skip", set by the stop/skip
    commands before killing the process.
    """

    id: int
    domain: str
    window: int
    models: list[str]
    dataset: str = DEFAULT_DATASET
    status: str = "pending"
    added: str = ""
    started: str | None = None
    finished: str | None = None
    exit_code: int | None = None
    host: str | None = None
    pid: int | None = None
    process_start: int | None = None
    log: str | None = None
    stop_request: str | None = None
    note: str | None = None
    history: list[str] = field(default_factory=list)

    def label(self) -> str:
        """
        Short description: representation, window and models (prefixed by the dataset when it is not the default).
        """
        prefix = f"{self.dataset} " if self.dataset != DEFAULT_DATASET else ""

        return f"{prefix}{self.domain} {self.window}s {' '.join(self.models)}"

    def to_dict(self) -> dict:
        """
        Fields as a dict (saved in queue.json).
        """
        return asdict(self)

    @staticmethod
    def from_dict(values: dict) -> "QueueItem":
        """
        Item from a dict read from queue.json.
        """
        return QueueItem(**values)
