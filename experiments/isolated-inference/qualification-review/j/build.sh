#!/bin/sh
set -eu
python3 inject.py
mkdir -p scratch
export TMPDIR="$PWD/scratch"
cd instrumented
exec ~/.local/bin/heavy env RAYON_NUM_THREADS=1 blood build --release -o qualify
