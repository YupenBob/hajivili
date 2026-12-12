#!/usr/bin/env bash
# T61 • NOT FOR FABRICATION
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-3}"
for stage in run harness sheets61 master61 poster61 construction61; do
  "${PYTHON:-python3}" -u "$stage.py"
done
"${PYTHON:-python3}" -u verify.py --record
