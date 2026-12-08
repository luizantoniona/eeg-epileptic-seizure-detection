import hashlib
import os

import Engine.Dataset.Siena.DatasetSiena as DatasetSiena
from Engine.Database.DatabaseSummary import DatabaseSummary
from Engine.Dataset.CHBMIT.ConfigureCHBMIT import download

# Versioned PhysioNet URL (Siena Scalp EEG Database v1.0.0), for reproducibility.
BASE_URL = "https://physionet.org/files/siena-scalp-eeg/1.0.0/"


def get_file(relative_path: str) -> str:
    """
    Download one file of the dataset (path relative to the dataset root), if not present yet.
    """
    fullpath = os.path.join(DatasetSiena.DATA_DIR, relative_path)

    if not os.path.exists(fullpath):
        os.makedirs(os.path.dirname(fullpath), exist_ok=True)
        print(f"DOWNLOADING: {fullpath}")
        if not download(BASE_URL + relative_path, fullpath):
            raise RuntimeError(f"Could not download: {BASE_URL + relative_path}")

    return fullpath


def check_sha256(fullpath: str, expected: str) -> None:
    """
    Compare a downloaded file with the checksum published with the dataset.
    """
    digest = hashlib.sha256()
    with open(fullpath, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)

    if digest.hexdigest() != expected:
        raise RuntimeError(f"SHA256 mismatch: {fullpath} (remove it and run configure again)")


def clock(seconds: int) -> str:
    """
    Seconds as "HH:MM:SS" (hours may exceed 24, as in the CHB-MIT summaries).
    """
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def download_and_process():
    """
    Download the Siena recordings and seizure lists, check them, convert every recording to the 18 bipolar channels
    at 256 Hz and register the files with seizures in the database.
    """
    checksums = {}
    with open(get_file("SHA256SUMS.txt")) as f:
        for line in f:
            digest, name = line.split()
            checksums[name] = digest

    with open(get_file("RECORDS")) as f:
        records = [line.strip() for line in f if line.strip()]

    for record in sorted({path.split("/")[0] for path in records}):
        get_file(f"{record}/Seizures-list-{record}.txt")

    for relative_path in records:
        fullpath = get_file(relative_path)
        if not os.path.exists(DatasetSiena.converted_path(fullpath)):
            check_sha256(fullpath, checksums[relative_path])
            print(f"CONVERTING: {fullpath}")
            DatasetSiena.convert(fullpath)

    problems = DatasetSiena.invalid_annotations()
    if problems:
        raise RuntimeError("Invalid seizure annotations:\n" + "\n".join(problems))

    database = DatabaseSummary()
    headers = DatasetSiena.file_headers()

    for file_name, seizures in sorted(DatasetSiena.seizure_annotations().items()):
        if file_name in DatasetSiena.EXCLUDED_FILES:
            print(f"EXCLUDED: {file_name} ({DatasetSiena.EXCLUDED_FILES[file_name]})")
            continue

        if database.summary_by_name("Siena", file_name) is None:
            start, duration = headers[file_name]
            record = file_name.split("-")[0]
            print(f"INSERTING: {file_name}")
            database.insert_sumarry_data(
                "Siena", record, file_name, clock(start), clock(start + duration), len(seizures),
                ",".join(str(s) for s, _ in seizures), ",".join(str(e) for _, e in seizures),
                len(DatasetSiena.BIPOLAR_PAIRS), ",".join(DatasetSiena.BIPOLAR_PAIRS), "epilepsy",
            )
        else:
            print(f"INSERTED: {file_name}")
