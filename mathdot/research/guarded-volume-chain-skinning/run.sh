#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1
python study.py > study.jsonl
python table.py > table.jsonl
python controls.py > controls.jsonl
python partial.py > partial.jsonl
python septic.py > septic.jsonl
python minjerk.py > minjerk.jsonl
python final_controls.py > final_controls.jsonl
python table_minjerk.py > table_minjerk.jsonl
python partial_minjerk.py > partial_minjerk.jsonl
python export_bench.py
python export_bench_minjerk.py
g++ -O3 -std=c++17 bench.cpp -o bench
for k in elbow shoulder twist;do ./bench "$k.bench.bin";done > bench.log
for k in elbow shoulder twist;do ./bench "$k.minjerk.bench.bin";done > bench_minjerk.log
g++ -O3 -std=c++17 raster.cpp -o raster
python render.py
python render_strong.py
python render_minjerk.py
