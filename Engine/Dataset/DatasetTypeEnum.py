from enum import Enum


class DatasetTypeEnum(Enum):
    """
    Datasets supported by the pipeline.
    """

    NONE = 0
    CHBMIT = 1
    Siena = 2


def dataset_enum_by_name(dataset_name: str) -> DatasetTypeEnum:
    """
    Dataset enum from its name (NONE when not mapped).
    """
    dataset_map = {
        "CHBMIT": DatasetTypeEnum.CHBMIT,
        "Siena": DatasetTypeEnum.Siena,
    }

    if dataset_name in dataset_map:
        return dataset_map[dataset_name]

    print(f"DatasetTypeEnum [NOT_MAPPED]: {dataset_name}")
    return DatasetTypeEnum.NONE
