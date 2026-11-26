import argparse
import gc
import Utils.Commons as cm
from Preprocessor.Preprocessor import Preprocessor
from Preprocessor.Transposer.Transposer import Transposer
from Trainer.Trainer import Trainer
from Object.Signal.SignalTypeEnum import signal_enum_by_name
from IA.NeuralNetworkTypeEnum import neural_network_enum_by_name

# Leave-one-patient-out cross-validation for every architecture x representation x window.
# Completed folds are skipped, so the script can be stopped and resumed.
# Restrict the lists below (or use the command-line options) to run a subset of the configurations.
#
# Splitting one configuration across machines:
#   1. run the tuning once:            python utils_train.py --domains Time --windows 1 --models RNN --tune-only
#   2. copy data/Hyperparameters/ to the other machines (the saved hyperparameters are loaded instead of tuning again)
#   3. run different folds on each:    python utils_train.py --domains Time --windows 1 --models RNN --patients chb01 chb03
#   4. copy each machine's data/Predictions/ back and rebuild the metrics table with utils_collect.py
DATASET = cm.datasets()
MODELS = cm.models()
DOMAINS = cm.signals()
WINDOWS = cm.windows()
PATIENTS = None  # None = all LOPOCV patients
TUNE_ONLY = False


def run():
    for domain in DOMAINS:
        for window in WINDOWS:
            # Preprocessing does not depend on the architecture: compute it once and reuse it for every model.
            print(f"##### PREPROCESSING {domain.name} | {window}s #####")
            data, labels, groups = Preprocessor.load(dataset_type=DATASET, signal_type=domain, window_length=window)

            for model in MODELS:
                print(f"##### TRAINING (LOPOCV) {model.name} | {domain.name} | {window}s #####")
                model_data = Transposer.transpose(signal_type=domain, model_type=model, data=data)
                Trainer.train(dataset_type=DATASET, model_type=model, signal_type=domain, window_length=window, data=model_data, labels=labels, groups=groups, test_patients=PATIENTS, tune_only=TUNE_ONLY)
                del model_data
                gc.collect()

            del data, labels, groups
            gc.collect()


def parse_args():
    parser = argparse.ArgumentParser(description="LOPOCV training (all configurations by default).")
    parser.add_argument("--domains", nargs="+", help="e.g. Time PSDWelch PSDMultitaper Spectrogram DWT")
    parser.add_argument("--windows", nargs="+", type=int, help="e.g. 1 2 5 10")
    parser.add_argument("--models", nargs="+", help="e.g. RNN CNN CRNN")
    parser.add_argument("--patients", nargs="+", help="LOPOCV test patients to run, e.g. chb01 chb03 (default: all)")
    parser.add_argument("--tune-only", action="store_true", help="only run (or load) the hyperparameter tuning")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.domains:
        DOMAINS = [signal_enum_by_name(name) for name in args.domains]
    if args.windows:
        WINDOWS = args.windows
    if args.models:
        MODELS = [neural_network_enum_by_name(name) for name in args.models]
    PATIENTS = args.patients
    TUNE_ONLY = args.tune_only
    run()
