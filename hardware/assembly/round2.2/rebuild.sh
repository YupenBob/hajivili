#!/usr/bin/env bash
# T47 · HajiVILI-H1 · mm · NOT FOR FABRICATION
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
py="${PYTHON:-python3}"
mkdir -p results/preview
date -u
echo "T47 · NOT FOR FABRICATION"
"$py" -c 'import sys,cadquery,OCP,numpy,scipy,shapely,cairosvg,PIL; print(sys.version,cadquery.__version__,OCP.__version__,numpy.__version__,scipy.__version__,shapely.__version__,cairosvg.__version__,PIL.__version__)'
if [[ "${1:-all}" == all ]]; then
  # 同一批任务只写各自文件，逐项保留退出码。
  for batch in "20 24 28 32" "H1 grid detail"; do
    declare -A job
    for task in $batch; do
      "$py" -u unit.py "$task" &
      job[$task]=$!
    done
    failed=0
    for task in $batch; do
      code=0
      wait "${job[$task]}" || code=$?
      echo "$task exit=$code"
      if ((code)); then failed=$code; fi
    done
    if ((failed)); then exit "$failed"; fi
  done
  "$py" section_check.py
elif [[ "$1" != views ]]; then
  echo "usage: bash rebuild.sh [all|views]" >&2
  exit 2
fi
"$py" graphics.py
"$py" curves.py
"$py" geometry.py
"$py" studio.py hero orthos structure
"$py" proofs.py
"$py" turntable.py
"$py" evidence.py
"$py" verify_archive.py --record
date -u
