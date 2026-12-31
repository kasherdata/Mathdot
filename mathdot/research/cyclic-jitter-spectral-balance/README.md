# Cyclic weighted-EMA jitter balance — HOLD general change

Board 0609fff9/f76a70a3, main bf41ec6f verified before work. No renderer changes, PC/GPU work or shared/claimed paths. Original CPU source and raw receipts.

## Actual native source and relation to previous study
[renderer_scene_cull.cpp](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/servers/rendering/renderer_scene_cull.cpp), blob 1b887997: lines54–62 Halton radical inverse, returns centered NDC offset; 2717–2730 cache Halton(2,3) from **index zero**, phase frame modulo. Pixel jitter is radical inverse minus .5 (projection NDC half conversion). [renderer_viewport.cpp](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/servers/rendering/renderer_viewport.cpp), 088edc83 lines279–290 selects16 for native TAA, scale-dependent temporal upsampling sequence length. Only 16-phase TAA examined. [scene_forward_clustered.glsl](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl), 5eaa1e84 lines3372–3378 subtracts current/previous jitter to calculate motion. [taa_resolve.glsl](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/servers/rendering/renderer_rd/shaders/effects/taa_resolve.glsl), 0e87154f lines177–228 Catmull–Rom nine physical taps, 263–291 motion-dependent RGB variance, 314–370 velocity and history resolve with1/16 blend, componentwise Reinhard, luma factor. We do not alter any of these.

Prior [phase-conditioned temporal AA](https://github.com/kasherdata/Mathdot/blob/review/phase-conditioned-temporal-aa/mathdot/research/phase-conditioned-temporal-aa/README.md) optimized **order of existing Halton points** against resonant Doppler peaks and tested prime chirp17, HOLD general. New work optimizes **placement and order of centered Latin points** for actual cyclic exponential weighted frequency response, audited independently across scene-shaped RGB samples, including exact prior order comparator. No need to duplicate that previous chirp theorem. Prior native ordering changes can improve narrow Doppler peaks but not uniform velocities (Parseval). Public primary references: [Yang et al. TAA survey](https://www.leiy.cc/publications/TAA/TemporalAA.pdf), [Christensen et al. progressive multi-jittered sequences](https://research.pixar.com/docs/2018.Others.CKK.pdf), [Wolfe et al. spatiotemporal blue noise](https://research.nvidia.com/publication/2022-07_spatiotemporal-blue-noise-masks). Pixel-wise spatiotemporal masks are not identical to global camera jitter; no claim for FSR4 or vendor model.

## Math: exact cyclic steady-state spectral objective
For one spatial harmonic k in cycles/pixel, periodic jitter p_j, z_j=exp(2π i k·p_j). Periodic Fourier coefficients Z_l=DFT(z)_l/N. Linear EMA with current weight α has response H_l=α/[1−(1−α)exp(−2πi l/N)]. If the ideally reconstructed box target is B=sinc(k_x)sinc(k_y), cyclic mean squared complex response error is exactly |H_0 Z_0−B|² + Σ_{l≠0}|H_l Z_l|² by Parseval. For per-frame residual phase d, use H(l/N+d), target still current phase; exact for that single harmonic with prescribed residual drift. This criterion concerns ideal linear EMA, not clipping/translucency/BRDF, sampled synthetic distribution of frequencies only. Finite 4/8-sample rolling uniform prefix loss included as a heuristic for short history. 
Native point set starts at (-.5,-.5); per-cycle mean (-.03125,-.0740741) pixels. For an affine scalar field with gradient g, ideal uniform full-cycle mean bias exactly g·mean(p). In a linear fixed EMA steady state average over phases same mean. Actual adaptive TAA nonlinear clipping may violate affine mean result, short histories depend on start phase. Optimized and rank-centered Sobol have exact zero sample mean. No universal spectral dominance possible; a frequency chosen after optimization can favor a different sequence.

Training fixed 96 random angles spanning eight continuous frequencies, small residual drift d =0,±.025 cycles/frame, α={1/16,1/4,1/2}; separate 512 angular samples on same radii for holdout. Anneal 4×4000 proposals swapping point coordinate ranks/order, preserving all16 centered x/y bins. **Does not enforce 4×4 occupancy:** optimized has two empty cells, native three, rank-centered scrambled Sobol has none. This helps explain why a lower spectral loss does not imply lower scene error. Source and frozen table archived before image tests.

| fixed sequence | train loss | spectral holdout |
|---|---:|---:|
| native Halton0 | .129342 | .124674 |
| Halton1 | .128209 | .122330 |
| recentered Halton0 | .125073 | .121059 |
| Sobol0 | .127546 | .134249 |
| scrambled Sobol | .123649 | .124480 |
| R2 | .117105 | .123078 |
| ordered 4×4 midpoint | .123794 | .125748 |
| ranked Halton | .125171 | .122284 |
| ranked scrambled Sobol | .126036 | .125666 |
| prior Doppler-optimized Halton order | .143849 | .135180 |
| new optimized Latin table | .102069 | .116153 |
Training −21.1%, independent spectral holdout −6.8% vs native; −4.1% vs recentered. This was only guide, not real quality proof. Table points fit exactly in signed binary fractions, no extra shader taps, 128B FP32 same existing 16×Vector2 cache; existing frame modulo routing and camera setup preserved. Current actual source computes Halton as float32, model F64 discrepancy negligible for these rank tables but not a verified renderer identity.

## Heldout scene tests and negatives
Run `python optimize.py`, `python scene_test.py`, `python prior_order_control.py`, `python reference_check.py`, `python stationary_long.py`. Frozen sequences.json and raw receipt JSON are authoritative. Standard Python NumPy/SciPy. Cloud interruption after first linear row; resumed exact source in independent bounded batches, archive each. 9 scenes, 64 frames, display64×48, one jittered sample per pixel, 10 compared sequences, 2 origins0/7, special sample-ID/depth reset control on layered foliage/panel. Additional prior-order comparator eight scenes; long 256-frame stationary linear, wire, face with mirrored Y projection direction and five strong sequences. 70,778,880 model pixel-times including control repeats, not actual GPU render.

Source-shaped RGB resolve: Catmull–Rom separable 16 virtual taps (native 9 physical combines), componentwise Reinhard, RGB neighborhood variance ray clip, actual 1/16 current with luma factor, ideal unjittered motion on opaque moving geometry, 1080 virtual resolution scale, source 2.5px velocity threshold, force offscreen current. Motion-dependent variance uses center velocity rather than exact native nearest-depth gather; sample-ID negative reset is a deliberate alternative, nearest prior reprojected *sampled* ID not exact geometry/true integrated visibility. Camera pan and moving texture analytic, no 3D rasterization, real skin, shader costs, game footage or actual FSR. Box reference12×12; separate 24×24 and48×48 at t9,31. RMS disagreement vs48 up to .00100 wires, .000236 face, .00466 checker (subtle checker differences inconclusive), .00046 leaf, .00052 panel. Tail/temporal metrics may have corresponding quadrature uncertainty, no human perception guarantee. Metric RMS tonemapped RGB, temporal error-difference RMS, worst1% pixel-time RMS, and ID mismatch region RMS. Score after frame8 with 3pixel border removed.

Mean RMS across two phase origins, native-shaped mode, no extra ID reset:
| scene | native | rank-Sobol | new optimized |
|---|---:|---:|---:|
| affine ramp | .0003011 | .0000655 | .0001350 |
| stationary wire | .0383156 | .0296573 | .0351310 |
| moving wire | .0558526 | .0554043 | .0570554 |
| stationary face | .0051425 | .0031764 | .0036777 |
| moving face | .0075844 | .0082330 | .0086278 |
| moving checker | .0618722 | .0620241 | .0622367 |
| untracked shading | .0333516 | .0365202 | .0352640 |
| moving leaf layer | .0288543 | .0294582 | .0297469 |
| moving panel | .0109863 | .0115481 | .0112440 |

New table improves stationary face RMS28.5%, wire8.3%, but conventional rank-Sobol stronger (38.2%,22.6%) in 64-frame run. Moving face regresses13.8%, moving wire2.2%, untracked5.7%, moving leaf3.1%, moving panel2.3%. New point-placement objective improves stationary and known spectral controls but cannot offset history reprojection or clipping. Under sample-ID reset, new leaf RMS.02896 vs native.03016 and temporal.03784 vs.04188; panel .010288 vs .010937, temporal .013249 vs .013772. Reset changes which samples disappear and can alias on thin leaves. Exact visibility/coverage not represented; do not broadly reset or infer physical improvement from these conditionals. Prior Halton order is closer to native on moving wire and untracked shading, not broad spectral win.

Long stationary test, origin7, 256 frames and24×24 reference, identity reprojection exact shortcut, both Y signs. Average native stationary face RMS .0038175; recentered Halton .00267695 (−29.9%), rank-Sobol .00275150 (−27.9%), new .00288605 (−24.4%). Long wire native .0252107; rank-Sobol .0240482 (−4.6%), new .0258320 (+2.5%). New wire worsens +8.5% in one Y orientation, so initial stationary gains were not robust even after motion removed. Long linear native .0001174 (orientation matters); rank-Sobol .0000510, new .0000945. Strong conventional centered sequences beat new candidate.

## Recommendation / actual test if revisited
HOLD changing global default; no general improved image quality under motion. Recentered Halton or centered rank-Sobol could be cheap optional stationary still-frame mode if owner wants photographed character closeups, but first prove engine compatibility and do not automatically change sequences while moving. A mode transition or resetting history creates a visible discontinuity; no detector/transition behavior validated. Other stochastic temporal users may share phase index (alpha hash, shadows, SSR/GI, etc.); even unchanged index but altered positions can change correlations. Need actual Vulkan/D3D12 A/B with native exact16 Halton, standard centered Halton, rank-Sobol and unchanged upscaler, same 16 frames/current sample and history resolve. Test long still faces/eyes/hair and fine opaque railings, actual camera pan/character movement, running grass and particles, scene cuts, zoom and render scale, native UI and transparent shadows. Ground-truth supersampled locked camera, same temporal region metrics and visual comparison; no patent/vendor reconstruction claim.
