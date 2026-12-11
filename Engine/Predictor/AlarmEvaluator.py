import numpy as np

from Engine.Object.Summary import Summary
from Engine.Predictor.Prediction import Prediction

THRESHOLD = 0.5
NEAR_SECONDS = 600
REVIEW_MARGIN_SECONDS = 30


class AlarmEvaluator:
    """
    Alarms raised by a continuous prediction and their evaluation per seizure and per hour:
    - a window is positive when its probability reaches the threshold; with smoothing k of n, an alarm is raised at
      t when at least k of the last n windows (consecutive seconds) are positive;
    - a decision at t is seizure-related when its window [t - window_length, t] overlaps a seizure;
    - a seizure is detected when a seizure-related decision raises an alarm; latency = t of the first such alarm
      minus the seizure onset;
    - a false alarm is a run of consecutive alarms with no seizure-related decision, counted near the seizures
      (run starting within NEAR_SECONDS of one) or far from them, per hour of the non-seizure decisions of each part;
    - the time to review is the part of the predicted time an expert would read if only the alarms were inspected:
      the data of every alarm window plus REVIEW_MARGIN_SECONDS of context before and after it.
    """

    @staticmethod
    def alarms(prediction: Prediction, threshold: float = THRESHOLD, k: int = 1, n: int = 1) -> np.ndarray:
        """
        Alarm at each window end; the k-of-n count restarts at every gap between predicted intervals.
        """
        positive = prediction.probability() >= threshold
        alarm = np.zeros(len(positive), dtype=bool)

        for segment in np.split(np.arange(len(positive)), np.where(np.diff(prediction.ends) != 1)[0] + 1):
            counts = np.convolve(positive[segment].astype(int), np.ones(n, dtype=int))[:len(segment)]
            alarm[segment] = counts >= k

        return alarm

    @staticmethod
    def evaluate(summary: Summary, prediction: Prediction, threshold: float = THRESHOLD, k: int = 1, n: int = 1) -> dict:
        """
        Seizures, detected seizures, latencies (s) and false alarms of one recording.
        """
        ends = prediction.ends
        alarm = AlarmEvaluator.alarms(prediction, threshold, k, n)

        related = np.full(len(ends), -1)
        near = np.zeros(len(ends), dtype=bool)
        for seizure, (onset, offset) in enumerate(zip(summary.start_occurrence, summary.end_occurrence)):
            related[(ends > onset) & (ends - prediction.window_length < offset)] = seizure
            near |= (ends > onset - NEAR_SECONDS) & (ends - prediction.window_length < offset + NEAR_SECONDS)

        latencies = []
        for seizure, onset in enumerate(summary.start_occurrence):
            hits = np.where(alarm & (related == seizure))[0]
            if len(hits):
                latencies.append(float(ends[hits[0]] - onset))

        false_near = false_far = 0
        breaks = np.where((np.diff(ends) != 1) | (np.diff(alarm.astype(int)) != 0))[0] + 1
        for run in np.split(np.arange(len(ends)), breaks):
            if len(run) and alarm[run[0]] and np.all(related[run] == -1):
                if near[run[0]]:
                    false_near += 1
                else:
                    false_far += 1

        reviewed = AlarmEvaluator.reviewed(prediction, alarm)

        return {
            "file": summary.file_name,
            "hours": len(ends) / 3600,
            "hours_to_review": float(np.sum(reviewed)) / 3600,
            "seizures": len(summary.start_occurrence),
            "detected": len(latencies),
            "latencies": latencies,
            "false_alarms_near": false_near,
            "false_alarms_far": false_far,
            "hours_near": float(np.sum((related == -1) & near)) / 3600,
            "hours_far": float(np.sum((related == -1) & ~near)) / 3600,
        }

    @staticmethod
    def reviewed(prediction: Prediction, alarm: np.ndarray, margin: int = REVIEW_MARGIN_SECONDS) -> np.ndarray:
        """
        Seconds an expert would read (one per window end): those within the data of an alarm window
        [t - window_length, t] widened by margin seconds on both sides.
        """
        alarm_ends = prediction.ends[alarm]
        if not len(alarm_ends):
            return np.zeros(len(prediction.ends), dtype=bool)

        # Second s is read when some alarm end a satisfies s - margin <= a < s + window_length + margin
        index = np.searchsorted(alarm_ends, prediction.ends - margin)
        found = index < len(alarm_ends)
        nearest = alarm_ends[np.minimum(index, len(alarm_ends) - 1)]

        return found & (nearest < prediction.ends + prediction.window_length + margin)

    @staticmethod
    def summarize(results: list[dict]) -> dict:
        """
        Totals of several recordings: detected seizures, median latency, false alarms per hour and time to review.
        """
        hours = sum(result["hours"] for result in results)
        hours_to_review = sum(result["hours_to_review"] for result in results)
        latencies = [latency for result in results for latency in result["latencies"]]
        hours_near = sum(result["hours_near"] for result in results)
        hours_far = sum(result["hours_far"] for result in results)
        false_near = sum(result["false_alarms_near"] for result in results)
        false_far = sum(result["false_alarms_far"] for result in results)

        return {
            "seizures": sum(result["seizures"] for result in results),
            "detected": sum(result["detected"] for result in results),
            "latency_median": float(np.median(latencies)) if latencies else None,
            "false_alarms_per_hour_near": false_near / hours_near if hours_near else None,
            "false_alarms_per_hour_far": false_far / hours_far if hours_far else None,
            "false_alarms_per_hour": (false_near + false_far) / (hours_near + hours_far) if hours_near + hours_far else None,
            "hours": hours,
            "hours_to_review": hours_to_review,
            "fraction_to_review": hours_to_review / hours if hours else None,
        }
