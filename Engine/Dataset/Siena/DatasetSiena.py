"""
Siena Scalp EEG Database specifics: subjects, channels, seizure annotations and the timeline of each record.
"""

import functools
import glob
import os
import re

import mne
import numpy as np
from scipy.signal import resample_poly

import Engine.Utils.Paths as Paths
from Engine.Dataset.CHBMIT.DatasetCHBMIT import CHANNELS

DATA_DIR = Paths.dataset_dir("Siena")

# Recordings are resampled from 512 Hz to the CHB-MIT rate.
SAMPLING_RATE = 256

# The 18 CHB-MIT bipolar channels (same order), built from the referential Siena electrodes,
# which use the old 10-20 names (T3 = T7, T4 = T8, T5 = P7, T6 = P8).
BIPOLAR_PAIRS = {
    "P8-O2": ("T6", "O2"), "CZ-PZ": ("Cz", "Pz"), "T7-P7": ("T3", "T5"), "FZ-CZ": ("Fz", "Cz"),
    "C3-P3": ("C3", "P3"), "P4-O2": ("P4", "O2"), "C4-P4": ("C4", "P4"), "FP1-F7": ("Fp1", "F7"),
    "F3-C3": ("F3", "C3"), "F4-C4": ("F4", "C4"), "P7-O1": ("T5", "O1"), "FP2-F8": ("Fp2", "F8"),
    "F7-T7": ("F7", "T3"), "FP2-F4": ("Fp2", "F4"), "FP1-F3": ("Fp1", "F3"), "P3-O1": ("P3", "O1"),
    "F8-T8": ("F8", "T4"), "T8-P8": ("T4", "T6"),
}

# Files left out, with the reason.
EXCLUDED_FILES: dict[str, str] = {}

# Corrections of the seizure lists: file -> (seizure index in the file, start, end). PN00-3: the listed end (19.29.29)
# is after the end of the recording (18.57.13); 18.29.29 (60 s) as in the SzCORE annotations (Dan et al., 2024).
CORRECTIONS = {
    "PN00-3.edf": (0, "18.28.29", "18.29.29"),
}

# Files with seizures expected in the database (41 recordings, all with seizures, minus the excluded ones).
MIN_SEIZURE_FILES = 41 - len(EXCLUDED_FILES)

# Files of a record less than this apart (s) are consecutive pieces of one session; the others have an unknown gap
# (the dates are anonymized) and are placed one day apart, so their seizures never affect each other.
CONTIGUOUS_GAP_SECONDS = 600

DAY_SECONDS = 24 * 3600

CLOCK_PATTERN = re.compile(r"(\d{1,2})\s*[.:]\s*(\d{2})\s*[.:]\s*(\d{2})\s*(\([^)]*\))?")


def subject_of(record_name: str) -> str:
    return record_name


def converted_path(edf_path: str) -> str:
    """
    Bipolar, 256 Hz copy of a Siena EDF file (created by convert).
    """
    return edf_path[: -len(".edf")] + "_bipolar_256hz_raw.fif"


def convert(edf_path: str) -> None:
    """
    Save the 18 bipolar channels of an EDF file resampled to SAMPLING_RATE (polyphase FIR with anti-aliasing),
    as float32. Done channel by channel, so long recordings are never fully loaded.
    """
    raw = mne.io.read_raw_edf(edf_path, preload=False, verbose="error")
    names = {name.replace("EEG", "").strip().lower(): name for name in raw.ch_names}
    sfreq = int(raw.info["sfreq"])

    channels = []
    for anode, cathode in BIPOLAR_PAIRS.values():
        derivation = raw.get_data(picks=[names[anode.lower()]])[0] - raw.get_data(picks=[names[cathode.lower()]])[0]
        channels.append(resample_poly(derivation, SAMPLING_RATE, sfreq).astype(np.float32))

    info = mne.create_info(list(BIPOLAR_PAIRS), SAMPLING_RATE, "eeg")
    converted = mne.io.RawArray(np.array(channels), info, verbose="error")
    converted.set_meas_date(raw.info["meas_date"])
    converted.save(converted_path(edf_path), fmt="single", overwrite=True, verbose="error")


def read_raw(fullpath: str) -> mne.io.BaseRaw:
    raw = mne.io.read_raw_fif(converted_path(fullpath), preload=False, verbose="error")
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
def file_headers() -> dict:
    """
    Start (s of the day) and duration (s) of every EDF file, from its header.
    """
    headers = {}

    for path in sorted(glob.glob(f"{DATA_DIR}/PN*/PN*.edf")):
        raw = mne.io.read_raw_edf(path, preload=False, verbose="error")
        start = raw.info["meas_date"]
        headers[os.path.basename(path)] = (start.hour * 3600 + start.minute * 60 + start.second, int(round(raw.n_times / raw.info["sfreq"])))

    return headers


@functools.cache
def seizure_annotations() -> dict:
    """
    Seizures (start, end) of every file, in seconds from the start of the file, read from the Seizures-list-PNxx.txt
    files. The lists are free text: a seizure belongs to the last "File name" given before it, file names are matched
    to the files of the record ("PNO6" -> "PN06"; a record with a single file takes it), clock times accept "." or ":"
    as separators, and when an electrographic onset is given besides the clinical one, the electrographic is used.
    """
    headers = file_headers()
    annotations = {}

    for path in sorted(glob.glob(f"{DATA_DIR}/PN*/Seizures-list-PN*.txt")):
        record = os.path.basename(os.path.dirname(path))
        files = sorted(name for name in headers if name.startswith(record + "-"))
        file_name, start = None, None

        with open(path, errors="ignore") as f:
            for line in f:
                lower = line.lower()

                if "file name" in lower:
                    file_name = _match_file(line.split(":", 1)[1].strip(), files)
                elif "start time" in lower and not lower.strip().startswith("registration"):
                    start = _clock(line)
                elif "end time" in lower and not lower.strip().startswith("registration") and start is not None:
                    file_start, _ = headers[file_name]
                    annotations.setdefault(file_name, []).append(((start - file_start) % DAY_SECONDS, (_clock(line) - file_start) % DAY_SECONDS))
                    start = None

    for file_name, (index, start, end) in CORRECTIONS.items():
        file_start, _ = headers[file_name]
        annotations[file_name][index] = ((_seconds(start) - file_start) % DAY_SECONDS, (_seconds(end) - file_start) % DAY_SECONDS)

    return annotations


def invalid_annotations() -> list[str]:
    """
    Seizures outside their file or longer than 10 minutes, after the CORRECTIONS (files in EXCLUDED_FILES are not checked).
    """
    headers = file_headers()
    problems = []

    for file_name, seizures in seizure_annotations().items():
        for start, end in seizures:
            if file_name not in EXCLUDED_FILES and not (0 <= start < end <= headers[file_name][1] and end - start <= 600):
                problems.append(f"{file_name}: seizure {start}-{end} s, file {headers[file_name][1]} s")

    return problems


@functools.cache
def _timeline() -> tuple[dict, dict]:
    """
    Offset (s) of every file on the timeline of its record, and the seizures of each record on that timeline.
    """
    headers = file_headers()
    annotations = seizure_annotations()
    offsets, seizures = {}, {}

    for record in sorted({name.split("-")[0] for name in headers}):
        files = sorted((name for name in headers if name.startswith(record + "-")), key=_file_number)
        previous_end, previous_clock_end = None, None

        for file_name in files:
            start, duration = headers[file_name]

            if previous_end is None:
                offset = start
            else:
                gap = (start - previous_clock_end) % DAY_SECONDS
                offset = previous_end + (gap if gap < CONTIGUOUS_GAP_SECONDS else DAY_SECONDS)

            offsets[file_name] = offset
            previous_end, previous_clock_end = offset + duration, (start + duration) % DAY_SECONDS
            seizures.setdefault(record, []).extend((offset + s, offset + e) for s, e in annotations.get(file_name, []))

    return offsets, seizures


def _match_file(name: str, files: list[str]) -> str:
    name = re.sub(r"^PNO", "PN0", name.split()[0])

    if name in files:
        return name
    if len(files) == 1:
        return files[0]

    raise ValueError(f"Seizure list: file {name} not found among {files}")


def _clock(line: str) -> int:
    """
    Seconds of the day of the clock time in a line (the electrographic onset when both onsets are given).
    """
    times = CLOCK_PATTERN.findall(line.split(":", 1)[1])
    hours, minutes, seconds, _ = next((t for t in times if "electric" in t[3].lower()), times[0])

    return int(hours) * 3600 + int(minutes) * 60 + int(seconds)


def _seconds(text: str) -> int:
    """
    Seconds of the day of a clock time "hh.mm.ss".
    """
    hours, minutes, seconds, _ = CLOCK_PATTERN.findall(text)[0]

    return int(hours) * 3600 + int(minutes) * 60 + int(seconds)


def _file_number(file_name: str) -> int:
    return int(re.search(r"-(\d+)", file_name).group(1))
