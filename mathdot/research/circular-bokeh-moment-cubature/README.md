# Circular depth-of-field: moment-balanced disk cubature (HOLD)

Research only. No renderer, default, engine configuration, or game changes. CPU float64 mathematical witness, not a native shader/GPU benchmark. The candidate is not a general postprocess replacement.

## Actual system anchor
Reviewed commit `06499e6729515a4cde5f71b9d46ec24371b5d7c2`; all these exact blob hashes also confirmed on the created review branch:
- `servers/rendering/renderer_rd/shaders/effects/bokeh_dof.glsl` 48c1b0a3f6438393aecb55214937bce28da0362f, lines 180–209 circular gather and 212–228 composite.
- `servers/rendering/renderer_rd/shaders/effects/bokeh_dof_raster.glsl` 1bc5419b46a8c5e499fe020771eff6d2f3b081ee, equivalent gather/weight texture path.
- `servers/rendering/renderer_rd/shaders/effects/bokeh_dof_inc.glsl` 4a2b0edc1824e7fd0d172d8e78f2bb1f495182ed, constants.
- `servers/rendering/renderer_rd/effects/bokeh_dof.cpp` b7b78701c810fd91cdba60b9e1cd0de64d359967, lines 133–147 global size cap and linear samplers, 255–289 and 456–486 half-size circular path and upscale.

Current radius recurrence starts at quality scale s, then r ← r + s/r as angle increments by 2.39996323. Includes center sample. At step i (0-indexed after center), color mean evolves as M ← M + m/(i+1)(sample − M), where m is smoothstep on the radius and signed CoC; even a zero-weight read increments the accumulator. With constant CoC, zero-accepted suffix does not change the current mean, but with heterogeneous CoC acceptance is order-dependent. Do not change this depth/occlusion policy based on constant-field proof.

## Primary literature
- Cook, Porter, Carpenter, *Distributed Ray Tracing*, SIGGRAPH 1984, pp.137–145, [author paper](https://graphics.pixar.com/library/DistributedRayTracing/paper.pdf): integrates lens area and visibility; the physical reference here represents the simplest thin-lens two-plane analogue, not their full renderer.
- Shirley & Chiu, *A Low Distortion Map Between Disk and Square*, JGT 2(3), 1997, [original article](https://doi.org/10.1080/10867651.1997.10487479): area-preserving concentric square/disk sampling; motivates the strong competing equal-area baseline, not a claim that our direct polar mapping is their map.
- Hammon, *Practical Post-Process Depth of Field*, GPU Gems 3 ch.28, [author chapter](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-28-practical-post-process-depth-field): demonstrates foreground blur and single-depth postprocess challenges; this candidate does not solve them.

## Mathematics
An explicit constant signed CoC disk radius R, no nearer occlusion, unbounded/larger-than-footprint sampled image, uniform circular aperture, common full-res center: target I = E[f(R sqrt(t) cos θ,R sqrt(t) sin θ)] where t uniform [0,1], θ uniform [0,2π). Partition N taps into rings of ≥3 equal angular samples, prefer 4 with remainder assigned to last ring. If ring j has n_j taps and k_j preceding taps, t_j=(k_j+n_j/2)/N and angles 2πl/n_j+jG; all taps equal weight. Regular polygons give E[cosθ]=E[sinθ]=E[cosθ sinθ]=0, E[cos²θ]=E[sin²θ]=1/2. The weighted midpoint of t intervals integrates t exactly, E[r²]=R²/2. Hence constants, affine functions and every quadratic polynomial are integrated exactly (arithmetic abstract). N<3 refused as a claim; full results include trivial center/antipodal controls, not exact covariance. A clean Taylor remainder could certify smoothness only with an independent full-footprint derivative bound, not center CoC or sampled color alone. Rings can alias oriented high frequencies, and no proof gives arbitrary texture superiority.

## Reproduction
Python 3, NumPy and SciPy. `OPENBLAS_NUM_THREADS=1 python test.py > result.json`. Fixed seed 791025. 20 combinations of R∈{2,4,8,16,32} and quality scales 8,4,1,.5, global maximum32 (physical path cap). 48 independent orientations/phases etc per combination (960 per family, 720 where old useful reads≥3). Current source recurrence evaluated in float64 with exact numerical weights; 61–1023 total reads including center depending on quality, useful K is count of retained numerical weights >1e−14 (count diagnostic, not a production threshold). Baselines equal-area golden and radical-inverse angular Hammersley with identical full read count or identical useful K. Use exact affine, quadratic, disk Fourier with Bessel J1, circular segment edge integral; spot reference dense Gauss-Legendre 64 x angular 256. No texture quantization, GPU sampling or shader timings here.

Mean absolute errors on 720 admitted ≥3 useful read budgets:
| field | actual spiral | equal-area golden K | rings K | golden N | rings N |
|--|--:|--:|--:|--:|--:|
| linear | .003850 | .005907 | ~0 | .000494 | ~0 |
| quadratic | .005418 | .004703 | ~0 | .000328 | ~0 |
| low sine | .008213 | .007665 | .001347 | .000531 | .000064 |
| high sine | .046890 | .043004 | .049958 | .003236 | .010925 |
| edge | .026414 | .024256 | .022224 | .003171 | .004587 |
| narrow spot | .007060 | .005829 | .007540 | .000423 | .001362 |

Second independent stage accounts for full-resolution input bilinear reconstruction, compute path half-resolution centers on even source pixels, and bilinear upscale into four parity classes. Reference same reconstructed full-res image integrated over ideal disk at actual output pixel center. R∈{4,8,16,32}, same scales and ≥3 useful taps; 1,040 cases/family.
| field | actual spiral | golden K | rings K | golden N | rings N |
|--|--:|--:|--:|--:|--:|
| low sine | .012497 | .012499 | .011948 | .012234 | .011929 |
| high sine | .019790 | .014947 | .019430 | .005896 | .009664 |
| edge | .023514 | .023320 | .023828 | .022178 | .022257 |
| spot | .004000 | .002899 | .003991 | .001175 | .002108 |

The major smooth-field ideal improvement largely disappears with the real compute path's half-res sampling lattice. These are interior pixels, constant abs CoC≥4 so composite RGB mix=1; no border, exact shader FP32/FP16, odd dimension, raster differences, or TAA claims. Equal-read calculations are not equal time (different coordinate arithmetic). One cannot assume eliminating rejected reads is safe unless full relevant far/near coverage is certified externally. Goldens have stronger arbitrary detail quality than rings here.

## Occlusion counterexamples
640 two-plane opaque scenes per case set, foreground edge and constant background, signed CoC F<0<B; thin lens reference traces foreground screen point at F times aperture sample first. Current gather modeled at full-res centers without half-res compositor; normalized alternative uses same signed CoC restriction, but sums actual weights rather than averaging accepted samples progressively. With equal abs CoC (simplified visible colors) current .05937 mean, normalized .05968; with varied abs CoC current .05767, normalized .06997, naive ring at center CoC .02614. Improvement in this simplified constant-background edge is not a general guarantee. Specifically construct two opaque scene layers whose background differs only behind foreground half-plane x>−.5, F=−1, B=1. Pinhole RGB and depth identical in both, yet physical thin-lens color at center differs ~.1367 because some lens rays discover hidden background. This cannot be resolved by replacement quadrature with single-layer pinhole buffers. Treat occlusion and signed-depth logic as separate, not modified by this math.

## Decision
HOLD blanket replacement. Analytical moment exactness is worthwhile for explicitly smooth, constant-depth authored layers only, but gain nearly vanishes at actual half-resolution composite and no cheap robust smooth/coverage gate established. Arbitrary image detail often favors ordinary equal-area golden. No default/source change, no GPU claims. If a future explicitly constant CoC layer with tagged smooth radiance needs a specialized aperture evaluation, test exact shader, native scene, borders and cost first. No inference to full-field variable-depth camera or noncircular apertures.