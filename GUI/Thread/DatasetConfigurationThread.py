from PyQt5.QtCore import QThread
import Dataset.DatasetConfigure as DatasetConfigure
from Dataset.DatasetTypeEnum import dataset_enum_by_name


class DatasetConfigurationThread(QThread):
    """
    Class: DatasetConfigurationThread

    Downloads and configures a dataset without freezing the window (QThread.finished is emitted at the end).
    """

    def __init__(self, dataset_name):
        super().__init__()
        self.dataset_type = dataset_enum_by_name(dataset_name)

    def run(self):
        DatasetConfigure.configure(dataset_type=self.dataset_type)
