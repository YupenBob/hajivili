#!/usr/bin/env bash
# T37 可逆评审装配，NOT FOR FABRICATION。先激活 Sol 验收环境。
set -euo pipefail
cd "$(dirname "$0")"
python_bin="${PYTHON:-python3}"
printf '%s\n' 'NOT FOR FABRICATION'
date -u
"$python_bin" -c 'import sys,cadquery,OCP; print(sys.executable,sys.version,cadquery.__version__,OCP.__version__)'
"$python_bin" solve.py
jobs_dir="$(mktemp -d)"
trap 'rm -rf "$jobs_dir"' EXIT
declare -A proc
for code in V U W P; do
    "$python_bin" build.py "$code" >"$jobs_dir/$code" 2>&1 &
    proc[$code]=$!
done
status=0
for code in V U W P; do
    rc=0
    wait "${proc[$code]}" || rc=$?
    cat "$jobs_dir/$code"
    echo "build.py $code exit=$rc"
    if [[ $rc -ne 0 ]]; then status=$rc; fi
done
if [[ $status -ne 0 ]]; then exit "$status"; fi
"$python_bin" views.py
"$python_bin" review.py
"$python_bin" verify.py
date -u
