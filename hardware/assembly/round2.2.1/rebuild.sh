#!/usr/bin/env bash
# T54 · 仅重建 R2.2.1 评审文件。NOT FOR FABRICATION
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
py="${PYTHON:-python3}"
for task in lineage palette layer_step inspect_layers plates showcase; do
    echo "T54  $task"
    "$py" -u "$task.py"
done
"$py" -u verify.py --record
