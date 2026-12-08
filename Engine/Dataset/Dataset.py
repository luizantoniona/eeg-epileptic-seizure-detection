"""
Dataset-specific information used by the generic pipeline (subjects, reading, record timeline).
"""

import mne

import Engine.Dataset.CHBMIT.DatasetCHBMIT as DatasetCHBMIT
import Engine.Dataset.Siena.DatasetSiena as DatasetSiena
from Engine.Dataset.DatasetTypeEnum import DatasetTypeEnum, dataset_enum_by_name


def _module(dataset):
    """
    Module with the specifics of the dataset (accepts the enum or its name).
    """
    dataset_type = dataset if isinstance(dataset, DatasetTypeEnum) else dataset_enum_by_name(dataset)

    match dataset_type:
        case DatasetTypeEnum.CHBMIT:
            return DatasetCHBMIT

        case DatasetTypeEnum.Siena:
            return DatasetSiena

        case _:
            raise ValueError(f"Dataset not mapped: {dataset}")


def subject_of(dataset, record_name: str) -> str:
    """
    Subject of a record: records of the same subject must stay in the same partition.
    """
    return _module(dataset).subject_of(record_name)


def read_raw(dataset, fullpath: str) -> mne.io.BaseRaw:
    """
    EDF recording with the channels used by the pipeline, in a fixed order.
    """
    return _module(dataset).read_raw(fullpath)


def file_offset(dataset, file_name: str) -> int:
    """
    Start (s) of a file on the continuous timeline of its record.
    """
    return _module(dataset).file_offset(file_name)


def record_seizures(dataset, record_name: str) -> list[tuple[int, int]]:
    """
    Every seizure (start, end) of a record on its continuous timeline.
    """
    return _module(dataset).record_seizures(record_name)
