#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1
python source.py > source.log
python instrument.py
python instrument_ops.py
g++ -O3 -std=c++17 native.cpp meshopt/allocator.cpp meshopt/simplifier.cpp -o baseline
g++ -O3 -std=c++17 native.cpp meshopt/allocator.cpp meshopt/simplifier_observed.cpp -o observed
g++ -O3 -std=c++17 native_ops.cpp meshopt/allocator.cpp meshopt/simplifier_operations.cpp -o observed_ops
for k in carved torus lobes seam; do
 n=$(python -c "import numpy as n;print(len(n.load('$k.npz')['F']))")
 for b in 2 3; do
  t=$((n/b)); ./baseline "$k.src" "$k.h$b.base" "$t" "$k.h$b.basemap"; ./observed "$k.src" "$k.h$b.obs" "$t" "$k.h$b.map"; cmp "$k.h$b.base" "$k.h$b.obs"
  ./observed_ops "$k.src" "$k.h$b.opobs" "$t" "$k.h$b.opmap"; cmp "$k.h$b.base" "$k.h$b.opobs"; cmp "$k.h$b.map" "$k.h$b.opmap"
  t=$((n/3/b)); ./baseline "$k.src" "$k.$b.base" "$t" "$k.$b.basemap"; ./observed "$k.src" "$k.$b.obs" "$t" "$k.$b.map"; cmp "$k.$b.base" "$k.$b.obs"
 done
done
python - <<'PY' > guard.jsonl
from guard import run
for k in ['carved','torus','lobes','seam']:
 for t in (['h2','h3','2','3'] if k=='carved' else ['h2','h3']): run(k,t)
PY
python waves.py > waves.jsonl
python rounding.py > rounding.jsonl
python summarize_rounding.py > rounding_summary.jsonl
python numeric_guard.py > numeric_guard.jsonl
g++ -O3 -std=c++17 raster.cpp -o raster
g++ -O3 -std=c++17 raster_full.cpp -o raster_full
python render.py
python render_certified.py
for k in carved torus lobes seam; do
 for t in h2 h3; do
  a=""; b=""; for i in $(seq 0 19);do a="$a $k.$t.frames/$i.txt";b="$b $k.$t.certframes/$i.txt";done
  ./raster_full $a > "$k.$t.full.log"
  ./raster_full $b > "$k.$t.cert_full.log"
 done
done
