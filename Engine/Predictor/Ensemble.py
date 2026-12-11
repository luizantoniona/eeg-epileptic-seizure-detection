import numpy as np

from Engine.Predictor.Prediction import Prediction


class Ensemble:
    """
    Combination of the predictions of several configurations for the same recording.
    """

    @staticmethod
    def combine(predictions: dict[str, Prediction]) -> Prediction:
        """
        Mean probability of the members (equal weights) at the window ends present in all of them. Windows of
        different lengths ending at the same t are combined, so the decision remains causal.

        Parameters:
        - predictions (dict): {member name: prediction of that configuration}.
        """
        members = list(predictions.values())
        ends = members[0].ends

        for member in members[1:]:
            ends = np.intersect1d(ends, member.ends)

        rows = [member.probability()[np.searchsorted(member.ends, ends)] for member in members]

        return Prediction(members[0].file_name, max(member.window_length for member in members), ends, np.array(rows), list(predictions))
