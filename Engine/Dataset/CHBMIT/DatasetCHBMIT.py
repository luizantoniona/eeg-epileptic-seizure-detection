"""
CHB-MIT specifics: subjects, channels and the timeline of each record.
"""

import functools
import glob
import os
import re

import mne

import Engine.Utils.Paths as Paths

DATA_DIR = Paths.dataset_dir("CHBMIT")

# Case chb21 was recorded from the same subject as chb01 (1.5 years later).
SAME_SUBJECT_RECORDS = {"chb21": "chb01"}

# 18 bipolar channels present in every record.
CHANNELS = [
    "P8-O2", "CZ-PZ", "T7-P7", "FZ-CZ", "C3-P3", "P4-O2",
    "C4-P4", "FP1-F7", "F3-C3", "F4-C4", "P7-O1", "FP2-F8",
    "F7-T7", "FP2-F4", "FP1-F3", "P3-O1", "F8-T8", "T8-P8",
]

# Some montages list T8-P8 twice (MNE names them T8-P8-0 and T8-P8-1); both are the same signal.
DUPLICATE_CHANNEL_DROP = ["T8-P8-1"]
DUPLICATE_CHANNEL_RENAME = {"T8-P8-0": "T8-P8"}

# Minimum number of seizure files for the dataset to be considered configured (116 are used).
MIN_SEIZURE_FILES = 112

DAY_SECONDS = 24 * 3600

FILE_PATTERN = re.compile(
    r"File Name:\s*(\S+)\s*File Start Time:\s*([\d:]+)\s*File End Time:\s*([\d:]+)(.*?)(?=File Name:|\Z)",
    re.S,
)


def subject_of(record_name: str) -> str:
    return SAME_SUBJECT_RECORDS.get(record_name, record_name)


def read_raw(fullpath: str) -> mne.io.BaseRaw:
    raw = mne.io.read_raw_edf(fullpath, include=CHANNELS, preload=False, verbose="critical")

    raw.drop_channels(DUPLICATE_CHANNEL_DROP, on_missing="ignore")
    if "T8-P8-0" in raw.info["ch_names"]:
        raw.rename_channels(DUPLICATE_CHANNEL_RENAME)

    raw.reorder_channels(CHANNELS)

    return raw


def file_offset(file_name: str) -> int:
    """
    Start (s) of a file on the continuous timeline of its record.
    """
    offsets, _ = _timeline()
    return offsets[file_name]


def record_seizures(record_name: str) -> list[tuple[int, int]]:
    """
    Every seizure (start, end) of the record on its continuous timeline, including the files not used.
    """
    _, seizures = _timeline()
    return seizures.get(record_name, [])


@functools.cache
def _timeline() -> tuple[dict, dict]:
    """
    Offset (s) of every file on the timeline of its record, and the seizures of each record on that timeline,
    read from the chbXX-summary.txt files (they list every file of the record, with or without seizures).

    The files of a record are consecutive pieces of one monitoring session, a few seconds apart; clock times that
    wrap past midnight are moved to the next day.
    """
    offsets, seizures = {}, {}

    for path in sorted(glob.glob(f"{DATA_DIR}/chb*/chb*-summary.txt")):
        record = os.path.basename(path).split("-")[0]
        with open(path, errors="ignore") as f:
            text = f.read()

        day, previous_end = 0, None

        for file_name, start, end, details in FILE_PATTERN.findall(text):
            start = _clock_seconds(start) % DAY_SECONDS
            end = _clock_seconds(end) % DAY_SECONDS

            if previous_end is not None and start + day < previous_end - 60:
                day += DAY_SECONDS

            offset = start + day
            offsets[file_name] = offset
            previous_end = offset + (end - start) % DAY_SECONDS

            seizure_starts = [int(v) for v in re.findall(r"Seizure (?:\d+ )?Start Time:\s*(\d+)", details)]
            seizure_ends = [int(v) for v in re.findall(r"Seizure (?:\d+ )?End Time:\s*(\d+)", details)]
            record_list = seizures.setdefault(record, [])
            record_list.extend((offset + s, offset + e) for s, e in zip(seizure_starts, seizure_ends))

    return offsets, seizures


def _clock_seconds(text: str) -> int:
    hours, minutes, seconds = (int(value) for value in text.split(":"))
    return hours * 3600 + minutes * 60 + seconds
