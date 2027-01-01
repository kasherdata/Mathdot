# Keep-volume sign orientation QA: authored bone order, ambiguity, temporal tradeoff

Research only. No source/default change, no runtime correction, no private character geometry, no GPU execution or real renderer validation. Actual official Godot 4.8.stable.official.6b1d9928d native Skeleton3D CPU matrices/poses and ArrayMesh native packed weights supply inputs; shader position/dual quaternion math independently reproduced on CPU. Native MeshInstance3D skeleton bake unavailable in dummy headless; isolated cloud Xorg software-only attempt twice failed creating local Unix display listener; no software renderer initialized and no environment forcing. Keep actual hardware test separate.

Current Mathdot shader source skeleton.glsl blob fd072378b8a6d3248d7533d68cdede2af6a47946: blend_bone computes rotation using Gram-Schmidt, quaternion extraction, flips q when dot(q, accumulated blend_real)<0, accumulates q and corresponding dual quaternion with same sign and scale separately. get_blended_bone normalizes the dual/real pair, recovers translation and rotation*scale. 4/8 influences processed in authored array order. Current weight decoding UNORM16; test exact codes sum65535, excludes nonnormalized weights. Native CPU bake's weighted position/remainder differs from shader for nonunit sums; see previous corrective QA, not conflated here.

Prior art: dual quaternion skinning and [Real-time Skeletal Skinning with Optimized Centers of Rotation](https://binh.graphics/papers/2016s-cor/) discuss LBS/rotation blending tradeoffs. This work audits the current accumulated sign rule, not a claim that one quaternion mean is physically correct for skin. All transforms bounded, rigid, no shear, no mirrored/scaled bones. Actual weight and matrix input readback, no actual shader render.

## Math

For unit q_i and nonnegative w_i, sign choices s_i∈{±1} correspond to the same bone rotations. Weighted real quaternion sum norm² = sum_i w_i² +2 sum_{i<j} w_i w_j s_i s_j dot(q_i,q_j). Source chooses signs relative to the accumulated quaternion, so inconsistent-sign sets can depend on order. If largest-weight anchor-aligned all pair dots >1e-5, every positive weighted pair term is maximized by coherent signs; induction on positive dot sums shows source chooses that same alignment for any order, up to global sign. Dual quaternion gets same sign, so translation is invariant too. Positive margin is empirical finite precision safeguard, not a proof of all runtime floating arithmetic. Ignore zero-weight nodes in a practical gate; current corpus positive weights.

Compare exact source-sign CPU emulation, deterministic largest-weight anchor (ties first authored bone ID), and finite exact norm-maximizing sign enumeration (2^(n-1), global sign fixed). Canonical accumulation order isolates sign-selection effects from floating summation changes, actual shader performs both in authored order; double and float32 source-emulation comparison recorded. Exact norm objective maximizes weighted quaternion chordal consistency, not geodesic mean or anatomical ground truth. Intrinsic SO(3) squared geodesic cost compared with multistart 40-step Karcher descent diagnostic, not global certificate. Planted symmetric coherent rotations and translation controls supply actual known target; wide sign-frustrated poses deliberately have no artist target. Never switch automatically based on norm objective.

## Actual native input and source-emulation results

768 synthetic 4/8-influence cases, 8 families ×96, exact raw integer weights and native CPU pack readback zero errors. Native Skeleton3D pose matrices and translations (actual native CPU) plus native quaternion control: source-extracted orientation discrepancy max1.306e-5 degrees; float32 vs binary64 source point max drift1.074e-7m. Native weights sum exact code65535. Exhaustive all24 orders for4 and64 fixed orders for8 =33,792 permutations. 502 positive-pair certificates, zero observed failures (old acos tiny-angle cancellation initially gave170 false positives with zero point/translation difference; replaced unstable acos distance with sign-invariant chord-based angle; original failed log preserved). Exact norm objective zero violations against tested source orders. No actual runtime renderer claim.

| family | max order-dependent angle | max translation | max point delta | cases >1° |
|---|---:|---:|---:|---:|
| coherent shallow symmetric |~0 |0 |0 |0 |
| coherent larger symmetric |~0 |0 |0 |0 |
| evenly spread broad |179.745°|.189m|.870m|96|
| tiny-weight outlying rotation |5.912°|.00153m|.0421m|20|
| random broad |177.778°|.327m|1.173m|74|
| short arc twist |~0|0|0|0|
| coherent translation perturbations |~0|0|0|0|
| large-angle axes |179.529°|.0683m|.990m|76|

All differences compare same bone rotations, translations, weights and vertex with only order changed. Large differences are synthetic ambiguity warnings, not claims of real game bug frequency. Source/anchor/exact agree on all planted coherent targets: point RMS .885µm shallow,3.231µm broad coherent, .948mm symmetric translation perturbations; ordinary LBS6.690/66.977/6.186mm respectively. Existing keep-volume source is strong in coherent cases; do not alter. Wide-family exact maxnorm lowers average observed excess intrinsic objective relative to source/anchor (e.g. evenly spread .21458/.14157→.001384, random broad .08242/.14365→.00437), cannot establish posed target correctness. Largest anchor sometimes worse vs source. For identical rigid input, dual sign consistently flipped with real quaternion; translation can also change dramatically across ambiguous sign assignments.

## Temporal adverse tests and bounded offline tradeoff

Three symmetric rotating bones sweep ±5° near equal sign objective: source accumulation jumps120°/.0291m translation/.3751m point, exact maxnorm jumps120.012°/.0346m/.3751m; largest anchor remains continuous there. Separate 2-bone 180° anchor crossing produces jump134.745°/.0413m/.3894m in **all** policies. Hence no global anchor/maxnorm fix. Ties and near-ties are useful diagnostic flags; changing sign convention is insufficient without authored motion continuity evidence.

Offline finite-state minimax dynamic programming over all sign states constrained to a per-frame maximum norm² objective loss budget, transition cost maximum point displacement. Recurrence D[t,j]=min_i max(D[t−1,i],||p[t,j]−p[t−1,i]||). At zero loss jumps remain; three-bone example needs 10.786% norm² loss along optimal path (budget20%) to yield ~17µm max point step; 2-bone example needs7.741% loss (budget10%) for ~48µm step. At 0.5–5% loss still large jumps. This is a clip-specific continuity/normalization tradeoff, not skin accuracy or universal runtime algorithm; history dependence and arbitrary blend states out of scope. Keep source coherent unchanged; QA explicit authored problematic large-angle influence sets and inspect real target animation rather than automatically selecting a different sign branch.

## Reproduce

```sh
python generate.py
godot --headless --path . -s native.gd
python analyze.py
python temporal_dp.py
```
NumPy/SciPy1.17. Full deterministic fixture/native JSON SHA256 in data.sha256. Actual native float32 input fields also archived bit-for-bit in compact binary gzip parts (row count byte then n×17 little-endian float32 fields: weight, matrix9, translation3, Quaternion4). Original native JSON decimal representation can differ by tiny serialization rounding, measured in pack.log; exact f32 data preserved. If needed `python pack_native.py restore` reconstructs numerical native.json from parts (original textual hash intentionally different). generate.py recreates synthetic input. Initial failed arccos/SciPy Euler shape audit and successful corrected audit retained. No PC/GPU. Suggested next step only actual real rig QA with source order tests and known targets, no automatic changes.
