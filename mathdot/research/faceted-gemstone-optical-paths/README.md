# Faceted virtual gemstone optical paths — research only

**Decision:** compelling visible real internal-direction transport vs ordinary material approximations; bounded selective path allocation is substantially better than an equal-work fixed hit limit in these authored scenes. HOLD runtime integration: very high absolute work, unresolved rays, no shader or GPU, no hardware timing. Possible authored convex-cut hero jewelry quality tier or offline direction/path atlas research, not a new engine default.

## Evidence and scope
Original synthetic convex mesh built from authored crown/table, girdle and pavilion rings, scipy ConvexHull supporting planes (66 high-IOR cut), exact plane intersections in CPU NumPy float64 model. No real stone fabrication, physical operational instructions, artist/private assets, proprietary source, PC or production engine. No Blender/actual Godot/native screenshot: these are actual deterministic CPU optical-ray computed images with 2×2 fixed subpixel sampling. Two 160px camera/cut/lighting/IOR controls, plus 256px crown deeper reference. Board before work: main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger184867dbd58008d5f5c85144749bffd0cbe3bf1d; failuresc7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM166528b06d233a172ccf77c65566c048a87c9843; Cloud 8e893943355f27f1f5bf3eff9774ba147cc3e65f. No overlap with active source reservations.

## Optical calculation
At a dielectric facet, exact unpolarized Fresnel coefficients and Snell refraction in ideal arithmetic, total internal reflection when transmitted cosine squared is nonpositive. Each inside path splits energy weight W into outgoing environment branch W(1−F) and remaining internal reflection WF; external reflected contribution at entry included. Since (1−F) and F nonnegative and sum to one, future emitted weights telescope to no more than current W. With explicitly bounded nonnegative environment radiance M≤12.5 in the actual model, omitted future detected radiance is bounded by MW for each wavelength. At any point stop if MW≤.02; per-channel bound is positive weighted sum across wavelengths. This is a mathematical ideal-model tail bound, not an interval-certified intersection or shader floating-point proof. Rays exceeding cap at 96/256 hits are **unresolved, not converged**. Pruning W≤1e−9 also omits a bounded tail. No hidden geometry, light transmission through surrounding scene, volumetric absorption, surface roughness, scattering, caustic projection on other objects, polarization correlation, Fresnel spectral calibration, spatially varying IOR or temporal motion. Specular direction environment only. Nine discrete wavelengths 450…650nm, 25nm spacing, authored Cauchy-like IOR profile (2.42 or 1.76 at 550nm) and normalized invented Gaussian RGB sensor response plus positive spectral environment approximation. Not measured human colorimetry or calibrated diamond spectrum. Under this broad studio environment dispersion is subtle; visible interior facet highlights are the main advantage.

## Actual measured images
Fixed display transform x→(x/(1+x))^(1/2.2). Metrics on reference geometry-covered pixels incl shared subpixel silhouettes; not perception percentages.

| Method | High-IOR crown 256px display RMS vs 256-step reference |
|---|---:|
| Ordinary opaque exact entry Fresnel + neutral diffuse control | .099351 |
| One-entry bend directional environment (screen-refraction proxy, not native Godot) | .113751 |
| True 3-hit finite path sum | .085007 |
| True 6-hit | .050538 |
| True 12-hit | .036738 |
| True 24-hit | .020848 |
| True 48-hit | .011294 |
| True 96-hit | .003003 |
| True 256-hit finite reference | 0 |
| Positive nearest-node 3-wavelength quadrature, full 256 hits | .007402 |
| Positive nearest-node 5-wavelength quadrature, full 256 hits | .006326 |
| Adaptive MW≤.02 stop, 256-hit cap | .000479 |

Strong internal 96/256 path transport (not opaque) is the practical comparator. Nine-node reference finite subpixel integration, 114,224 hit subpixels ×9=1,028,016 wavelength-ray pairs. Actual measured full count 75,696,826 hit steps after tiny-energy pruning; adaptive count22,432,327 path steps (−70.36%, **count not measured runtime**). Fixed24 uses24,667,443 steps, more than adaptive's count, >43× larger display RMSE. Each step tests 66 planes in this brute model, so even the reduced work is large. Uniform GPU divergence/cost unknown. Selective stopping is recorded in full run rather than separately timed. 259 wavelength-ray pairs still exceed strict .02 cutoff at deeper limit, corresponding to127 covered subpixels where weighted channel remaining bound>.02; mean reference residual bound .000109, worst4.37789. Thus highly converged in mean and ~99.89% of geometric hit samples at criterion, not universally. Adaptive mean bound .0110234, maximum4.38446 from unresolved rays. Hard fallback/data policy required; do not silently call capped paths certified. Actual reduced spectral controls use nearest positive regrouping of all nine sensor weights into 3 selected nodes 450/550/625 and 5 nodes450/500/550/600/650, no proof for high-frequency spectral highlight edges. Under altered spectrum or cut, three/five may fail and must remain quality options.

Original 160px controls:
- High IOR: true12 RMS .03500, true48 .00859; same finite96 reference adaptive .000444, 8.413M vs25.119M path steps (−66.5%).
- Lower IOR oblique: true12 .03035, true48 .00713; adaptive .000384,2.925M vs8.267M (−64.6%).
- Same optical internal paths with no wavelength-dependent IOR differ from dispersive 96 ref .01226/.01746; broad lights make visible dispersion subdued, no rainbow guarantee.
- Original96 reference not high confidence: 3,470/44,620 and623/30,950 geometric covered subpixels unresolved by .02 max weighted bound, worst10.04/5.35. Deep reference intentionally separates this.
- Initial deeper source failed KeyError at intermediate 96 snapshot; exact failed source/log retained, corrected v2 rerun only valid high result.

Independent numerical stress: 1,000,000 sampled angle-interface cases across 5 IOR pairs and 2 directions, zero observed TIR classification mismatches vs direct sine² criterion, finite normalized directions, F in [0,1]. 1,366 actual source rays at 550nm with epsilon1e−8/1e−9/1e−10 had bit-identical 96-hit computed detected output in this case. Not robust exact-boundary or F32 proof; face ties, grazing, near critical angle, nonconvex cuts, transform, finite precision, high-frequency environments, source radiance beyond cap, absorption/polarization must be validated.

## Reproduction
`python gem.py output 160`; `python gem_high_v2.py output/high 256`; `python checks.py output`; `python montage.py output`. Python NumPy, SciPy, Pillow. Actual CPU result JSON and logs archived; `gem-high.svg`, `gem-oblique.svg` embed matched actual ray-computed JPEGs. Native 256px CPU high run87.75s shared cloud, not GPU speed. Visual sheets actual image computed, no image-generator reconstruction.

## Handoff
For explicitly authored convex jewelry in close-ups: retain ordinary standard material for tiny/distant ornaments, use actual internal-direction transport in adjustable hero tier. Early terminate on conservative known HDR bound; unresolved rays require fallback/reference or accept explicit lower quality. Potential offline per-cut entry position + incidence direction atlas of weighted exit directions (environment then dynamic lookup) to reduce per-frame geometry traversal. Must test interpolation across noncontinuous facet-hit sequences, light movement, roughness, multiple surrounding objects, strong normal/cube-map material and full/biased GPU ray tracing, quantization, native precision and actual shader/VRAM/frame cost. No other renderer feature claimed.
