import glob
import numpy as np
import Utils.Commons as cm
from Dataset.DatasetTypeEnum import dataset_enum_by_name
from IA.NeuralNetworkTypeEnum import neural_network_enum_by_name
from Object.Signal.SignalTypeEnum import signal_enum_by_name
from Utils.Graphics.ROCPlotter import ROCPlotter

# ROC curves from OUT-OF-FOLD predictions (LOPOCV): every segment is scored by the model
# that never saw its patient during tuning or training. Predictions of all test patients are pooled.
DATASET = dataset_enum_by_name("CHBMIT")
MODEL = neural_network_enum_by_name("CNN")
DOMAIN = signal_enum_by_name("Time")
windows = [1, 2, 5, 10]
colors = ["r", "g", "b", "y"]

plotter = ROCPlotter()

for window, color in zip(windows, colors):
    files = sorted(glob.glob(f"{cm.output_dir('Predictions', DATASET.name, DOMAIN.name, MODEL.name, window)}/*.npz"))

    if not files:
        print(f"No predictions found for {MODEL.name}, {DOMAIN.name}, window size {window}")
        continue

    folds = [np.load(file) for file in files]
    y_true = np.concatenate([fold["y_true"] for fold in folds])
    y_prob = np.concatenate([fold["y_prob"] for fold in folds])

    print(f"{MODEL.name} {DOMAIN.name} {window}s: {len(files)} test patients, {len(y_true)} segments")
    plotter.add_curve(y_true, y_prob, label=f"{MODEL.name} {DOMAIN.name} {window}", color=color)

plotter.plot()
