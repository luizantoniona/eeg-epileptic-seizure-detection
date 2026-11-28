import argparse


class ConfigureCommand:
    """
    Downloads the dataset files with seizures and creates the database (summary_info). Steps already done are skipped.
    """

    NAME = "configure"
    HELP = "download the CHB-MIT files with seizures and create the database"

    @staticmethod
    def add_arguments(parser: argparse.ArgumentParser):
        """
        No options.
        """
        pass

    @staticmethod
    def execute(args: argparse.Namespace):
        """
        Create the database tables and download/register the dataset, when not done yet.
        """
        import Database.DatabaseConfiguration as DBConfig
        import Dataset.DatasetConfigure as DTConfig
        from Dataset.DatasetTypeEnum import DatasetTypeEnum

        if not DBConfig.is_configured():
            DBConfig.configure()

        if not DTConfig.is_configured(DatasetTypeEnum.CHBMIT):
            DTConfig.configure(DatasetTypeEnum.CHBMIT)
