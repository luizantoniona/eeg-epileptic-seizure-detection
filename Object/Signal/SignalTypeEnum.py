from enum import Enum


class SignalTypeEnum(Enum):
    """
    EEG representations (signal domains) supported by the pipeline.
    """

    NONE = 0
    Time = 1
    PSDWelch = 2
    PSDMultitaper = 3
    Spectrogram = 4
    DWT = 5


def signal_enum_by_name(signal_name: str) -> SignalTypeEnum:
    """
    Signal enum from its name (NONE when not mapped).
    """
    dataset_map = {
        "Time": SignalTypeEnum.Time,
        "PSDWelch": SignalTypeEnum.PSDWelch,
        "PSDMultitaper": SignalTypeEnum.PSDMultitaper,
        "Spectrogram": SignalTypeEnum.Spectrogram,
        "DWT": SignalTypeEnum.DWT,
    }

    if signal_name in dataset_map:
        return dataset_map[signal_name]

    print(f"SignalTypeEnum [NOT_MAPPED]: {signal_name}")
    return SignalTypeEnum.NONE
