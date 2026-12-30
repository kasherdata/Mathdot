# Best-fit normal LUT startup search: exact incumbent pruning

**Research only. No runtime normal encoding, lighting, engine defaults, PC or production changes.** Pinned `80acbce3de5f80060be41e9946275293a84d410a`. This is startup cost, not rendering-frame FPS. Prior [best-fit-normal-filtering](https://github.com/kasherdata/Mathdot/tree/mathdot-4.8/mathdot/research/best-fit-normal-filtering) already covers cardinal encoder guard and filtering/point quality tradeoffs; not duplicated here. Existing GPU fixture result for BFN is a different test. No undefined cardinal lookup simulated or altered.

## Actual source and strong baseline

* [best_fit_normal.glsl](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/forward_clustered/best_fit_normal.glsl), blob 8280d192e33cb634815f8765464caf4228357452. Each of 1024² texels computes chart vector (x,y,1), x=(col+.5)/1024, y=x*(row+.5)/1024, then tests nstep=1.5,2.5,…126.5, t=nstep/127.5. Quantize normal*t to RGB8 signed-reconstructed grid, compute max absolute component error divided by t, strict < winner in ascending order (first smallest t in ties). No objective or candidate set change; exact byte table is the target. Baseline 132,120,576 candidates and 396,361,728 component errors for one full LUT generation.
* [render_forward_clustered.cpp L5514–5548](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/forward_clustered/render_forward_clustered.cpp#L5514-L5548), blob c81df527047daf392f6e786eddb7ea2c8e8ea76e. Actual renderer initialization creates R8_UNORM 1024×1024 LUT and dispatches generator. No persistent lookup table in this code block. Exact native GPU generation may already be fast; don't imply startup is bottleneck.
* Public method [Kaplanyan CryEngine best-fit normal encoding](https://advances.realtimerendering.com/s2010/Kaplanyan-CryEngine3%28SIGGRAPH%202010%20Advanced%20RealTime%20Rendering%20Course%29.pdf), [Khronos normalized format conversion](https://docs.vulkan.org/spec/latest/chapters/fundamentals.html). The mathematical pruning below is an independent algorithm for source's current objective (not angular reoptimization nor a different representation).

## Exact candidate in ideal and separate rounded F32 model

For fixed source t and chart n, error is max of three nonnegative residuals. Evaluating only one component and seeing a value strictly > incumbent proves candidate cannot match or improve. Descend t from largest to smallest to get strong incumbent early, **replace on <=** so the final tie winner is the same smallest t as original ascending strict <. When a partial component equals incumbent, do continue evaluating others (tie may win). No epsilon in comparisons.

Further monotone lower bound: all signed RGB8 decoded component values lie on odd multiples of 1/255, hence their magnitude ≥1/255. Under the source's separate F32 reconstruction, explicitly enumerating all 256 possible code outputs gives minimum absolute decoded value .00392150878906; use conservative exactly represented q_low=1/256=.00390625. The chart's second component y is nonnegative. For current t>0, vp_y=fl(y*t). For any still smaller t', vp_y'≤vp_y (monotonic positive F32 multiplication) and |quantizedp|≥q_low, so absolute residual is at least
```
lower(t) = max(0,q_low−vp_y)/t.
```
This lower bound is nondecreasing as t decreases. With separate round-to-nearest F32 operations, monotonic positive subtraction/division preserves lower inequality (symmetry for negative quantized component). If lower **strictly** exceeds incumbent, stop searching all smaller t. No approximating candidate error and no false tie pruning. This proof needs chart domain 0≤y≤x≤1, t enumerated positive, actual quantizer output set and ordered separate operations. Driver contraction (FMA), flush or alternate vector/scalar arithmetic can differ; exact native GPU table comparison remains necessary. Do not turn source-level mathematical proof into unsupported backend bit guarantee.

Candidate GLSL file replaces find_minimum_error only, preserving source main, chart sampling and imageStore. `BFN_PRUNE_INTERVAL` controls lower-test interval; 0 staged only, 8/16 check every 8/16 candidates (checking less often cannot invalidate correctness). Original quantization expression copied in scalar function.

## Full compiled CPU witness (not device)

Run `g++ -O3 -ffp-contract=off -std=c++17 witness.cpp -o witness && ./witness`. Compiled independent source-shaped F32 baseline and five candidate variants over **every 1,048,576 actual chart texel**, under each of two tie-rounding conventions (nearest-away and nearest-even). Across 10,485,760 candidate-vs-baseline texels, zero winner-index, output-byte, or min-error F32 bit mismatches. Both baseline byte hashes identical (partition cases happened not to change final winner under modeled convention). FNV-style receipt hash a61258442356ffa5 (not cryptographic provenance). Raw exact logs `results.txt`.

| mode | candidate steps | component errors | lower tests | pruned whole t steps | instrumented CPU time (away) |
|---|---:|---:|---:|---:|---:|
| native ascending |132,120,576|396,361,728|0|0|2.93 s|
| staged descending |132,120,576|153,875,067|0|0|1.82 s|
| lower each step |122,168,761|142,804,949|122,899,786|9,951,815|2.00 s|
| lower every 4 |123,046,170|143,758,786|31,558,223|9,074,406|1.80 s|
| lower every 8 |124,048,824|144,848,149|15,982,186|8,071,752|1.76 s|
| lower every 16 |125,423,498|146,372,943|8,105,824|6,697,078|1.80 s|

Times single cloud instrumented execution under scalar host compiler; no repetitions/bench distribution, no actual GPU claim. The big saving is component early refusal; lower bound gains a little but adds a division/check. Checking it every iteration is worse than staged on both tie modes. CPU exactness is meaningful; CPU timings don't predict vector GPU.

## SIMD adverse and offline shader compilation

`wave.cpp` measures issue activity proxy, sampled 2,048 neighboring 8×4 groups of chart texels, not actual hardware subgroup assignment. Count a component as issued if any active lane requires it. Baseline 774,144 component issue slots. Staged 449,856 (41.9% fewer), interval8 424,461 +30,877 lower checks, interval16 428,034 +15,681 checks. Each-step lower variant 420,129 +237,221 checks is much worse. Since divisions, branches and components have unequal costs, this is only activity/branch coherence proxy; near-boundary and rough chart variation included by sample stride. Real shader vector operations may be issued/optimized differently; uniform z=1 residual may be scalarized by driver across lanes and already cheap. Full logs `wave-results.txt`.

`python3 compile.py` reads exact pinned source and compiles source, staged, interval8, interval16 at optimization0/2 with libshaderc.so.1. All 8 succeed. Static optimized module byte sizes 1864 native, 2276 staged, 2628 interval8/16. Branches increase (OpBranchConditional 1→3 or5); vector OpFDiv1 (3 lanes) becomes scalar3 or4; scalar multiplies increase and backend may not fuse the same way. This is adverse cost/rounding evidence, **HOLD actual GPU equality and speed**, not assume fewer component evaluations translate directly to GPU win.

## Stronger startup alternative and next gate

This LUT is one MiB R8, generated once per renderer initialization in pinned code, independent of game scene. Stronger alternative where startup matters: versioned persistent lookup table or canonical offline precomputation, reducing runtime search to loading/uploading a fixed 1 MiB table. A cache could store **actual verified native generated bytes**, key by source hash, backend/compiler flags/driver/precision and table format/dimensions, validate complete content/hash before use, use original generator on any mismatch. CPU canonical bytes cannot be assumed GPU parity (rounding/contraction semantics). Shipping a static table also shifts work out of startup, but requires deciding supported device parity, source updates and artifact provenance. No cache or shipping change proposed here. If normal startup already negligible, no reason to complicate code; cache may be simpler than branch algorithm.

If actual startup generation is significant, compare original GPU, staged and interval8/16 with exact full 1024² R8 readback on AMD and NVIDIA; compare actual byte equality and min-error/ties diagnostic if necessary, all endpoint chart cells and high-frequency regions. Inspect real shader ISA for scalarized uniform components, branch occupancy and loop latency. Repeat initialization timestamp measurements (prewarm pipeline compile separately), include texture allocation, launch and sync, compare versioned precompute/cache load end-to-end. If any byte differs without intended quality policy, preserve native. No rendering-frame performance assertion; encoding, cardinal issue, consumer filtering all unchanged.

No PC, engine/main/default changes or actual GPU claims.
