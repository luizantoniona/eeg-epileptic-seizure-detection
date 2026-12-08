# Methodology

Preprocessing, models, metrics and database of the project. How to run the experiments is described in the [README](../README.md); the datasets and their results are in [Datasets and Results](../README.md#datasets-and-results).

- [Preprocessing](#preprocessing)
- [Models and Training](#models-and-training)
- [Metrics](#metrics)
- [Database](#database)

## Preprocessing

###  Generate segmented data:

- **Search anomalous summaries:** Search in the database for EEG files containing epileptic seizures.
  
- **For each file:** *(This steps are performed using multithreading for improved performance)*
  
  - **Read file:** Read the EEG file.
  
  - **Remove unused channels:** Keep only the 18 channels common to all recordings.

  - **Window selection:** Windows of 1, 2, 5 or 10 seconds on a 1-second grid. Seizure windows (label 1) are every window that overlaps a seizure, including onset and offset (edge) windows. Normal windows (label 0) are interictal windows drawn at random (fixed seed), as many as the seizure windows of the file, among the windows at least 10 minutes away from every seizure of the record (measured on the continuous timeline of the record, so seizures in neighbouring files count). Peri-ictal windows are never used. A further 300 windows evenly spaced along the file, without labels, are used only for the normalization statistics.

  - **Compute PSD (Power Spectral Density):** If the requested data is in the frequency domain, compute the Power Spectral Density (PSD) of each segment.

  - **Compute Spectrogram:** If the requested data is in the time-frequency domain, compute the spectrogram of each segment.

  - **Compute DWT:** If the requested data is the wavelet representation, decompose each segment with the discrete wavelet transform.

- **Pre-processed data:** Obtain the pre-processed data as the output of the entire process.

```mermaid
   flowchart LR
   A[Search anomalous summaries]
   A --> B
   B[Read file]
   subgraph B [For each file]
      C[Read file]
      D[Remove unused channels]
      C-->D
   end
   B-->E
   subgraph E [For each file]
      F[Seizure and interictal windows]
   end
   E-->G
   G{Domain?}
   H[Compute PSD]
   I[Compute Spectrogram]
   K[Compute DWT]
   J[Pre-processed data]
   G-->|Time| J
   G-->|Frequency Welch| H
   G-->|Frequency Multitaper| H
   G-->|Time-Frequency Spectrogram| I
   G-->|Time-Frequency DWT| K
   H-->J
   I-->J
   K-->J
```

### Adjust data for training:

- **Pre-processed data:** This represents the pre-processed data obtained from the previous stage of data pre-processing.

- **Normalization:** Robust z-score per recording: each segment becomes (x − median) / IQR, with the median and the interquartile range of each channel and feature taken from the statistics windows of its recording (no labels involved). Power representations (PSD and spectrogram) are log-transformed first. Seizures are a small fraction of a recording, so each recording is scaled by its own background activity, which removes amplitude differences between patients and sessions.

- **Labels and patients:** Each segment is labeled as seizure (1) or normal (0) and associated with its patient.

- **Balancing:** Classes are balanced by random undersampling within each patient, with a fixed seed.

- **Data split (by patient):** All segments of a patient always belong to the same subset, so overlapping windows are never shared between subsets.

  - **Tuning patients:** 6 patients, the same for every configuration, are reserved exclusively for hyperparameter tuning. They are chosen by a rule based only on the signals and annotations: subjects whose seizures barely change (or lower) the EEG amplitude (median RMS ratio seizure/interictal below 1.25) are atypical, and the 6 patients are taken in proportion to the atypical and typical groups, at evenly spaced positions of the ranking by total seizure duration within each group (`Engine/Trainer/TuningPatients.py`; the result and the ratios are saved in `data/Cache/{dataset}/tuning_patients.json`). Each candidate is evaluated with leave-one-patient-out over these patients (each one is the validation patient once, the others are used for training).

  - **LOPOCV:** For each remaining patient, a model is trained and tested on that patient, which is never seen during tuning or training. The other patients are split by patient into 80% for training and 20% for validation.

- **Hyperparameter tuning:** Bayesian optimization (Keras Tuner; 25 trials, the first 15 drawn at random and the remaining 10 proposed by the Gaussian process) on the tuning patients, once per configuration; each trial is scored by the median, over the tuning folds, of the lowest validation loss reached in each fold (the median keeps a single atypical patient from driving the choice).

- **Training:** Training on the training patients of each fold, with the validation patients used for early stopping and to keep the weights of the epoch with the lowest validation loss.

- **Evaluation:** The model of each fold is evaluated on its test patient. Results are reported as mean ± standard deviation across test patients.

## Models and Training

### Data Domains
The data will be processed and inserted into the models in three different domains:
- Temporal:
   - Raw EEG.

- Frequency:
   - Power Spectral Density - Welch method.
   - Power Spectral Density - Multitaper method.

- Time-frequency 
   - Spectrogram - Multitaper method.
   - Discrete Wavelet Transform - Daubechies 4 (`db4`), 5 decomposition levels.

### Models:
- CNN (Convolutional Neural Network)
- RNN (Recurrent Neural Network)
- CRNN (Convolutional Recurrent Neural Network)

## Metrics:

A set of metrics was used to evaluate the performance of the models, with seizure as the positive class. For those metrics, we consider $TP$ for true positives, $TN$ for true negatives, $FN$ for false negatives, $FP$ for false positives, and $T$ as the total number of samples.

### Used Metrics:

| Metric          | Equation |
|:---------------:|:--------:|
| **Accuracy**    | $Acc = \frac{TP + TN}{T}$ |
| **Precision**   | $Pre = \frac{TP}{TP + FP}$ |
| **Sensitivity** | $Sen = \frac{TP}{TP + FN}$ |
| **Specificity** | $Spe = \frac{TN}{TN + FP}$ |
| **F1-Score**    | $F1 = \frac{2 \times Pre \times Sen}{Pre + Sen}$ |
| **AUC**         | Area under the ROC curve of the predicted seizure probabilities |

## Database

Due to the volume and complexity of the files, a database solution is employed to streamline access and improve the management of seizure metadata across subjects.

The database is implemented using `sqlite3` and stores information about the EEG files, including metadata and seizure annotations, and the evaluation results. The database schema is designed to facilitate efficient querying and retrieval of data for preprocessing and model training.

### summary_info:

Used to store information about the files in the dataset.

| dataset_name | record_name | file_name | start_time | end_time | nr_occurrence | start_occurrence | end_occurrence | nr_channels | ds_channels | disease_type |
|---|---|---|---|---|---|---|---|---|---|---|
| CHBMIT | ch01 | chb01_01.edf | 12:34:22 | 13:13:07 | 2 | 1862, 2000 | 1963, 2213 | 24 | FP1-F7,F7-T7,... | epilepsy |

### metrics_patient_info:

Used to store the evaluation of each trained model on each test patient (one row per model, data domain, window and test patient).

| dataset_name | model_name | model_data_domain | model_window_length | test_patient | accuracy | precision | sensitivity | specificity | true_positive_rate | false_positive_rate | f1_score | auc | true_positives | true_negatives | false_positives | false_negatives | total_samples |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CHBMIT | CNN | PSDMultitaper | 10 | chb01 | 0.95 | 0.96 | 0.94 | 0.96 | 0.94 | 0.04 | 0.95 | 0.98 | 470 | 480 | 20 | 30 | 1000 |
