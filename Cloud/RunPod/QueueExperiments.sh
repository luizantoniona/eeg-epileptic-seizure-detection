#!/bin/bash
# Puts the chosen configurations in the experiment queue and starts it in the background, after SetupPod.sh.
#
# Set the configurations below and run it from the cloned repository:
#   bash Cloud/RunPod/QueueExperiments.sh
#
# Each (representation, window, model) becomes one queue item, in the order representation → window → model. Items
# already in the queue (in any state) are not added again, so after a pod restart the same command only resumes the
# queue: interrupted and failed items run again, reusing their finished tuning trials and folds. To follow the queue,
# run QueueStatus.sh.
set -eu

# Time, PSDWelch, PSDMultitaper, Spectrogram or DWT.
DOMAINS=(Spectrogram)

# 1, 2, 5 or 10 (seconds).
WINDOWS=(10)

# CNN, RNN or CRNN.
MODELS=(CNN RNN CRNN)

VENV=/root/venv

cd "$(dirname "$0")/../.."
[ -x "$VENV/bin/python" ] && [ -L data ] || { echo "environment not ready: run Cloud/RunPod/SetupPod.sh first"; exit 1; }

# The activation also sets LD_LIBRARY_PATH, which the runner and its training processes inherit.
set +u
source "$VENV/bin/activate"
set -u

for DOMAIN in "${DOMAINS[@]}"; do
    for WINDOW in "${WINDOWS[@]}"; do
        for MODEL in "${MODELS[@]}"; do
            if python -c "import sys; from Engine.Queue.Queue import Queue; sys.exit(0 if any(i.domain == '$DOMAIN' and i.window == $WINDOW and '$MODEL' in i.models for i in Queue.load()) else 1)"; then
                echo "already in the queue: $DOMAIN ${WINDOW}s $MODEL"
            else
                python cli.py queue add "$DOMAIN" "$WINDOW" --models "$MODEL" --no-start
            fi
        done
    done
done

python cli.py queue start
python cli.py status
