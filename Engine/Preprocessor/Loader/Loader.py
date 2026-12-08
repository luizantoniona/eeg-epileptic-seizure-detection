import concurrent.futures

import Engine.Object.SummaryConverter as Converter
from Engine.Database.DatabaseSummary import DatabaseSummary
from Engine.Dataset.DatasetTypeEnum import DatasetTypeEnum
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum
from Engine.Object.Summary import Summary
from Engine.Preprocessor.Normalizer.Normalizer import Normalizer
from Engine.Preprocessor.Segmenter.Segmenter import Segmenter

OVERLAP_SHIFT_SIZE_DEFAULT = 1


class Loader:
    """
    This class provides functions to load and process summary data from a database, as well as generate various types of data and segmented data from the loaded summaries.
    """

    @staticmethod
    def load_summaries(dataset_type: DatasetTypeEnum) -> list[Summary]:
        """
        Load summary data from the database and convert it into a list of Summary objects.
        """
        summaries = []

        database = DatabaseSummary()
        db_objects = database.summaries(dataset_type.name)

        for db_object in db_objects:
            summaries.append(Converter.model_from_tuple(db_object))

        return summaries

    @staticmethod
    def load_anomalous_summaries(dataset_type: DatasetTypeEnum) -> list[Summary]:
        """
        Load anomalous summary data from the database and convert it into Summary objects.
        """
        summaries = []

        database = DatabaseSummary()
        db_objects = database.summaries_with_anomaly(dataset_type.name)

        for db_object in db_objects:
            summaries.append(Converter.model_from_tuple(db_object))

        return summaries

    @staticmethod
    def load_summary(dataset_type: DatasetTypeEnum, file_name: str = "") -> list[Summary]:
        """
        Load summary data from the database and convert it into Summary object.
        """
        summaries = []

        database = DatabaseSummary()
        db_object = database.summary_by_name(dataset_type.name, file_name)

        summaries.append(Converter.model_from_tuple(db_object))

        return summaries

    @staticmethod
    def load_segmented_data(summaries: list[Summary], signal_type: SignalTypeEnum, window_length: int, overlap_shift_size: int = OVERLAP_SHIFT_SIZE_DEFAULT, full_file=False, max_workers=8) -> list[Summary]:
        """
        Choose the windows of every file (Segmenter: seizure windows + interictal windows; or every window of the
        file with full_file), compute their representation and the normalization statistics of each recording
        (summary.statistics = (median, IQR)).

        The windows are chosen sequentially, so the random choice of the interictal windows does not depend on the
        thread order. The statistics windows are reduced to the statistics inside each thread and discarded, so they
        never accumulate in memory.

        Returns:
            list[Summary]: the summaries with at least one window.
        """
        if not summaries or window_length <= 0:
            print("NO SUMMARIES OR INVALID WINDOW LENGTH.")
            return []

        if full_file:
            for summary in summaries:
                Segmenter.plan_full_file(summary, window_length, shift=overlap_shift_size)
        else:
            Segmenter.plan(summaries, window_length)

        summaries = [summary for summary in summaries if summary.window_starts]

        def generate(summary: Summary):
            print(f"GENERATING:{signal_type.name} WINDOW:{str(window_length)} FILE:{summary.file_name} WINDOWS:{len(summary.window_starts)}")
            summary.generate_segmented_data(signal_type=signal_type, window_length=window_length)

            summary.statistics = Normalizer.recording_statistics(summary.statistics_windows, signal_type)
            del summary.statistics_windows

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            list(executor.map(generate, summaries))

        return summaries
