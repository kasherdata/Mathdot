# Dynamic diffuse GI: local signed residual control variate (research only)

**Status:** specialist CPU evidence, no engine patch or GPU performance claim. This is an investigation of improved multi-bounce illumination in a moving scene, not a replacement for SDFGI, ReSTIR, radiance caches or general path tracing. Current Mathdot source pinned at 80acbce3de5f80060be41e9946275293a84d410a. Companion static positive marginal diffuse transport: [review branch](https://github.com/kasherdata/Mathdot/tree/review/positive-marginal-diffuse-gi/mathdot/research).

## Model and derivation

On a finite patch domain, new Lambertian exitance satisfies B=E+A B, A=diag(rho)P, with 0<=rho<1 and row-stochastic cosine-hit probabilities P. Use an arbitrary **fixed** cache H defined at the corresponding patch positions. Its signed correction D=B-H satisfies D=R+A D, R=E+A H-H. Old exact cache H obeys H=E0+A0 H, hence R=E-E0+(A-A0)H. With approximate cache the old residual R0=E0+A0 H-H must be included. For an old geometry cache basis H=sum alpha_j B_j, E0 is the same linear combination of anchor emissions. Compute the deterministic old residual exactly on this finite model; real production approximation requires an independent estimator for it, not silently zeroing it.

Sample paired old/new directions from shared uniform variates with correct marginal distributions in the respective patch's local frame. The old/new receiver identity and corresponding local sample must be known, not estimated by screen-space color. g=E-E0+R0+rho H[J1]-rho0 H[J0] has mean R. Continue through J1 with independent roulette p:

    Z=g+I_survive*rho*Z[J1]/p
    output H+Z

Do not clamp signed corrections or per-sample output, or discard residual tail with an uncorrected hard cap. This infinite estimator on the finite table has finite second moment when spectral radius(diag(rho²/p)P)<1; use p>max rho² and a deterministic prefix if wanted. The mean is D and the conditional variance recurrence is

    v=(I-diag(rho²/p)P)^(-1) ( Var(g+rho D[J1]) + rho²(1/p-1)P(D²) )

Independent residual and continuation would instead add their variances. For unchanged geometry the old irradiance PH is known in the cached model: calculate R directly (light-only R=E-E0) and skip the paired old/new residual ray. In the changed geometry case, shared J1 serves both residual and continuation, so only two new/old traces per evaluated local term prior to skipping. Cost proxy counts sampled hit visits, not arithmetic, memory traffic, visibility construction of direct E, acceleration build or wall time.

### Exact old-ray skip (ideal geometric model)
For unchanged receiver and identical ray where the current first-hit primitive is itself unchanged, if every changed primitive's old/swept conservative box misses the segment up to current t, the old first hit must equal the current hit. Otherwise trace both; this includes moving receiver origins, changing primitive identity, nonconservative bounds, edge precision or uncertain scene revisions. Actual box check must include outward rounding and identical hit/tie conventions. No claim for arbitrary geometry, dynamic transforms without reliable revisions, or stochastic alpha. This fixture uses an actual translated rectangular bench and exact F64 expanded boxes, not production GPU FP32. Preserving/querying the old scene could cost more than these ray savings.

### Reducing stale light-cache error
For a previous cache H=alpha B0, conditional variance is quadratic in alpha for fixed proposal, since g+rho D[J1] and D depend affinely on alpha. Pick fixed alpha from independent data (oracle here is diagnostic only). For predictable light motion, five static geometry anchor solves at x offsets 0,.6,1.2,1.8,2.4m; interpolate H and E0 together, then correct the residual against actual E and new P. Weighted direct-source NNLS is an alternative—not unbiased if cache field is returned without correction. Inputs to any estimator selection must be independent of the final samples. No trained/pilot selector has been validated here; adopt only as explicitly selected research tier, or compare independent pilot costs including cache uploads and fallback. Known static transport can be solved directly and may dominate this estimator.

## Reproduce
Run Python 3 with numpy/scipy/Pillow. Each script is independent and creates an analytical scene, no assets or hardware required:
- `python variance.py`: exact finite-table variance and ray-work proxy, baseline full cosine RR, independent residual, paired residual with shared/independent continuation, ideal guide (known current P, previous H, 25% cosine floor), and biased finite cache truncation.
- `python monte_carlo.py`: independently seeded finite-table paths, including whole-path coupled old/new and approximate-cache R0 negative control.
- `python alpha.py`, `python basis.py`: fixed coefficient study and cache anchor basis.
- `python skip.py`: actual ray and conservative AABB skip study.
- `python visual.py`: CPU pinhole room render with per-pixel direct shadows and patch-interpolated indirect. Emits base64 PNG; see [comparison](visual.svg) (display-only clipping and tonemap; no estimator clamping).

Scene: closed furnished 6x4x3m Lambertian room with 400 patches, same patch IDs under pure bench translation, raw row-stochastic 8192 paired scrambled Sobol cosine-hit samples per patch, two direct point lights with actual box/room visibility; reference independently solves each channel of finite matrix. This discretization and ray table are the reference, not convergence to continuous photoreal path tracing. See results.txt for exact outputs. Native renderer is not invoked.

## Results
Area-weighted variance times average expected ray visits, normalized to same-scene optimized full cosine path baseline. Policies selected offline over p=.72,.82,.9,.95 and deterministic prefix k=0,2,4. No assertion that production oracle selection is possible.

| Change | Paired residual cost-variance ratio |
|---|---:|
| Light .12m, static geometry | .02258 |
| Light .6m | .385 |
| Light 2m | 1.421 (reject) |
| Bench .12m | .01608 |
| Bench .45m | .05433 |
| Bench 1m | .10682 |
| Bench 1m + light 2m | 3.684 (reject) |
| Repaint with static geometry, exact cached irradiance | .01840 |

Ideal cache-guided proposal ratios .07496 for small light and .0741 for .45m bench; not a substitute for modern ReSTIR/NRC benchmark. Near unchanged geometry the correlated residual is tiny, but large source moves or combined changes can lose badly. Biased short cache policies may give lower low-budget MSE: retain them as comparator; residual's advantage is corrected expectation and reduced variance when cache is good, not unconditional MSE supremacy.

Independent 2048 paths/patch in three new seeded cases: measured/analytic variance ratios .9925–1.0145. .45m bench local paired .08065 vs full 1.4813 absolute normalized variance-cost; whole-path paired .1833; combined large paired 5.328 vs full 1.307 (worse). Approximate old field perturbed 8%: including R0 observed relative mean error .258%, omission 5.681% (predicted deterministic bias 5.683%). Signed individual outputs below zero occur; do not clamp.

Conservative skip: 9,830,400 actual paired rays for three displacements; zero observed false skips, area-weighted 83.22/82.09/80.19% old queries omitted. At fixed p=.72, before/after mean expected ray costs 7.143 to 4.170/4.211/4.279. Ratios .00924/.03207/.06419 after skip. Not GPU timing.

Cache basis: midpoint light queries .3/.9/1.5/2.1m, stale cache residual ratio .132–1.449; interpolated anchor correction .01867–.01967. Uncorrected lerp field still ~10.3% RMS wrong. Combined .45m bench + 1.5m light stale 3.094, anchor .159; combined 1m bench + 2.1m light stale 3.754, anchor .287. Five FP32 RGB B/E fields at 400 patches =48,000 raw bytes (no indirection, packing, geometry, derivatives or upload cost). For authors with predictable light trajectory only. Direct LS scale alpha reduces 2m light case from fixed-policy 1.484 to .876; combined large remains >2.15. 

Visual: .45m bench, independent seed, same current direct light and spatial interpolation in all panels. Stale cache patch total L2 3.441% (biased), full path six paths/patch 23.542% (~27.05 physical ray visits), paired four paths/patch 6.315% (~28.14 ray visits). Thus single frame sampling does **not** beat stale cache on RMS at that low sample count; correction converges properly instead of retaining incorrect spatial lighting. Denoising/TAA not modeled. Seven negative patch-channel averages in paired case, clipped only for display. Approximate field and direct lighting use separate rendering treatment; printed errors are on raw patch radiosity not displayed pixels.

## Engine handoff / stop criteria
Mathdot `servers/rendering/renderer_rd/environment/gi.cpp` blob 148958b7ae4c59a5b3f49b493f997fb69453bf3e lines339–350 two bounce GI and492–527 SH history/probe textures; `servers/rendering/renderer_rd/shaders/environment/sdfgi_direct_light.glsl` 6806394e26470256e74eab85b879c5c78c57e9bf lines218–276 bounce feedback; `scene_forward_gi_inc.glsl` e15b16b5bc438073e5c9d9690469b4a75dd99a8e lines4–38,131–203 probe cone/trilinear/occlusion. Existing approximations are intentional. Proposed higher-tier research requires world-space authoritative old/current hit identities, patch or cache radiance with tracked validity, unbiased residual and direct-source update, conservative object revision AABBs, old/new acceleration data for misses, signed accumulation at sufficient precision, and careful area/source sampling. This finite model neither renders glossy metals nor transmittance, specular caustics, skin, participating media, dynamic topology or arbitrary deforming geometry. It does not infer invisible pixels or supply a true path tracing backend.

Claude: compare equal measured frame time, cache memory/updates, BVH maintenance and independent GPU variance across moving lights, geometry and material changes, including cache misfit and independent full trace fallback; compare against actual state-of-art GI/radiance-cache/path-resampling where feasible. Test contact shadows, leak/flicker at disocclusions, signed cancellation, reproducible seeds, view-dependent materials, GPU FP32/AABB edge cases, heavy stylized game scenes and adversarial fast motion. Retain as optional diffuse tier only if spatial/temporal error improves at budget. Do not merge production changes based on this CPU model alone.

## Primary references / relationship
- [Xu et al., Residual Path Integrals for Re-rendering, 2024](https://diglib.eg.org/items/d907a262-2b38-4e97-bf7e-2c0b38e8e02f), [paper](https://bingxu.tech/papers/residual_path_integral_bing_final.pdf). Correlated residual rendering is established; our finite paired Bellman local estimator, exact local variance calculation, cache interpolation and geometry skip are a bounded transfer, not a novelty claim for residual rendering.
- [Rousselle et al., Image-space control variates](https://cs.dartmouth.edu/~wjarosz/publications/rousselle16image.html).
- [Müller et al., Real-time neural radiance caching](https://research.nvidia.com/publication/2021-06_real-time-neural-radiance-caching-path-tracing).
- [ReSTIR GI](https://research.nvidia.com/publication/2021-06_restir-gi-path-resampling-real-time-path-tracing), [GRIS/ReSTIR PT](https://research.nvidia.com/publication/2022-07_generalized-resampled-importance-sampling-foundations-restir).
- [Neural Two-Level Monte Carlo](https://onlinelibrary.wiley.com/doi/10.1111/cgf.70050), [Precomputed local reconstruction](https://arisilvennoinen.github.io/Projects/RTGI/index.html). General previous/cache guidance can be strong; compare in real implementation, no superior-to-production claim.
