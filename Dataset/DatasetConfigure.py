import Dataset.CHBMIT.ConfigureCHBMIT as ConfigureCHBMIT
import Dataset.CHBMIT.DatasetCHBMIT as DatasetCHBMIT
from Database.DatabaseSummary import DatabaseSummary
from Dataset.DatasetTypeEnum import DatasetTypeEnum


def configure(dataset_type: DatasetTypeEnum):
    """
    Download the dataset and register its seizure files in the database.
    """
    match dataset_type:
        case DatasetTypeEnum.CHBMIT:
            ConfigureCHBMIT.download_and_process()
            return

        case _:
            print(f"DatasetConfigure [NOT_MAPPED]: {dataset_type.name}")


def is_configured(dataset_type: DatasetTypeEnum) -> bool:
    """
    Whether the seizure files of the dataset are already registered in the database.
    """
    match dataset_type:
        case DatasetTypeEnum.CHBMIT:
            seizure_files = DatabaseSummary().summaries_with_anomaly(dataset_name=dataset_type.name)
            return len(seizure_files) >= DatasetCHBMIT.MIN_SEIZURE_FILES

        case _:
            print(f"DatasetConfigure [NOT_MAPPED]: {dataset_type.name}")
            return False
