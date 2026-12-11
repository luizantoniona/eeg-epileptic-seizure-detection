import Engine.Utils.Paths as Paths
from Engine.Dataset.DatasetTypeEnum import dataset_enum_by_name
from Engine.IA.NeuralNetworkTypeEnum import neural_network_enum_by_name
from Engine.Object.Signal.SignalTypeEnum import signal_enum_by_name


def datasets():
    """
    Dataset used by the experiments (default for training, the queue and the report).
    """
    return dataset_enum_by_name("CHBMIT")


def dataset_names() -> list[str]:
    """
    Names of every dataset supported by the pipeline.
    """
    from Engine.Dataset.DatasetTypeEnum import DatasetTypeEnum

    return [dataset.name for dataset in DatasetTypeEnum if dataset != DatasetTypeEnum.NONE]


def signals():
    """
    Representations evaluated.
    """
    return [
        signal_enum_by_name("Time"),
        signal_enum_by_name("PSDWelch"),
        signal_enum_by_name("PSDMultitaper"),
        signal_enum_by_name("Spectrogram"),
        signal_enum_by_name("DWT"),
    ]


def models():
    """
    Architectures evaluated.
    """
    return [
        neural_network_enum_by_name("RNN"),
        neural_network_enum_by_name("CNN"),
        neural_network_enum_by_name("CRNN"),
    ]


def output_dir(kind: str, dataset_name: str, signal_name: str, model_name: str, window_length: int) -> str:
    """
    Folder of the outputs of one configuration. kind: Models, Predictions, Hyperparameters, Tuner or Continuous.
    """
    return Paths.configuration_dir(kind, dataset_name, signal_name, model_name, window_length)


def windows():
    """
    Window lengths (s) evaluated.
    """
    return [
        1,
        2,
        5,
        10,
    ]
