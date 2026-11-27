import mne
import numpy as np
import matplotlib.pyplot as plt
import Utils.Commons as cm
from IA.NNBase import NNBase
from Preprocessor.Preprocessor import Preprocessor
from Dataset.DatasetTypeEnum import dataset_enum_by_name
from Object.Signal.SignalTypeEnum import signal_enum_by_name
from Object.Signal.SignalTypeEnum import SignalTypeEnum
from Utils.Graphics.Heatmap import plot_2d_heatmap
from Utils.Graphics.SignalPlot import plot_signal
from Preprocessor.Loader.Loader import Loader
from IA.NeuralNetworkTypeEnum import neural_network_enum_by_name

DATASET = dataset_enum_by_name("CHBMIT")
MODELS = [
    neural_network_enum_by_name("RNN"),
    # neural_network_enum_by_name("CNN"),
    neural_network_enum_by_name("CRNN"),
]
DOMAINS = [
    # signal_enum_by_name("PSDWelch"),
    signal_enum_by_name("PSDMultitaper"),
]
WINDOWS = [
    # 5,
    10,
]


FILE_NAME = "chb04_28.edf"

all_wrong_pred = []


def label_name(label) -> str:
    return "epilepsy" if int(label) == 1 else "normal"


for model in MODELS:
    for domain in DOMAINS:
        for window in WINDOWS:

            summaries = Loader.load_summary(dataset_type=DATASET, file_name=FILE_NAME)
            mne.utils.set_log_level("CRITICAL")
            Loader.load_segmented_data(summaries, signal_type=SignalTypeEnum.Time, window_length=window, overlap_shift_size=window)
            signal_original = summaries[0].signal.get_data_segmented()
            labels_original = summaries[0].signal.get_label_segmented()
            signal_combined = np.concatenate(signal_original, axis=1)

            # plot_signal(signal_combined, FILE_NAME, SignalTypeEnum.Time, 256)

            data, labels, groups = Preprocessor.preprocess_with_file_name(dataset_type=DATASET, model_type=model, signal_type=domain, window_length=window, overlap_shift_size=window, file_name=FILE_NAME)

            # LOPOCV: use the model of the fold in which this file's patient was the (unseen) test patient.
            test_patient = groups[0]
            model_path = f"{cm.output_dir('Models', DATASET.name, domain.name, model.name, window)}/{test_patient}.keras"

            modelNN = NNBase(0, 0)
            modelNN.load_model(model_path)

            modelNN.predict_classes(data)

            index = [i for i in range(modelNN.predictions.size) if modelNN.predictions[i] != labels[i]]

            all_wrong_pred.append(f"Model: {model.name} | Domain: {domain.name} | Window: {window} | Test patient: {test_patient} | INDEXES: {index}")

            for i in range(summaries[0].get_nr_occurrence()):
                print(f"START: {summaries[0].start_time_of_ocurrence(i)} | END: {summaries[0].end_time_of_ocurrence(i)}")

            for i in index:
                plot_signal(signal_original[i], f"Index: {i} | GROUND TRUTH: {labels_original[i]} | PREDICTION: {label_name(modelNN.predictions[i])}", SignalTypeEnum.Time, 256)
                plot_signal(data[i], f"Index: {i} | GROUND TRUTH: {label_name(labels[i])} | PREDICTION: {label_name(modelNN.predictions[i])}", domain, 256)

print(all_wrong_pred)
