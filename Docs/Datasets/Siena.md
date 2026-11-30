# Siena Scalp EEG Database

- [Dataset](#dataset)
- [Results](#results)
- [References](#references)

## Dataset

The [Siena Scalp EEG Database v1.0.0](https://physionet.org/content/siena-scalp-eeg/1.0.0/) from PhysioNet [1, 2] was recorded at the Unit of Neurology and Neurophysiology of the University of Siena and includes video-EEG recordings from 14 adult patients (20 to 71 years) with focal epilepsy, with 47 annotated seizures in 41 recordings (about 128 hours).

- **Sampling rate**: 512 Hz
- **Electrode placement**: 10–20 system, referential montage (29 EEG channels; 20 in patient `PN10`)

Each patient has one or more EDF recordings, all with seizures, and a `Seizures-list-PNxx.txt` file with the start and end clock times of each recording and seizure.

The dataset is downloaded with `python3 cli.py configure --dataset Siena` (about 21 GB, checked against the published SHA256 checksums).

Notes on the records used:
- The 18 bipolar channels of the CHB-MIT recordings are built from the referential electrodes, in the same order (old 10–20 names: `T3` = `T7`, `T4` = `T8`, `T5` = `P7`, `T6` = `P8`), and resampled to 256 Hz (`scipy.signal.resample_poly`, with anti-aliasing), so the inputs have the same layout as in CHB-MIT. The converted recordings are saved once, during `configure`.
- The start time and duration of each recording are taken from the EDF header (the dates are anonymized). Recordings of a patient less than 10 minutes apart are treated as one continuous session (only `PN10-4.5.6` and `PN10-7.8.9`); the others are treated as independent.
- The seizure lists are free text: file names are matched to the recordings of the patient (`PNO6` = `PN06`; a patient with a single recording takes it), and when both a clinical and an electrographic onset are given (`PN10-3`), the electrographic onset is used.
- In `PN00-3`, the listed seizure end (19.29.29) is after the end of the recording (18.57.13); 18.29.29 (a 60-second seizure) is used, as in the SzCORE annotations [3].

## Results

Exploratory test on data from another center: **no model was trained or tuned on Siena**. For each configuration, the 16 models trained on CHB-MIT in the leave-one-patient-out cross-validation (one per CHB-MIT test patient, with the hyperparameters selected on the CHB-MIT tuning patients) predict the Siena windows, and the seizure probability of each window is the mean of the 16 models (threshold 0.5). The Siena windows are selected, balanced and normalized exactly as in CHB-MIT ([Adjust data for training](../Methodology.md#adjust-data-for-training) and [Metrics](../Methodology.md#metrics), in the methodology). Each cell is the mean ± standard deviation across the test patients (14 patients); accuracy, precision, sensitivity, specificity and F1-score in %.

### Evaluation of RNN

| **Metric** | **Window** | **Time** | **Welch** | **Multitaper** | **Spectrogram** | **DWT** |
|---|---|---|---|---|---|---|
| **Accuracy** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **Precision** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **Sensitivity** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **Specificity** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **F1-Score** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **AUC** | 1s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |
|  | 2s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |
|  | 5s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |
|  | 10s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |

### Evaluation of CNN

| **Metric** | **Window** | **Time** | **Welch** | **Multitaper** | **Spectrogram** | **DWT** |
|---|---|---|---|---|---|---|
| **Accuracy** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **Precision** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **Sensitivity** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **Specificity** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **F1-Score** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **AUC** | 1s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |
|  | 2s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |
|  | 5s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |
|  | 10s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |

### Evaluation of CRNN

| **Metric** | **Window** | **Time** | **Welch** | **Multitaper** | **Spectrogram** | **DWT** |
|---|---|---|---|---|---|---|
| **Accuracy** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **Precision** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **Sensitivity** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **Specificity** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **F1-Score** | 1s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 2s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 5s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
|  | 10s | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 | 0.00±0.00 |
||||||||
| **AUC** | 1s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |
|  | 2s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |
|  | 5s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |
|  | 10s | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 | 0.0000±0.0000 |

## References

[1] Detti P. Siena Scalp EEG Database (version 1.0.0). PhysioNet. 2020. Available from: https://doi.org/10.13026/5d4a-j060

[2] Detti P, Vatti G, Zabalo Manrique de Lara G. EEG Synchronization Analysis for Seizure Prediction: A Study on Data of Noninvasive Recordings. Processes. 2020;8(7):846. Available from: https://doi.org/10.3390/pr8070846

[3] Dan J, et al. SzCORE: Seizure Community Open-source Research Evaluation framework for the validation of electroencephalography-based automated seizure detection algorithms. Epilepsia. 2024. Available from: https://doi.org/10.1111/epi.18113
