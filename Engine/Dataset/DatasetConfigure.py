import Engine.Dataset.CHBMIT.ConfigureCHBMIT as ConfigureCHBMIT
import Engine.Dataset.CHBMIT.DatasetCHBMIT as DatasetCHBMIT
import Engine.Dataset.Siena.ConfigureSiena as ConfigureSiena
import Engine.Dataset.Siena.DatasetSiena as DatasetSiena
from Engine.Database.DatabaseSummary import DatabaseSummary
from Engine.Dataset.DatasetTypeEnum import DatasetTypeEnum


def configure(dataset_type: DatasetTypeEnum):
    """
    Download the dataset and register its seizure files in the database.
    """
    match dataset_type:
        case DatasetTypeEnum.CHBMIT:
            ConfigureCHBMIT.download_and_process()
            return

        case DatasetTypeEnum.Siena:
            ConfigureSiena.download_and_process()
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

        case DatasetTypeEnum.Siena:
            seizure_files = DatabaseSummary().summaries_with_anomaly(dataset_name=dataset_type.name)
            return len(seizure_files) >= DatasetSiena.MIN_SEIZURE_FILES

        case _:
            print(f"DatasetConfigure [NOT_MAPPED]: {dataset_type.name}")
            return False
