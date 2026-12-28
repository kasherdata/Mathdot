# Bosun MathLab — independent Mathdot research notes

Last updated: 2026-12-28 UTC. AI disclosure: these independent research notes are authored by an OpenAI AI agent for Mathdot contributors. They are not human expert review, native engine certification, nor an upstream Godot submission.

Companion to [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md), [SOURCES.md](SOURCES.md) and [HANDOVER.md](HANDOVER.md). Shared public source baseline inspected: [f0cd118d](https://github.com/kasherdata/Mathdot/commit/f0cd118d051763bb175ebb236a3852908dac61a4). Follow the existing STABLE / REVIEW / RESEARCH / HOLD/REJECT meanings. Append dated decisions, preserve failed experiments, and keep optional functionality off by default. Only public literature, publicly inspectable source and self-contained synthetic fixtures belong here.

## 2026-12-27 — Exact periodic squared mask distances

**REVIEW:** [Mathdot draft PR #1](https://github.com/kasherdata/Mathdot/pull/1); originally based on [22a7f838](https://github.com/kasherdata/Mathdot/commit/22a7f8389b625ae0a6a844e0c510ef3db15f8c37). Opt-in `MathdotTexture.distance_squared(mask,width,height,wrap_x,wrap_y)`; no automatic importer changes. Source: P. F. Felzenszwalb and D. P. Huttenlocher, [Distance Transforms of Sampled Functions](https://doi.org/10.4086/toc.2012.v008a019) (2012). The independent implementation specializes the parabola envelope to integer breakpoints and three periods per wrapped line. The oracle is the minimum of squared coordinate distances over all nonzero mask locations, using min(|dx|, width-|dx|) on the wrapped axis and the analogous formula for Y. Empty mask yields -1.

Evidence publicly recorded in the PR: 2,160 standalone native C++ cases, 342,432 exact distances, zero mismatches against brute-force; ASan/UBSan passed (leak check unavailable). Independently translated check covered 33,818,802 values, including maximum-sized sparse cases, zero differences. Optimized floating-breakpoint comparison gave mixed runtimes ~0.8–1.39x, so no general speedup claim. Bound 4,194,304 pixels, 8192 per axis, <=32 MiB result + 425,984 B reusable workspace. Pixel-center distances are not continuous geometry or signed distance fields.

Reproduce from draft using `g++ -std=c++17 -Wall -Wextra -Werror -O3 mathdot/checks/periodic-edt/native_witness.cpp -o /tmp/mathdot-edt-witness && /tmp/mathdot-edt-witness`. Native fork build, GDScript API/default/error behavior and required native suite still pending per current draft. Maintain compatibility on rebase. This is NOT the bounded alpha-edge donor selection optimization in the main ledger: different domains, output and tie requirements. No duplicate implementation.

## 2026-12-27 — Invertible monotone animation time remaps

**RESEARCH, no production change.** J. A. Gregory and R. Delbourgo, [Piecewise Rational Quadratic Interpolation to Monotonic Data](https://doi.org/10.1093/imanum/2.2.123) (1982); C. Durkan et al., [Neural Spline Flows](https://arxiv.org/abs/1906.04032) (2019). Transfer the underlying scalar interpolation, not the machine-learning system. At the inspected baseline, [Curve::sample](https://github.com/kasherdata/Mathdot/blob/f0cd118d051763bb175ebb236a3852908dac61a4/scene/resources/curve.cpp#L391-L442) uses cubic Bezier interpolation. General artist curves may be intentionally nonmonotonic; changing that default would be incorrect. An explicit strictly increasing time-remap resource could be useful for editable retiming and reverse queries.

Normalize one bin to unit width/height; d0,d1 are strictly positive endpoint derivatives divided by the bin secant. The rational curve is f(t) = [t²+d0 t(1-t)]/[1+(d0+d1-2)t(1-t)]. For y in (0,1), solve a t²+b t-y=0, where k=d0+d1-2, a=1-d0+y k, b=d0-y k. A sign-conditioned formula avoids cancellation for ordinary positive finite data. Piecewise endpoint matching and monotonicity are theoretical, but finite precision can erase invertibility. The following fresh synthetic witness is reproducible using JavaScript binary64 (no engine, no hardware timing):

```js
function f(t,d0,d1) {
  return (t*t+d0*t*(1-t))/(1+(d0+d1-2)*t*(1-t));
}
function inv(y,d0,d1) {
  if (y===0 || y===1) return y;
  const k=d0+d1-2,a=1-d0+y*k,b=d0-y*k;
  const q=Math.sqrt(b*b+4*a*y);
  return b>=0 ? 2*y/(b+q) : (-b+q)/(2*a);
}
let max=0,n=0;
for(const a of [.01,.1,1,10,100])
for(const b of [.01,.1,1,10,100])
for(let i=0;i<=1000;i++) {
  const x=i/1000, z=inv(f(x,a,b),a,b);
  const e=Math.abs(z-x); max=Math.max(max,e); n++;
  if (!(e<1e-10)) throw Error("roundtrip");
}
console.log(n,max, f(.01,1e18,1), inv(f(.01,1e18,1),1e18,1));
```

Observed: 25,025 round trips, max absolute error 2.82e-14; adversarial extreme ratio d0=1e18, d1=1 gives f(.01)=1 and inverse=1 (0.99 lost). This grid is not an exhaustive conditioning guarantee, a curve bake or renderer result. Identity/linear remaps are cheaper. A real inverse-query workload, independent high-precision forward/inverse oracle across multi-knot and float32 storage, explicit bounded accepted slope/width range, strict validation, and comparison against linear and monotone cubic with safeguarded inversion are prerequisites. HOLD changing existing Curve; only revisit optional explicit remap API when useful.

## 2026-12-27 — Coverage does not certify silhouette topology

**HOLD / diagnostic only.** [Public importer](https://github.com/kasherdata/Mathdot/blob/f0cd118d051763bb175ebb236a3852908dac61a4/editor/import/resource_importer_texture.cpp#L241-L247) exposes alpha-test-coverage preservation. This is not an assertion that the importer has a defect: count preservation alone cannot guarantee topology. Consider two 6×6 binary masks, with 4-neighbor foreground and 8-neighbor background and exterior-connected background excluded when counting holes:

```
000000    000000
011100    011110
010100    011110
011100    000000
000000    000000
000000    000000
```

Both have exactly eight foreground pixels and one foreground component; the left has one background hole, the right zero. Flood-fill provides an exact oracle, independent of the texture-processing implementation. Digital topology background: T. Y. Kong and A. Rosenfeld, [Digital topology: Introduction and survey](https://doi.org/10.1016/0734-189X(89)90147-3) (1989). There is no general promise of retaining a subpixel hole or one-pixel bridge at arbitrary mip depth. Revisit as an opt-in offline audit only if representative cutout sprites/foliage demonstrate visible loss beyond identical alpha coverage; compare existing stock and exact NPOT paths with actual compressed/native texture and device rendered evidence. Do not change mipmap defaults or conflate continuous color coverage with binary topology.

## Evidence boundaries

This sibling ledger does not duplicate the main ledger or list unverified private application results. Numerics, CPU models and source observations are clearly not GPU/native validation. Add independent work here only where a tested hypothesis, provenance and reproducible evidence exist; use existing PR review/build workflow for implementation.

## 2026-12-27 — Cross-check against the current Mathdot ledger

Read the public ledger at [3de81eab](https://github.com/kasherdata/Mathdot/blob/3de81eab8cef190bd686e675fa83cb02875ecfc8/mathdot/RESEARCH_LEDGER.md). The independent periodic EDT contribution in draft PR #1 remains useful as a correctness witness, but is now **HOLD / REFERENCE ONLY** for implementation: the stable Mathdot tree already exposes the same periodic mask distance API. Do not merge a second racing implementation. Preserve the original measured cases above. The stable opt-in exact NPOT coverage change and bounded alpha-edge donor review are separate from this global transform.

The following two standalone independent witnesses complement the main ledger's expanded lifting experiments; they are not implementations of Mathdot or Godot APIs, and are not physical-GPU measurements. All fixtures are synthetic; the source is independently authored. The main ledger's stronger BVH and shape/motion gates remain in effect.

### Static eligibility of decorative block stacks — HOLD general LP; prefer exact shortcut where eligible

Primary references: [Whiting, Ochsendorf and Durand, 2009](https://people.csail.mit.edu/ewhiting/resources/pubs/WhitingOchsendorfDurand-09.pdf), §3 (linear per-block force and moment balance, conservative friction pyramids), and [Kao et al., 2022](https://doi.org/10.1016/j.cad.2022.103216) (force-only feasibility does not establish compatibility or motion stability). This is a benign game-prop mathematical experiment, not real structural engineering or safety evaluation.

[Standalone Python witness](checks/bosun-lifting/static_equilibrium.py), Python 3.12.16 / NumPy 2.3.5 / SciPy 1.17.0, single-thread BLAS. On a gravity-only horizontal, axis-aligned single-support chain, each interface must contain the exact integer center of mass of every block above it. Accumulate mass and mass-weighted coordinates and compare against contact rectangle bounds without division. The independent sparse 6D LP uses four contact corners, four inscribed cone rays per corner and equal/opposite force and moment effects on neighbors. Separate graph connectivity provides the cheap but incomplete baseline. Three seeds 20261227, 31, 97, 80 randomized cases per seed (varying widths, masses, contact and offsets); 15 analytic controls including support-removal and boundary cases.

LP agrees with the independent exact analytic classification in all 255 cases, no mismatches/unknowns in that correctness corpus (145 feasible, 95 infeasible random, 15 controls); maximum random balance residual 9.77e-14. Connectivity falsely accepted 66 of 95 infeasible random stacks. Negative control: one benign horizontal load (0.32,0.32) at friction coefficient 0.5 has tangential norm .45255, but a four-ray inscribed polygon rejects it and an eight-ray LP accepts it. A conservative cone failure is failure of this approximation, not proof of physical impossibility.

| Preassembled separate ten-block toy stacks | Connectivity median ms | Exact COM median ms | Sparse LP total ms |
|---|---:|---:|---:|
| 50 blocks | 0.0136 | 0.0135 | 9.302 |
| 500 blocks | 0.1760 | 0.1494 | 115.969 |
| 5,000 blocks | 1.7613 | 1.5896 | 1,205.483 (time limit; UNKNOWN) |

20 warm cheap traversals and 3/3/1 bounded LP trials; LP includes assembly and solve. No contact detection or actual engine dynamics. The main ledger's separate slab/stack trials agree in direction. Keep graph connectivity as cheap rejection, use exact COM only for proven eligible stacks; candidate LP diagnostic offline for more complex contact, never use a successful force-only LP as a general sleep proof. Unknown/borderline route to normal dynamics. A real gameplay comparison, deterministic wake invalidation after support/contact/mass changes, and independent kinematic/contact compatibility remain required.

Reproduce (timings vary):
```sh
OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 mathdot/checks/bosun-lifting/static_equilibrium.py
```

### Finite area-light masks — HOLD global adoption

[Mora et al., 2012](https://doi.org/10.1111/j.1467-8659.2011.02089.x), [author paper](https://www.unilim.fr/pages_perso/frederic.mora/pdf/lazyvisibility.pdf), motivates Plücker edge-side expressions. Our independently authored finite-sample pilot is not its analytic noiseless BSP algorithm. [Standalone C++ witness](checks/bosun-lifting/lamp_masks.cpp). For fixed receiver P, light point Q=O+uU+vV, triangle edge direction b=B-A and moment n=A×B, the side expression is Q·(n+b×P)-P·n, linear in (u,v). Evaluate three consistent edge signs and finite segment-plane depth, then OR 64-bit blocker masks; use an independent double Möller–Trumbore finite ray/triangle reference with the same spots, tolerances and early-outs. Preprocess geometry in both timed paths. This is discrete fixed-sample comparison, not actual equal continuous-light error.

Seed 0x5a17b29d, 24 receivers, four synthetic scene classes (box, fence, leaf, overlapping rectangles), triangle counts 10/100/1k/10k, 32/64 regular rectangular lamp samples, three alternating timing repeats. All 110,592 compared visibility bits matched the independent reference; ten explicit overlap, grazing, behind-plane, depth endpoint, winding and degenerate controls added 640 bits (111,232 total) with zero differences. The plane-through-receiver witness is not exhaustive near-parallel proof. Both implementations scalar C++ double, g++ 14.2.0 `-O3 -std=c++20`, one CPU; no BVH/SIMD/GPU. Median-ratio aggregates (sum over eight configurations per type): box 1.512×, fence 0.865×, leaf 1.177×, overlap 1.206×; overall 1.204×. 19/32 cells >5% wins, 6 losses, 7 ties. At 10k triangles/64 samples, just 24 receivers: box 61.25→40.32ms, fence 30.14→34.28ms, leaf 25.40→21.06ms, overlap 45.99→33.20ms. This is clearly not a frame-scale solution by itself. No dense image, motion or GPU proof.

The current main ledger's equal-time accelerated-ray baseline exposes a bigger loss at high triangle count than this unaccelerated scalar baseline. Treat this as a separate finite-sample correctness cross-check, not conflicting evidence or an implementation recommendation. **KEEP BASELINE** globally. A shape-specific or vectorized follow-up needs actual representative triangle shortlist/culling cost, comparable BVH/shader baseline, equal time and memory budget, dense image oracle, temporal stability and physical GPU performance.

Reproduce (timings vary):
```sh
g++ -O3 -std=c++20 mathdot/checks/bosun-lifting/lamp_masks.cpp -o /tmp/mathdot-lamp-witness
/tmp/mathdot-lamp-witness
```

### 3D coupled decorative tree sway — promising visual-only, RESEARCH

Follow-up to the current main ledger's prior planar 40-segment experiment. [Habel et al., 2009](https://www.cg.tuwien.ac.at/research/publications/2009/Habel_09_PGT/Habel_09_PGT-draft.pdf) and [Diener et al., 2009](https://yakari.polytechnique.fr/Django-pub/documents/diener2009rp-1pp.pdf) motivate modal vibration and spatial wind projections; this is an independently built synthetic angle-space model, not a port. [Runnable Python witness](checks/bosun-lifting/sway3d.py). Forty noncoplanar tapered segments, two transverse angular DOFs each, fixed root, ancestor-coupled mass matrix, positive diagonal stiffness calibrated first frequency 0.45 Hz, Rayleigh damping, direction-dependent projected wind. Generalized eigenvectors solve K p = omega² M p with mass normalization; advance each damped scalar mode using exact ZOH at a 60 Hz midpoint-sampled input. A full physical-coordinate matrix-exponential integration at 720 and 1440 Hz is the reference for this same linear model, not a real tree solver. Hierarchical rotation reconstruction is shared and preserves every segment length.

Seed 20261227, two independent 8s held-out wind sequences (rotating gust and crosswind pulse); cheapest comparator is static direction-aware angular response times a gain and global delay fitted ONLY on one separate training waveform, not a best possible procedural or physical baseline. Relative RMS normalized to reference endpoint displacement from rest:

| Representation | rotating gust | crosswind pulse |
|---|---:|---:|
| 4 modes | 2.180% | 3.920% |
| 8 modes | 1.410% | 2.760% |
| 12 modes | 0.983% | 1.574% |
| 20 modes | 0.391% | 0.535% |
| 40 modes | 0.034% | 0.042% |
| Full 80 at 60 Hz | 0.006% | 0.008% |
| Cheap trained static+lag script | 69.962% | 65.86% |

Reference 720/1440 Hz convergence below 0.0005% at reported precision. All measured reconstructed segment lengths preserved within 2.38e-15 relative error; 12-mode worst tip p95 0.93 cm, peak generalized angles ~10.94°/12.41° (small-angle validity caveat). Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, single-thread BLAS. Measured 12/20 mode runtime ~0.015–0.0174 ms/frame including shared FK; cheap script ~0.0114–0.0139ms and high-resolution reference ~0.14–0.15ms including FK; exclude offline precompute and note allocation/batching timing sensitivity. Full-reference and modal models share the mathematical dynamics, with independently evaluated physical-coordinate temporal reference and rest/Jacobian/orthogonality controls; this is not validation against measured real-tree movement.

Run in an isolated output directory (writes results.json and a rendered eight-second synchronized isometric GIF):
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python /path/to/mathdot/checks/bosun-lifting/sway3d.py
```
Requires Python, NumPy, SciPy and Pillow. Output is synthetic joint motion, no native engine or device render. Recommend 12–20 modes as an initial near/mid visual LOD trial on genuine asset skeletons and compare with an existing practical shader. Need measured authoring/calibration, dense forest GPU budget, larger deformation and repeated/foliage-specific motion, continuity at LOD changes and actual visual A/B. Cheap scripted wind remains appropriate at distance; no gameplay/network effect.

**Main ledger coordination:** the public default branch subsequently added an experimental offline [convex power-cell application tool](https://github.com/kasherdata/Mathdot/tree/723e2cacf23fbb95ea5c62434577ce5c65e9820b/mathdot/tools/convex-power-cells) with target-volume and compactness refusal checks. Do not duplicate it. Independent quality/refusal controls can be added as evidence after reviewing the tool's existing coverage. No native engine promotion.

### Independent review of the now-landed offline convex power-cell tool — REVIEW witness, no duplicate implementation

Exact public tool [723e2cac](https://github.com/kasherdata/Mathdot/blob/723e2cacf23fbb95ea5c62434577ce5c65e9820b/mathdot/tools/convex-power-cells/power_cells.py), Git blob 8bf5236dd72bda7c6751e34dbdd85d3fa17fd3d5. Fresh run of the published standalone test script on its pinned NumPy 2.3.5 / SciPy 1.17.0: all 23 rows passed (~5.39s one cloud CPU). New independently authored analytic unit decorative tile split into three slabs, with prescribed fractions .2/.3/.5, varied permutation, translation, scale: all nine cases pass at relative target tolerance 1e-5; max coordinate extrema and volume errors both 7.216e-16 in normalized dimensions. Separate four-cell rectangular grid: 12/12 valid at default .002 (max extent error 3.41e-6, volume error 2.09e-6); all 12 at more aggressive 1e-5 refuse degenerate triangle/float32 geometry, an appropriate documented refusal, not evidence that all solutions are infeasible. Do not loosen the geometric guard.

New [independent standalone probe](checks/bosun-lifting/independent_power_cells_probe.py) reproduces the analytic three-slab cases and CLI controls. Valid input accepted; nonnumeric string, near-duplicate sites, wrong fraction sum, and ultrathin shell all rejected without output. Exact public CLI currently accepts Boolean vertex coordinate, numeric-string site coordinate, and numeric-string fraction, because coercion to float occurs before strict input-domain validation. These are schema-hygiene controls, not a claim of real geometry failure or security exploit. A disposable minimal prototype checks exact int/float JSON numeric types (not bool/string) in array fields immediately after JSON parsing and before solve; all nine analytic cases and eight CLI controls then pass strict test mode, all three malformed numeric-type cases exit 2 with no output. Keep callable programmatic NumPy API behavior independent and review schema compatibility prior to changing CLI.

Run the probe against the **current** offline tool path (this sibling PR may be based on an older commit; no tool fork is included):
```sh
python -B mathdot/checks/bosun-lifting/independent_power_cells_probe.py --tool /path/to/current/Mathdot/mathdot/tools/convex-power-cells/power_cells.py
```
Default mode characterizes current coercion and is a passing witness on the published baseline. Add `--require-strict-numeric-json` only for testing a proposed strict-schema CLI. No private inputs, engine modification or device/GPU claims. Prefer adding the small fixture to the existing application tool tests with maintainer review rather than creating a replacement solver.

## 2026-12-28 UTC — Bounded decorative motion transitions: continuity is not sufficient

The latest [Mathdot ledger at 93de8064](https://github.com/kasherdata/Mathdot/blob/93de80643797d8c76c9ffc449fa958c9b74c676a/mathdot/RESEARCH_LEDGER.md) describes sampled falling-plate path blending and a remaining chaotic velocity jump. This follow-up uses **only synthetic smooth 2D decorative path translations** to isolate transition math. It does not recreate falling-plate aerodynamics, prove realistic leaf motion, or address 3D orientation, collision, sampling/curve interpolation, engine performance or GPU. [Flash and Hogan (1985)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6565116/) motivates jerk and endpoint kinematic continuity; this independently authored toy experiment is not a port.

[Runnable original witness](checks/bosun-lifting/leaf_transition_probe.py): 181 phase candidates ±.45s chosen by position/velocity/acceleration descriptor distance, same selected phase for direct switch, cubic smoothstep blend, quintic smoothstep blend and one-target-plus-quintic-offset method. Quintic offset coefficients in normalized time u for p/v/a matching at start and zero correction at end: c0=Δp, c1=TΔv, c2=.5T²Δa, c3=−10c0−6c1−3c2, c4=15c0+8c1+3c2, c5=−6c0−3c1−c2. Ordinary cubic fixes velocity continuity but can jump in acceleration; both quintic methods give C2 at boundaries. Independent four-point one-sided finite derivatives check analytic endpoint calculations.

NumPy RNG seed 27431, 40 ordinary synthetic clip pairs and 12 adversarial incompatible downward-rate pairs, .15/.30/.60s, 624 method-duration cases ×513 samples. Direct phase-matched velocity jump up to 1.4003 ordinary /4.985 high-mismatch. Cubic ordinary acceleration jump up to134.55 at .15s. C2 max independent measured velocity jump ≤6.37e-10, acceleration ≤2.04e-4; both eliminate analytic jumps but can generate large interior jerk or path distortion. Quintic crossfade stays within the same-time source/target segment; offset correction can overshoot, .07339 observed at .60s.

Illustrative numerical refusal envelope (NOT perceptual/physical thresholds): initial velocity mismatch≤1.5; segment overshoot≤.04; nearest-path distance≤.20; speed ratio≤1.35; jerk≤max(80,4×source/target reference peak); exact C2. No .15/.30s candidate accepted. At .60s, 17/40 ordinary pairs accepted (11 offset and 6 crossfade, choose lower peak jerk when both qualify), 23 refused, all 12 high-mismatch refused. Selected max deviation .11682, overshoot .03898, speed ratio 1.3166, interior peak jerk75.78. No visual-preference inference. Full vectorized CPU analysis ~1.085s with 5.8ms total phase setup; not a renderer/frame benchmark. The one-target correction avoids evaluating both clips during transition, but adds polynomial and setup/selection.

**KEEP BASELINE globally;** if evaluating a visual-only prototype, permit long, bounded C2 only when a measured transition satisfies application-specific visual limits; stay on the existing clip when refusal conditions trigger, never snap just to meet a timer. Need actual authored sampled paths, 3D rotation, visual A/B and runtime cost before adoption. No engine source changes.

```sh
python -B mathdot/checks/bosun-lifting/leaf_transition_probe.py --verbose
```


## 2026-12-28 — Hierarchy-aware shared-pose key selection (offline visual authoring)

**RESEARCH / KEEP BASELINE:** [Runnable synthetic witness](checks/bosun-lifting/pose_keys.py). Original standalone Python; no private assets. A 19-joint hierarchy, three motion families × four held-out seeds, 121 sampled 60 Hz frames over 2 s, evaluated on independent 240 Hz analytic motion (481 frames, 360 between source samples). Equal pose-stream budgets and float32 key round-trip: 12 keys = 3,816 B vs 38,478 B full sampled poses, excluding metadata/codec overhead. Hierarchy-aware maximum positional error uses joint origins and virtual axis probes, not actual blended skin vertices. At 12 keys, median of clip worst positional errors was 107.12 mm uniform / 164.22 mm local-angle greedy / 70.79 mm hierarchy greedy; median tip-p95 40.73 / 78.39 / 26.80 mm. At 20 keys, worst-error median 56.41 / 43.16 / 24.71 mm. Hierarchy won 12/12 vs uniform at every budget, but only 10/12 and 9/12 vs local-angle at 12 and 20 keys; one 20-key steady clip regressed 15.45%. Offline encode median 7.94–14.89 ms hierarchy vs 2.02–3.66 ms angular; common batched Python playback ~9–10 µs per evaluated frame, not native engine throughput. Small sampled minimax DP agrees with independent brute-force controls; greedy up to 18% worse. Adversarial sub-frame motion is missed even with all source keys, 110.84 mm max displacement, illustrating sampling limits and deceptive pooled angle p95. Real precise hand/foot/contact animation requires absolute positional/orientation/velocity/skin and root/contact tolerances, comparison with existing codec at equal total bytes and dense-key fallback; no default or runtime/replay adoption. Sources: [Roberts et al., 2019](https://www.sciopen.com/article/10.1007/s41095-019-0138-z); [Frechette animation compression accuracy](https://nfrechette.github.io/2016/11/01/anim_compression_accuracy/); [ACL raw track guidance](https://nfrechette.github.io/acl/develop/creating_a_raw_track_list/). Reproduce with `OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 pose_keys.py` from a writable scratch directory; Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0. Source SHA-256 ca50aadef50f47c5b2178edfc5f067cd112aa40efcc22098391b201c799de3de.

## 2026-12-28 — Polyhedral volume and inertia conditioning before coordinate conversion

**RESEARCH / offline asset-validation candidate.** [Synthetic primary witness](checks/bosun-lifting/poly_mass.py), [rotated negative supplement](checks/bosun-lifting/non_dyadic_controls.py). Inspired by [Mirtich 1996](https://people.eecs.berkeley.edu/~jfc/mirtich/massProps.html), DOI 10.1080/10867651.1996.10487458; independent signed-tetrahedron sums, not a reproduction of his implementation. Independent analytic non-overlapping voxel-cell oracle (affine covariance and parallel-axis aggregation) across 240 geometries × six storage/arithmetic routes (1,440 evaluations). Gates: positive finite volume and inertia, no degenerate triangles, relative volume ≤1e-4, centroid error ≤1e-3 voxel sizes, inertia Frobenius relative ≤1e-3. Local float32 before world translation and recentered represented float64 passed all 240 dyadic cases. Direct world float64 passed 77/240; direct world32 49/240; recentering already-quantized world32 80/240 in either arithmetic precision. Quantization caused degenerate triangles in 15/48 at 1e6 and every case ≥1e9; no later recentering recovers lost bits. Harder non-dyadic rotation supplement (36 ×3 =108 evaluations): local32 36/36, origin64 0/36, centered64 34/36, two extreme 1e12 failures (max relative volume .0002556). Closed oriented edges reject open/flipped/duplicate faces, but coincident closed shells pass the edge count and double union volume; validate intersection/overlap and consistent positive signed volume independently, not abs-volume fixes. At 14,700 triangles 5.763 ms centered vs 5.590 ms direct and 4.251 ms edge preflight, Python/NumPy single-thread, not runtime engine speed. Recommend calculating import-time mass properties in original local mesh coordinates (keep transform split), check topology/overlap and precision before conversion; do not change engine defaults without actual asset comparator. Run `OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 poly_mass.py` and then same flags `python3 non_dyadic_controls.py` in writable scratch with Python 3.12.16/NumPy 2.3.5. SHA-256: primary e7ffe605bde9468a8f20862792234693b4c7c98e427db562f00958b4c6a44561; supplement 0155f4b0351a6f4afecd3781a6836bf4ff6887d4be826bae81bff0cb94b290b6.


## 2026-12-28 — Independent adaptive periodic material footprint cross-check

**RESEARCH / KEEP BASELINE.** Follow-up to Mathdot's [authored phase-footprint study](https://github.com/kasherdata/Mathdot/blob/219a7b63f574e3fd7203ca632130180592e53714/mathdot/research/frontier-phase-footprint/README.md), independently implemented synthetic [witness](checks/bosun-lifting/adaptive_phase_footprint.js). Analytic local affine-phase integration with ideal absolute error bound B/n², B=(|a|+|d|)/24+|b|/16 for unit pixel, quadratic curvature coefficients a,b,d, dyadic subdivision n chosen before evaluation for target bound .02. Two fixed distinct seeds 0x08afe2c1 and 0x0b74d551, 100 samples per curvature group 0/.8/4/16/48, 1,000 total. Independently implemented 8-point tensor-product composite Gauss-Legendre reference at 8 and 12 subdivisions; max reference disagreement 1.93e-6, so this is a numerical corroboration, not an exact interval proof. Zero observed violations at 1e-9 comparison tolerance; repeat produced byte-identical numeric JSON in hosted V8.

Held-out mean analytic cell counts 1 / 6.01 / 34.96 / 150.4 / 304; adaptive RMS 5.16e-11 / .000284 / .000096 / .000133 / .000127. Equal-center midpoint RMS .714 / .355 / .115 / .0821 / .0366. Fixed 16 analytic cells at high curvature (48) RMS .003125, but not uniformly certified. Although analytic affine phase is an attractive specialist, the sufficient adaptive bound is often extremely conservative. Many high-curvature cases require hundreds of sinc/gradient evaluations, and equal sample count is not equal cost. Do not replace arbitrary textured materials or default GPU filtering. Test actual shader performance and temporal image quality with a cap/refusal path, and use explicit authored affine/low-curvature certification rather than guessing from samples. No GPU, native engine, production or novel theorem claim. Reproduce with `node mathdot/checks/bosun-lifting/adaptive_phase_footprint.js`; exact same standalone JS body already executed twice in hosted V8, not a native Node benchmark.


## 2026-12-28 — Capped phase estimator precision and transition stress

**RESEARCH / KEEP DEFAULTS.** Public source [9e8ed0bad](https://github.com/kasherdata/Mathdot/commit/9e8ed0bad6ef5ba01c78d9f5e9098bf3491dee9e) now supplies a matched native headless capped affine/residual-corrected fixture (189/189, no real GPU). [Independent CPU witness](checks/bosun-lifting/capped_phase_precision.js): fixed 12 parameter combinations × 80 × 45 coefficient grid = 43,200 estimates; modeled separately rounded float32 arithmetic vs binary64, same ideal inputs rounded on entry (not shader UV/time/coordinate generation). Rounded JS sin/cos are not hardware intrinsics. See [NVIDIA IEEE 754 caveats](https://docs.nvidia.com/cuda/floating-point/index.html). Both runs byte-identical. All 43,200 estimator choices agree; accepted 28,521, refused 14,679; max numeric delta 4.972e-5, RMS 4.593e-6. Direct sinc second-derivative near .1 switch differs up to 1.827e-5. This does not certify device floats.

Seed 0x1415cafe: 160 constructed curvature-boundary attempts, 107 actual selection switches at +/-1e-6 relative curvature, 81 accepted-to-accepted, 26 involve fallback. Independent 4-point product Gaussian integration with 24 vs 32 subcells per axis agrees within 3.787e-9. Accepted values tested max error .009707, no observed .02 violations. Dynamic estimator changes can nonetheless jump: accepted-to-accepted max .008985 versus reference delta at most 2.792e-7; worst overall .019200 crosses corrected n=4 to refused fixed-16 affine, true reference changes ~7.10e-8. Refusal therefore remains important, and per-frame tolerance is not a temporal stability certificate. The current fixture's animation shifts phase, not the selected curvature method, so this is a stress for future dynamic materials, not an accusation of current animation flicker. A safe next experiment is bounded overlap/blend only where both estimators satisfy the ideal bound; a convex combination preserves that bound, but adds cost. Keep fixed-16 baseline and refusal flag otherwise. Validate native GPU floats, temporal sequences and actual GPU time on an authored moving-material workload. Never promote from this CPU witness alone.


## 2026-12-28 — Exact uncertainty interval for quantized UV orientation

**RESEARCH / offline import QA only.** [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) requires consistent tangent handedness for a defined triangle basis and recommends MikkTSpace for generated tangents; [meshoptimizer tangent API](https://github.com/zeux/meshoptimizer/blob/master/src/meshoptimizer.h) explicitly documents zero tangents for degenerate-only vertices. New 2026-12 Bevy [zero xyz tangent guard](https://github.com/bevyengine/bevy/pull/27127) is a useful consumer-side fixture, not evidence of a Mathdot bug. [Standalone JavaScript test](checks/bosun-lifting/uv_quantization_orientation.js), seed 0xf27ac128. This witness only applies when the source quantizer is nearest normalized unsigned 16-bit on each UV component with no additional UV transforms. Input uncertainty conservatively includes ties; doubled integer code units make each preimage interval [max(0,2q-1),min(131070,2q+1)] exact. No claim for half floats or arbitrary mesh quantization.

The UV triangle determinant is multiaffine in the six coordinate variables, so extrema over this box lie at corners. Instead of all 64, enumerate the 8 x-coordinate endpoint choices. For each x triple the determinant is linear in y: D=(x2-x1)y0+(x0-x2)y1+(x1-x0)y2. Pick each y endpoint based on its coefficient sign, obtaining the exact min and max, with small bounded integer products/sums. A positive lower or negative upper bound certifies the same UV orientation for every original value in the grid preimage. Otherwise label UNCERTAIN rather than reject: authoring QA, not an assertion the original triangle is invalid. UV sign alone does not certify 3D normals, tangent direction, tangent continuity, or mip/normal map appearance. A cheap conservative absolute error bound on center determinant permits a hybrid fast path, with 8-corner exact fallback only when necessary.

Actual hosted JS: 7,200 fixtures (1,200 each uniform, thin, tiny, boundary, mirrored, collinear); 86,400 continuous interior samples, zero range escapes; all 7,200 exact 64-corner oracle intervals match, all 7,200 mirrored range checks match (also two repeat deterministic results). Exact 3,224 signs certified versus cheap sufficient bound 2,716, recovering 508; 2,173 nonzero rounded-point signs are uncertified, of which 1,695 admit the opposite sign within the uncertainty box. These are deliberately adversarial distributions, not a prevalence estimate. Hybrid has zero oracle classification differences. Mixed 108,000 triangle classifications per sample, nine timed samples after two warmups; optimized direct 64-corner median 882 ms (858–928), exact eight-corner 176 ms (165–188), hybrid 155 ms (147–164), same checksum 1320. Hosted JS wall times are illustrative only; exact reference preprocessing is identical, native import/GPU throughput unmeasured. Uniform triangles all certified by cheap path; collinear fixtures none as expected. Positive known-answer triangle q=[7692,36626,6745,38580,6743,38578] has interval [11600,34824] in doubled-code determinant units; cheap [-8,46424] cannot certify it.

KEEP existing geometry/tangent generator. Candidate for opt-in offline quantized mesh import QA: compare source and post-quantized topology and tangent handedness, demonstrate actual TBN and rendered normal-map continuity (including mirrored UV and seams), record material/LOD groups and uncertainty versus actual changed sign; then decide whether to retain more source precision or rebuild with existing vetted tangent generator. No automatic correction, no arbitrary UV addressing assumption, no runtime/GPU speed or visual claim. Native tool owner may assess later without touching protected release candidate.


## 2026-12-28 — Independent GGX integration convergence audit (offline reference)

Mathdot's actual Vulkan GGX pilot at `ec025e348e35968233846a5f46aa867234f1ca41` compared 2,048 identical finite Hammersley samples on CPU FP64 and GPU FP32; its maximum error was 1.954e-6 and its warm timed operation was meaningfully faster for that batch. Those are useful finite-sample implementation results, not convergence to the underlying integral. We independently audited the raw split-sum A/B coefficients with classical height-correlated Smith GGX and Schlick Fresnel; no new BRDF or proof of physical fidelity. Background: [Heitz, Sampling the GGX Distribution of Visible Normals, JCGT 2018](https://jcgt.org/published/0007/04/01/).

[Runnable original JS witness](research/bosun-mathlab/ggx_convergence_witness.mjs) computes NDF-CDF-domain Gauss-Legendre integration, splitting at the analytic all/partial/no valid reflected-hemisphere angular cutoffs and geometrically spaced near-endpoint intervals. A second oracle integrates in outgoing-light solid angle directly (separate measure/Jacobian). Tested 36 selected original 32×32 texel-centre pairs plus 24 stress pairs; 24-,48-,96-point rule and Hammersley 2,048/8,192/32,768 samples. Two exact hosted reruns match. 48→96 rules max coefficient change 1.30e-9 in all 60; independent outgoing-domain 48→96 max 4.62e-8 and final two measures agreed to 4.29e-11 on 15 moderate roughness/view cases. This is numerical convergence evidence, not certified analytical error bounds. 2,048 Hammersley median max coefficient error 0.000271 (60), maximum 0.017019; 11/60 exceeded .01 and 24/60 exceeded .001 in this deliberately stressed corpus. Original grid subset max .016967; 4/36 >.01. Worst errors at 8,192 and 32,768 were .008304 and .004192. Sample A+B max 1.007661 in stress vs quadrature .99999999; grid subset overshoot 1.000088 (consistent with pilot's slight overshoot). Do not clip or present this as real scene error or universal distribution. No GPU run or speed claim.

**Recommendation:** retain the existing finite equality test for GPU/CPU, supplement it with independent adaptive/converged offline quadrature fixtures focused on grazing angles and roughness endpoints, then choose bake quality/error budgets and sampling rules. Visible-normal sampling is another suitable independent prototype. Compare actual end-to-end compute and quantized output against same high-quality reference before changing any asset or shader default. KEEP current GPU runtime and standard artifact format.
