from Dataset.DatasetTypeEnum import dataset_enum_by_name
from Object.Signal.SignalTypeEnum import signal_enum_by_name
from IA.NeuralNetworkTypeEnum import neural_network_enum_by_name


def datasets():
    return dataset_enum_by_name("CHBMIT")


def signals():
    return [
        signal_enum_by_name("Time"),
        signal_enum_by_name("PSDWelch"),
        signal_enum_by_name("PSDMultitaper"),
        signal_enum_by_name("Spectrogram"),
        signal_enum_by_name("DWT"),
    ]


def models():
    return [
        neural_network_enum_by_name("RNN"),
        neural_network_enum_by_name("CNN"),
        neural_network_enum_by_name("CRNN"),
    ]


def lopo_dir(kind: str, dataset_name: str, signal_name: str, model_name: str, window_length: int) -> str:
    """
    Folder of the LOPOCV outputs of one configuration. kind: Models, Predictions, Hyperparameters or Tuner.
    """
    return f"data/{kind}/LOPO/{dataset_name}/{signal_name}/{model_name}/{window_length}"


def windows():
    return [
        1,
        2,
        5,
        10,
    ]
