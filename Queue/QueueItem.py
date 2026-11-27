from dataclasses import asdict
from dataclasses import dataclass
from dataclasses import field

# pending: waiting; running: being trained; done: finished with exit code 0; failed: finished with an error;
# interrupted: stopped, skipped or cut off (e.g. the machine was turned off). failed and interrupted items run again
# (completed trials, tuning and folds are skipped).
RUNNABLE = ("pending", "interrupted", "failed")


@dataclass
class QueueItem:
    """
    Class: QueueItem

    One queue entry: a representation x window trained with one or more architectures (one training process).
    """

    id: int
    domain: str
    window: int
    models: list[str]
    status: str = "pending"
    added: str = ""
    started: str | None = None
    finished: str | None = None
    exit_code: int | None = None
    host: str | None = None
    pid: int | None = None
    process_start: int | None = None
    log: str | None = None
    stop_request: str | None = None  # "stop" or "skip", set by the stop/skip commands before killing the process
    note: str | None = None
    history: list[str] = field(default_factory=list)

    def label(self) -> str:
        return f"{self.domain} {self.window}s {' '.join(self.models)}"

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(values: dict) -> "QueueItem":
        return QueueItem(**values)
