import argparse
import gc

import Engine.Utils.Commons as cm


class TrainCommand:
    """
    Leave-one-patient-out cross-validation for every architecture x representation x window (or the selected subset).
    Completed folds are skipped and a saved tuning is reused, so an interrupted run can be resumed.

    Splitting one configuration across machines:
      1. run the tuning once:            python cli.py train --domains Time --windows 1 --models RNN --tune-only
      2. copy data/Hyperparameters/ to the other machines (the saved hyperparameters are loaded instead of tuning again)
      3. run different folds on each:    python cli.py train --domains Time --windows 1 --models RNN --patients chb01 chb03
      4. copy each machine's data/Predictions/ back and rebuild the metrics table with: python cli.py collect
    """

    NAME = "train"
    HELP = "training and evaluation (all configurations by default; resumable)"

    @staticmethod
    def add_arguments(parser: argparse.ArgumentParser):
        """
        Dataset, subsets of representations, windows, models and test patients, and --tune-only.
        """
        parser.add_argument("--dataset", default=cm.datasets().name, choices=cm.dataset_names(), help=f"dataset to train on (default: {cm.datasets().name})")
        parser.add_argument("--domains", nargs="+", help="e.g. Time PSDWelch PSDMultitaper Spectrogram DWT (default: all)")
        parser.add_argument("--windows", nargs="+", type=int, help="e.g. 1 2 5 10 (default: all)")
        parser.add_argument("--models", nargs="+", help="e.g. RNN CNN CRNN (default: all)")
        parser.add_argument("--patients", nargs="+", help="test patients to run, e.g. chb01 chb03 (default: all)")
        parser.add_argument("--tune-only", action="store_true", help="only run (or load) the hyperparameter tuning")

    @staticmethod
    def execute(args: argparse.Namespace):
        """
        Resolve the selected configurations and train them.
        """
        from Engine.Dataset.DatasetTypeEnum import dataset_enum_by_name
        from Engine.IA.NeuralNetworkTypeEnum import neural_network_enum_by_name
        from Engine.Object.Signal.SignalTypeEnum import signal_enum_by_name

        domains = [signal_enum_by_name(name) for name in args.domains] if args.domains else cm.signals()
        windows = args.windows or cm.windows()
        models = [neural_network_enum_by_name(name) for name in args.models] if args.models else cm.models()

        TrainCommand.train(domains, windows, models, patients=args.patients, tune_only=args.tune_only, dataset=dataset_enum_by_name(args.dataset))

    @staticmethod
    def train(domains: list, windows: list[int], models: list, patients: list[str] | None = None, tune_only: bool = False, dataset=None):
        """
        Train every (representation, window, model). Preprocessing does not depend on the architecture, so it is
        computed once per (representation, window) and reused for every model.
        """
        from Engine.Preprocessor.Preprocessor import Preprocessor
        from Engine.Preprocessor.Transposer.Transposer import Transposer
        from Engine.Trainer.Trainer import Trainer

        dataset = dataset or cm.datasets()

        for domain in domains:
            for window in windows:
                print(f"##### PREPROCESSING {domain.name} | {window}s #####")
                data, labels, groups = Preprocessor.load(dataset_type=dataset, signal_type=domain, window_length=window)

                for model in models:
                    print(f"##### TRAINING (LOPOCV) {model.name} | {domain.name} | {window}s #####")
                    model_data = Transposer.transpose(signal_type=domain, model_type=model, data=data)
                    Trainer.train(dataset_type=dataset, model_type=model, signal_type=domain, window_length=window, data=model_data, labels=labels, groups=groups, test_patients=patients, tune_only=tune_only)
                    del model_data
                    gc.collect()

                del data, labels, groups
                gc.collect()
