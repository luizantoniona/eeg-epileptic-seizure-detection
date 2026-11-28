import os
import platform
import signal
import time

# Command-line fragments that identify a training process (inside or outside the queue).
TRAINING_MARKERS = ("utils_train.py", "cli.py train")


class Process:
    """
    Linux process helpers based on /proc. A process is identified by (host, pid, start time): the start time
    protects against a pid reused by the system after the original process ended.
    """

    @staticmethod
    def host() -> str:
        """
        Name of this machine.
        """
        return platform.node()

    @staticmethod
    def start_time(pid: int) -> int | None:
        """
        Start time of the process in clock ticks since boot (field 22 of /proc/<pid>/stat), None if it does not exist.
        """
        try:
            with open(f"/proc/{pid}/stat") as f:
                fields = f.read().rsplit(")", 1)[1].split()

            return int(fields[19])
        except (OSError, IndexError, ValueError):
            return None

    @staticmethod
    def cmdline(pid: int) -> str:
        """
        Command line of the process ("" if it does not exist).
        """
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                return f.read().replace(b"\0", b" ").decode(errors="replace").strip()
        except OSError:
            return ""

    @staticmethod
    def is_same(pid: int | None, start_time: int | None, host: str | None) -> bool:
        """
        True when the recorded process is still the one running (same host, pid and start time).
        """
        return pid is not None and host == Process.host() and start_time is not None and Process.start_time(pid) == start_time

    @staticmethod
    def elapsed_seconds(start_time: int) -> float:
        """
        Seconds since a process started (start time in clock ticks since boot).
        """
        with open("/proc/uptime") as f:
            uptime = float(f.read().split()[0])

        return uptime - start_time / os.sysconf("SC_CLK_TCK")

    @staticmethod
    def elapsed_text(start_time: int | None) -> str:
        """
        Elapsed time as "XhYYm" ("?" when unknown).
        """
        if start_time is None:
            return "?"

        seconds = int(Process.elapsed_seconds(start_time))
        return f"{seconds // 3600}h{seconds % 3600 // 60:02d}m"

    @staticmethod
    def training_processes() -> list[int]:
        """
        Pids of the training processes running on this machine (started by the queue or by hand).
        """
        pids = []
        for name in os.listdir("/proc"):
            if name.isdigit() and int(name) != os.getpid():
                cmdline = Process.cmdline(int(name))
                if "python" in cmdline and any(marker in cmdline for marker in TRAINING_MARKERS):
                    pids.append(int(name))

        return sorted(pids)

    @staticmethod
    def terminate(pid: int, group: bool, timeout: float = 30) -> str:
        """
        SIGTERM to the process (or to its whole process group), then SIGKILL if it is still alive after the timeout.
        Returns "terminated" or "killed".
        """
        send = (lambda sig: os.killpg(pid, sig)) if group else (lambda sig: os.kill(pid, sig))

        try:
            send(signal.SIGTERM)
        except ProcessLookupError:
            return "terminated"

        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                send(0)
            except ProcessLookupError:
                return "terminated"
            time.sleep(1)

        try:
            send(signal.SIGKILL)
        except ProcessLookupError:
            return "terminated"

        return "killed"
