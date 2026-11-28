import numpy as np

RANDOM_SEED = 42


class Balancer:
    """
    Class balancing by undersampling within each patient.
    """

    @staticmethod
    def balance(data, labels, groups):
        """
        Balance classes by random undersampling of the majority class, independently within each
        patient (group), so every patient-wise test fold is balanced. A fixed seed makes the selection
        reproducible across architectures, representations and windows.

        Returns:
            tuple: (data, labels, groups) balanced.
        """
        selected = Balancer.balanced_indices(labels, groups)

        return data[selected], labels[selected], groups[selected]

    @staticmethod
    def balanced_indices(labels, groups) -> np.ndarray:
        """
        Indices of the balanced selection (see balance).
        """
        rng = np.random.default_rng(RANDOM_SEED)

        selected = []
        for group in np.unique(groups):
            group_indices = np.where(groups == group)[0]
            selected.append(Balancer._balanced_indices(labels[group_indices], group_indices, rng))

        return np.concatenate(selected)

    @staticmethod
    def _balanced_indices(labels, indices, rng):
        """
        Indices of one group with as many segments of each class as the minority class (none if a class is missing).
        """
        unique_labels, counts = np.unique(labels, return_counts=True)

        if len(unique_labels) < 2:
            return np.array([], dtype=int)

        min_count = np.min(counts)

        selected = []
        for label in unique_labels:
            label_indices = indices[labels == label]
            selected.append(np.sort(rng.choice(label_indices, size=min_count, replace=False)))

        return np.concatenate(selected)
