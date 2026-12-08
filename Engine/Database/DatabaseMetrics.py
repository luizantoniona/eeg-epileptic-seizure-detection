from Engine.Database.Database import Database


class DatabaseMetrics(Database):
    """
    Access to the metrics_patient_info table (one row per test patient of each configuration).
    """

    def __init__(self):
        super().__init__()
        self.execute_from_file("./Engine/Database/SQL/Structure/create_table_metrics_patient_info.sql")

    def insert_patient_metrics_data(
        self,
        dataset_name,
        model_name,
        model_data_domain,
        model_window_length,
        test_patient,
        accuracy,
        precision,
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
        total_samples,
    ):
        """
        Insert the metrics of one test patient into the database.
        """
        fd = open("./Engine/Database/SQL/Metrics/insert_patient_metric.sql", "r")
        sql_file = fd.read()
        fd.close()

        try:
            self.cursor.execute(
                sql_file,
                (
                    dataset_name,
                    model_name,
                    model_data_domain,
                    model_window_length,
                    test_patient,
                    accuracy,
                    precision,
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
                    total_samples,
                ),
            )
            self.db.commit()

        except Exception as e:
            print(f"DatabaseMetrics [ERROR] {e}")

    def patient_metric_configurations(self) -> list[object]:
        """
        Retrieve every configuration (dataset, model, domain, window_length) with results and its number of test patients.
        """
        fd = open("./Engine/Database/SQL/Metrics/select_patient_metric_configurations.sql", "r")
        sql_file = fd.read()
        fd.close()

        try:
            self.cursor.execute(sql_file)
            return self.cursor.fetchall()

        except Exception as e:
            print(f"DatabaseMetrics [EMPTY] {e}")
            return []

    def patient_metrics_by_model_domain_window(self, dataset_name, model_name, domain_name, window_length) -> list[object]:
        """
        Retrieve the metrics (one row per test patient) by model, domain and window_length.
        """
        fd = open("./Engine/Database/SQL/Metrics/select_patient_metrics_by_model_domain_window.sql", "r")
        sql_file = fd.read()
        fd.close()

        try:
            self.cursor.execute(sql_file, (dataset_name, model_name, domain_name, window_length))
            return self.cursor.fetchall()

        except Exception as e:
            print(f"DatabaseMetrics [EMPTY] {e}")
            return []
