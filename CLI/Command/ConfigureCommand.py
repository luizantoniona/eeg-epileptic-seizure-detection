import argparse


class ConfigureCommand:
    """
    Downloads the dataset files with seizures and creates the database (summary_info). Steps already done are skipped.
    """

    NAME = "configure"
    HELP = "download the files with seizures of a dataset and create the database"

    @staticmethod
    def add_arguments(parser: argparse.ArgumentParser):
        """
        Dataset to configure (default: CHB-MIT).
        """
        parser.add_argument("--dataset", choices=["CHBMIT", "Siena"], default="CHBMIT", help="dataset to download and register (default: CHBMIT)")

    @staticmethod
    def execute(args: argparse.Namespace):
        """
        Create the database tables and download/register the dataset, when not done yet.
        """
        import Engine.Database.DatabaseConfiguration as DBConfig
        import Engine.Dataset.DatasetConfigure as DTConfig
        from Engine.Dataset.DatasetTypeEnum import dataset_enum_by_name

        if not DBConfig.is_configured():
            DBConfig.configure()

        dataset_type = dataset_enum_by_name(args.dataset)
        if not DTConfig.is_configured(dataset_type):
            DTConfig.configure(dataset_type)
