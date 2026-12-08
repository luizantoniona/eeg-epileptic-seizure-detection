from Engine.Database.Database import Database


class DatabaseSummary(Database):
    """
    Access to the summary_info table (one row per EEG file with its seizure annotations).
    """

    def __init__(self):
        super().__init__()

    def insert_sumarry_data(self, dataset_name, record_name, file_name, start_time, end_time, nr_occurrence, start_occurrence, end_occurrence, nr_channels, ds_channels, disease_type):
        """
        Insert summary data into the database.
        """
        fd = open("./Engine/Database/SQL/Summary/insert_summary.sql", "r")
        sql_file = fd.read()
        fd.close()

        try:
            self.cursor.execute(
                sql_file,
                (
                    dataset_name,
                    record_name,
                    file_name,
                    start_time,
                    end_time,
                    nr_occurrence,
                    start_occurrence,
                    end_occurrence,
                    nr_channels,
                    ds_channels,
                    disease_type,
                ),
            )
            self.db.commit()

        except:
            print(f"DatabaseSummary [ALREADY_EXIST]: {file_name}")

    def summary_by_name(self, dataset_name, file_name) -> object:
        """
        Retrieve summary data from the database based on the file name.
        """
        fd = open("./Engine/Database/SQL/Summary/select_summary_by_name.sql", "r")
        sql_file = fd.read()
        fd.close()

        try:
            self.cursor.execute(
                sql_file,
                (
                    dataset_name,
                    file_name,
                ),
            )
            return self.cursor.fetchone()

        except:
            print(f"DatabaseSummary: [DONT_EXIST]: {file_name}")

    def summaries(self, dataset_name) -> list[object]:
        """
        Retrieve all summary data from the database.
        """
        fd = open("./Engine/Database/SQL/Summary/select_all_summaries.sql", "r")
        sql_file = fd.read()
        fd.close()

        try:
            self.cursor.execute(sql_file, (dataset_name,))
            return self.cursor.fetchall()

        except:
            print(f"DatabaseSummary: [DONT_EXIST]")
            return []

    def summaries_with_anomaly(self, dataset_name) -> list[object]:
        """
        Retrieve all summary data with anomaly information from the database.
        """
        fd = open("./Engine/Database/SQL/Summary/select_all_summaries_with_anomaly.sql", "r")
        sql_file = fd.read()
        fd.close()

        try:
            self.cursor.execute(sql_file, (dataset_name,))
            return self.cursor.fetchall()

        except:
            print(f"DatabaseSummary: [DONT_EXIST]")
            return []
