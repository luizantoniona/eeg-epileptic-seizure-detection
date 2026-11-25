INSERT OR REPLACE INTO metrics_patient_info
(
    dataset_name,
    model_name,
    model_data_domain,
    model_window_length,
    test_patient,
    accuracy,
    `precision`,
    sensitivity,
    specificity,
    true_positive_rate,
    false_positive_rate,
    f1_score,
    auc,
    true_positives,
    true_negatives,
    false_positives,
    false_negatives,
    total_samples
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
