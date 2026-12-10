import os
import re
import time
from urllib.request import urlretrieve

from wfdb import io

import Engine.Utils.Paths as Paths
from Engine.Database.DatabaseSummary import DatabaseSummary

# Versioned PhysioNet URL (CHB-MIT Scalp EEG Database v1.0.0), for reproducibility.
BASE_URL = "https://physionet.org/files/chbmit/1.0.0/"
DOWNLOAD_ATTEMPTS = 3


def download(url, fullpath) -> bool:
    """
    Download to a temporary '.part' file and rename only when complete,
    so an interrupted download never leaves a truncated file that looks valid.
    """
    partial_path = fullpath + ".part"

    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        try:
            urlretrieve(url, partial_path)
            os.replace(partial_path, fullpath)
            return True

        except Exception as e:
            print(f"DOWNLOAD FAILED ({attempt}/{DOWNLOAD_ATTEMPTS}): {url} -> {e}")
            if os.path.exists(partial_path):
                os.remove(partial_path)
            time.sleep(5 * attempt)

    return False


def get_summary(part_code):
    """
    Download the chbXX-summary.txt of a record, if not present yet.
    """
    url = BASE_URL + part_code + "/" + part_code + "-summary.txt"
    directory = f"{Paths.dataset_dir('CHBMIT')}/{part_code}/"
    filename = part_code + "-summary.txt"

    fullpath = os.path.join(directory, filename)

    if not os.path.exists(fullpath):
        os.makedirs(directory, exist_ok=True)
        if not download(url, fullpath):
            raise RuntimeError(f"Could not download summary: {url}")


def get_edf_by_record(record, file):
    """
    Download one EDF file of a record, if not present yet.
    """
    url = BASE_URL + record + "/" + file
    directory = f"{Paths.dataset_dir('CHBMIT')}/{record}/"
    filename = file

    fullpath = os.path.join(directory, filename)

    if not os.path.exists(fullpath):
        print(f"DOWNLOADING: {fullpath}")
        if download(url, fullpath):
            print(f"DOWNLOADED: {fullpath}")
        else:
            print(f"DOWNLOAD NOT POSSIBLE: {filename}")

    else:
        print(f"EXISTS: {fullpath}")


def get_summary_info(record):
    """
    Lines of the chbXX-summary.txt of a record.
    """
    directory = f"{Paths.dataset_dir('CHBMIT')}/{record}/"
    filename = record + "-summary.txt"
    fullpath = os.path.join(directory, filename)

    with open(fullpath, encoding="UTF-8") as f:
        content = f.readlines()
        f.close()

    return content


def summary_info(content, record_name):
    """
    Parse a chbXX-summary.txt: download every file with seizures and register it in the database.
    """
    database = DatabaseSummary()

    nr_channels = 0
    file_name = ""
    start_time = ""
    end_time = ""
    start_seizure = []
    end_seizure = []
    nr_seizures = ""
    ds_channels = []

    for line in content:

        if re.findall("Channel \\d+", line):
            nr_channels += 1
            channel = re.findall(line.split(": ")[1], line)[0].replace("\n", "")
            ds_channels.append(channel)

        elif re.findall("Channels changed", line):
            nr_channels = 0
            ds_channels.clear()

        elif re.findall("File Name", line):
            file_name = re.findall("\\w+_\\w+.\\.edf", line)[0]

        elif re.findall("File Start Time", line):
            start_time = re.findall("\\d+:\\d+:\\d+", line)[0]

        elif re.findall("File End Time", line):
            end_time = re.findall("\\d+:\\d+:\\d+", line)[0]

        elif re.findall("(Seizure \\d+ Start Time|Seizure Start Time)", line):
            seizure = re.findall("\\d+", line.split(": ")[1])[0].replace("\n", "")
            start_seizure.append(seizure)

        elif re.findall("(Seizure \\d+ End Time|Seizure End Time)", line):
            seizure = re.findall("\\d+", line.split(": ")[1])[0].replace("\n", "")
            end_seizure.append(seizure)

        elif re.findall("Number of Seizures in File", line):
            nr_seizures = re.findall("\\d+", line)[0]

        else:
            if file_name != "" and int(nr_seizures) > 0:
                directory = f"{Paths.dataset_dir('CHBMIT')}/{record_name}/"
                fullpath = os.path.join(directory, file_name)

                get_edf_by_record(record_name, file_name)

                if os.path.exists(fullpath):
                    if database.summary_by_name("CHBMIT", file_name) is None:
                        print(f"INSERTING: {file_name}")
                        database.insert_sumarry_data("CHBMIT", record_name, file_name, start_time, end_time, int(nr_seizures), ",".join(start_seizure), ",".join(end_seizure), nr_channels, ",".join(ds_channels), "epilepsy")
                    else:
                        print(f"INSERTED: {file_name}")

                file_name = ""
                start_time = ""
                end_time = ""
                start_seizure.clear()
                end_seizure.clear()
                nr_seizures = ""


def download_and_process():
    """
    Download the summaries and the seizure files of every CHB-MIT record and register them in the database.
    """
    records_list = io.get_record_list("chbmit", records="all")
    part_codes = sorted(list(set([record.split("/")[0] for record in records_list])))

    for part_code in part_codes:
        print(f"PROCESSING: {part_code}")
        get_summary(part_code)
        record_context = get_summary_info(part_code)
        summary_info(record_context, part_code)
