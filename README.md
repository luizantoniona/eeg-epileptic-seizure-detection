![eeg](https://github.com/user-attachments/assets/fc6201f5-8c0a-4a16-bfb6-692cd9c834ad)

This project focuses on the detection of epileptic seizures in EEG data using various machine learning models. The models implemented aim to classify EEG signals using different data domains: temporal, frequency, and time-frequency.

## Table of Contents

- [Releases and Publications](#releases-and-publications)
- [Packages](#packages)
- [Command-Line Interface](#command-line-interface)
- [Running the Experiments](#running-the-experiments)
- [Running in the Cloud](#running-in-the-cloud)
- [Graphical Application](#graphical-application)
- [Methodology](#methodology)
- [Datasets and Results](#datasets-and-results)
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
  author={Anghinoni, Luiz Antonio Nicolau},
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
- `SciPy`, `scikit-posthocs`, `statsmodels`, `pandas` – For statistical tests (`SciPy` also resamples the Siena recordings).
- `matplotlib` – For plots.
- `PyQt` – Used to develop the front-end interface for the application.
- `sqlite3` – Used to store info on database.

On Linux, `requirements.txt` installs TensorFlow with CUDA support (`tensorflow[and-cuda]`). For GPU training on Windows, use WSL2 (Ubuntu), since native Windows TensorFlow has no GPU support since version 2.11.

## Command-Line Interface

All tasks run through a single entry point, `python3 cli.py <command>` (`python3 cli.py <command> --help` describes each one):

| Command | Description |
|---|---|
| `configure` | Downloads the CHB-MIT files with seizures and creates the database (`--dataset Siena` for the Siena Scalp EEG Database). |
| `train` | Trains and evaluates every architecture × representation × window on a dataset (CHB-MIT by default), or a subset (down to a single fold). Completed folds are skipped, so an interrupted run can be resumed. |
| `queue` | Experiment queue: configurations run one at a time in a background process (`add`, `list`, `remove`, `up`, `down`, `start`, `stop`, `skip`). |
| `status` | Queue runner, training in progress (model, tuning trial or test fold, epoch), errors, pending and finished items. |
| `collect` | Rebuilds the per-patient metrics table from the saved predictions, merging results produced on different machines. |
| `report` | Results of the finished configurations as CSV files (`data/Report/{dataset}/`). |
| `predict` | Continuous prediction of recordings (one window ending every second) with a configuration or an ensemble of several, and the alarms of each smoothing rule (detected seizures, latency, false alarms per hour). |

## Running the Experiments

1. **Install** (Python 3.12):
```
git clone https://github.com/luizantoniona/eeg-epileptic-seizure-detection.git
cd eeg-epileptic-seizure-detection
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```
**In every new terminal**, go to the repository folder and activate the virtual environment before running `cli.py` or `gui.py`:
```
cd eeg-epileptic-seizure-detection && source venv/bin/activate
```
**Check that TensorFlow sees the GPU** (Linux/WSL); an empty list means training runs on the CPU, several times slower, and the training log, `status` and the GUI show `WARNING: NO GPU`:
```
python3 -c "import tensorflow as tf; print(tf.config.list_physical_devices('GPU'))"
```
If `nvidia-smi` works but the list is empty, run the same command with `TF_CPP_MAX_VLOG_LEVEL=1` in front to see which CUDA library failed to load. When it reports `Could not load dynamic library` for a library that is present in `venv/lib/python3.12/site-packages/nvidia/*/lib`, add those folders to the library path in the virtual environment, then deactivate and activate it again (and restart the queue from that terminal):
```
echo 'export LD_LIBRARY_PATH=$(python -c "import glob, os; print(chr(58).join(sorted(glob.glob(os.environ[\"VIRTUAL_ENV\"] + \"/lib/python3.12/site-packages/nvidia/*/lib\"))))")' >> venv/bin/activate
```
2. **Download the dataset and create the database** (CHB-MIT files with seizures, about 8 GB, in `data/`):
```
python3 cli.py configure
```
3. **Train and evaluate.** A single fold (test patient `chb01`):
```
python3 cli.py train --domains PSDMultitaper --windows 1 --models CNN --patients chb01
```
Without options, all configurations and folds are run on CHB-MIT. Options: `--dataset` (`CHBMIT`, `Siena`), `--domains` (`Time`, `PSDWelch`, `PSDMultitaper`, `Spectrogram`, `DWT`), `--windows` (`1`, `2`, `5`, `10`), `--models` (`RNN`, `CNN`, `CRNN`), `--patients` (test patients) and `--tune-only`. Each fold saves its model in `data/Models/`, and its predictions (`.npz`) and run info (times, epochs, GPU memory, machine; `.json`) in `data/Predictions/`.

4. **Or use the queue** (Linux/WSL), which keeps training after the terminal is closed. Each item is one representation × window × architecture, run in its own process; adding several architectures adds one item per architecture:
```
python3 cli.py queue add PSDMultitaper 1 --models CNN     # adds the item and starts the runner (--dataset Siena to train on Siena)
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

   Then write the results as CSV files (also the "Report" button of the GUI's Results tab; the folder is rebuilt on every run):
```
python3 cli.py report
```
   - `results/folds.csv`: one row per configuration and test patient (metrics, confusion matrix, epochs, training time, GPU peak memory, machine);
   - `results/configurations.csv`: mean and standard deviation of each metric across the test patients, folds and times of each configuration;
   - `results/patients.csv`: each test patient over the complete configurations (mean, minimum and maximum accuracy, mean of the other metrics, configurations with an AUC below 0.5);
   - `hyperparameters.csv`: hyperparameters selected by the tuning and tuning time of each configuration;
   - `statistics/`: Friedman test of each factor (window, representation, architecture) with the other two fixed, paired by test patient, with Holm's correction across the tests of the factor, and of all complete configurations together (`friedman.csv`); Nemenyi p-value of every pair (`nemenyi.csv`); mean and mean rank of every level (`ranks.csv`);
   - `tuning_patients.csv`: seizure contrast, seizure duration and role (tuning or evaluation) of every subject.

7. **Continuous prediction.** The trained models can classify whole recordings, one window ending every second, as an online detector would. With several `--configuration` options, the probabilities of the configurations are averaged at each second (ensemble), aligning windows of different lengths by their end; `--smoothing K N` raises an alarm only when at least K of the last N windows are positive:
```
python3 cli.py predict --dataset Siena --patients PN00 --configuration PSDMultitaper CNN 1 --configuration PSDMultitaper CNN 10 --smoothing 1 1 --smoothing 5 10
```
   For each recording and rule, it prints the detected seizures, the detection latency (end of the first alarm window minus the seizure onset), the false alarms near (within 10 minutes of a seizure) and far from the seizures, and the time to review (the alarm windows with 30 s of context on each side, as a part of the recording); `--margin S` predicts only from S seconds before to S seconds after each seizure. The models are the ones trained on CHB-MIT (`--trained-on Siena` for models trained on Siena). A recording of a test patient of the training dataset is predicted only by the model of its own fold (the other models were trained on it); other recordings by the mean of all fold models. Predictions are saved in `data/Continuous/{dataset}/{representation}/{model}/{window}/` and reused (`--recompute` ignores them).

The tuning patients and the training/validation split of each fold are deterministic, so the folds of one configuration can be split across machines (sharing the same `best_hyperparameters.json`, e.g. after `train --tune-only` on one machine) and still use the same data splits.

## Running in the Cloud

The folder [`Cloud/`](Cloud/) runs whole configurations (tuning and every fold) on a cloud GPU with the same code as `cli.py train`, so they can be used without a local GPU or as extra machines. The notebooks check out the code at a fixed commit (on RunPod, check it out after cloning), all of them create a Python 3.12 environment with the pinned versions of `requirements.txt` with `uv`, and all of them resume: finished tuning trials, saved hyperparameters and finished folds are reused.

| | Google Colab | Kaggle | RunPod |
|---|---|---|---|
| File | [`ColabExperiments.ipynb`](Cloud/Colab/ColabExperiments.ipynb) | [`KaggleExperiments.ipynb`](Cloud/Kaggle/KaggleExperiments.ipynb) | [`SetupPod.sh`](Cloud/RunPod/SetupPod.sh), [`QueueExperiments.sh`](Cloud/RunPod/QueueExperiments.sh) and [`QueueStatus.sh`](Cloud/RunPod/QueueStatus.sh) |
| How it runs | *Run all* in the browser | *Save & Run All (Commit)*, without the browser | the experiment queue (`cli.py queue`), as on a local machine |
| Dataset | downloaded once, kept on Drive as `chbmit_data.tar` | a private Kaggle Dataset with `chbmit_data.tar` | downloaded once to the network volume |
| Results | Google Drive | the output of each version (the next version takes it as input) | the network volume (`/workspace/data`) |
| Preprocessing cache | Google Drive | the output of each version | the network volume |

**Google Colab** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/luizantoniona/eeg-epileptic-seizure-detection/blob/main/Cloud/Colab/ColabExperiments.ipynb): set the parameters in the first cell and use *Run all*. With `MODE = "download"` (once, CPU runtime) it stores the dataset on Drive; with `MODE = "train"` (GPU + High-RAM runtime) it trains the chosen configuration, each architecture in its own process, and keeps the preprocessing cache on Drive.

**Kaggle:** import the notebook, add the dataset as input, turn on the GPU and the internet, set the parameters and use *Save & Run All (Commit)*. Training stops before Kaggle's session limit; to go on, add the output of the previous version as input and run a new version.

**RunPod:** create a pod with a network volume at `/workspace` and enough RAM for the configuration (e.g. 64 GB or more for the spectrogram with 10 s windows). The network volume does not support `chmod`, so the repository and the Python environment stay on the container disk and only `data/` goes to the volume. In the pod's terminal:

```bash
cd /root
git clone https://github.com/luizantoniona/eeg-epileptic-seizure-detection.git eeg
cd eeg
bash Cloud/RunPod/SetupPod.sh
bash Cloud/RunPod/QueueExperiments.sh
```

- `SetupPod.sh` links `data/` to the volume, creates the Python environment, checks that TensorFlow sees the GPU (before downloading anything) and downloads the dataset to the volume once.
- `QueueExperiments.sh` puts the configurations set at its top (`DOMAINS`, `WINDOWS`, `MODELS`) in the experiment queue, one item per model, and starts it in the background. Items already in the queue are not added again.
- `QueueStatus.sh` shows the queue, the GPU, RAM and disk use, and the last lines of the running item's log (`bash Cloud/RunPod/QueueStatus.sh 30` for 30 lines).

The container disk is erased when the pod stops: after a restart, run the same commands again; the queue resumes and finished tuning trials and folds are reused. The pod is billed while it runs: stop it when the queue is done.

To merge the results with those of another machine, copy `Predictions` and `Hyperparameters` (and `Models`, if needed) into that machine's `data/` without overwriting existing files, and run `python3 cli.py collect` (see step 6 above). Run each configuration on a single machine.

## Graphical Application

The graphical application is developed using `PyQt` (Linux or WSL) and works on the same queue as the command-line interface:

- **Dataset:** database and dataset status, and their configuration (download).
- **Queue:** adds configurations (dataset, representation, window and architectures), moves items up or down, removes items, starts the runner, and stops or skips the current item after a confirmation.
- **Progress:** training in progress (tuning trial or test fold, epoch, errors and the last lines of the log) and training processes started outside the queue.
- **Results:** overview cards, one row per configuration (dataset trained on, mean ± standard deviation across test patients, folds done, tuning and training times), and the metrics of each test patient and the tuning (patients, search, selected hyperparameters) of the selected configuration. Metrics can be colored by value. *Collect* rebuilds the metrics table from the saved predictions (same as `cli.py collect`), and *Report* writes the results as CSV files (same as `cli.py report`).
- **Predictions:** continuous prediction of a recording (same as `cli.py predict`): choose the dataset, the recording and one or more trained configurations of any training dataset (an ensemble when more than one), the threshold and the smoothing rule (k of n). The plot shows the seizure probability over time, the annotated seizures and the alarms, and the cards show the detected seizures, the median latency, the false alarms per hour and the time to review: the part of the recording an expert would read if only the alarms were inspected, with 30 s of context before and after each alarm window. The threshold and the smoothing can be changed without predicting again.

The application follows a light or dark theme (switch in the footer) and reads the queue, logs and results in the background, so it stays responsive while large training logs are followed.

<details>
<summary>Screenshots (light theme)</summary>
<p align="center">
  <img width="49%" alt="Dataset tab: database and dataset configuration status" src="https://github.com/user-attachments/assets/67bbff23-2eb2-4de7-927a-99faa001602a" />
  <img width="49%" alt="Queue tab: configurations to add, runner controls, queued and done items" src="https://github.com/user-attachments/assets/6c98e3ee-2675-4e1b-b54a-114377b4cfa4" />
  <img width="49%" alt="Progress tab: tuning trial, inner fold and epoch progress and the last lines of the training log" src="https://github.com/user-attachments/assets/30a563d0-810c-4e98-8008-2ff2879fc5b7" />
  <img width="49%" alt="Results tab: overview cards, metrics per configuration and per test patient, and the tuning of the selected configuration" src="https://github.com/user-attachments/assets/c49593e8-6e29-4b18-9d4b-ce5d08c37dce" />
</p>
</details>

<details>
<summary>Screenshots (dark theme)</summary>
<p align="center">
  <img width="49%" alt="Dataset tab, dark theme" src="https://github.com/user-attachments/assets/36837b46-b5e5-486f-887c-0ad7fb517e05" />
  <img width="49%" alt="Queue tab, dark theme" src="https://github.com/user-attachments/assets/3476a7a5-8531-4a98-b4dd-c42a22398c97" />
  <img width="49%" alt="Progress tab, dark theme" src="https://github.com/user-attachments/assets/4251c8e7-873d-420b-8903-deb8db7b5795" />
  <img width="49%" alt="Results tab, dark theme" src="https://github.com/user-attachments/assets/4d236983-740f-43cf-bd58-aab0e36cd62d" />
</p>
</details>

Training always runs in the queue's background process, so closing the application does not stop it. To run (from the repository root):
```
python3 gui.py
```
On Ubuntu without a desktop environment (e.g. WSL), Qt needs these X11 libraries:
```
sudo apt install -y libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libxkbcommon-x11-0
```
Alternatively, without installing them, use Wayland: `QT_QPA_PLATFORM=wayland python3 gui.py`.

## Methodology

The preprocessing (window selection, representations, normalization, patient-wise split, tuning and training), the models, the metrics and the database are described in [Docs/Methodology.md](Docs/Methodology.md):

- [Preprocessing](Docs/Methodology.md#preprocessing)
- [Models and Training](Docs/Methodology.md#models-and-training)
- [Metrics](Docs/Methodology.md#metrics)
- [Database](Docs/Methodology.md#database)

## Datasets and Results

Each dataset has its own page, with the description of the dataset, the records used and the results (mean ± standard deviation across test patients for every architecture × representation × window):

- [CHB-MIT Scalp EEG Database](Docs/Datasets/CHBMIT.md)
- [Siena Scalp EEG Database](Docs/Datasets/Siena.md): exploratory test of the models trained on CHB-MIT on recordings from another center (no training or tuning on Siena).

## License

- This work is licensed under the Creative Commons Attribution 4.0 International License.  
- To view a copy of this license, visit http://creativecommons.org/licenses/by/4.0/.

Copyright © 2025 [Luiz Antonio Nicolau Anghinoni](https://github.com/luizantoniona)
