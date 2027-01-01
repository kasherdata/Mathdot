# Optional offline quantized UV orientation certificate, native CPU pilot

Follow-up to the exact Bosun MathLab orientation witness in PR2 head d9bc2fe; same stated nearest normalized UNORM16 contract (clipped endpoints, inclusive ties), deliberately adverse independent synthetic cases. No real asset import or GPU claims. Do not automatically adjust UVs or tangents from this diagnosis. Coordinate uncertainty is independent across vertices and any other quantization/UV transforms require a separate model.

Run:

```sh
c++ -std=c++17 -O3 -Wall -Wextra -Werror uv_cert.cpp -o uv_cert
./uv_cert
set -o pipefail
./uv_cert --vectors | python3 oracle.py
```

The determinant is multiaffine; extrema lie on the uncertainty-box vertices. Fixing the three x endpoints makes the determinant linear in y0,y1,y2 with coefficients (x2−x1,x0−x2,x1−x0). Optimize each y independently by sign; eight x cases suffice. Cheap interval expands the two difference products using doubled-coordinate perturbations ≤2, |ΔD|≤2Σ|four differences|+8. Cheap gate returns a certified sign or falls back to exact eight corners. Signed 64-bit casts before doubling/multiplication are required: determinant magnitude up to 17,179,344,900 exceeds int32. The Python oracle uses expanded integer shoelace and all 64 corners plus exact rational interior samples.

Actual two native CPU runs on 34,096 fixed cases, identical 7-group counts and checksums. 2,182,144 exact Python corner evaluations and 102,288 rational interior checks; all agree, no containment/mirror violation. Exact certified 17,160 vs cheap 15,208, recovers 1,952 additional. All 5k uniform cases cheap certify, all 5k collinear fail cheap/precise; quantized nonzero sign cannot be assumed original sign. Representative separate native runs mixed median ns/case brute 258.4 and 199.9, exact8 58.7 and 42.1, hybrid 54.4 and 28.6; cost includes box/setup and dispatch inside loop but excludes generation and any actual mesh I/O. This is CPU synthetic speed evidence only, not expected asset prevalence, native-import speed, or GPU acceleration. Collinear hybrid is slower than exact8, a valid adverse case. Retain exact CPU fallback. An optional one-thread-per-triangle int64 HIP/CUDA kernel might test divergent fallback vs compacted two-pass or uniform exact8; include allocation/copy/synchronization/compaction in total. No GPU kernel yet tested.
