#!/usr/bin/env bash
# T44 • NOT FOR FABRICATION • 仅在本轮结果目录写入评审文件
set -euo pipefail
cd "$(dirname "$0")"
py="${PYTHON:-python3}"
export OPENBLAS_NUM_THREADS=1
mkdir -p results/preview
date -u
echo 'T44 • NOT FOR FABRICATION'
"$py" -c 'import sys,cadquery,OCP,scipy,numpy,PIL; print(sys.executable,sys.version,cadquery.__version__,OCP.__version__,scipy.__version__,numpy.__version__,PIL.__version__)'
logdir="$(mktemp -d)"
trap 'rm -rf "$logdir"' EXIT
declare -A pid
stage() {
  echo "[$1] start"
  local task="$1"
  shift
  "$py" -u "$@" >"$logdir/$task" 2>&1 &
  pid[$task]=$!
}
complete() {
  local status=0
  for task in "$@"; do
    code=0
    wait "${pid[$task]}" || code=$?
    cat "$logdir/$task"
    echo "[$task] exit=$code"
    if [[ $code -ne 0 ]]; then status=$code; fi
  done
  return "$status"
}
for c in C12 C14 C15 S14; do stage "$c" deliver.py "$c"; done
complete C12 C14 C15 S14
stage J sections.py
stage keys search.py
stage views illustrate.py
complete J keys views
"$py" boundary.py
"$py" gallery.py
"$py" verify.py
date -u
