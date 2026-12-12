#!/usr/bin/env bash
# T57 · NOT FOR FABRICATION
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
for stage in original star validate views57 preview; do
  "${PYTHON:-python3}" -u "$stage.py"
done
"${PYTHON:-python3}" -u verify.py --record
