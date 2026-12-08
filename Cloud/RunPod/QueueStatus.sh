#!/bin/bash
# Shows how the experiment queue and the pod are doing: queue items, GPU, RAM, disk and the end of the running log.
#
# Run it from the cloned repository, at any time (it changes nothing):
#   bash Cloud/RunPod/QueueStatus.sh [LINES]          # LINES: lines of the running item's log to show (default: 10)
set -eu

LINES="${1:-10}"
VENV=/root/venv

cd "$(dirname "$0")/../.."
[ -x "$VENV/bin/python" ] && [ -L data ] || { echo "environment not ready: run Cloud/RunPod/SetupPod.sh first"; exit 1; }

set +u
source "$VENV/bin/activate"
set -u

python cli.py status

echo "== Pod"
nvidia-smi --query-gpu=name,utilization.gpu,memory.used,memory.total --format=csv,noheader
free -g | head -2
df -h /workspace | tail -1

LOG=$(python -c "from Engine.Queue.Queue import Queue; item = Queue.running(); print(item.log if item and item.log else '')")
if [ -n "$LOG" ] && [ -f "$LOG" ]; then
    echo "== $LOG"

    # Keras progress bars are rewritten with \r and ANSI colors: keep only plain lines and the end-of-epoch summaries.
    tail -c 500000 "$LOG" | tr '\r' '\n' | sed 's/\x1b\[[0-9;]*m//g' | awk '/━/ && !/val_loss/ {next} NF' | tail -n "$LINES"
fi
