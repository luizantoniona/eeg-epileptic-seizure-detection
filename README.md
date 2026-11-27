![eeg](https://github.com/user-attachments/assets/fc6201f5-8c0a-4a16-bfb6-692cd9c834ad)

This project focuses on the detection of epileptic seizures in EEG data using various machine learning models. The models implemented aim to classify EEG signals using different data domains: temporal, frequency, and time-frequency.

## Table of Contents

- [Releases and Publications](#releases-and-publications)
- [Packages](#packages)
- [Command-Line Interface](#command-line-interface)
- [Running the Experiments](#running-the-experiments)
- [Running on Google Colab](#running-on-google-colab)
- [Graphical Application](#graphical-application)
- [Datasets](#datasets)
- [Database](#database)
- [Preprocessing](#preprocessing)
- [Models and Training](#models-and-training)
- [Metrics](#metrics)
- [Evaluation Tables](#evaluation-tables)
- [References](#references)
- [License](#license)

## Releases and Publications

📌 **NOTE:** If you use this software in academic work, please cite the following papers:

### 🚧 Version 3.0 - Current main branch (in progress)
- 📄 Journal publication **under review** — DOI not available yet. Citation will be added once the paper is published.
- Main changes from version 2.0:
  - Patient-independent evaluation with leave-one-patient-out cross-validation (LOPOCV), with patients reserved exclusively for hyperparameter tuning.
  - Metrics computed with seizure as the positive class, and AUC per test patient.
  - New time-frequency representation: discrete wavelet transform (DWT).
  - Reproducible per-patient class balancing and reliable dataset download.

---

### 🎓 Version 2.0 - Master's Thesis
- 💻 [Release v2.0.0-Final](https://github.com/luizantoniona/eeg-epileptic-seizure-detection/releases/tag/v2.0.0-Final)  
- 📄 **The use of multi-domain electroencephalogram representations in the building of models based on convolutional and recurrent neural networks for epilepsy detection**  
- 📅 **March 2025** — 🎓 *Master’s Thesis* — Graduate Program in Electrical and Computer Engineering, Federal University of Technology – Paraná (UTFPR), Pato Branco, Brazil  
- 📚 **Preprint DOI:** [10.48550/arXiv.2504.17908](https://doi.org/10.48550/arXiv.2504.17908)  
- 🔗 [Read on ResearchGate](https://www.researchgate.net/publication/391219682_The_use_of_Multi-domain_Electroencephalogram_Representations_in_the_building_of_Models_based_on_Convolutional_and_Recurrent_Neural_Networks_for_Epilepsy_Detection)
- How to Cite:
``` bibtex
@mastersthesis{anghinoni2025uso,
  title={Uso de representa{\c{c}}{\~a}o multidom{\'\i}nio de eletroencefalogramas para a constru{\c{c}}{\~a}o de modelos baseados em redes neurais convolucionais e recorrentes para a dete{\c{c}}{\~a}o de epilepsia},
  author={Anghinoni, Luiz Antonio Nicolau and others},
  year={2025},
  school={Universidade Tecnol{\'o}gica Federal do Paran{\'a}}
}
```

---

### 📌 Version 1.0  
- 💻 [Release v1.0.0-CBIS](https://github.com/luizantoniona/eeg-epileptic-seizure-detection/releases/tag/v1.0.0-CBIS)  
- 📄 **Detecção de epilepsia em eletroencefalogramas utilizando redes neurais convolucionais reduzidas**  
- 📅 **November 2024** — 📰 *Journal of Health Informatics*  
- 📚 **DOI:** [10.59681/2175-4411.v16.iEspecial.2024.1279](https://doi.org/10.59681/2175-4411.v16.iEspecial.2024.1279)  
- 🔗 [Read on ResearchGate](https://www.researchgate.net/publication/385979561_Deteccao_de_epilepsia_em_eletroencefalogramas_utilizando_redes_neurais_convolucionais_reduzidas)  
- How to Cite:
``` bibtex
@article{anghinoni2024detecccao,
  title={Detec{\c{c}}{\~a}o de epilepsia em eletroencefalogramas utilizando redes neurais convolucionais reduzidas},
  author={Anghinoni, Luiz Antonio Nicolau and Teixeira, Marcelo and de Castro Barbosa, Marco Antonio and Casanova, Dalcimar and Oliva, Jefferson Tales},
  journal={Journal of Health Informatics},
  volume={16},
  number={Especial},
  year={2024}
}
```

## Packages
The following Python libraries were used in this project (see `requirements.txt`):

- `wfdb` – For downloading dataset files and info.
- `TensorFlow` / `Keras` – For model training and evaluation.
- `Keras Tuner` – For hyperparameter optimization.
- `MNE` – For EEG signal processing (PSD and spectrogram).
- `PyWavelets` – For the discrete wavelet transform.
- `scikit-learn` – For patient-wise data splitting, normalization and AUC.
- `SciPy`, `scikit-posthocs`, `statsmodels`, `pandas` – For statistical tests.
- `matplotlib` – For plots.
- `PyQt` – Used to develop the front-end interface for the application.
- `sqlite3` – Used to store info on database.

On Linux, `requirements.txt` installs TensorFlow with CUDA support (`tensorflow[and-cuda]`). For GPU training on Windows, use WSL2 (Ubuntu), since native Windows TensorFlow has no GPU support since version 2.11.

## Command-Line Interface

All tasks run through a single entry point, `python3 cli.py <command>` (`python3 cli.py <command> --help` describes each one):

| Command | Description |
|---|---|
| `configure` | Downloads the CHB-MIT files with seizures and creates the database. |
| `train` | Trains and evaluates every architecture × representation × window, or a subset (down to a single fold). Completed folds are skipped, so an interrupted run can be resumed. |
| `queue` | Experiment queue: configurations run one at a time in a background process (`add`, `list`, `remove`, `start`, `stop`, `skip`). |
| `status` | Queue runner, training in progress (model, tuning trial or test fold, epoch), errors, pending and finished items. |
| `collect` | Rebuilds the per-patient metrics table from the saved predictions, merging results produced on different machines. |

## Running the Experiments

1. **Install** (Python 3.12):
```
git clone https://github.com/luizantoniona/eeg-epileptic-seizure-detection.git
cd eeg-epileptic-seizure-detection
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```
**In every new terminal**, go to the repository folder and activate the virtual environment before running `cli.py` or `main.py`:
```
cd eeg-epileptic-seizure-detection && source venv/bin/activate
```
2. **Download the dataset and create the database** (CHB-MIT files with seizures, about 8 GB, in `data/`):
```
python3 cli.py configure
```
3. **Train and evaluate.** A single fold (test patient `chb01`):
```
python3 cli.py train --domains PSDMultitaper --windows 1 --models CNN --patients chb01
```
Without options, all configurations and folds are run. Options: `--domains` (`Time`, `PSDWelch`, `PSDMultitaper`, `Spectrogram`, `DWT`), `--windows` (`1`, `2`, `5`, `10`), `--models` (`RNN`, `CNN`, `CRNN`), `--patients` (test patients) and `--tune-only`. Each fold saves its model in `data/Models/`, and its predictions (`.npz`) and run info (times, epochs, GPU memory, machine; `.json`) in `data/Predictions/`.

4. **Or use the queue** (Linux/WSL), which keeps training after the terminal is closed. Each item is one representation × window with one or more architectures:
```
python3 cli.py queue add PSDMultitaper 1 --models CNN     # adds the item and starts the runner
python3 cli.py status                                     # progress
python3 cli.py queue start                                # after a restart: resumes the interrupted item
python3 cli.py queue stop                                 # stops the current item and the runner (asks for confirmation)
```
The queue state is kept in `data/Queue/` and its events in `data/logs/queue.log`; one runner and one training process run at a time per machine.

5. **Hyperparameters:** tuning runs once per configuration on the reserved tuning patients and is saved in `data/Hyperparameters/{dataset}/{representation}/{model}/{window}/best_hyperparameters.json`. To reuse a tuning already run on another machine, copy that file to the same path; it is loaded instead of tuning again.

6. **Merge results from several machines.** Each finished fold writes its metrics to the local database (`data/eeg_data.db`, table `metrics_patient_info`) and saves its predictions in `data/Predictions/`. To gather results produced elsewhere, copy the other machine's folders into the same paths here, without overwriting existing files:
   - `data/Predictions/` (required): `{patient}.npz` (true labels, probabilities, predictions) and `{patient}.json` (times, epochs, GPU memory, machine);
   - `data/Hyperparameters/` (required): `best_hyperparameters.json` (tuning patients, search, time, selected hyperparameters);
   - `data/Models/` (optional): `{patient}.keras`, needed only to run the models again (e.g. error analysis);
   - `data/Tuner/` is not needed (it only lets an interrupted tuning resume).

   Then rebuild the metrics table:
```
python3 cli.py collect
```
   `collect` reads every `data/Predictions/{dataset}/{representation}/{model}/{window}/{patient}.npz` and writes one row per fold (`INSERT OR REPLACE`, keyed by dataset, model, representation, window and patient), so it can be run any number of times. It does not delete rows: a fold whose `.npz` was removed keeps its row until the table is cleared. Metrics are always recomputed from the predictions, so results from any machine are computed the same way.

The tuning patients and the training/validation split of each fold are deterministic, so the folds of one configuration can be split across machines (sharing the same `best_hyperparameters.json`, e.g. after `train --tune-only` on one machine) and still use the same data splits.

## Running on Google Colab

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/luizantoniona/eeg-epileptic-seizure-detection/blob/main/Notebooks/ColabExperiments.ipynb)

[`Notebooks/ColabExperiments.ipynb`](Notebooks/ColabExperiments.ipynb) runs whole configurations (tuning and every fold) on a Colab GPU with the same code as `cli.py train`, so it can be used without a local GPU or as an extra machine. Each cell is described in the notebook; in short:

- **Results are kept on Google Drive** (`Predictions`, `Hyperparameters`, `Models`, `Tuner`, `logs`), so nothing is lost when the session ends; the EEG files, the preprocessing cache and the Python environment stay on the session's local disk.
- **Set the parameters in the first cell and use *Run all*.** With `MODE = "download"` (once, CPU runtime), it downloads the dataset and stores a copy on Drive; with `MODE = "train"` (GPU + High-RAM runtime), it extracts that copy and trains the chosen configuration.
- **Same environment as the local runs:** the code is checked out at a fixed commit, and a Python 3.12 environment with the pinned versions of `requirements.txt` is created with `uv`, whatever Python version Colab ships.
- **Resumable:** if the session drops, running the cells again reloads the finished tuning trials, the saved hyperparameters and the finished folds.

To merge the Colab results with those of another machine, download `Predictions` and `Hyperparameters` (and `Models`, if needed) from Drive, copy them into that machine's `data/` without overwriting existing files, and run `python3 cli.py collect` (see step 6 above). Run each configuration on a single machine.

## Graphical Application

The graphical application is developed using `PyQt` (Linux or WSL) and works on the same queue as the command-line interface:

- **Dataset:** database and dataset status, and their configuration (download).
- **Queue:** adds configurations (representation, window and architectures), removes items, starts the runner, and stops or skips the current item after a confirmation.
- **Progress:** training in progress (tuning trial or test fold, epoch, errors and the last lines of the log) and training processes started outside the queue.
- **Results:** overview cards, one row per configuration (mean ± standard deviation across test patients, folds done, tuning and training times), and the metrics of each test patient and the tuning (patients, search, selected hyperparameters) of the selected configuration. Metrics can be colored by value. *Collect* rebuilds the metrics table from the saved predictions (same as `cli.py collect`).

The application follows a light or dark theme (switch in the footer) and reads the queue, logs and results in the background, so it stays responsive while large training logs are followed.

<p align="center">
  <img width="49%" alt="Dataset tab: database and dataset configuration status" src="https://github.com/user-attachments/assets/67bbff23-2eb2-4de7-927a-99faa001602a" />
  <img width="49%" alt="Queue tab: configurations to add, runner controls, queued and done items" src="https://github.com/user-attachments/assets/6c98e3ee-2675-4e1b-b54a-114377b4cfa4" />
  <img width="49%" alt="Progress tab: tuning trial, inner fold and epoch progress and the last lines of the training log" src="https://github.com/user-attachments/assets/30a563d0-810c-4e98-8008-2ff2879fc5b7" />
  <img width="49%" alt="Results tab: overview cards, metrics per configuration and per test patient, and the tuning of the selected configuration" src="https://github.com/user-attachments/assets/c49593e8-6e29-4b18-9d4b-ce5d08c37dce" />
</p>

<details>
<summary>Dark theme</summary>
<p align="center">
  <img width="49%" alt="Dataset tab, dark theme" src="https://github.com/user-attachments/assets/36837b46-b5e5-486f-887c-0ad7fb517e05" />
  <img width="49%" alt="Queue tab, dark theme" src="https://github.com/user-attachments/assets/3476a7a5-8531-4a98-b4dd-c42a22398c97" />
  <img width="49%" alt="Progress tab, dark theme" src="https://github.com/user-attachments/assets/4251c8e7-873d-420b-8903-deb8db7b5795" />
  <img width="49%" alt="Results tab, dark theme" src="https://github.com/user-attachments/assets/4d236983-740f-43cf-bd58-aab0e36cd62d" />
</p>
</details>

Training always runs in the queue's background process, so closing the application does not stop it. To run (from the repository root):
```
python3 main.py
```
On Ubuntu without a desktop environment (e.g. WSL), Qt needs these X11 libraries:
```
sudo apt install -y libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libxkbcommon-x11-0
```
Alternatively, without installing them, use Wayland: `QT_QPA_PLATFORM=wayland python3 main.py`.

## Datasets

### CHB-MIT Scalp EEG Database

This project utilizes the [CHB-MIT Scalp EEG Database v1.0.0](https://physionet.org/content/chbmit/1.0.0/) from PhysioNet [1]. The dataset was collected at Boston Children’s Hospital and includes EEG recordings from 22 pediatric patients with intractable seizures.

- **Sampling rate**: 256 Hz  
- **Resolution**: 16-bit  
- **Electrode placement**: 10–20 system (as defined by the [International Federation of Clinical Neurophysiology (IFCN)](https://www.ifcn.info/))

Each subject includes 9 to 42 EEG recordings, with seizure occurrences annotated. A summary file is provided per patient with key metadata such as seizure start times, durations, and file identifiers.

Due to the volume and complexity of the files, a database solution is employed to streamline access and improve the management of seizure metadata across subjects.

Notes on the records used:
- Case `chb21` was recorded from the same subject as `chb01` (1.5 years later), so both are treated as the same patient in the patient-wise split.
- Case `chb24` is excluded because its summary has no file start/end times.
- Files `chb12_27`, `chb12_28` and `chb12_29` are excluded because they use a different montage, without the 18 common channels.

## Database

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

## Preprocessing

###  Generate segmented data:

- **Search anomalous summaries:** Search in the database for EEG files containing epileptic seizures.
  
- **For each file:** *(This steps are performed using multithreading for improved performance)*
  
  - **Read file:** Read the EEG file.
  
  - **Remove unused channels:** Keep only the 18 channels common to all recordings.

  - **Sliding window segmentation:** Segment the data into windows of 1, 2, 5 or 10 seconds, shifted by 1 second. These segments are centered around seizures to optimize time and memory usage.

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
   subgraph E [For each epileptic seizure]
      F[Sliding window segmentation]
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

#### Adjust data for training:

- **Pre-processed data:** This represents the pre-processed data obtained from the previous stage of data pre-processing.

- **Normalization:** The pre-processed data is normalized (min-max) per EEG file to ensure that all features have a similar scale, which helps improve the convergence speed of the training algorithm and prevents any particular feature from dominating the learning process.

- **Labels and patients:** Each segment is labeled as seizure (1) or normal (0) and associated with its patient.

- **Balancing:** Classes are balanced by random undersampling within each patient, with a fixed seed.

- **Data split (by patient):** All segments of a patient always belong to the same subset, so overlapping windows are never shared between subsets.

  - **Tuning patients:** 20% of the patients (sorted by total seizure duration, every fifth one; the same for every configuration) are reserved exclusively for hyperparameter tuning. Each candidate is evaluated with leave-one-patient-out over these patients (each one is the validation patient once, the others are used for training).

  - **LOPOCV:** For each remaining patient, a model is trained and tested on that patient, which is never seen during tuning or training. The other patients are split by patient into 80% for training and 20% for validation.

- **Hyperparameter tuning:** Bayesian optimization (Keras Tuner; 25 trials, the first 15 drawn at random and the remaining 10 proposed by the Gaussian process) on the tuning patients, once per configuration; each trial is scored by the mean, over the tuning folds, of the lowest validation loss reached in each fold.

- **Training:** Training on the training patients of each fold, with the validation patients used for early stopping and best-weight selection.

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

## Evaluation Tables:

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

[1] Guttag J. CHB-MIT Scalp EEG Database (version 1.0.0). PhysioNet. 2010. Available from: https://doi.org/10.13026/C2K01R

## License

- This work is licensed under the Creative Commons Attribution 4.0 International License.  
- To view a copy of this license, visit http://creativecommons.org/licenses/by/4.0/.

Copyright © 2025 [Luiz Antonio Nicolau Anghinoni](https://github.com/luizantoniona)
