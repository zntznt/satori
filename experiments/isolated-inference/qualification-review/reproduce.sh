#!/bin/bash
# Linux / Codeboy. Run only on trusted lab sources, without python -O.
set -euo pipefail
cd "$(dirname "$0")"
review=$PWD
guard=$HOME/.local/bin/heavy
(cd ../qualification && sha256sum --quiet -c "$review/baseline.sha256")
lab=$(mktemp -d)
echo "Disposable lab retained at $lab"
for a in h i j integration; do
    cp -R "$a" "$lab/"
    cp -R ../qualification "$lab/$a/base"
done
cd "$lab"
cp -R h/base/blood build
(cd build && "$guard" env RAYON_NUM_THREADS=1 blood build --release -o qualify)
binary="$lab/build/qualify"
(cd h && "$guard" python3 -B probe.py "$binary")
(cd i && "$guard" python3 -B probes.py "$binary")
(cd j && sh build.sh && "$guard" python3 -B edges.py)
(cd integration && "$guard" python3 -B mutant.py && "$guard" python3 -B cross.py "$binary")
