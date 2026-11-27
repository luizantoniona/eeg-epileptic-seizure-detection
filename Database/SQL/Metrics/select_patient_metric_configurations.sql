SELECT dataset_name, model_name, model_data_domain, model_window_length, COUNT(*) AS folds
FROM metrics_patient_info
GROUP BY dataset_name, model_name, model_data_domain, model_window_length
