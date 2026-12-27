# Mathdot research ledger — living notes

Last updated: 2026-12-27 UTC. Audience: Mathdot contributors, including independent research and implementation agents. This is a shared record of what we have investigated, what is implementable, why, and which evidence supports each decision. Append new dated entries or update the current status and preserve the previous conclusion. Do not treat a numerical prototype as a native-engine or GPU validation.

See [SOURCES.md](SOURCES.md) for existing numbered engine changes and [HANDOVER.md](HANDOVER.md) for build/test instructions. Stable code baseline of this entry: [89525fc](https://github.com/kasherdata/Mathdot/commit/89525fc39150aec3bd2a55d16a9c2389a6f561fb). A docs-only ledger commit does not alter the binary.

## Status and rules of engagement

| Status | Meaning |
|---|---|
| STABLE | Merged into `mathdot-4.8` after native gates; check opt-in/default semantics. |
| REVIEW | Source branch exists; no stable merge until the listed gates pass. |
| RESEARCH | Numerical/analytic evidence, not engine-ready; do not implement indiscriminately. |
| HOLD/REJECT | Constraints, correctness failures, or no realistic workload justify a change yet. |

Do not enable experimental rendering options by default. F82 metal Fresnel remains opt-in/off by default. Brief 137 (alternative smoother sun shadows) is **HOLD**: physical-GPU results were worse in some conditions; do not implement pending a corrected design and explicit review. Other renderer-only ideas require actual device fidelity/performance tests. Report negative results, exact versions and whether numbers come from standalone, native or GPU runs.

## 2026-12-27 — Stable integration snapshot

- [Round 20 integration](https://github.com/kasherdata/Mathdot/commit/70c948f57f0591d9a4a06809628264e45ca2682e), with [documentation follow-up](https://github.com/kasherdata/Mathdot/commit/0105d5470ce3f6a4f83bcd70dd94c2f329027cdf): default roughness texture importer correctness fix (all 11 synthetic flat-normal mismatched-size cases retained expected channel value, versus first-row/column artifacts on control); signed weighted periodic morphology, exact distinct k-nearest labelled graph search, sparse portal route oracle are opt-in. Full selected native suite 1,629/1,629 cases, 1,722,438 assertions. Standalone weighted morphology and graph-oracle comparisons passed. A paired actual application transition/save/Continue smoke passed. The graph speedup is workload-specific; do not infer global engine gains.
- [Round 21 NPOT color mip coverage](https://github.com/kasherdata/Mathdot/commit/89525fc39150aec3bd2a55d16a9c2389a6f561fb): **STABLE, opt-in** `exact_npot=false` fifth argument preserves legacy default and existing method compatibility hashes. Integrate each destination texel's entire source footprint, including odd last row/column, in linear-light premultiplied color and average coverage; fully transparent footprint falls back to straight color. Color texture path only; no silent normal/roughness/alpha-cutout behavior change. Actual control/candidate imports, 1,632 native cases and 1,723,219 assertions, and matched real application transition/Continue passed. Do not treat CPU correctness as GPU parity.
- Existing independent additions and limitations remain documented in [SOURCES.md](SOURCES.md), including Hodge matchup decomposition, scent search, linear regex, groom, and F82. Earlier crowd neighbor-list and timing-wheel experiments were held: density-dependent regressions / changed neighbor tie or expiry ordering outweigh isolated wins. Prefer correctness and measured workloads over algorithmic novelty.

## 2026-12-27 — Faster exact transparent texture-edge fill

**REVIEW**: [review/alpha-edge-bounded](https://github.com/kasherdata/Mathdot/tree/review/alpha-edge-bounded), exact candidate [a1ca5326](https://github.com/kasherdata/Mathdot/commit/a1ca5326e1b0a0acdee4604257aa900d1dbea238), parent 89525fc. Native build/validation pending.

**Source gap:** `Image::fix_alpha_edges` scans a 9×9 box for each RGBA8 pixel with alpha below 20, to copy RGB from the minimum squared-distance donor with alpha at least 20. Do not substitute an unbounded Euclidean distance transform: the operation has square radius 4, deterministic row-major ties, unchanged recipient alpha, and existing conversion/mip behavior.

**Inspiration:** A. Meijster, J. B. T. M. Roerdink and W. H. Hesselink, [A General Algorithm for Computing Distance Transforms in Linear Time (2000)](https://research.rug.nl/en/publications/a-general-algorithm-for-computing-distance-transforms-in-linear-t/). Our bounded-box separable adaptation is not the paper's global transform.

**Construction/proof idea:** For each eligible row, the nearest eligible donor within column distance four minimizes horizontal squared distance for a fixed vertical offset. Among up to nine such candidates, select the minimum of horizontal distance squared plus vertical distance squared; preserve row-major ties, including leftmost donor within a row. No omitted donor can improve its row minimum. Donor qualification depends only on alpha, and qualified donors' RGB never changes, so in-place recipient RGB writes cannot change future eligible donor colors. A ring of at most nine rows suffices; small/thin and sparse cases use direct fallback.

**Standalone evidence:** Actual proposed C++ helper versus an independent copy/snapshot oracle: 6,000 randomized images, 4,096 exhaustive small masks, 484 radius/threshold/mip-tail cases, 3,705,555 base pixels; zero differing output bytes. 2048² standalone CPU median examples (milliseconds, baseline → candidate): opaque 6.71→2.32; one transparent 6.68→4.22; 10% holes 36→23; 50% 265.97→76.46; block atlas 148.58→15.92; circle sprite 188.2→17.3; all transparent 275→19.73. Counterexamples: 4% mixed 19.39→19.80; thin 16384×17 sparse ~0.18→0.27. These are isolated timings, not import or whole-engine speedups.

**Release gates:** actual Image API control/candidate byte identity including non-RGBA conversion, threshold 19/20, ties/corners, empty/small and mip data; actual lossless/uncompressed native importer CTEX payload parity with fix_alpha_border on/off and mip variants; representative native timing medians/p95 including sparse/thin; full test suite; actual application smoke. Do not alter default appearance.

## 2026-12-27 — Solar-spectroscopy numerics for froxel fog

**RESEARCH, not implemented.** Relevant papers:
- J. de la Cruz Rodríguez and N. Piskunov (2013), [DELO-Bézier Formal Solutions of the Polarized Radiative Transfer Equation](https://doi.org/10.1088/0004-637X/764/1/33), [preprint](https://arxiv.org/abs/1212.2737).
- G. Janett et al. (2017), [Formal Solutions for Polarized Radiative Transfer. I. The DELO Family](https://arxiv.org/abs/1709.01274), DOI [10.3847/1538-4357/aa671d](https://doi.org/10.3847/1538-4357/aa671d).
These are polarized stellar radiative-transfer solvers, not game engine papers. Small optical-depth stability principles inspire our scalar specialization.

**Source gap:** `servers/rendering/renderer_rd/shaders/volumetric_fog_process.glsl` (89525fc integration step). With scalar extinction `rho`, path length `d`, source radiance `j`, and optical depth `tau=d*rho`, the current per-channel source difference `j-j*exp(-tau)` can cancel to zero before division by `max(rho,1e-5)`. This is separate from transmittance storage and sampling. Preserve existing density floor and cutout semantics in a compatibility candidate.

**Derivation:** For nonnegative tau, define phi(tau) = (1-exp(-tau))/tau, with phi(0)=1. For tau ≤ 1/8, use Horner evaluation of

```
P5(t) = 1 - t/2 + t*t/6 - t^3/24 + t^4/120 - t^5/720
den = max(rho, 1e-5)
T = exp(-tau)
w = (tau <= 0.125)
    ? (d * (rho / den)) * P5(tau)
    : (1 - T) / den
source_increment = j * w * prior_transmittance
```

Here the degree-five truncation remainder is bounded by (1/8)^6/7! (<8e-10 absolute) via the alternating series. Evaluate the polynomial using multiplication/Horner; t^n above denotes powers, not a language's XOR operator. With rho=0 the existing compatibility weight is exactly zero and T=1, including negative-volume cutout behavior. Below the floor the rho/den factor preserves the existing intended attenuation. This is a numerically stable rewrite of the same expression, not higher-order interpolation of the volume or an excuse to change its physics. The optical depth and scalar positive density are in the shader's actual clamped domain.

**Independent CPU model, not GPU measurements:** 250,000 cases with fp16-quantized inputs, FP32 arithmetic (including an optimistic fused-multiply-add control), high dynamic range, zero and below-floor tests. Legacy 47,909 false-zero results versus double expm1 oracle; candidate zero, worst relative error 9.29e-7 before storage, p99 2.26e-7. 500 exact zero-density cutouts identical, and 45,618 positive below-floor cases improved without changing floor. Half-storage p99 exactly matched rounded reference; occasional subnormal rounding boundary differs by one half ULP. Example 64m depth/64 slices, spread 2, rho=.0001, source=1: first integrated value in half 0.0041733 vs 0.00390625 reference (~6.84% legacy relative error); candidate pre-storage relative error ~1.95e-7. 128 slices yielded ~39% control relative error on first slice; candidate ~4.88e-8 pre-storage; final far integrated half output was unchanged. Keep that limited visual impact in mind. No GPU timings or broad image-fidelity claim.

**Gates:** real GPU backend/platform precision, FTZ/approximate exp and actual shader compiler behavior; representative fog scenes including dense, thin, HDR, signed accumulation where applicable, negative volumes, temporal reprojection, half target storage and performance. Use a reference with existing clamps preserved. No general default change until validation.

**Transfer:** the scalar integral can occur in other engines' participating-media integrators. Inspect authorized current shader source before proposing any patch; do not assume another renderer shares the bug. A source search for (1-exp(-extinction*step))/extinction or equivalent source subtraction, plus a double expm1 oracle, is enough to establish the numerical question without installing the whole engine.

### Separate fog geometry research: actual segment length

A separate physical issue, not part of the small-tau compatibility rewrite: use the centerline Euclidean length of a froxel ray segment rather than axial |delta-view-Z| when the grid mapping uses perspective rays. In the linear camera-plane interpolation case the scale factor is sqrt(1+||u*(far_half-near_half)/fog_end||^2), constant per XY column; verify projection conventions. Orthographic identity. In a homogeneous medium at FOV75°, 16:9, corner, axial depth10, extinction .05: axial length10 versus actual centerline 18.3576 gives T=.60653 vs .39937. Analytic agreement across 24 modeled configurations, no native/GPU test. **RESEARCH only, potentially changes appearance; keep separate and opt-in if ever evaluated.** Check engine mapping and actual shader's segment definition rather than blindly applying correction.

## Other cross-discipline leads

- **HOLD:** [Antipodal generalized winding number, Martens et al. (2026)](https://arxiv.org/abs/2605.01536) ([library](https://github.com/MartensCedric/antipodal)). Mathdot/Godot bundled Embree lacks required user geometry configuration. Independent sign-coupled near-edge predicate and whole-cell margin experiments suggest dependency-free conservative classification may be viable, but exact outward-rounded intervals and triangle-box boundary tests remain requirements. Avoid global Embree option changes or accidental classification of ambiguous geometry.
- **HOLD / content-authoring only:** [Reconstructing Van Gogh's palette (2018)](https://www.nature.com/articles/s40494-018-0181-6). A measured-pigment Kubelka–Munk calibration experiment using pure and tint data and 16 held-out recipes on two substrates dropped mean spectral RMSE .262837→.063107 and mean DeltaE76 38.77→5.41 versus naive mixing. This does not make RGB shaders physically spectral or establish a game workload. Possible optional pigment recipe LUT when real authoring need exists. No renderer default changes.
- **HOLD:** sparse continuous-time Markov uniformization toy model passed tolerance checks, but no demonstrated game workload. Weighted-morphology fixed-point quantization bounds were checked via exact rational arithmetic; no Lean proof is claimed. Continue exploring formal verification when actual proof artifacts and toolchains are available.

## 2026-12-27 — Cross-engine generalizations of stable optical-depth arithmetic

**RESEARCH only.** Source audit while researching other graphics engines confirmed a numerically equivalent source-subtraction integrator. The engine already uses actual Euclidean froxel step length, so the separate Godot slanted-ray proposal does not apply. An independent CPU model respecting centimeter units, existing extinction floor, fade, pre-exposure and half-float storage found 14,150 false-zero legacy values in 200,000 randomized cases (195,426 nonzero oracle cases), zero with the compatibility phi rewrite, worst relative error 3.52e-7 before target storage. A realistic very thin fog first slice went from 1.90% error to 0.12% after half-float rounding. Ordinary fog and far cumulative output were frequently identical. No external implementation code distributed here; no shader build, engine runtime or GPU validation. Do not substitute these measurements for actual rendered tests.

Two independent generalizations are also useful to other participating-media calculations:

**Combination of coverage rather than extinction.** Let a,b be finite nonnegative optical depths, define c(x)=1-e^(-x), evaluated as x*P5(x) for x<=1/8 and 1-exp(-x) otherwise. If the authored composition means product of the two coverage factors, the equivalent optical depth is D=-log(1-c(a)c(b)); do not replace it by a+b (different physical/artistic model). For p=c(a)c(b)<=1/8, evaluate D=p*(1+p/2+...+p^7/8). The omitted sum is at most p^9/[9(1-p)] <9.47e-10 absolute, and either/both zero inputs produce zero exactly. For p>1/8, avoid losing the difference near saturation: m=min(a,b), M=max(a,b), D=m-log(1+exp(-(M-m))*c(m)). This follows by factoring exp(-m) from exp(-a)+exp(-b)-exp(-(a+b)). Both very large depths yield approximately m-log(2), not infinity. Preserve any existing unit conversion, cap, fade/soft-start and order of authored scale factors; evaluate final coverage c(scale*D) after scaling where the original model does so. Domain: finite nonnegative depths. Independent 150,000-case CPU experiment with component depths 1e-10..1000 incl zeros: two naive equivalent legacy formulations respectively 76,665/76,400 false zeroes, 838/2,738 uncapped nonfinite values; stable formulation zero false zero/nonfinite, worst relative 4.84e-7. Existing caps may already suppress infinities, but not thin-volume cancellation. No claim of a one-size-fits-all replacement or native rendering improvement.

**Analytic exponential height integral.** Let A denote the existing clamped log-density offset, B the signed change in that offset along the segment, H the extinction multiplier, L the segment length. The analytic integral is H*L*exp(-A)*phi(B), phi(B)=(1-exp(-B))/B with continuous limit 1. For |B|<=1/8 the same signed P5 polynomial has remainder <= exp(1/8)*(1/8)^6/7! (~8.58e-10); use multiplication/Horner and preserve both signs, existing clamp, ray safety and all other semantics. Keep existing large-|B| path until endpoint-overflow behavior separately tested. 100,000 signed small-B CPU cases: old 21,401 false zeros, worst relative 538%; stable form none, worst 2.22e-7. These are cancellation tests, not a general shading model or proof of scene-level quality. To release, verify actual compiled shader variants including underflow/flush-to-zero, both zero and saturated coverage, unit and fade correctness, realistic depth/height distribution, temporal behavior and GPU performance.

## 2026-12-27 — Coordination with the Bosun MathLab companion

[Draft PR #2: Bosun MathLab independent research ledger](https://github.com/kasherdata/Mathdot/pull/2), head 66d4deb069efe7ae0553dffa1954a65ac0e4bbf1, is a separate documentation-only companion. Read it alongside this ledger. As of this reading it has three distinct threads:

- Periodic squared mask distances: [draft PR #1](https://github.com/kasherdata/Mathdot/pull/1) supplied an independent integer-envelope implementation and standalone witnesses. The current STABLE 89525fc tree already exposes the same `MathdotTexture.distance_squared(mask,width,height,wrap_x,wrap_y)` public API with empty-mask -1, domain limits and periodic pixel-center semantics. Its current header differs from the old PR's file. Do not merge a duplicate/racing implementation; use the independently derived witness and edge cases as cross-checks against current stable behavior and broader signed weighted morphology. Do not confuse this global transform with the small bounded alpha-edge donor kernel above. Status of the old PR is still draft; this note does not close or merge it.
- Monotone rational-quadratic time mapping: independent source links [Gregory & Delbourgo (1982)](https://doi.org/10.1093/imanum/2.2.123) and [Durkan et al. (2019)](https://arxiv.org/abs/1906.04032). Interesting optional explicit inverse-time API, not a replacement for artistic Curve. The companion's binary64 round-trip grid and extreme-slope failure are useful conditioning evidence. HOLD implementation until actual repeated inverse-query workload, accepted slope/range bounds and float32 storage/oracle comparisons versus linear/safeguarded monotone cubic.
- Alpha coverage and topology: independent [Kong & Rosenfeld (1989)](https://doi.org/10.1016/0734-189X(89)90147-3) topology counterexample distinguishes equal foreground coverage from hole connectivity. This complements the stable opt-in NPOT footprint coverage and bounded alpha-edge RGB donor work; neither asserts or promises preservation of subpixel holes at arbitrary mip depth. HOLD topology-preserving runtime changes; optional offline audit only when actual compressed/rendered cutout workload reveals a meaningful issue.

These are read-only cross-references to the companion's work. Preserve separate contributions and decision statuses; run independent tests before changing production code.

## Incoming contributions

For every substantive result, add date, exact source/branch/commit, paper DOI or authoritative link, derivation/algorithm (and how it differs from the cited source), realistic workload, baseline, error/counterexamples, test count and status/gates. Separate private application samples from public evidence; use reproducible synthetic data. Record explicit changes of status, including rejected prototypes. Coordinate engine builds and tests rather than duplicating them. 
