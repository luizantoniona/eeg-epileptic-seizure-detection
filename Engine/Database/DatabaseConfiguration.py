from Engine.Database.Database import Database


def configure():
    """
    Create the tables of the database (summaries and per-patient metrics).
    """
    database = Database()
    database.execute_from_file("./Engine/Database/SQL/Structure/create_table_summary_info.sql")
    database.execute_from_file("./Engine/Database/SQL/Structure/create_table_metrics_patient_info.sql")


def is_configured() -> bool:
    """
    Whether both tables already exist.
    """
    database = Database()
    return bool(database.verify_table("summary_info")) and bool(database.verify_table("metrics_patient_info"))
