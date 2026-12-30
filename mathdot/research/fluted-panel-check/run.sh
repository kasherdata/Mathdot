#!/bin/bash
# Usage: GODOT=path/to/godot ./run.sh   (needs numpy, scipy, pillow, g++, xvfb and a Vulkan driver)
# Copies this folder and Dot's scripts to ./work, so nothing generated lands in the repository.
set -e; here=$(cd "$(dirname "$0")" && pwd); repo=$(git -C "$here" rev-parse --show-toplevel); W=${WORK:-/tmp/fluted-panel-check}
D=mathdot/research/certified-directional-relief-micromesh; B=origin/review/certified-directional-relief-micromesh
mkdir -p "$W" && cp -r "$here"/. "$W" && cd "$W" && mkdir -p m o shots dot64 dot128 dot8
for f in probe tensor pack; do git -C "$repo" show $B:$D/$f.py > dot64/$f.py; for n in 128 8; do sed "s/^N=64/N=$n/" dot64/$f.py > dot$n/$f.py; done; done
T=$repo/thirdparty/meshoptimizer; g++ -O2 -I$T simp.cpp $T/*.cpp -o simp; g++ -O3 -w -fopenmp meas.cpp -o meas
export OPENBLAS_NUM_THREADS=1
for s in 1 2 3 4; do python3 check_proof.py $s 60 & done; wait
python3 rotate.py
for s in fluted_panel flutes_with_round_ends roof_straight_rows roof_staggered_tiles bricks carved_rosette stairs jali_screen column_straight_flutes column_round_ended_flutes; do echo $s; done | xargs -P4 -n1 python3 gen.py
"$GODOT" --headless --path godot --script lods.gd | grep lod
for f in m/*.dense.bin; do s=${f%.dense.bin}; C="64 128 256 512 768 1024 1536 2048 3072 4096 6144 8192"; [ $s = m/fluted_panel ] || C="$C 12288 16384"
 ./simp $f $s.lock 1 1 $C; ./simp $f $s.free 0 1 $C; GEO=1 ./simp $f $s.geo 0 1 $C; done > /dev/null
ls m/*.dense.bin | xargs -P2 -I{} sh -c 's=${1%.dense.bin}; OMP_NUM_THREADS=2 ./meas $1 $(ls $s.* | grep -v dense) > o/$(basename $s).jsonl' _ {}
python3 table.py | tee results.txt
python3 maps.py; python3 jobs.py; xvfb-run -a -s "-screen 0 1280x1024x24" "$GODOT" --path godot --rendering-driver vulkan --rendering-method forward_plus --resolution 560x560 --script shots.gd > shots.log 2>&1
python3 sheet.py
