import os

import numpy as np


class Prediction:
    """
    Seizure probabilities of the windows of one recording, one window ending every second. Each window is indexed by
    its end t (s), so a decision at t only uses the data of [t - window_length, t].

    Attributes:
    - file_name (str): Recording.
    - window_length (int): Length (s) of the windows (the longest member for an ensemble).
    - ends (np.ndarray): End of each window (s), increasing.
    - probabilities (np.ndarray): One row per member (fold model or ensemble member), one column per window.
    - members (list[str]): Name of each row.
    """

    def __init__(self, file_name: str, window_length: int, ends: np.ndarray, probabilities: np.ndarray, members: list[str]):
        self.file_name = file_name
        self.window_length = window_length
        self.ends = np.asarray(ends)
        self.probabilities = np.asarray(probabilities, dtype=np.float32)
        self.members = list(members)

    def probability(self) -> np.ndarray:
        """
        Seizure probability of each window: mean of the members.
        """
        return self.probabilities.mean(axis=0)

    def save(self, path: str):
        """
        Write the prediction as a compressed .npz file.
        """
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez_compressed(path, file_name=self.file_name, window_length=self.window_length, ends=self.ends, probabilities=self.probabilities, members=np.array(self.members))

    @staticmethod
    def load(path: str) -> "Prediction":
        """
        Read a prediction written by save.
        """
        data = np.load(path)
        return Prediction(str(data["file_name"]), int(data["window_length"]), data["ends"], data["probabilities"], data["members"].tolist())
