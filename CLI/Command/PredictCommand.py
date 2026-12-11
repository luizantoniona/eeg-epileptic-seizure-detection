import argparse

THRESHOLD = 0.5


class PredictCommand:
    """
    Continuous prediction of recordings (one window ending every second) with one configuration or an ensemble of
    several (mean probability, windows aligned by their end), and the alarms of each smoothing rule: detected
    seizures, median latency, false alarms per hour near (within 10 min of a seizure) and far from the seizures, and
    the time an expert would review if only the alarms (with 30 s of context) were inspected.
    Predictions are saved in data/Continuous/{dataset}/ and reused.
    """

    NAME = "predict"
    HELP = "continuous prediction of recordings with a configuration or an ensemble, and its alarms"

    @staticmethod
    def add_arguments(parser: argparse.ArgumentParser):
        """
        Dataset, recordings, configurations (ensemble when more than one), threshold, smoothing rules and margin.
        """
        parser.add_argument("--dataset", required=True, help="CHBMIT or Siena")
        parser.add_argument("--configuration", nargs=3, action="append", required=True, metavar=("REPRESENTATION", "MODEL", "WINDOW"), help="e.g. PSDMultitaper CNN 1; repeat it for an ensemble")
        parser.add_argument("--trained-on", default="CHBMIT", help="dataset the models were trained on (default: CHBMIT)")
        parser.add_argument("--files", nargs="+", default=[], help="only these recordings (e.g. PN00-1.edf)")
        parser.add_argument("--patients", nargs="+", default=[], help="only the recordings of these patients (e.g. PN00 chb05)")
        parser.add_argument("--threshold", type=float, default=THRESHOLD)
        parser.add_argument("--smoothing", nargs=2, type=int, action="append", metavar=("K", "N"), help="alarm when k of the last n windows are positive; repeat it for several rules (default: 1 1)")
        parser.add_argument("--margin", type=int, default=0, help="only from MARGIN s before to MARGIN s after each seizure (default: whole recordings)")
        parser.add_argument("--recompute", action="store_true", help="ignore the saved predictions")

    @staticmethod
    def execute(args: argparse.Namespace):
        """
        Predict the selected recordings and print the alarms of each recording and the totals of each rule.
        """
        import mne

        import Engine.Dataset.Dataset as Dataset
        from Engine.Dataset.DatasetTypeEnum import dataset_enum_by_name
        from Engine.IA.NeuralNetworkTypeEnum import neural_network_enum_by_name
        from Engine.Object.Signal.SignalTypeEnum import signal_enum_by_name
        from Engine.Predictor.AlarmEvaluator import AlarmEvaluator
        from Engine.Predictor.Ensemble import Ensemble
        from Engine.Predictor.Predictor import Predictor
        from Engine.Preprocessor.Loader.Loader import Loader

        mne.utils.set_log_level("CRITICAL")
        summaries = Loader.load_anomalous_summaries(dataset_enum_by_name(args.dataset))

        if args.files:
            summaries = [summary for summary in summaries if summary.file_name in args.files]
        if args.patients:
            summaries = [summary for summary in summaries if Dataset.subject_of(summary.dataset_name, summary.record_name) in args.patients]
        if not summaries:
            print("NO RECORDINGS SELECTED.")
            return

        predictors = [Predictor(signal_enum_by_name(signal), neural_network_enum_by_name(model), int(window), args.trained_on) for signal, model, window in args.configuration]
        name = " + ".join(predictor.name() for predictor in predictors)
        print(f"== {name} · {len(summaries)} recordings · threshold {args.threshold}" + (f" · margin {args.margin} s" if args.margin else ""))

        # One configuration at a time over every recording, so the GPU holds the models of a single configuration
        members = {summary.file_name: {} for summary in summaries}
        for predictor in predictors:
            for summary in summaries:
                members[summary.file_name][predictor.name()] = predictor.predict(summary, args.margin, use_saved=not args.recompute)
                print(f"predicted {predictor.name()} {summary.file_name}")

            predictor.release()

        predictions = {}
        for summary in summaries:
            files = members[summary.file_name]
            predictions[summary.file_name] = (summary, Ensemble.combine(files) if len(files) > 1 else next(iter(files.values())))

        for k, n in args.smoothing or [(1, 1)]:
            results = [AlarmEvaluator.evaluate(summary, prediction, args.threshold, k, n) for summary, prediction in predictions.values()]

            print(f"== Smoothing {k} of {n}")
            for result in results:
                latencies = ", ".join(f"{latency:.0f}" for latency in result["latencies"]) or "-"
                print(f"{result['file']:<16} seizures {result['detected']}/{result['seizures']}  latency (s) {latencies:<16} false alarms near {result['false_alarms_near']:>4} far {result['false_alarms_far']:>4}")

            total = AlarmEvaluator.summarize(results)
            print(f"TOTAL detected {total['detected']}/{total['seizures']}, median latency {PredictCommand.number(total['latency_median'])} s, "
                  f"false alarms/h {PredictCommand.number(total['false_alarms_per_hour'])} (near {PredictCommand.number(total['false_alarms_per_hour_near'])}, far {PredictCommand.number(total['false_alarms_per_hour_far'])}), "
                  f"time to review {60 * total['hours_to_review']:.1f} of {60 * total['hours']:.1f} min ({PredictCommand.number(100 * total['fraction_to_review'] if total['fraction_to_review'] is not None else None)}%)")

    @staticmethod
    def number(value) -> str:
        """
        Value with one decimal, or - when undefined.
        """
        return "-" if value is None else f"{value:.1f}"
