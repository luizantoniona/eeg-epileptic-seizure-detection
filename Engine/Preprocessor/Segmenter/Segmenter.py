import numpy as np

import Engine.Dataset.Dataset as Dataset
from Engine.Object.Summary import Summary

# Normal (interictal) windows must be at least this far (s) from every seizure of the record, on the record's
# continuous timeline (seizures in neighbouring files included). Peri-ictal windows are therefore never used.
INTERICTAL_GAP_SECONDS = 600

# Windows evenly spaced along each file, used only for the normalization statistics (no labels).
STATISTICS_WINDOWS = 300

SHIFT_SECONDS = 1

RANDOM_SEED = 42


class Segmenter:
    """
    Chooses the windows of each file:
    - seizure windows (label 1): every window that overlaps a seizure, including onset/offset (edge) windows;
    - normal windows (label 0): interictal windows drawn at random (fixed seed), as many as the seizure windows
      of the file, among the windows at least INTERICTAL_GAP_SECONDS away from every seizure of the record;
    - statistics windows: STATISTICS_WINDOWS windows evenly spaced along the whole file, without labels, used only
      to normalize the recording.
    """

    @staticmethod
    def plan(summaries: list[Summary], window_length: int) -> None:
        """
        Sets summary.window_starts, summary.window_labels and summary.statistics_starts. Runs sequentially, in the
        order of `summaries`, so the random draw is reproducible.
        """
        rng = np.random.default_rng(RANDOM_SEED)

        for summary in summaries:
            seizure_starts = Segmenter.seizure_window_starts(summary, window_length)
            candidates = Segmenter.interictal_window_starts(summary, window_length)

            size = min(len(candidates), len(seizure_starts))
            normal_starts = np.sort(rng.choice(candidates, size=size, replace=False)).tolist() if size else []

            summary.window_starts = seizure_starts + normal_starts
            summary.window_labels = [1] * len(seizure_starts) + [0] * len(normal_starts)
            summary.statistics_starts = Segmenter.statistics_window_starts(summary, window_length)

    @staticmethod
    def plan_full_file(summary: Summary, window_length: int, shift: int = SHIFT_SECONDS) -> None:
        """
        Every window of the file, in order (error analysis on whole recordings; not balanced).
        """
        starts = list(range(0, int(summary.duration()) - window_length + 1, shift))

        summary.window_starts = starts
        summary.window_labels = [int(summary.has_anomaly_in_interval(t, t + window_length) != "normal") for t in starts]
        summary.statistics_starts = Segmenter.statistics_window_starts(summary, window_length)

    @staticmethod
    def statistics_window_starts(summary: Summary, window_length: int) -> list[int]:
        """
        STATISTICS_WINDOWS starts evenly spaced from the beginning to the end of the file.
        """
        last_start = int(summary.duration()) - window_length

        return np.linspace(0, last_start, STATISTICS_WINDOWS).astype(int).tolist()

    @staticmethod
    def seizure_window_starts(summary: Summary, window_length: int) -> list[int]:
        last_start = int(summary.duration()) - window_length
        starts = set()

        for start, end in zip(summary.start_occurrence, summary.end_occurrence):
            # [t, t + window_length] overlaps [start, end]
            first = max(start - window_length + 1, 0)
            last = min(end - 1, last_start)
            starts.update(range(first, last + 1, SHIFT_SECONDS))

        return sorted(starts)

    @staticmethod
    def interictal_window_starts(summary: Summary, window_length: int) -> np.ndarray:
        offset = Dataset.file_offset(summary.dataset_name, summary.file_name)
        seizures = Dataset.record_seizures(summary.dataset_name, summary.record_name)

        starts = np.arange(0, int(summary.duration()) - window_length + 1, SHIFT_SECONDS)
        absolute = offset + starts

        far = np.ones(len(starts), dtype=bool)
        for start, end in seizures:
            before = absolute + window_length <= start - INTERICTAL_GAP_SECONDS
            after = absolute >= end + INTERICTAL_GAP_SECONDS
            far &= before | after

        return starts[far]
