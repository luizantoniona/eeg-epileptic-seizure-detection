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
| **Accuracy** | 1s | 71.05±13.07 | 83.88±7.74 | 85.11±8.09 | 83.35±8.28 | 80.34±6.76 |
|  | 2s | 72.99±13.52 | 83.77±8.61 | 86.18±8.76 | 84.32±8.29 | 81.28±6.22 |
|  | 5s | 73.88±11.47 | 83.92±7.54 | 87.44±9.02 | 79.48±6.59 | 81.13±7.29 |
|  | 10s | 73.34±11.17 | 85.15±6.99 | 87.52±8.01 | 82.07±8.01 | 80.74±8.21 |
||||||||
| **Precision** | 1s | 79.94±11.80 | 85.19±6.11 | 89.11±3.99 | 88.33±5.02 | 78.40±6.04 |
|  | 2s | 81.84±12.49 | 86.13±7.05 | 88.32±5.79 | 89.67±5.91 | 81.35±7.58 |
|  | 5s | 78.39±9.53 | 81.04±6.59 | 90.42±5.38 | 74.17±5.33 | 84.80±8.09 |
|  | 10s | 81.94±8.30 | 87.26±5.75 | 89.30±5.69 | 88.21±5.10 | 85.64±8.00 |
||||||||
| **Sensitivity** | 1s | 54.25±27.39 | 81.45±14.03 | 79.72±16.64 | 76.58±17.24 | 84.14±14.15 |
|  | 2s | 57.05±28.43 | 79.71±15.08 | 82.72±16.90 | 77.59±17.57 | 82.53±13.28 |
|  | 5s | 65.03±24.91 | 88.36±11.14 | 83.21±17.56 | 90.20±10.50 | 77.01±15.50 |
|  | 10s | 60.26±26.98 | 82.18±12.61 | 84.89±15.18 | 73.92±17.51 | 74.81±17.62 |
||||||||
| **Specificity** | 1s | 87.84±7.66 | 86.32±4.49 | 90.50±3.89 | 90.12±4.17 | 76.54±8.22 |
|  | 2s | 88.92±7.65 | 87.82±4.98 | 89.64±4.78 | 91.06±5.96 | 80.02±10.37 |
|  | 5s | 82.73±8.03 | 79.49±6.73 | 91.66±4.67 | 68.77±5.99 | 85.24±9.28 |
|  | 10s | 86.42±8.45 | 88.12±5.50 | 90.15±5.18 | 90.22±4.59 | 86.67±9.17 |
||||||||
| **F1-Score** | 1s | 61.50±21.91 | 82.83±10.49 | 83.07±13.19 | 81.08±11.57 | 80.55±8.38 |
|  | 2s | 63.85±23.15 | 82.30±11.93 | 84.62±12.97 | 82.06±12.31 | 81.12±7.49 |
|  | 5s | 68.98±16.74 | 84.36±8.33 | 85.65±14.03 | 81.25±7.16 | 79.57±9.97 |
|  | 10s | 66.07±18.30 | 84.21±9.11 | 86.35±11.70 | 79.33±11.74 | 78.39±12.47 |
||||||||
| **AUC** | 1s | 0.8426±0.0758 | 0.9055±0.0630 | 0.9164±0.0675 | 0.9183±0.0611 | 0.8879±0.0670 |
|  | 2s | 0.8577±0.0763 | 0.9080±0.0592 | 0.9227±0.0540 | 0.9172±0.0713 | 0.8920±0.0579 |
|  | 5s | 0.8474±0.0941 | 0.9064±0.0818 | 0.9261±0.0757 | 0.8818±0.0848 | 0.8955±0.0714 |
|  | 10s | 0.8574±0.0727 | 0.9088±0.0558 | 0.9324±0.0600 | 0.9112±0.0639 | 0.8957±0.0714 |

### Evaluation of CNN

| **Metric** | **Window** | **Time** | **Welch** | **Multitaper** | **Spectrogram** | **DWT** |
|---|---|---|---|---|---|---|
| **Accuracy** | 1s | 70.24±12.81 | 84.81±7.49 | 84.25±9.60 | 85.22±6.80 | 80.84±9.83 |
|  | 2s | 74.63±10.83 | 85.82±7.73 | 85.67±9.30 | 86.39±6.13 | 83.90±7.35 |
|  | 5s | 72.75±11.31 | 86.54±6.23 | 87.53±6.68 | 86.88±6.29 | 83.64±6.49 |
|  | 10s | 69.01±11.02 | 84.33±6.53 | 87.38±5.94 | 87.03±5.20 | 83.54±7.12 |
||||||||
| **Precision** | 1s | 78.30±11.17 | 85.32±3.30 | 86.11±6.33 | 91.09±2.96 | 85.16±8.55 |
|  | 2s | 78.77±8.59 | 86.27±5.10 | 88.00±6.78 | 90.58±5.67 | 85.45±8.27 |
|  | 5s | 82.22±10.74 | 88.60±3.89 | 88.73±3.97 | 89.36±5.85 | 84.76±8.16 |
|  | 10s | 75.68±8.62 | 83.88±6.18 | 88.75±4.82 | 89.13±6.35 | 86.39±8.36 |
||||||||
| **Sensitivity** | 1s | 53.59±26.92 | 83.64±16.38 | 80.06±20.52 | 78.12±14.41 | 74.38±20.20 |
|  | 2s | 66.12±22.57 | 84.68±15.45 | 81.86±18.46 | 81.58±12.10 | 82.88±13.52 |
|  | 5s | 58.34±24.79 | 83.83±12.20 | 85.96±13.46 | 83.89±10.47 | 83.52±12.42 |
|  | 10s | 55.54±23.84 | 85.23±10.31 | 85.76±11.41 | 84.99±9.44 | 81.69±16.56 |
||||||||
| **Specificity** | 1s | 86.89±6.15 | 85.98±3.19 | 88.45±3.08 | 92.31±3.19 | 87.31±6.86 |
|  | 2s | 83.14±6.59 | 86.96±3.89 | 89.48±5.70 | 91.20±6.45 | 84.93±9.53 |
|  | 5s | 87.15±8.26 | 89.25±4.08 | 89.09±4.27 | 89.88±5.77 | 83.76±10.00 |
|  | 10s | 82.48±8.19 | 83.44±7.23 | 88.99±5.27 | 89.07±7.50 | 85.39±10.65 |
||||||||
| **F1-Score** | 1s | 60.86±20.76 | 83.61±11.57 | 81.60±17.52 | 83.38±8.87 | 77.96±14.89 |
|  | 2s | 70.23±16.22 | 84.83±11.03 | 83.75±14.69 | 85.30±7.63 | 83.27±9.01 |
|  | 5s | 65.41±17.89 | 85.70±7.94 | 86.73±9.01 | 86.22±7.10 | 83.28±7.53 |
|  | 10s | 61.70±16.58 | 84.27±7.13 | 86.79±7.58 | 86.60±5.74 | 82.30±10.87 |
||||||||
| **AUC** | 1s | 0.8515±0.0823 | 0.9131±0.0613 | 0.9009±0.1076 | 0.9257±0.0423 | 0.8959±0.0688 |
|  | 2s | 0.8431±0.0914 | 0.9120±0.0731 | 0.9101±0.0761 | 0.9264±0.0397 | 0.9032±0.0701 |
|  | 5s | 0.8520±0.0832 | 0.9300±0.0551 | 0.9264±0.0661 | 0.9274±0.0501 | 0.9070±0.0611 |
|  | 10s | 0.7839±0.1017 | 0.9018±0.0676 | 0.9246±0.0468 | 0.9315±0.0426 | 0.9116±0.0608 |

### Evaluation of CRNN

| **Metric** | **Window** | **Time** | **Welch** | **Multitaper** | **Spectrogram** | **DWT** |
|---|---|---|---|---|---|---|
| **Accuracy** | 1s | 72.39±11.23 | 84.61±7.73 | 83.65±9.85 | 84.97±7.45 | 81.21±7.88 |
|  | 2s | 71.28±9.68 | 85.74±8.13 | 86.09±7.86 | 85.60±6.33 | 82.01±7.75 |
|  | 5s | 76.36±10.94 | 82.86±10.87 | 84.32±10.73 | 87.81±6.91 | 83.49±6.35 |
|  | 10s | 76.27±10.53 | 81.22±9.57 | 80.70±10.09 | 85.80±7.83 | 82.98±6.51 |
||||||||
| **Precision** | 1s | 78.27±8.82 | 87.70±4.68 | 86.88±7.10 | 90.09±4.25 | 82.39±7.33 |
|  | 2s | 82.53±9.41 | 86.93±6.61 | 88.43±5.46 | 91.37±6.10 | 82.06±8.81 |
|  | 5s | 80.91±10.29 | 84.04±10.80 | 90.66±6.07 | 91.24±5.08 | 83.14±7.75 |
|  | 10s | 79.54±11.12 | 84.73±7.65 | 80.36±9.10 | 92.03±4.46 | 83.08±8.59 |
||||||||
| **Sensitivity** | 1s | 60.59±24.52 | 80.00±15.22 | 77.90±20.49 | 78.36±14.59 | 80.11±16.90 |
|  | 2s | 53.24±20.66 | 83.70±14.25 | 82.94±15.65 | 79.16±12.94 | 83.16±13.28 |
|  | 5s | 68.74±21.87 | 79.26±20.46 | 75.53±21.51 | 83.57±12.34 | 85.16±11.18 |
|  | 10s | 70.38±23.09 | 75.34±19.28 | 79.64±19.46 | 78.45±16.02 | 84.38±11.21 |
||||||||
| **Specificity** | 1s | 84.19±7.13 | 89.22±3.34 | 89.39±4.57 | 91.58±3.50 | 82.30±9.00 |
|  | 2s | 89.31±5.65 | 87.79±5.79 | 89.25±6.01 | 92.05±6.86 | 80.86±10.95 |
|  | 5s | 83.98±8.81 | 86.47±5.56 | 93.10±3.43 | 92.05±4.62 | 81.82±9.75 |
|  | 10s | 82.17±9.19 | 87.10±5.81 | 81.75±6.09 | 93.15±4.50 | 81.58±11.02 |
||||||||
| **F1-Score** | 1s | 66.07±17.79 | 83.02±11.09 | 80.78±17.06 | 83.19±9.83 | 80.15±10.42 |
|  | 2s | 62.74±16.82 | 84.83±10.65 | 84.79±11.26 | 84.13±7.96 | 81.90±8.50 |
|  | 5s | 72.77±14.93 | 80.67±16.35 | 80.77±17.49 | 86.82±8.47 | 83.57±6.70 |
|  | 10s | 72.85±15.79 | 78.65±14.28 | 79.17±14.65 | 83.75±10.85 | 83.06±6.80 |
||||||||
| **AUC** | 1s | 0.8288±0.0708 | 0.9156±0.0833 | 0.9097±0.0834 | 0.9257±0.0543 | 0.8990±0.0762 |
|  | 2s | 0.8344±0.0824 | 0.9237±0.0611 | 0.9277±0.0548 | 0.9257±0.0523 | 0.9010±0.0815 |
|  | 5s | 0.8526±0.0854 | 0.9001±0.0938 | 0.9310±0.0556 | 0.9386±0.0620 | 0.9091±0.0840 |
|  | 10s | 0.8571±0.0771 | 0.8712±0.0890 | 0.8878±0.0813 | 0.9252±0.0515 | 0.9062±0.0828 |

## References

[1] Detti P. Siena Scalp EEG Database (version 1.0.0). PhysioNet. 2020. Available from: https://doi.org/10.13026/5d4a-j060

[2] Detti P, Vatti G, Zabalo Manrique de Lara G. EEG Synchronization Analysis for Seizure Prediction: A Study on Data of Noninvasive Recordings. Processes. 2020;8(7):846. Available from: https://doi.org/10.3390/pr8070846

[3] Dan J, et al. SzCORE: Seizure Community Open-source Research Evaluation framework for the validation of electroencephalography-based automated seizure detection algorithms. Epilepsia. 2024. Available from: https://doi.org/10.1111/epi.18113
