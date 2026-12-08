#!/bin/bash
# Prepares a RunPod pod to run the experiments: Python environment, GPU check, dataset and data/ on the network volume.
#
# Run it from the repository cloned in /root (see "Running in the Cloud" in the README), then QueueExperiments.sh:
#   bash Cloud/RunPod/SetupPod.sh
#
# The network volume (/workspace) does not support chmod, so the repository and the Python environment (/root/venv)
# stay on the container disk, which is erased when the pod stops: after a restart, clone again and run this script
# again (a few minutes). Only data/ goes to the volume (/workspace/data, linked as data/): dataset, caches, queue and
# results survive a restart, and the dataset is downloaded once.
set -eu

WORK=/workspace
DATA="$WORK/data"
VENV=/root/venv

cd "$(dirname "$0")/../.."
[ -f cli.py ] || { echo "repository not found: run the script from the cloned repository"; exit 1; }
[ -d "$WORK" ] || { echo "$WORK not found: attach a network volume to the pod"; exit 1; }

echo "== code"
git log -1 --oneline

mkdir -p "$DATA"
[ -e data ] || ln -s "$DATA" data
[ -L data ] || { echo "data/ is not a link to $DATA: move it away and run the script again"; exit 1; }

echo "== Python environment"
# The pod template may point the caches to the volume, where uv cannot set file permissions.
export UV_CACHE_DIR=/root/.cache/uv
command -v uv > /dev/null || pip install -q uv || pip install -q --break-system-packages uv
[ -x "$VENV/bin/python" ] || uv venv -q --python 3.12 "$VENV"
grep -iv pyqt5 requirements.txt > /tmp/requirements_runpod.txt
uv pip install -q --python "$VENV/bin/python" -r /tmp/requirements_runpod.txt

# TensorFlow does not find the CUDA libraries installed by tensorflow[and-cuda] without this path.
LIBS=$(ls -d "$VENV"/lib/python3.12/site-packages/nvidia/*/lib | paste -sd:)
export LD_LIBRARY_PATH="$LIBS${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
grep -q LD_LIBRARY_PATH "$VENV/bin/activate" || echo "export LD_LIBRARY_PATH=\"$LIBS\${LD_LIBRARY_PATH:+:\$LD_LIBRARY_PATH}\"" >> "$VENV/bin/activate"

"$VENV/bin/python" -c "import sys, tensorflow as tf, keras, keras_tuner, mne, numpy; print(sys.version.split()[0], tf.__version__, keras.__version__, keras_tuner.__version__, mne.__version__, numpy.__version__)"

# Stop before the dataset download (and its cost) when TensorFlow does not see the GPU.
"$VENV/bin/python" -c "import sys, tensorflow as tf; gpus = tf.config.list_physical_devices('GPU'); print(gpus); sys.exit(0 if gpus else 'TensorFlow does not see the GPU: stop the pod')"

echo "== machine"
echo "host: $(hostname)"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
free -g | head -2
df -h "$WORK" | tail -1

echo "== dataset"
"$VENV/bin/python" -u cli.py configure

# configure skips the registration once the database has enough files, so a file whose download failed in an earlier
# run stays out of the database even after its EDF is downloaded. Download and register whatever is missing.
"$VENV/bin/python" -u -c "import Engine.Dataset.CHBMIT.ConfigureCHBMIT as C; C.download_and_process()" | grep -E "DOWNLOADED|INSERTING|FAILED|NOT POSSIBLE" || true
echo "patient folders: $(ls data/CHBMIT | wc -l) ($(du -shL data/CHBMIT | cut -f1))"

# The same 131 seizure files as the other machines (a failed download leaves a file out of the database).
EDF_FILES=$(find -L data/CHBMIT -name '*.edf' | wc -l)
echo "seizure EDF files: $EDF_FILES"
[ "$EDF_FILES" = 131 ] || { echo "expected 131 EDF files: run the script again to download the missing ones"; exit 1; }
"$VENV/bin/python" - << 'EOF'
import hashlib
import sqlite3
import sys

rows = sorted(repr(row) for row in sqlite3.connect("data/eeg_data.db").execute("SELECT * FROM summary_info WHERE dataset_name = 'CHBMIT'"))
digest = hashlib.md5("\n".join(rows).encode()).hexdigest()
print("CHBMIT summary_info rows", len(rows), "md5", digest)
sys.exit(0 if digest == "e5955d0e8b421bedcc97f6d67dde4a74" else "summary_info differs from the other machines")
EOF

# Same tuning patients as the other machines. When missing, the first tuning computes it: run the script again then.
TUNING=data/Cache/CHBMIT/tuning_patients.json
if [ -f "$TUNING" ]; then
    "$VENV/bin/python" -c "import hashlib, json, sys; t = json.load(open('$TUNING')); d = hashlib.md5(json.dumps(t, sort_keys=True).encode()).hexdigest(); print('tuning patients', t['tuning_patients'], d); sys.exit(0 if d == '2bc57ee3dc43de65f1c6969d0c745428' else 'tuning_patients.json differs from the other machines')"
else
    echo "no $TUNING yet: the first tuning computes it; run the script again then to check it"
fi

echo
echo "Ready: set the configurations in Cloud/RunPod/QueueExperiments.sh and run it."
