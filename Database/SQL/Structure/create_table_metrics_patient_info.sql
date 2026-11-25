CREATE TABLE IF NOT EXISTS metrics_patient_info
(
    dataset_name VARCHAR(20),
    model_name VARCHAR(20),
    model_data_domain VARCHAR(20),
    model_window_length INTEGER,
    test_patient VARCHAR(20),
    accuracy FLOAT,
    `precision` FLOAT,
    sensitivity FLOAT,
    specificity FLOAT,
    true_positive_rate FLOAT,
    false_positive_rate FLOAT,
    f1_score FLOAT,
    auc FLOAT,
    true_positives INTEGER,
    true_negatives INTEGER,
    false_positives INTEGER,
    false_negatives INTEGER,
    total_samples INTEGER,
    UNIQUE (dataset_name, model_name, model_data_domain, model_window_length, test_patient)
);
