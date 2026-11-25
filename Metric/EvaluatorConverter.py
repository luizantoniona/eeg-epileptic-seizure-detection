"""
Module: EvaluatorConverter
"""

from Metric.Evaluation import Evaluation


def model_from_tuple(metric_tuple) -> Evaluation:
    """
    Converts a metric row from `metrics_patient_info` (leave-one-patient-out) to an Evaluation object.
    """
    model = Evaluation(
        metric_tuple["dataset_name"],
        metric_tuple["model_name"],
        metric_tuple["model_data_domain"],
        metric_tuple["model_window_length"],
        metric_tuple["true_positives"],
        metric_tuple["true_negatives"],
        metric_tuple["false_positives"],
        metric_tuple["false_negatives"],
        metric_tuple["total_samples"],
        metric_tuple["accuracy"],
        metric_tuple["precision"],
        metric_tuple["sensitivity"],
        metric_tuple["specificity"],
        metric_tuple["true_positive_rate"],
        metric_tuple["false_positive_rate"],
        metric_tuple["f1_score"],
        auc=metric_tuple["auc"],
        test_patient=metric_tuple["test_patient"],
    )

    return model
