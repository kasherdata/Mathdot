# Bounced light, sky, fog and light probes

58 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### On a branch (4)

<a id="c-detailed-bounce"></a>
**Check: detailed bounced light.** Finer bounced light on top of SDFGI, by a final gather with traces through the screen, voxels and sky. Walls come within a few percent of the path tracer where plain SDFGI is far off (for example 1.04 against 0.75 on one wall). From published talks.  
*From its notes:* How it works and the sources: research/detailed-bounce. … The scenes and scripts are in checks/look-test, branch review/claude-cloud-scenes. … Plain SDFGI 69 % on the left wall and 73 % on the floor, first version 73 and 62 %, now 107 and 101 %. … A simple figure runs at 4 m/s through the hall, one ray per four pixels, TAA off: no trails, no visible noise.  
*Where:* [`mathdot/checks/detailed-bounce`](https://github.com/kasherdata/Mathdot/tree/430e21d200995bd811555728fb034a118b490ab7/mathdot/checks/detailed-bounce), branch `review/claude-cloud-reflections-3`, commit 430e21d200, 2026-12-31

<a id="c-sky-look"></a>
**Sky look: air, clouds and haze from one model.** Sky, clouds and haze from one model of the air. Clear sky on average 4 % off an exact simulation with the sun at 35 degrees, 7 % at 3 degrees.  
*From its notes:* It compares Godot's skies with Mathdot's AtmosphereSkyMaterial. … Pick AtmosphereSkyMaterial as the material of a Sky. … In seven directions the clear sky is on average 4.0% off with the sun at 35 degrees, and 6.9% off at 3 degrees. … The largest errors are next to the horizon at sunset, up to 18% too dark.  
*Where:* [`mathdot/checks/sky-look`](https://github.com/kasherdata/Mathdot/tree/fac5c7235fc55d28c29781a397552b7d1e858b63/mathdot/checks/sky-look), branch `review/claude-cloud-sky-nz6dn5`, commit fac5c7235f, 2026-12-30

<a id="c-ssil-distances"></a>
**Bounced light without what stands in front.** Screen-space bounced light reads a blurred last frame, so near lamps color walls far behind them. Keeping a near and a far average per block cuts that false light from 4.76 to 0.43 of 255. First version cost 0.24 to 0.49 ms at 1080p; the leaner one isn't timed.  
*From its notes:* rendering/mathdot/separate_ssil_distances, off by default. … From Dots' ssil-depth-conditioned-history, in a simpler form. … Single pairs varied from 0.16 to 0.51 ms. … python run.py path/to/engine repeats all of it in about a minute. case=cellar is the scene with lanterns.  
*Related:* [ssil-depth-conditioned-history](#ssil-depth-conditioned-history)  
*Where:* [`mathdot/checks/ssil-distances`](https://github.com/kasherdata/Mathdot/tree/bd9754e87fa7186febc29814bf7901e1f59be0af/mathdot/checks/ssil-distances), branch `review/claude-ssil-depth`, commit bd9754e87f, 2026-12-31

<a id="detailed-bounce"></a>
**Detailed bounced light.** How detailed bounced light works. Third version: .4 to .5 ms faster than SDFGI with SSAO and SSIL on Direct3D 12, at 1080p on a Radeon RX 9060 XT. Lists faults found in SDFGI.  
*From its notes:* Looks are checked against a path tracer, on a computer without a graphics card. … The second version was timed on a Radeon RX 9060 XT, one ray per four pixels, 1080p: a whole frame took 0.2 to 0.5 ms more than SDFGI with SSAO and SSIL on Vulkan, and 0.04 to 0.11 ms more on Direct3D 12. … The third version takes 0.4 to 0.5 ms less than SDFGI with SSAO and SSIL on Direct3D 12, and between 0.3 ms less and 0.1 ms more on Vulkan. … Making the check always fail gives the card's error here.  
*Sources:* [advances.realtimerendering.com/s2022/SIGGRAPH2022-Advances-L](https://advances.realtimerendering.com/s2022/SIGGRAPH2022-Advances-Lumen-Wright%20et%20al.pdf)  
*Where:* [`mathdot/research/detailed-bounce`](https://github.com/kasherdata/Mathdot/tree/430e21d200995bd811555728fb034a118b490ab7/mathdot/research/detailed-bounce), branch `review/claude-cloud-reflections-3`, commit 430e21d200, 2026-12-31

### Works on paper (28)

<a id="anthropic-grh-lightmap-atlas"></a>
**GRH source-body transfer: finite lightmap atlas packing and certificates.** Bounds and better sorting for lightmap packing. Only worth it for big bakes.  
*From its notes:* Simple area branch pruning is exactly conservative for the existing texel-count objective; additional proof-inspired packing bounds add little. … Thus lower count ceil(A/(WH)); if lower countWH = incumbent total, this candidate cannot beat existing strict improvement. … Maximum of these and area bounds gives conservative lower bound. … Combined maximum per-layout modeled saving 33.33%, weighted packing fraction 75.39%→80.26%, zero larger outputs by selection.  
*Related:* [google-jnlm-shared-weights](#google-jnlm-shared-weights)  
*Where:* [`mathdot/research/anthropic-grh-lightmap-atlas`](https://github.com/kasherdata/Mathdot/tree/acacb61fb8bc703bbba1b6365c562d97a11d648c/mathdot/research/anthropic-grh-lightmap-atlas), branch `review/anthropic-grh-lightmap-atlas`, commit acacb61fb8, 2026-12-29

<a id="authored-optical-source-moments"></a>
**Exact exponential moments for authored smooth optical-depth source segments (HOLD).** Light added inside a fog step with smoothly changing density has a closed form; fewer steps for the same error.  
*From its notes:* Preintegrated emission/absorption is a classical way of reducing slice undersampling; this independent simple moment model is not their GPU texture scheme or a novel theorem. … Multiply by M0 for conservative integrated error bound. … Adaptive GL8 also zero failures and more accurate. … Candidate source-call proxy1,462,039 vs adaptive2,196,224 (−33.4%); independent 3-segment constant midpoint fails1,272 and even8 fails1,011.  
*Sources:* [cgl.ethz.ch/teaching/scivis_common/Literature/Engel2001.pdf#](https://cgl.ethz.ch/teaching/scivis_common/Literature/Engel2001.pdf#page=1), [diglib.eg.org/items/a1d7b759-0e50-46c9-b67d-0de61e946196](https://diglib.eg.org/items/a1d7b759-0e50-46c9-b67d-0de61e946196)  
*Where:* [`mathdot/research/authored-optical-source-moments`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/authored-optical-source-moments), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="dynamic-diffuse-residual-cv"></a>
**Dynamic diffuse GI: local signed residual control variate (research only).** Trace only the difference to an old bounced light solution. 44 to 62 times less noise work for small moves, worse after big ones (a lamp moved 2 m).  
*From its notes:* This is an investigation of improved multi-bounce illumination in a moving scene, not a replacement for SDFGI, ReSTIR, radiance caches or general path tracing. … Approximate old field perturbed 8%: including R0 observed relative mean error .258%, omission 5.681% (predicted deterministic bias 5.683%). … Stale cache patch total L2 3.441% (biased), full path six paths/patch 23.542% (~27.05 physical ray visits), paired four paths/patch 6.315% (~28.14 ray visits).  
*Sources:* [diglib.eg.org/items/d907a262-2b38-4e97-bf7e-2c0b38e8e02f](https://diglib.eg.org/items/d907a262-2b38-4e97-bf7e-2c0b38e8e02f), [bingxu.tech/papers/residual_path_integral_bing_final.pdf](https://bingxu.tech/papers/residual_path_integral_bing_final.pdf), [cs.dartmouth.edu/~wjarosz/publications/rousselle16image.html](https://cs.dartmouth.edu/~wjarosz/publications/rousselle16image.html), [research.nvidia.com/publication/2021-06_real-time-neural-rad](https://research.nvidia.com/publication/2021-06_real-time-neural-radiance-caching-path-tracing) and 4 more in the notes  
*Where:* [`mathdot/research/dynamic-diffuse-residual-cv`](https://github.com/kasherdata/Mathdot/tree/ab857ad64e8ffb5e8aacf45c4ed5a96d040329ed/mathdot/research/dynamic-diffuse-residual-cv), branch `review/dynamic-diffuse-residual-cv`, commit ab857ad64e, 2026-12-29

<a id="finite-cone-hg"></a>
**Finite solid-angle Henyey–Greenstein scattering (research-only; HOLD).** Fog scattering of a light with a real size, by shrinking the terms of the Henyey-Greenstein series. Keeps energy.  
*From its notes:* A cheaper 12×24 quadrature max relative error over all cases was 4.26%; this includes refused cases. … Accepted mean order 8.17 averaged including zero-order fast branches (roughly 9.93 for series only), max relative error 0.03044%, mean 0.00165%, zero observed tolerance violations. … Point-direction baseline for same accepted finite-cap queries had mean relative error 59.15%, max 5872%; these broad artificial caps magnify the issue, not typical solar-disk error.  
*Sources:* [pmc.ncbi.nlm.nih.gov/articles/PMC8051203/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8051203/)  
*Where:* [`mathdot/research/finite-cone-hg`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/finite-cone-hg), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-harmonic-cap"></a>
**Exact low-order harmonic cap filtering and conservative band omission.** Averages of spherical harmonics over a cone, and when the highest band can be dropped safely.  
*From its notes:* Inspired by reading the Fischer pairing and harmonic decomposition formal library, an existing mathematical technique appearing in the Riemann proof library. … This is standard spherical harmonic mathematics specialized to a synthetic graphics field, not a transplantation of the Riemann theorem or a new harmonic identity. … 14,400 seeded queries across six families, 5,815 accepted omission (40.38%) vs naive triangle-coefficient bound 2,771 (19.24%).  
*Sources:* [github.com/leanprover-community/riemann-hypothesis/blob/main](https://github.com/leanprover-community/riemann-hypothesis/blob/main/src/Lib/DiscreteSeries/Theta/FockDualPair.lean)  
*Where:* [`mathdot/research/frontier-harmonic-cap`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-harmonic-cap), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-inverse-quad-probe"></a>
**Inverse-quadratic scalar probe reconstruction (CPU experimental specialist).** Between light probes, blend the reciprocal of the light: exact for a single point lamp, with a test for when it doesn't fit.  
*From its notes:* Two seeds, each 61,440 moving queries (8 families ×120 regions ×64). … Holdout isolated single source 120/120 accepted, log RMS .229004/.254542/.314532 baselines versus 6.61e-8 fitted, temporal .009250→3.91e-9, max relative error1.12e-6. … But a deliberate invisible-between-probes perturbation adds 4 sin²(pi x)sin²(pi y)sin²(pi z) relative spike, all 27 probes identical, gate accepts all regions, interior log RMS .537608.  
*Sources:* [doi 10.1109/TVCG.2005.83](https://doi.org/10.1109/TVCG.2005.83), [gene.greger-weltin.org/professional/publications/irradiance_](https://www.gene.greger-weltin.org/professional/publications/irradiance_volume_ieee.html)  
*Where:* [`mathdot/research/frontier-inverse-quad-probe`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-inverse-quad-probe), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="gln-maxvol-probe-compression"></a>
**GLn weighted maximum-volume basis — static directional probe fusion candidate.** Store a block of light probes as a few real probes and mixing weights. Not tried on hardware.  
*From its notes:* Weighted coordinate bound and exact expansion. … Matrix special case bounds coordinates by one. … Shader path currently up to 24 bilinear atlas fetches (8 probes ×3 common directions), r3 fusion could be 9 atlas fetches plus 8 coefficient-scale loads (one packed point fetch per probe if feasible) =17 nominal instructions, or 25 if two loads, potentially no gain; visibility/normal computations unchanged. … Diffuse/spec two-direction case 16→6+8=14, smaller.  
*Sources:* [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/LinearAlgebra/Determinant/MaximalDeterminantBasis.lean#L84-L122), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/LinearAlgebra/Rank/Factorisation.lean#L12-L43), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/LinearAlgebra/UnitaryFactors/Gram.lean#L10-L50), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/LinearAlgebra/BlockMatrix/TensorPower.lean#L18-L44) and 6 more in the notes  
*Where:* [`mathdot/research/gln-maxvol-probe-compression`](https://github.com/kasherdata/Mathdot/tree/017e575e5189a7de677738bbc5df090acce9ab25/mathdot/research/gln-maxvol-probe-compression), branch `review/gln-maxvol-probe-compression`, commit 017e575e51, 2026-12-29

<a id="gln-oct-spherical-energy"></a>
**Solid-angle-preserving octahedral environment mip filtering — research handoff.** Sky mipmaps on an octahedral map weighted by true solid angle. Keeps energy; some rough reflections get worse.  
*From its notes:* Decision: candidate for optional fidelity-oriented sky/reflection prefilter A/B. … Strong spherical-domain synthetic gains and conservative direct energy preservation within represented texels. … 320² R16F ~205KB level0 plus mip levels ~273KB, or packed normalized weights on destination; actual precision and bandwidth need profiling. … Center J max drift 1.086%; existing filter ~49.55% worst synthetic energy drift.  
*Sources:* [cg.ivd.kit.edu/publications/2013/Dissertation_Engelhardt_201](https://cg.ivd.kit.edu/publications/2013/Dissertation_Engelhardt_2013.pdf), [developer.nvidia.cn/gpugems/gpugems3/part-iii-rendering/chap](https://developer.nvidia.cn/gpugems/gpugems3/part-iii-rendering/chapter-20-gpu-based-importance-sampling), [gpuopen.com/learn/fetching-from-cubes-and-octahedrons/](https://gpuopen.com/learn/fetching-from-cubes-and-octahedrons/)  
*Related:* [octahedral-solid-angle-downsample](#octahedral-solid-angle-downsample)  
*Where:* [`mathdot/research/gln-oct-spherical-energy`](https://github.com/kasherdata/Mathdot/tree/391dd3338a941344fcd78cf070642b02c43dfe93/mathdot/research/gln-oct-spherical-energy), branch `review/gln-oct-spherical-energy`, commit 391dd3338a, 2026-12-29

<a id="google-chapman-ground-asymptotic"></a>
**Google Fourier–Bessel source transfer: uniform bounded Chapman ground approximation without LUT.** Air mass along a slanted ray from the ground by a formula instead of a table.  
*From its notes:* A distinct mathematical bound and fixed-parameter no-texture polynomial for upward optical columns in a spherical exponential atmosphere. … Midpoint M0(1+1/(2X)) absolute relative error ≤1/(2X). … If both species approximate relative error ≤ε and nonnegative extinction coefficients, Beer-Lambert relative optical depth errors ≤ε; absolute transmittance error ≤ε/[e(1−ε)] for ε1 by mean value; this applies only to optical T, not final stylized sky RGB.  
*Sources:* [arXiv 2609.26537](https://arxiv.org/abs/2609.26537), [doi 10.1186/s40623-021-01435-y](https://doi.org/10.1186/s40623-021-01435-y), [elib.dlr.de/142416/1/Vasylyev-2021-Earth%2C_Planets_and_Spac](https://elib.dlr.de/142416/1/Vasylyev-2021-Earth%2C_Planets_and_Space.pdf)  
*Where:* [`mathdot/research/google-chapman-ground-asymptotic`](https://github.com/kasherdata/Mathdot/tree/f0c8c2703f1b0fb68a5062f8075abbc84e2021f3/mathdot/research/google-chapman-ground-asymptotic), branch `review/google-chapman-ground-asymptotic`, commit f0c8c2703f, 2026-12-29

<a id="google-l2-sh-positivity-certificate"></a>
**Google PSD source transfer: exact packed L2 lightmap capture positivity certificate.** Test whether a baked second-order light probe is negative anywhere. Offline check.  
*From its notes:* Native signed SH coefficients intentionally represent directional variation. … No corrected sampled or modeled lower bound negative violations. … Mean normalized squared RGB error vs true directional diffuse, denominator Σ over sampled channels c²: … Free shared fit better than Sloan 36/36 (17.34% MSE reduction averaged ringing families), never worse all84, but only 2.05% MSE reduction vs uniform.  
*Sources:* [arXiv 2507.09165](https://arxiv.org/abs/2507.09165), [doi 10.1364/JOSAA.18.002448](https://doi.org/10.1364/JOSAA.18.002448), [research.activision.com/publications/2020-03/deringing-spher](https://research.activision.com/publications/2020-03/deringing-spherical-harmonics), [ppsloan.org/publications/shdering.pdf](https://www.ppsloan.org/publications/shdering.pdf) and 1 more in the notes  
*Related:* [offline-gpu-math-workshop/uv-certificate](textures.md#offline-gpu-math-workshop-uv-certificate), [joint-sh-packed-independent-review](#joint-sh-packed-independent-review)  
*Where:* [`mathdot/research/google-l2-sh-positivity-certificate`](https://github.com/kasherdata/Mathdot/tree/0cffe6ad3be18fc6bceadb17a9f423739f4be5f4/mathdot/research/google-l2-sh-positivity-certificate), branch `review/google-l2-sh-positivity-certificate`, commit 0cffe6ad3b, 2026-12-29

<a id="google-layered-fog-transport"></a>
**Layered fog/cloud multiple-scattering transport — macro/micro proof transfer.** Light bouncing many times in layered fog or clouds; single scattering alone is off by 71 % on average.  
*From its notes:* Practical new quality feature candidate: an authored horizontally layered participating medium (large cloud bank, mist layer) under incident illumination along the slab normal, with physically meaningful all-order light scattering rather than an arbitrary ambient boost. … Physical single-scatter-only model outgoing diffuse relative RMS error ranges 21.44% to 99.27%, mean 71.22% over these intentionally varying profiles; thick cloud nearly black if higher orders absent.  
*Sources:* [arXiv 2607.01346](https://arxiv.org/abs/2607.01346), [doi 10.1175/1520-0469(1976](https://doi.org/10.1175/1520-0469(1976), [diglib.eg.org/items/8a3e5350-18b3-46bd-9274-3add5af88c75](https://diglib.eg.org/items/8a3e5350-18b3-46bd-9274-3add5af88c75), [sebh.github.io/publications/egsr2020.pdf](https://sebh.github.io/publications/egsr2020.pdf) and 2 more in the notes  
*Where:* [`mathdot/research/google-layered-fog-transport`](https://github.com/kasherdata/Mathdot/tree/15dcaaf7d67938151c79e13f4d572769d9c62dae/mathdot/research/google-layered-fog-transport), branch `review/google-layered-fog-transport`, commit 15dcaaf7d6, 2026-12-29

<a id="google-math-corpus-inventory-tetra-shape-condition"></a>
**Tetrahedron conditioning guard from longest-edge degeneration result.** Find badly shaped tetrahedra between probes from cheap limits.  
*From its notes:* Do not delete simplices or change engine tetrahedralization. … MainTheorems.lean:738 for every integer n≥2 an explicit nested longest-edge descendant family has decreasing diameter→0 but lacks shape regularity, normalized volume, angle bounds and finite similarity classes; n≥3 unique longest edge, n=2 tie. … DiameterBounds.lean:523 scale-dependent volume lower bound; … Exact E_n(a) similar shapes at even descendant index k=0..24 computed from source coordinate formula for n=2..5.  
*Sources:* [arXiv 2609.29153](https://arxiv.org/abs/2609.29153), [arXiv 2611.13588](https://arxiv.org/abs/2611.13588), [arXiv 2609.38871](https://arxiv.org/abs/2609.38871), [arXiv 2610.38197](https://arxiv.org/abs/2610.38197) and 2 more in the notes  
*Related:* [flt-lightmap-tetra-dual-basis](#flt-lightmap-tetra-dual-basis)  
*Where:* [`mathdot/research/google-math-corpus-inventory/tetra-shape-condition`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/google-math-corpus-inventory/tetra-shape-condition), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="google-qmc-lightmapper"></a>
**Digital nets for lightmap ray generation — research only.** Better spread rays for lightmaps: use the known scrambled Sobol points, not the new construction.  
*From its notes:* The public July 2026 Artin–Schreier construction is real mathematics with a useful numerical target: offline lightmap ray directions. … The new prime-base construction is HOLD versus conventional scrambled binary Sobol. … No production patch, runtime FPS claim, GPU execution, or Lean execution. … Result: ordinary Sobol is strong at existing power-of-two ray budgets, prime-base AS and simpler Faure sometimes win at chosen prime powers but fail to dominate the strongest comparator.  
*Sources:* [arXiv 2607.15141](https://arxiv.org/abs/2607.15141)  
*Related:* [google-math-corpus-inventory/progressive-triangle-sampling](math.md#google-math-corpus-inventory-progressive-triangle-sampling)  
*Where:* [`mathdot/research/google-qmc-lightmapper`](https://github.com/kasherdata/Mathdot/tree/c3be73643750216a8eed685ab915babc9c163ff3/mathdot/research/google-qmc-lightmapper), branch `review/google-qmc-lightmapper`, commit c3be736437, 2026-12-29

<a id="guarded-sh-normal-moments"></a>
**Guarded diffuse SH normal-footprint moments (research only).** Baked diffuse light averaged over a bumpy normal map, from stored normal moments, instead of one average normal.  
*From its notes:* HOLD renderer default / actual texture integration. … Exact raw linear average of existing second-order lightmap-capture SH diffuse polynomial over a known authored unit-normal texture footprint under one constant orthonormal TBN and constant probe. … Constant moment=1; equivalent first and symmetric second moment with trace1. … Zero observed bound violations and maximum accepted normalized error ~.00414.  
*Sources:* [graphics.stanford.edu/papers/envmap/envmap.pdf](https://graphics.stanford.edu/papers/envmap/envmap.pdf), [cs.columbia.edu/cg/pdfs/123-normalmap.pdf](https://www.cs.columbia.edu/cg/pdfs/123-normalmap.pdf)  
*Related:* [joint-sh-packed-independent-review](#joint-sh-packed-independent-review)  
*Where:* [`mathdot/research/guarded-sh-normal-moments`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/guarded-sh-normal-moments), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="octahedral-solid-angle-downsample"></a>
**Exact solid-angle octahedral mip hierarchy.** Sky mipmaps weighted by true area on the sphere: 20 % less error over many cases, but 15 of 168 get worse.  
*From its notes:* A promising opt-in alternative for intermediate probe/sky filtering, not a claim of universal sharper reflections. … At same comparison sample counts and LOD, method4 aggregate RMSE norm across 168 nonconstant channel/scenario statistics is 0.802× method0 (19.8% smaller), 153/168 wins, but 15 regress. … Uniform box method3 0.805×,147 wins, so area has only modest incremental aggregate advantage over actual raster ordinary 2x. … Exact J mixed method1 .981×,143 wins; method2 .979×,142.  
*Sources:* [activision.com/cdn/research/paper_egsr.pdf](https://www.activision.com/cdn/research/paper_egsr.pdf)  
*Related:* [gln-oct-spherical-energy](#gln-oct-spherical-energy)  
*Where:* [`mathdot/research/octahedral-solid-angle-downsample`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/octahedral-solid-angle-downsample), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="octahedral-solid-angle-filtering"></a>
**Octahedral reflection mip Jacobian — HOLD general adoption.** The theory of that; no general change advised.  
*From its notes:* effects/octmap_downsampler.glsl # and raster #: four bilinear reads of quadratic B-spline recurrence, approximate weight 1/(1+/d.z/)^3 normalized and blended half uniform. … effects/octmap_roughness.glsl # and raster #: GGX sample PDF and mip based on average 4π/N². … Local correction b=.9375 rough .65/.9 wins19/24 nonconstant field/sample groups but worst4.14% regression; unpadded highly mixed; no universal gate from roughness+border. … No PC, hardware, engine or main modification.  
*Sources:* [dcgi.fel.cvut.cz/wp-content/wpallimport-dist/publications/pd](https://dcgi.fel.cvut.cz/wp-content/wpallimport-dist/publications/pdf/publications-2008-krivanek-cgf-rts-paper.pdf), [activision.com/cdn/research/paper_egsr.pdf#page=4](https://www.activision.com/cdn/research/paper_egsr.pdf#page=4), [github.com/openai/math/blob/main/preprints/The-higher-dimens](https://github.com/openai/math/blob/main/preprints/The-higher-dimensional-Erdos-distinct-distances-conjecture-September-23-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/Deterministic-non](https://github.com/openai/math/blob/main/preprints/Deterministic-nonbipartite-Ramanujan-graphs-in-every-fixed-degree-September-23-2026/paper.pdf) and 10 more in the notes  
*Where:* [`mathdot/research/octahedral-solid-angle-filtering`](https://github.com/kasherdata/Mathdot/tree/3320465ac39f8c815fe16420bdb47c71b5730be1/mathdot/research/octahedral-solid-angle-filtering), branch `review/octahedral-solid-angle-filtering`, commit 3320465ac3, 2026-12-28

<a id="octahedral-solid-angle-mips"></a>
**Solid-angle exact octahedral radiance mip reduction — research-only HOLD.** Exact version of the same; research only.  
*From its notes:* Isidoro, Angular Extent Filtering with Edge Fixup (SIGGRAPH 2005), ; … Scope guard: explicit authored-cell-mean-linear-radiance metadata (cannot infer from point samples), finite nonnegative ≤65504 values, dimensions =4096, exact 2× chain, integer aligned interior border at every level, 0.5≤interior width fraction≤1, no unsupported format. … Area total 4π error =2.67e−14, child additivity =1.67e−16; normalized source spherical energy delta =3.42e−15.  
*Sources:* [doi 10.1109/TBME.1983.325207](https://doi.org/10.1109/TBME.1983.325207), [cg.ivd.kit.edu/publications/2013/Dissertation_Engelhardt_201](https://cg.ivd.kit.edu/publications/2013/Dissertation_Engelhardt_2013.pdf), [history.siggraph.org/wp-content/uploads/2023/01/2005-Talks-I](https://history.siggraph.org/wp-content/uploads/2023/01/2005-Talks-Isidoro_Angular-Extent-Filtering-with-Edge-Fixup-for-Seamless-Cubemap-Filtering.pdf)  
*Where:* [`mathdot/research/octahedral-solid-angle-mips`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/octahedral-solid-angle-mips), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="positive-atmosphere-block-transport"></a>
**Positive spherical multiple-scattering transport: block resolvent with residual certificate.** Sky with many bounces between air layers and ground, solved with a proven leftover error.  
*From its notes:* L745–762 has Rayleigh/Mie and ground color artist parameters; … Coarse 10×25 atmosphere +25 ground=275 states. … Finer 15×37 +37=592, 12 azimuth samples, 22 path segments. … Starting at q, monotone lower iterates bounded by exact solution: because q≤x, d≥0 when residual nonnegative and x_new≤x; future residual=(K-B)d≥0.  
*Sources:* [diglib.eg.org/items/8a3e5350-18b3-46bd-9274-3add5af88c75](https://diglib.eg.org/items/8a3e5350-18b3-46bd-9274-3add5af88c75), [diglib.eg.org/items/0af15b7c-795a-4cca-97d3-4cc9b99126e4](https://diglib.eg.org/items/0af15b7c-795a-4cca-97d3-4cc9b99126e4), [ebruneton.github.io/precomputed_atmospheric_scattering/atmos](https://ebruneton.github.io/precomputed_atmospheric_scattering/atmosphere/functions.glsl.html)  
*Related:* [structured-layer-bounce-solve](materials.md#structured-layer-bounce-solve)  
*Where:* [`mathdot/research/positive-atmosphere-block-transport`](https://github.com/kasherdata/Mathdot/tree/214e92fd58fb19a95d7a1b9016fae192d3e10d37/mathdot/research/positive-atmosphere-block-transport), branch `review/positive-atmosphere-block-transport`, commit 214e92fd58, 2026-12-29

<a id="positive-marginal-diffuse-gi"></a>
**Positive marginal-preserving static diffuse GI with bounded compressed multibounce tail.** Stored bounced light for unmoving rooms with all bounces, compressed so that energy stays right. Promising beside live light; not run on a card.  
*From its notes:* Independent lower-sample bake changes full discrete solution mean RGB L2 .187%/.208%, worst .304%/.277%. … At .012 exact2+tail 20/20 per room admit 2% maximum full-scene peak radiance per-component error certificate using surface-response + gamma range; max actual peak error .1108%/.1483%; max bound1.0046%/1.9912%. … Strong exact truncated one/two/four/eight bounce baseline furnished55.84/32.52/11.81/1.71% relative indirect error, alcove59.03/36.80/15.29/2.99%.  
*Sources:* [lightfield.stanford.edu/papers/rad/](https://lightfield.stanford.edu/papers/rad/), [jojendersie.de/wp-content/uploads/2013/06/picrgi_i3d16_autho](https://jojendersie.de/wp-content/uploads/2013/06/picrgi_i3d16_author.pdf), [arisilvennoinen.github.io/Projects/RTGI/index.html](https://arisilvennoinen.github.io/Projects/RTGI/index.html), [research.nvidia.com/publication/2021-06_restir-gi-path-resam](https://research.nvidia.com/publication/2021-06_restir-gi-path-resampling-real-time-path-tracing) and 2 more in the notes  
*Where:* [`mathdot/research/positive-marginal-diffuse-gi`](https://github.com/kasherdata/Mathdot/tree/2284aeeeac6691a9d40269f379916e21291195d4/mathdot/research/positive-marginal-diffuse-gi), branch `review/positive-marginal-diffuse-gi`, commit 2284aeeeac, 2026-12-29

<a id="proof-hg-azimuth-curvature"></a>
**Azimuth-curvature finite-cone HG specialist, complementary to spectral method — RESEARCH/HOLD.** Fog light from a wide lamp: correct the center direction by curvature.  
*From its notes:* Native environment anisotropy UI nominally -0.9..0.9 (environment.cpp); .97 fixtures intentionally adverse beyond UI. … Retain both as complementary specialists; no claim of new HG theory. … Gate B=.001 Q gives =.1% relative error measured against true positive mean. … Nonuniform counterexample half-cap radiance, normalized to same total, g=.9 theta=.03 rad alpha=.1 degree: numeric uniform guard would pass yet error .555%, so contract check required, not just curvature check.  
*Sources:* [doi 10.1086/144246](https://doi.org/10.1086/144246), [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/lake-manifest.json), [raw.githubusercontent.com/leanprover-community/mathlib4/56a0](https://raw.githubusercontent.com/leanprover-community/mathlib4/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Analysis/Calculus/Taylor.lean)  
*Where:* [`mathdot/research/proof-hg-azimuth-curvature`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-hg-azimuth-curvature), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-triangular-disk-sampling"></a>
**Family 090: finite triangular disk sampling, with native SSAO pattern controls.** Sample points on a disc in a triangular pattern, compared with the engine's ambient occlusion pattern. Model only.  
*From its notes:* 6-sample triangular lowers modeled error 40.27% and temporal error 53.92%, both stronger than golden baseline on pooled set, and no observed individual seed-family RMSE regression vs native. … At10 samples, triangular average only2.71% improvement, adverse radial-ring error 16.05% and69.01% worse than native; golden or radialized stronger in pooled. … At24, triangular saves39.09% spatial and32.69% temporal, golden wins spatial (47.02%), triangular wins temporal.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/An-atomic-certificate-for-triangular-lattice-universal-optimality-September-26-2026/build/main.tex), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/090.md)  
*Related:* [ssao-radial-moment-cubature](#ssao-radial-moment-cubature)  
*Where:* [`mathdot/research/proof-triangular-disk-sampling`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-triangular-disk-sampling), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="ray-sharing-control-variate"></a>
**Ray sharing without exact hit identity: bounded-support positive and unbiased paired controls (HOLD).** Share light rays between neighbors as a guess and correct with a few own rays, so that the mean stays right.  
*From its notes:* Its detailed GI probe-residual failure (cached probes left 89–92% variance and shifted brightness) motivates a separate mathematically correct experiment, not a patch or re-evaluation of their actual ray tracer. … Image-space Control Variates, Kettunen et al. gradient-domain path tracing, Peherstorfer et al. multifidelity Monte Carlo, ReSTIR GI, GRIS. … Group budget control: 4×4 receivers, source anchor one geometry-receiver, 8 rays/pixel budget =128 group rays (M23+15×7);  
*Sources:* [cs.dartmouth.edu/~wjarosz/publications/rousselle16image.html](https://cs.dartmouth.edu/~wjarosz/publications/rousselle16image.html), [mediatech.aalto.fi/publications/graphics/GPT/kettunen2015sig](https://mediatech.aalto.fi/publications/graphics/GPT/kettunen2015siggraph_paper.pdf), [kiwi.oden.utexas.edu/papers/multi-fidelity-monte-carlo-peher](https://kiwi.oden.utexas.edu/papers/multi-fidelity-monte-carlo-peherstorfer-willcox-gunzburger.pdf), [research.nvidia.com/publication/2021-06_restir-gi-path-resam](https://research.nvidia.com/publication/2021-06_restir-gi-path-resampling-real-time-path-tracing) and 1 more in the notes  
*Where:* [`mathdot/research/ray-sharing-control-variate`](https://github.com/kasherdata/Mathdot/tree/c1c21eb4c8f5029eac02af2dd069669704fff634/mathdot/research/ray-sharing-control-variate), branch `review/grumbus-ray-sharing-control-variate`, commit c1c21eb4c8, 2026-12-30

<a id="rectangular-fog-angular-integration"></a>
**Rectangular volumetric light: HG spherical boundary integral.** Fog lit by a rectangular lamp with forward scattering, along the edges of the lamp.  
*From its notes:* Prior strong primary work: Ureña, Fajardo & King An Area-Preserving Parametrization for Spherical Rectangles (2013), native solid-angle reference; maps uniform sample grid to spherical rectangle for standard sampling. … Midpoint relative error ≤(pmax−pmin)/(2pmin) (pmin0); exact-real guard, F32 outward intervals still needed. … Boundary rational GL8×2 at same 64 evaluations is much more accurate than standard planar area GL8×8 on the synthetic set.  
*Sources:* [ugr.es/~curena/publ/2013-egsr/](https://www.ugr.es/~curena/publ/2013-egsr/), [pbr-book.org/4ed/Volume_Scattering/Phase_Functions](https://www.pbr-book.org/4ed/Volume_Scattering/Phase_Functions)  
*Related:* [proof-rect-solid-angle-stability](materials.md#proof-rect-solid-angle-stability)  
*Where:* [`mathdot/research/rectangular-fog-angular-integration`](https://github.com/kasherdata/Mathdot/tree/df6f50b639374cdb246f08174ffe3f7165a6e3c5/mathdot/research/rectangular-fog-angular-integration), branch `review/grumbus-rectangular-fog-angular-integration`, commit df6f50b639, 2026-12-29

<a id="spherical-atmosphere-optical-columns"></a>
**Spherical atmospheric optical-column bounds and compact profile LUT.** Air along any sun ray on a round planet with proven limits, and a small table.  
*From its notes:* Hillaire, A Scalable and Production Ready Sky and Atmosphere Rendering Technique, 2020. … Separate transmittance, approximate multiple-scattering and sky/aerial perspective representations; ground through space; adjustable computation. … L771–788 uses empirical common air-mass factor 1/(μ+0.15(3.885+54.5 μ)^(-1.253)), μ=max(0,up·view). … Since exp(-h/H) is decreasing for H0, the exponential of chord gives a lower integrand and exponential of tangent gives an upper integrand.  
*Sources:* [doi 10.1111/j.1467-8659.2008.01245.x](https://doi.org/10.1111/j.1467-8659.2008.01245.x), [diglib.eg.org/items/8a3e5350-18b3-46bd-9274-3add5af88c75](https://diglib.eg.org/items/8a3e5350-18b3-46bd-9274-3add5af88c75), [ebruneton.github.io/precomputed_atmospheric_scattering/index](https://ebruneton.github.io/precomputed_atmospheric_scattering/index.html)  
*Where:* [`mathdot/research/spherical-atmosphere-optical-columns`](https://github.com/kasherdata/Mathdot/tree/1c3a97cbeb4f9949cc1e9a5e90321a16601840d1/mathdot/research/spherical-atmosphere-optical-columns), branch `review/spherical-atmosphere-optical-columns`, commit 1c3a97cbeb, 2026-12-29

<a id="spherical-positive-transport-quadrature"></a>
**Positive transport-functional quadrature for authored scattered directions.** Positive weights for irregular light directions with an error limit; ordinary fitting is stronger.  
*From its notes:* Mathematical error certificate is useful; ordinary fully corrected sparse moment fitting and spherical QR remain stronger baselines, and high-frequency lighting defeats the limited spectral promise. … An, Hu & Yuan, An Optimization Approach to Weight Collocation for Scattered Spherical Data, arXiv:2607.20085v1, 2026-07-22 (author-provided public manuscript, CC BY-NC-SA 4.0; no text/code copied into implementation). … Original projected-gradient acceleration and backtracking;  
*Sources:* [arXiv 2607.20085](https://arxiv.org/abs/2607.20085), [arXiv 2608.11915](https://arxiv.org/abs/2608.11915), [arXiv 2606.22880](https://arxiv.org/abs/2606.22880)  
*Where:* [`mathdot/research/spherical-positive-transport-quadrature`](https://github.com/kasherdata/Mathdot/tree/c67bcb2ae59732476109907e1b7feffc8e8ded67/mathdot/research/spherical-positive-transport-quadrature), branch `review/spherical-positive-transport-quadrature`, commit c67bcb2ae5, 2026-12-30

<a id="ssao-radial-moment-cubature"></a>
**SSAO paired disk radial moment cubature — CPU research, HOLD.** Better spread sample pairs for ambient occlusion at equal count. Model only.  
*From its notes:* Two rings reduce average MAE 39.6% discovery, 39.5% holdout against native raw tap pattern. … Ordinary stratified wins heldout aggregate (43.1% lower error than native). … Two rings also regress heldout small islands (.015433 vs native .010406) and temporal error proxy at several families e.g. slope .001728 vs native .000959, noise .025581 vs .018514. … Worst heldout smooth and radial smooth errors also regress against native.  
*Sources:* [belcour.github.io/blog/research/publication/2019/06/17/sampl](https://belcour.github.io/blog/research/publication/2019/06/17/sampling-bluenoise.html), [research.nvidia.com/publication/2012-06_scalable-ambient-obs](https://research.nvidia.com/publication/2012-06_scalable-ambient-obscurance)  
*Related:* [proof-triangular-disk-sampling](#proof-triangular-disk-sampling)  
*Where:* [`mathdot/research/ssao-radial-moment-cubature`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/ssao-radial-moment-cubature), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="stained-glass-shafts"></a>
**Colored shafts through stained glass: visible airborne light, not just the floor.** Colored light shafts through stained glass in hazy air; ordinary sampling of a colored light already makes the big difference. Built by us as MathdotStainedGlass (branch).  
*From its notes:* Quality recommendation: add colored transmitted volumetric lighting where authored windows project into known indoor haze; ordinary colored light-volume sampling makes the largest appearance difference. … Two matched 256×176 views (45,056 camera rays each), actual previous window grid, camera and finite source shift. … Broad source still admits algebra, but angular8 error worsens ~9×; extra angular directions multiply actual interval workload (12² more costly than 32-depth step).  
*Sources:* [pbr-book.org/3ed-2018/Volume_Scattering/The_Equation_of_Tran](https://www.pbr-book.org/3ed-2018/Volume_Scattering/The_Equation_of_Transfer), [pbr-book.org/4ed/Volume_Scattering/Transmittance](https://www.pbr-book.org/4ed/Volume_Scattering/Transmittance), [research.nvidia.com/sites/default/files/pubs/2013-07_Imperfe](https://research.nvidia.com/sites/default/files/pubs/2013-07_Imperfect-Voxelized-Shadow/ivsv.pdf), [research.nvidia.com/publication/2011-02_colored-stochastic-s](https://research.nvidia.com/publication/2011-02_colored-stochastic-shadow-maps)  
*Related:* [virtual-spectral-stained-shafts](#virtual-spectral-stained-shafts), [c/stained-glass-daylight](nature.md#c-stained-glass-daylight), [stained-glass-transmission](shadows.md#stained-glass-transmission)  
*Where:* [`mathdot/research/stained-glass-shafts`](https://github.com/kasherdata/Mathdot/tree/5c38a10fc27cf91ff5b14c010a355e528ac6de9d/mathdot/research/stained-glass-shafts), branch `review/grumbus-stained-glass-shafts`, commit 5c38a10fc2, 2026-12-30

<a id="virtual-spectral-stained-shafts"></a>
**Virtual spectral stained-glass shafts in heterogeneous air.** Stained glass shafts by wavelength; 31 bands are the strongest way.  
*From its notes:* Visible quality specialist, no native implementation or GPU claim. … Known authored window spectral transmission and two known heterogeneous medium density fields are required. … Reference uses 401 midpoint wavelengths (380..780nm) on the same table; tested direct quadrature independent and table error separately. … 9 and 31 midpoint band tables have same runtime storage in this experiment, lower preprocessing cost; one could build dense integration offline if spectra fixed.  
*Sources:* [diglib.eg.org/items/0af15b7c-795a-4cca-97d3-4cc9b99126e4](https://diglib.eg.org/items/0af15b7c-795a-4cca-97d3-4cc9b99126e4), [ebruneton.github.io/precomputed_atmospheric_scattering/atmos](https://ebruneton.github.io/precomputed_atmospheric_scattering/atmosphere/functions.glsl.html), [jcgt.org/published/0002/02/01/](https://www.jcgt.org/published/0002/02/01/), [jcgt.org/published/0014/01/01/paper.pdf#page=3](https://jcgt.org/published/0014/01/01/paper.pdf#page=3)  
*Related:* [stained-glass-shafts](#stained-glass-shafts), [spectral-stained-glass-pairs](materials.md#spectral-stained-glass-pairs)  
*Where:* [`mathdot/research/virtual-spectral-stained-shafts`](https://github.com/kasherdata/Mathdot/tree/124a60e17599b7eec490cb7ce75b493cf7a32499/mathdot/research/virtual-spectral-stained-shafts), branch `review/virtual-spectral-stained-shafts`, commit 124a60e175, 2026-12-30

### Right but tiny (1)

<a id="google-math-corpus-inventory-positive-directional-subframe"></a>
**Positive directional moment subframe: useful exact finite lemma, no general lighting acceleration.** Nine of many directions can carry the same light moments. No use found.  
*From its notes:* Related arXiv:2101.03658 WLSFrameQuad.lean:275 assumes actual spherical MZ sampling. … We use elementary finite positive Carathéodory elimination for already-authored discrete directional distributions with normalized weights. … Moment vector (1,x,y,z,x²,y²,xy,xz,yz); z²=1−x²−y². … On sharp threshold functions (not polynomial), moment compression has max absolute error .3314 and 1,603 individual regressions vs equal-count systematic resampling.  
*Sources:* [arXiv 2511.15425](https://arxiv.org/abs/2511.15425), [arXiv 2101.03658](https://arxiv.org/abs/2101.03658), [github.com/google-deepmind/formal-papers-2025/blob/2b76adaae](https://github.com/google-deepmind/formal-papers-2025/blob/2b76adaaed316373e74e4d8467083fc1f8d8b6c7/arxiv/2511.15425/Papers/arxiv_2511_15425/FrameSubsampling.lean#L586), [github.com/google-deepmind/formal-papers-2021/blob/44d59df0a](https://github.com/google-deepmind/formal-papers-2021/blob/44d59df0aa601f2129f6a1eab8d44caedfddbccc/arxiv/2101.03658/Papers/arxiv_2101_03658/WLSFrameQuad.lean#L275)  
*Where:* [`mathdot/research/google-math-corpus-inventory/positive-directional-subframe`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/google-math-corpus-inventory/positive-directional-subframe), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Failed (4)

<a id="hamls-directional-light-reconstruction"></a>
**Directional lighting reconstruction from irregular sample directions.** Rebuild light from uneven directions by a new local fit: an ordinary regularized fit wins most equal tests.  
*From its notes:* Offline high-band directional appearance reconstruction may be worthwhile at larger bandwidths, but strong global regularized least squares wins most of our equal-order tests. … L=6,10, 280/700 directions, uniform, 90% north-cap cluster plus 10% uniform, or remove north cap z.35. … The code stores 24×grid sparse tap IDs/weights (ideal 8 bytes/tap, 23,040 or 52,992 bytes), versus direct global precomputed coefficient map 54,880 or 338,800 bytes at 32-bit (not QR's actual storage).  
*Sources:* [arXiv 2609.39200](https://arxiv.org/abs/2609.39200)  
*Where:* [`mathdot/research/hamls-directional-light-reconstruction`](https://github.com/kasherdata/Mathdot/tree/69f417b600168a1d36f99ee8dcafa5feacca9408/mathdot/research/hamls-directional-light-reconstruction), branch `review/hamls-directional-light-reconstruction`, commit 69f417b600, 2026-12-30

<a id="l2-sh-neutral-additive-challenge"></a>
**Optional neutral additive positivity correction for L2 irradiance.** Repair negative baked light by adding neutral light: the known damping is stronger overall.  
*From its notes:* Necessary for any zero-mean common correction, not merely L2: sphere mean of min_i f_i must be nonnegative. … A channel identically zero forces δ≥0 and zero mean implies δ≡0. … For L≤2, six canonical axes equally weighted have exact zero non-DC basis sum. … Do not apply neutral projection by default; it preserves linear color differences at expense of more luminance shape error and can be provably infeasible.  
*Sources:* [ppsloan.org/publications/shdering.pdf](https://www.ppsloan.org/publications/shdering.pdf)  
*Where:* [`mathdot/research/l2-sh-neutral-additive-challenge`](https://github.com/kasherdata/Mathdot/tree/7d3b3a228cd9863e129f6fc2b95e700c444bced7/mathdot/research/l2-sh-neutral-additive-challenge), branch `review/grumbus-l2-sh-neutral-additive-challenge`, commit 7d3b3a228c, 2026-12-29

<a id="sky-directional-ao-moment-hold"></a>
**Screen-space directional AO first-moment correction: useful ideal identity, HOLD sampled renderer.** Directional ambient shadow corrected by its first moment: right in theory, not with real samples.  
*From its notes:* Public directional GTAO is still a plausible optional quality feature for real scenes; do not promise speed/fidelity improvement until an actual native benchmark. … L177–211 obscurance = positive normal projection above horizon bias times quadratic distance falloff, weighted average plus halo suppression. … If n_z=b≥0 and horizon h, lower bound is max(h,atan2(-a,b)); upper π/2. … More sampling 8×4 improves scalar but does not change raw vs bent conclusion.  
*Sources:* [research.activision.com/publications/archives/atvi-tr-16-01p](https://research.activision.com/publications/archives/atvi-tr-16-01practical-realtime-strategies-for-accurate-indirect-occlusion), [github.com/GameTechDev/XeGTAO](https://github.com/GameTechDev/XeGTAO), [rdimitrov.twistedsanity.net/HBAO_SIGGRAPH08.pdf](https://rdimitrov.twistedsanity.net/HBAO_SIGGRAPH08.pdf)  
*Where:* [`mathdot/research/sky-directional-ao-moment-hold`](https://github.com/kasherdata/Mathdot/tree/7a8d675cb95cd73e39e095d379a41c21738c6dec/mathdot/research/sky-directional-ao-moment-hold), branch `review/sky-directional-ao-moment-hold`, commit 7a8d675cb9, 2026-12-29

<a id="true-render-around-hero-2026-12-31"></a>
**A path-traced circle around the main character.** Path tracing only a circle around the main character, compared with Blender Cycles. From 10 to 14 m away the engine with shadows from every lamp already comes very close (2.6 % of pixels clearly different at night, 52.9 % without lamp shadows). Includes what the engine lacks for ray tracing, denoisers, licenses and estimated cost. Also: splitting triangles to one per pixel shows only on rough ground, and polished floors match with a corrected lamp formula and glints (branch review/claude-lamp-reflections).  
*From its notes:* Possible, but not worth building for a camera 10 to 14 m away. … Lamp shadows alone remove 95 % of the clearly different pixels at night (52.9 to 2.6 %). … It shows as a dark blotch when the outside lacks lamp shadows (36 %), and could show on polished floors (22 %). … That gives roughly 2.9 ms per million pixels on the RTX 5090 and 19 ms on the RX 9060 XT, everything in that game included, with two bounces.  
*Sources:* [github.com/NVIDIA-RTX/godot](https://github.com/NVIDIA-RTX/godot), [gpuopen.com/amd-fsr-rayregeneration/](https://gpuopen.com/amd-fsr-rayregeneration/), [github.com/NVIDIA-RTX/NRD](https://github.com/NVIDIA-RTX/NRD), [techspot.com/news/114194-radeon-rx-9070-xt-really-faster-tha](https://www.techspot.com/news/114194-radeon-rx-9070-xt-really-faster-than-rtx.html) and 3 more in the notes  
*Where:* [`mathdot/research/true-render-around-hero-2026-12-31`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/true-render-around-hero-2026-12-31), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

## Only for Godot

### Built (3)

<a id="c-picture-quality-138"></a>
**Brief 138 — corrected SDFGI.** SDFGI integrates its probe directions wrongly. Fixed, the error under a white sky falls from 27.7 % to 0.1 % at no cost. Switch.  
*From its notes:* This is a numerical approximation, not a rendered scene. … The supplied PC and software-renderer brief reports white-sky error 27.7%→0.1% and the SDFGI passes 0.653→0.646 ms on RX 9060 XT. … For the graphical gate, run the supplied research checks/round19/godot/gi.gd after enough frames to converge the probe history, compare to the ordinary sky light, repeat the enabled/disabled and old engine runs with identical settings, and check the 1% white-sky target and actual pass timing.  
*Where:* [`mathdot/checks/picture-quality-138`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/picture-quality-138), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="c-sdfgi-sky-energy"></a>
**Sky energy in SDFGI.** SDFGI multiplies the sky by the background energy twice. Switch that corrects it.  
*From its notes:* rendering/global_illumination/sdfgi/mathdot_correct_sky_energy (off by default, restart needed) makes the sky light that SDFGI reads follow Environment.background_energy_multiplier. … The fault: the radiance map of the sky is drawn with the multiplier already in it, and SDFGI multiplies by it again. … The map is also not drawn again when only the multiplier changes. … So SDFGI's sky light carries the multiplier the map happened to be drawn with.  
*Related:* [sdfgi-linear-bg-color](#sdfgi-linear-bg-color)  
*Where:* [`mathdot/checks/sdfgi-sky-energy`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/sdfgi-sky-energy), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="sdfgi-linear-bg-color"></a>
**Independent SDFGI colored-background linear-light correction.** SDFGI took a colored background without converting it; error fell from .045 to .0003. Part of Mathdot's bounced light repairs.  
*From its notes:* In the separate SDFGI #138 Vulkan investigation, source review found BG_COLOR passes raw sRGB Color to SDFGI (gi.cpp), but ordinary ambient and BG_CLEAR_COLOR convert to linear. … This is independent of #138 directional/normalization or SKY cached brightness handling. … Guard review for timeline/cost; no merge of #138/#137/#141. … Town A3.366/3.347/3.3225 vs B3.375/3.3535/3.329ms; small pre-existing scene stochastic workload variation (~13k primitives out of6.5M).  
*Related:* [c/sdfgi-sky-energy](#c-sdfgi-sky-energy)  
*Where:* [`mathdot/research/sdfgi-linear-bg-color`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/sdfgi-linear-bg-color), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Ran on a graphics card (2)

<a id="sdfgi-bg-color-current-gate"></a>
**Current-base independent SDFGI BG_COLOR regression — test-only review.** Second check of the background color repair on another build.  
*From its notes:* Exact base four files: gi.cpp # (L1351–53 conditional, L3519 startup setting), gi.h # (L708 false), rendering_server.cpp # (L3825 restart-required false), ProjectSettings.xml # (L3156 docs). … This feature is not waiting for promotion. … Legacy must visibly miss (max =10 code) and opt-in must match within 2 output codes and reduce mean linear spectral error at least 80%. … Analyzer reports explicit error/timing but no GPU speed claim.  
*Where:* [`mathdot/research/sdfgi-bg-color-current-gate`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/sdfgi-bg-color-current-gate), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="sdfgi138-vulkan-calibration"></a>
**#138 SDFGI directional and normalization gate, actual Radeon.** Direction and brightness of SDFGI measured on a Radeon card; the sky was used at the wrong strength.  
*From its notes:* HOLD combined renderer change; significant physical correctness result and independent sky-cache defect. … 5 history can remain up to4.91% white error, so a 1% criterion cannot generalize. … Excludes probe interpolation/spatial leaks. ray-box-reference.cjs independent cosine-weighted 256×512 and512×1024 ray-box half-space integration, max difference9.35e-5; true visibility at five panel positions [0.76713753,0.30465889,0.70763397,0.98586655,0.68879128].  
*Where:* [`mathdot/research/sdfgi138-vulkan-calibration`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/sdfgi138-vulkan-calibration), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Works on paper (10)

<a id="box-uv2-chart-axis-corrections"></a>
**BoxMesh UV2 two independent axis corrections (actual native arrays).** Lightmap charts of BoxMesh overlap for some shapes, because width and depth are swapped twice. A small, clear engine fault.  
*From its notes:* Actual native official Godot 4.8.stable.official.6b1d9928d BoxMesh UV2 arrays and native ArrayMesh narrow UV2 roundtrip. … V = 2(height_v+padding_v) + (1−u2)width_v. … All 32 overlap pairs have positive area inside actual native hint, largest520px² (8×1×2, subdivisions0,3,1, front/back). … Native size4×.25×.2, equal subdivision0 exact hint24×28, bottom min .24/max98.25px/m, anisotropy409.36; after bottom rotation min4.8/max4.9123, ratio1.0234, like other existing faces.  
*Where:* [`mathdot/research/box-uv2-chart-axis-corrections`](https://github.com/kasherdata/Mathdot/tree/564afcade00cc9e8079f13f7cc535387ea1d1aa2/mathdot/research/box-uv2-chart-axis-corrections), branch `review/box-uv2-chart-axis-corrections`, commit 564afcade0, 2026-12-29

<a id="flt-lightmap-tetra-dual-basis"></a>
**Lightmap tetrahedral barycentric coordinates: robust local dual map (HOLD cache; QA useful).** Steadier weights in thin tetrahedra between light probes. A cache of them isn't worth it.  
*From its notes:* No renormalization of clamped weights, including exterior BSP selections. … Current setter lightmap_set_probe_capture_data L2164–2177 replaces points/tetrahedra; any persistent geometry map must be versioned to lightmap RID/data revision and invalidated atomically here and on free, not global node number. … Neither cache nor source patch implemented. … Proof finds finite separating subset L63–76, then solves rational linear system L91–108.  
*Sources:* [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_Module_Basis_repr_mem_range_ratCast_of_forall_dual.lean#L136-L144), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_Algebra_isUnit_det_dual_mul_of_bijective.lean#L48-L54), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_ModularCurve_exists_basis_periodLattice_linearIndependent_real_span_eq_top.lean#L225-L232)  
*Related:* [google-math-corpus-inventory/tetra-shape-condition](#google-math-corpus-inventory-tetra-shape-condition)  
*Where:* [`mathdot/research/flt-lightmap-tetra-dual-basis`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/flt-lightmap-tetra-dual-basis), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="gln-ssil-signed-gauge"></a>
**GLₙ positive-cone transfer: signed SSIL firefly compression with bounded chroma.** The bright-spot limit in screen-space bounced light can break on negative colors; a safe version keeps the hue.  
*From its notes:* Distinct extension to root's earlier SSIL zero-obscurance tap/gauge concern, not an engine edit. … Actual negative-light game repro and artist semantics required. … Binary16 rounding normal relative u=2^-11 (+half subnormal quantum), absolute component error ≤uρ/β+tiny. … Recommended starting β=1/32; half inverse denominator margin≥.03515625 ideal plus arithmetic/normalization allowances, individual output before intensity ≤(ρ/β)(1+u)/(1−ρ−uρ/β), ~865, intensity≤16 gives 13.9k 65504.  
*Sources:* [github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergForms/HodgeMetric/GaussUnits/Potential/Bernstein.lean)  
*Where:* [`mathdot/research/gln-ssil-signed-gauge`](https://github.com/kasherdata/Mathdot/tree/f126a9f8d556134623459504e23935b5966ff541/mathdot/research/gln-ssil-signed-gauge), branch `review/grumbus-gln-ssil-signed-gauge`, commit f126a9f8d5, 2026-12-29

<a id="google-jnlm-shared-weights"></a>
**Google proof transfer: share lightmap JNLM weights across SH channels and tile patch values.** The lightmap denoiser computes the same weights for each light channel; share them for faster bakes with the same result.  
*From its notes:* Proposed first native bake-speed optimization, same existing internal denoiser, not a new denoiser or frame-generation filter. … It potentially frees offline light-bake budget for more rays, but no actual GPU timing or game FPS improvement measured. … 765 onward authentic 2D grid extension, error lower bound. … Tile cache2×196 reads per8×8 group =6.125 L0 reads per output, ~94% fewer patch reads vs fused and ~98.4% vs current SH source arithmetic.  
*Sources:* [arXiv 2505.21546](https://arxiv.org/abs/2505.21546), [benedikt-bitterli.me/nfor/](https://benedikt-bitterli.me/nfor/), [ipol.im/pub/art/2014/120/article.pdf](https://www.ipol.im/pub/art/2014/120/article.pdf)  
*Related:* [jnlm-omitted-mass-challenge](#jnlm-omitted-mass-challenge), [anthropic-grh-lightmap-atlas](#anthropic-grh-lightmap-atlas)  
*Where:* [`mathdot/research/google-jnlm-shared-weights`](https://github.com/kasherdata/Mathdot/tree/36f3de396f101122ab9104c282cd0e95f03dacd1/mathdot/research/google-jnlm-shared-weights), branch `review/google-jnlm-shared-weights`, commit 36f3de396f, 2026-12-29

<a id="lightmap-shared-preparation"></a>
**Directional lightmap shared preparation: bicubic footprint and moment response.** Compute the four smooth-filter positions of a lightmap once for all its layers. Same picture; not timed.  
*From its notes:* Two independent review-only exact-algebra candidates; native GPU equality/timing HOLD. … Thus setting default true is real, not the initial field false). … Candidate prepares once, stores four p coordinates and g0x/g1x/g0y/g1y, evaluates same texture object, sampler, layer arguments, exact same four implicit bilinear texture calls per layer and source weighted-sum arithmetic. … B prepared 3 vec3=9 F32 (36 bytes conceptually), held until possible spec.  
*Sources:* [developer.nvidia.com/gpugems/gpugems2/part-iii-high-quality-](https://developer.nvidia.com/gpugems/gpugems2/part-iii-high-quality-rendering/chapter-20-fast-third-order-texture-filtering), [media.gdcvault.com/gdc2018/presentations/ODonnell_Yuriy_Prec](https://media.gdcvault.com/gdc2018/presentations/ODonnell_Yuriy_PrecomputedGI.pdf)  
*Where:* [`mathdot/research/lightmap-shared-preparation`](https://github.com/kasherdata/Mathdot/tree/c349bc6e6ebeaac1c206a136e288d969231fe1c7/mathdot/research/lightmap-shared-preparation), branch `review/lightmap-shared-preparation`, commit c349bc6e6e, 2026-12-29

<a id="sdfgi-authored-visibility-certificate"></a>
**Certified static wall visibility for probe-grid interpolation (SDFGI candidate).** Bounced light: prove that a static wall lies between a probe and a surface, so no light leaks.  
*From its notes:* Unity APV leak troubleshooting and rendering-layer masks, Unity 6 GI architecture: geometric invalidity, virtual offsets, validity/normal bias, explicit layer restriction. … Our finite rectangle certificates differ from room labels and don't reject across a known portal just because a label differs. … Error relative C_v is ε B(C_b−C_v)/(V+ε B). … This is a sufficient geometric condition, not proof of exact rendered GI or zero false rejection under arbitrary numeric/metadata error.  
*Sources:* [docs.unity.com/en-us/engine/6000.3/manual/lighting-overview/](https://docs.unity.com/en-us/engine/6000.3/manual/lighting-overview/lighting/probevolumes/fixissues/troubleshoot-light-leaks), [unity.com/blog/engine-platform/new-ways-of-applying-global-i](https://unity.com/blog/engine-platform/new-ways-of-applying-global-illumination-in-unity-6), [jcgt.org/published/0008/02/01/](https://jcgt.org/published/0008/02/01/), [jcgt.org/published/0010/02/01/](https://jcgt.org/published/0010/02/01/)  
*Where:* [`mathdot/research/sdfgi-authored-visibility-certificate`](https://github.com/kasherdata/Mathdot/tree/f5b62748bbbdb1c6f232fb6926317035cea29724/mathdot/research/sdfgi-authored-visibility-certificate), branch `review/sdfgi-authored-visibility-certificate`, commit f5b62748bb, 2026-12-29

<a id="ss-depth-mip-ownership"></a>
**Ss depth mip ownership.** The depth mipmaps for ambient occlusion can read the wrong neighbor group at picture edges. A real fault, but invisible when tried.  
*From its notes:* Source-level correctness witness and candidate, native rendering HOLD. … Numerical experiments compare a proposed valid schedule against a separate scalar reference, not versus undefined legacy results. … 8×8 local workgroup, four shared depth layers [4][8][8], mip0 linearization and mip1–3 smart reductions, optional approximate mip4. … Mips3/4 eliminate redundant store candidates (75%/93.75%) and mip3 redundant averages, not a performance timing claim.  
*Sources:* [intel.com/content/www/us/en/developer/articles/technical/ada](https://www.intel.com/content/www/us/en/developer/articles/technical/adaptive-screen-space-ambient-occlusion.html), [registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.html](https://registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.html)  
*Where:* [`mathdot/research/ss-depth-mip-ownership`](https://github.com/kasherdata/Mathdot/tree/3be6c7d6c6f31c5756cd55b2c48be589affd5093/mathdot/research/ss-depth-mip-ownership), branch `review/ss-depth-mip-ownership`, commit 3be6c7d6c6, 2026-12-29

<a id="ssao-depth-interval-visibility-projection"></a>
**SSAO depth quantization: angle/distance intervals and nonworsening visibility projection (HOLD).** Ambient occlusion: treat rounded depth as a small range, so flat walls don't shade themselves.  
*From its notes:* Raw nearest LOD0 depth storage precision and source tap arithmetic are isolated. … This is not a complete native SSAO or physical ambient-occlusion renderer. … Mean absolute visibility error versus isolated unbiased pre-storage reference: … Projection altered 19.97% overall, 64.87% ordinary contact and 18.98% at z50 /14.55% at z100; tight midpoint only26.04% overall, 0.32% at z50, zero at z100.  
*Sources:* [research.nvidia.com/publication/2012-06_scalable-ambient-obs](https://research.nvidia.com/publication/2012-06_scalable-ambient-obscurance)  
*Where:* [`mathdot/research/ssao-depth-interval-visibility-projection`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/ssao-depth-interval-visibility-projection), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="ssil-depth-conditioned-history"></a>
**SSIL surface-conditioned history mip — targeted dynamic indirect-light fidelity research.** Screen-space bounced light mixes near and far surfaces in its blurred history. Built by us as separate_ssil_distances (branch review/claude-ssil-depth, off): false glow behind near lamps is gone.  
*From its notes:* ssil.glsl:185–215 samples CURRENT depth and normal, projects into PREVIOUS color buffer, reads LOD5 unconditionally, tone maps per sample before weighted averaging. … No previous geometry/provenance bound in this tap's color fetch. … Keep rejection separate for native evaluation only. … All 24 initial, shifted and adversarial scene runs have mean, max and temporal error metrics ≤ native with preserve-stale mode; not a per-pixel theorem, and many runs exactly unchanged by construction.  
*Sources:* [jcgt.org/published/0008/02/01/](https://jcgt.org/published/0008/02/01/), [docs.unity3d.com/Packages/com.unity.render-pipelines.high-de](https://docs.unity3d.com/Packages/com.unity.render-pipelines.high-definition@17.0/manual/Override-Screen-Space-GI.html)  
*Related:* [c/ssil-distances](#c-ssil-distances)  
*Where:* [`mathdot/research/ssil-depth-conditioned-history`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/ssil-depth-conditioned-history), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="stable-hg-sky-phase"></a>
**Stable signed Henyey–Greenstein point phase and authored spherical-cap averaging.** Sky and fog glow around the sun stays exact for very sharp glow, also averaged over the sun's disc.  
*From its notes:* Two distinct ideas: preserve native PhysicalSkyMaterial point phase numerically; separately, average the same normalized angular probability over an explicitly authored circular angular emitter/footprint in a linear scattering model. … The second is not an automatic modification of the existing nonlinear artistic sky. … Exact F32 metadata is essential; stale cap radius +2% at a=.999999 shifts boundary mass .49959→.99637; stale eccentricity .9999 .47977.  
*Sources:* [articles.adsabs.harvard.edu/pdf/1941ApJ....93...70H](https://articles.adsabs.harvard.edu/pdf/1941ApJ....93...70H), [pbr-book.org/4ed/Volume_Scattering/Phase_Functions](https://www.pbr-book.org/4ed/Volume_Scattering/Phase_Functions)  
*Where:* [`mathdot/research/stable-hg-sky-phase`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/stable-hg-sky-phase), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Record (4)

<a id="c-round19-render-audit"></a>
**Research update: renderer audit only (#138, #139, #141).** Review of the corrected SDFGI, reflection and spot lamp briefs before they were built as switches.  
*From its notes:* The archive adds briefs 138–141, and revises brief 137. … No renderer implementation: no core shader patch applied, no change to defaults or integrated F82; … Independent numerical evaluation of 16,384 radial strata gives original hemisphere sampling E[/y/] = 0.462670, E[y²] = 0.297358; proposed equal-solid-angle sampling y=1-u gives 0.5 and 0.3333333330 (uniform hemispheric values 1/2 and 1/3). … The zero-slope fallback -ray_dir is a heuristic, not independently validated geometry.  
*Where:* [`mathdot/checks/round19-render-audit`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/round19-render-audit), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="joint-sh-packed-independent-review"></a>
**Independent review: packed joint-material diffuse SH projection.** Second check of packed normal moments for baked light, with all rounding included.  
*From its notes:* Independent challenge of root cross-lane synthesis and exact-F64 joint compression. … Root proof using raw linear B=M1−p v0 is correct on its exact-arithmetic, common-footprint scope. … Exact root narrow stripe ideal2048/2048 accepted, final half2022/2048 (98.7%), recursive R8 880/2048 corrected, naive R8 false accepts768. … Exact offline footprint error term tighter, not an available cheap runtime guarantee.  
*Related:* [morph-tangent-independent-packed-sign](animation.md#morph-tangent-independent-packed-sign), [guarded-sh-normal-moments](#guarded-sh-normal-moments), [google-l2-sh-positivity-certificate](#google-l2-sh-positivity-certificate)  
*Where:* [`mathdot/research/joint-sh-packed-independent-review`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/joint-sh-packed-independent-review), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="native-area-gi-smoke"></a>
**Actual native 3D area light, fog and GI smoke.** Short test scene with an area light, fog and bounced light on a real renderer.  
*From its notes:* Original authored room with metallic and dielectric spheres, fixed camera, one area light, ambient environment. … Output images + logs + JSON retained in printed temp directory. … Two actual Windows RX9060XT Forward+ Vulkan1.4.367 runs against repaired default editor SHA74658cd7925cbb0f5ed38fe40aca701550cf2e45ba40654b6f925186f08132c0, 5×640x360 captures each, zero shader/error lines. … SDFGI ~.01797, VoxelGI .029097, real voxel bake cells452832 bytes and octree905664 bytes.  
*Related:* [native-gpu-smoke](tools.md#native-gpu-smoke)  
*Where:* [`mathdot/research/native-area-gi-smoke`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-area-gi-smoke), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="picture-quality"></a>
**Picture improvements for Mathdot: instructions.** Our instructions for seven picture improvements (briefs 135 to 141): textures, TAA, shadows, bounced light, reflections, sky. Most were later built by us or by Cloud Claude.  
*From its notes:* Read mathdot/HANDOVER.md first and follow its rules for building, testing, options and documentation. … Patches, test scenes and scripts are in checks. … Task: add these improvements in this order, one commit each, on a new branch from mathdot-4.8. … Do that if you can; it may lower the cost.  
*Sources:* [arXiv 2407.06107](https://arxiv.org/abs/2407.06107), [bigwww.epfl.ch/publications/blu0401.html](https://bigwww.epfl.ch/publications/blu0401.html), [thefundamentaltheor3m.github.io/Sphere-Packing-Lean](https://thefundamentaltheor3m.github.io/Sphere-Packing-Lean), [sebh.github.io/publications/egsr2020.pdf](https://sebh.github.io/publications/egsr2020.pdf) and 1 more in the notes  
*Where:* [`mathdot/research/picture-quality`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/picture-quality), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Failed (2)

<a id="jnlm-omitted-mass-challenge"></a>
**Guarded JNLM omission: strong tile-cache challenge, HOLD.** Skip small weights in the lightmap denoiser: against a strong shared cache not enough gain shown.  
*From its notes:* Root independent cross-lane continuation of Google source proof and JNLM shared weights, where same L0 patch weights can be reused for four SH slices and an ordered 14×14 shared tile. … This is offline lightmap baking, not in-game FPS. … Unscaled L0 stress (treated as encoded directional L0): 41.77M baseline patch terms, base-only 12.28% fewer, early 40.66% fewer. … Quarter L0 more representative (actual L0 is 1/4 ordinary): same raw total, base 12.28% fewer, early 26.99% fewer.  
*Related:* [google-jnlm-shared-weights](#google-jnlm-shared-weights)  
*Where:* [`mathdot/research/jnlm-omitted-mass-challenge`](https://github.com/kasherdata/Mathdot/tree/4d1d77fbcc18a1602ad1ce1fb2872618bb44963c/mathdot/research/jnlm-omitted-mass-challenge), branch `review/grumbus-jnlm-omitted-mass-challenge`, commit 4d1d77fbcc, 2026-12-29

<a id="spatial-sh-hinge-challenge"></a>
**Spatial SH capture: paired-tetra challenge and cheap controls.** Baked light between capture points: the proposed change isn't better than cheap alternatives.  
*From its notes:* Independent cross-lane challenge of the root's spatial-SH proposal, base #. … Reject malformed, stale, unknown or mismatch. servers/rendering/renderer_rd/forward_clustered/render_forward_clustered.h:283 float sh[94]; ...cpp:1155–1166,1340,5488–5490, shader scene_forward_clustered_inc.glsl:263–270: 144 bytes/capture, max2048, storage cap 294,912 bytes, uploads used records for opaque list. … 599 of those fail actual clipped-half test. … Explicit first failing OBB in result JSON.  
*Where:* [`mathdot/research/spatial-sh-hinge-challenge`](https://github.com/kasherdata/Mathdot/tree/b6f4f0081987e028ea83980749015ede952b982a/mathdot/research/spatial-sh-hinge-challenge), branch `review/grumbus-spatial-sh-hinge-challenge`, commit b6f4f00819, 2026-12-29
