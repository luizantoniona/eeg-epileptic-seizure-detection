SELECT * FROM metrics_patient_info
    WHERE dataset_name = ?
    AND model_name = ?
    AND model_data_domain = ?
    AND model_window_length = ?
    ORDER BY test_patient;
