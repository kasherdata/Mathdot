#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1
g++ -O3 -std=c++17 native.cpp meshopt/allocator.cpp meshopt/simplifier.cpp -o native
g++ -O3 -std=c++17 raster.cpp -o raster
python study.py > study.jsonl
python extra.py > extra.jsonl
python render.py > native.log
python hybrid.py > hybrid.jsonl
python render_hybrid.py > hybrid_native.log
python diagonal.py > diagonal.jsonl
python orientation.py > orientation.jsonl
python render_diagonal.py > diagonal_native.log
