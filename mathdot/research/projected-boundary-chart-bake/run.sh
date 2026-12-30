#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1
python generate.py
for name in hierarchy leaves global; do
  g++ -O3 -std=c++17 "$name.cpp" meshopt/allocator.cpp meshopt/clusterizer.cpp meshopt/simplifier.cpp meshopt/meshletutils.cpp meshopt/partition.cpp meshopt/spatialorder.cpp -o "$name"
done
g++ -O3 -std=c++17 ao.cpp -o ao
for name in carved torus lobes; do
 ./hierarchy "$name.src" "$name.hierarchy.json"
 ./leaves "$name.src" "$name.leaves.json"
 ./global "$name.src" "$name.global.json"
 ./ao "$name.src" "$name.ao"
done
python bake.py
python bake_ao.py
python export_ao.py
python export_global.py
python cone.py > cone.log
g++ -O3 -std=c++17 raster_ao.cpp -o raster_ao
g++ -O3 -std=c++17 global_raster.cpp -o global_raster
g++ -O3 -std=c++17 guard_witness.cpp -o guard_witness
./guard_witness > guard_witness.log
for name in carved torus lobes; do
 for r in 8 16 32; do ./raster_ao "$name.$r.ao.bin" > "$name.$r.ao.log"; done
 ./global_raster "$name.8.global.bin" > "$name.global.log"
done
