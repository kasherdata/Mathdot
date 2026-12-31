# Spectral stained glass: real color mixing under changing source and overlapping panes

**Quality-first recommendation:** authored spectral glass for color-critical transmitted sunlight, especially overlapping different glass layers. Conventional 15–31 positive wavelength bands are a sound general spectral baseline; a precomputed compact **joint pair** table can be extremely accurate with finite authored palette, parallel thin panes and agreed source spectral family. HOLD generic/runtime until current Godot/Mathdot hardware and actual authored asset tests. CPU lookup slower than conventional bands here; no speed claim. No PC, main, engine, Cloud SKY/GI or other reserved files edited. Main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb, refreshed Cloud board 8e893943355f27f1f5bf3eff9774ba147cc3e65f and shared board166528b06d233a172ccf77c65566c048a87c9843, ledger184867dbd58008d5f5c85144749bffd0cbe3bf1d, failures c7d37281d2a4489cb4f1eae6caff17fdd07e90d5 read. Distinct from earlier thin-sheet RGB transport, fluorescence, thin-film interference, and direct/volumetric stained-glass geometry. 

![Actual CPU noon comparison, ordinary RGB and source-conditioned RGB vs positive 9/15 spectral bands and compact joint LUT](spectral-noon.png)

![Actual CPU low-sun comparison, longer shifted shadow and warming of modeled source](spectral-dawn.png)

Both 256×176 panels × 6, rendered actual CPU geometry and color math, not Godot screenshots, photoreal palace assets, or measured glass. Same authored source direction, spectral intensity, window geometry, direct light, matte tile/room and display transform within each sheet; between sheets actual changed directional slope and camera, low sun projects longer rays onto wall/floor and source spectral shape/brightness changes. Noon shows clearer green/blue/chroma and overlapping region differences (RGB panels visibly desaturate/miscolor some tile shadow patches); 15 positive bands already close, pair LUT visually matches dense reference. Low sun warm/darker, differences subtler. No extra colored spotlight, painted window floor projection, or hidden data. No real Godot scene sun yet: acceptance contract [actual DirectionalLight3D sun handoff](https://github.com/kasherdata/Mathdot/blob/e1c7918b7a5653408c50da7cbdcd7bfc4405c4b7/mathdot/notes-to-cloud-claude/grumbus-stained-sun-acceptance.md) remains controlling.

## Data provenance and physical model

**Only actual standard observer data used:** CIE 2019, Colour-matching functions of CIE 1931 standard colorimetric observer, International Commission on Illumination, [DOI 10.25039/CIE.DS.xvudnb9b](https://doi.org/10.25039/CIE.DS.xvudnb9b), [dataset page](https://www.cie.co.at/datatable/cie-1931-colour-matching-functions-2-degree-observer), [official metadata](https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv_metadata.json) explicitly CC BY-SA 4.0. Actual downloaded 24,021B CSV, MD5 17cca777db64b17170f06f67ce9d3ab7, SHA256 fa663e3535a7e0763a745993a1f0a192eb0275ac46ad2d1befd7626841e713c1 match official checksums. 471 wavelengths360–830nm inclusive, 1nm. Raw licensed table not redistributed; download via script, verify both hashes. Preserve CIE credit and separate CC BY-SA 4.0 terms if redistributing that observer data/its derivative tables, no attempt to relicense it under engine license. Original code, generated synthetic patterns and results separate. No measured color glass, actual sun/atmosphere dataset, or commercial spectra fetched/assumed. Mathematical standard [PBRT Color](https://www.pbr-book.org/4ed/Radiometry%2C_Spectra%2C_and_Color/Color) explains why multiplying RGB colors is not generally spectral transport; no source copied.

Author palette clear + 9 illustrative spectral absorption profiles (ruby, cobalt, emerald, amber, amethyst, faint-blue clear and cool/warm/narrow-blue overlays). Nonnegative optical depth from explicit smooth analytic sigmoid/Gaussian functions. **Not reconstructed from the earlier RGB palette:** those existing color values identify authored cells only, new spectra are deliberately independent synthetic examples; cannot infer these curves from arbitrary asset RGB. Each optical depth τ≥0, T=exp(-τ). Opaque cell never leaks. Two parallel thin flat panes, same incidence secant q in [1,2.4]. Source stand-in relative 5778K Planck-shaped spectrum, direct atmospheric attenuation exp(-m κ(λ)), authored positive approximate Rayleigh λ^-4 plus aerosol λ^-1.3 and broad synthetic notch, m∈[1,8]. **Not measured solar spectrum, real sky model, physically fitted atmosphere, or spectral reconstruction from engine RGB.** Frame noon slopes(.09,.94) m1.48; low sun slopes(.30,.26) m4.15, roughly secant elevation for those direction vectors. Small rectangular finite directional footprint half widths .025 in slope domain, not real solar disk; actual geometry from previous exact shared pane partition [pinned witness](https://github.com/kasherdata/Mathdot/blob/cd228d69f97f006762f30198f6b45f14277817e9/mathdot/research/stained-glass-transmission/witness.py) blobd506d84f2cb8d4bbe70baa6fb4df710f6e6bb446. Exact piecewise geometric coverage with positive 2×2 smooth angular quadrature applied *equally* to every color method. No unregistered cast shadows, refraction, multiple scattering or volumetric spectral transport; neutral matte reflectance and illustrative backlit window color fixed across arms. Real source sun/sky metadata, actual shadow visibility and opaque blockers mandatory when integrating; never instantiate separate fake spotlights.

Reference XYZ for pair (a,b), q,m:
    F(q,m) = Σ_{λ=360..830} W_λ exp[−q(τ_a(λ)+τ_b(λ))−m κ(λ)],
where Wλ=Planck-shaped source×CIE XYZ trapezoid weight normalized globally to Y at m=1. All W≥0; preserve positive RGB? XYZ positivity is not RGB positivity (XYZ→linear sRGB may be out of gamut); convert only at output and apply shared nonnegative display clipping and tone map. Native RGB baseline uses fixed normal-incidence color calibrated under m=1.4, channel ratio clamped [0,1] then power q and actual source RGB; more generous source-conditioned RGB oracle computes each single pane's exact dense spectral output at every q,m, divides by same source RGB and clamps physical channel-like ratio before product. This is not a claim native Godot material's exact code; even ideal independent color calibration cannot generally determine the spectral product. Positive XYZ component-product oracle included. Strong conventional bands use **exact unattenuated positive colorimetric weights per wavelength band and shared observer-weighted centroid node**, not naive equal XYZ weights. Global positive Gauss-Legendre sample alternative tested too.

### Finite authored pair LUT and rigorous exact-arithmetic bound

For N=10 authored palette entries clear-inclusive, 55 unordered pair IDs, precompute F on q/m grid (9²,17²,33²), store XYZ16F texture array; actual hardware format alignment RGBA16F assume 8B texel rather than logical RGB6B. For symmetric pair same q, τ sum commutes. Only valid for known source family, same q, ≤2 declared layers, exact authored profiles, known light direction/angular sample and clear provenance; independent angles or other spectra refuse.

Positive function F is separately convex in q,m since F_qq = Σ W (τ_a+τ_b)^2 exp(...) ≥0 and F_mm=Σ W κ² exp(...)≥0. Both second derivatives decrease in q,m for W≥0. Exact bilateral linear interpolation over any rectangular parameter cell therefore overestimates each true XYZ component by Jensen; interpolation error bounded by Δq² max F_qq/8 + Δm² max F_mm/8, with maxima at lower q,m corner. Proof: interpolate q and m separately; weights positive, one-dimensional endpoint interpolation curvature error bound; compose. Add independent maximum absolute half quantization error among four cell corners. Additional sample-fraction model allowance 1/256 of each neighboring-axis maximum difference tested for all cells (illustrative, **not** generic GPU hardware guarantee; actual API interpolation/rounding, format, FMA and texture addressing still measure). Color transform/display does not preserve XYZ nonnegative envelope or prevent visible gamut clipping; separately evaluate final images. Can choose coarse table if material's global bound acceptable or refine/decline (no per-pixel scanning of derivatives intended). Actual q,m>domain refuse. Intensity multiplier scales absolute bound. No hidden q,m normalization or exposure changes per pair.

## Actual CPU results, exact discrete spectral reference

6,000 independent palette pair queries with q,m randomized plus endpoints. Relative L2 linear RGB before display clipping:
   
| Method | Linear RGB relative L2 | max absolute RGB component |
|---|---:|---:|
| native-style independently multiplied fixed-noon RGB |16.335%|.47475|
| source-conditioned per-layer RGB oracle |10.605%|.19479|
| independent XYZ ratio oracle |10.761%|.14530|
| positive 3 bands |42.147%|.46472|
| positive 9 bands |8.817%|.10366|
| positive 15 bands |2.089%|.02070|
| positive 31 bands |.5197%|.00455|
| positive Gauss31 |.4199%|.00572|
| joint half LUT9 |.3196%|.005576|
| joint half LUT17 |**.08452%**|.001329|
| joint half LUT33 |**.03619%**|.000913|

Gauss9 row loses even RGB significantly (~27.97% relative); simple positive preintegrated bands stronger here. 15/31 bands remain strong alternative. Joint LUT error relative to same authored dense discrete spectrum, not measured real glass. Actual 18,000 component checks zero raw-under/upper-bound/half-bound violations for each resolution. Exact global interval all cells all pair IDs tested computationally: 10,560/42,240/168,960 component intervals. Max half bound .006531/.001801/.000583 for 9/17/33; adding 1/256 coordinate fraction model .007260/.002188/.000770. Thus LUT33 qualifies global .001 normalized XYZ *under represented mathematical model plus specified quantization allowance*; LUT17 doesn't globally though sampled image almost exact. No claim of arbitrary device precision.

### Actual matched room image results

Reference dense471 wavelength integration uses fine q2049 table at fixed scene air mass, mathematically bounded extra q interpolation error in XYZ max2.842e−8 noon/1.915e−8 low sun (separate positive bound), common angular quadrature, no claim dense source-angle reference. Geometry actually rays/partitions crossing two authored panes: 83,688/158,928 valid colored nodes on 26,902/31,726 receiver queries. Display RMS code and max vs dense:
   
| method | noon RMS/max | low sun RMS/max |
|---|---:|---:|
| ordinary RGB |8.727 /89|1.238 /12|
| source RGB oracle |8.680 /88|1.210 /12|
| 9 bands |2.013 /66|.760 /11|
| 15 bands |.626 /22|.299 /3|
| joint LUT17 |.078 /1|.056 /1|
| joint LUT33 |.043 /1|.036 /1|

This explains *when visible*: saturated filters, overlapping unlike colors, and changing illuminant, not every scene/ordinary RGB surface. In low sun scene overall color error is small, better source/projection geometry likely more noticeable than going from 15-band to joint table.

### Important impossibility and negative controls

Two deliberately authored smooth transmittance spectra A,B from a positive [0.06,0.94] perturbation around .5 chosen in nullspace of exact discrete noon XYZ matching: actual before-filter differences max4.88e−16 despite different wavelengths. Through same emerald absorption overlay, XYZ output max difference .04113 (Y .22570 vs .18457). Thus no unambiguous RGB-to-spectrum inverse even with exact single-source RGB color; arbitrary material color/engine sun RGB cannot determine spectral interaction. Do not invent physical spectra without author measurements or explicit authored material and source parameters.
   
4,096 fresh queries against LUT33: valid domain relative XYZ L2 .0337%; intentionally changed solar absorption family (added narrow synthetic absorption bands) **12.34%**, independent incidence angles rather than common q **18.95%**. Refuse those cases. Nonparallel panes, multi-layer beyond known pair, thick/refraction glass, scattering/fluorescence/interference, directional source spectral family not provided, or unknown opaque visibility all require actual richer spectral/ray reference or conventional native RGB appearance; no guarantee from RGB alone. Need measured transmission data/author-selected known spectral profile or explicit physically modeled source, not infer spectrum from sun RGB. For general actual sunlight at changing weather/altitude/time, coordinate SKY source and validate spectral model; do not silently map real sun color to fake m. 

## Quality/cost and where to apply

55 pairs×9²/17²/33² grid, nominal RGB16F logical storage 26,730/95,370/359,370 bytes, RGBA16F actual texel proxy 35,640/127,160/479,160 before driver alignment. Single array layer for pair, one bilinear lookup at each positive geometric node, XYZ→RGB after linear accumulation. Band mode 9/15/31 wavelength transmissions and source attenuation products/exponents with positive XYZ weights, smaller fixed palette tables; independent band sampling supports arbitrary number of actual authored spectral layers and separate q per layer. Joint pair storage grows quadratically (100 profiles 5,050 pairs×17²×8≈11.7MB), unsuitable for arbitrary textures/materials. Offline author preparation needed. Source-conditioned table only if actual fixed source family fits; actual source power scalar multiplies result and error allowance. Habitat geometry partition cost unchanged/not a new base renderer. No native hardware timing, actual shader, texture support or asset import code. 

Measured isolated CPU vectorized 200,000 query after warmup median LUT17 .0384s vs bands9 .0182s and bands15 .0235s: **LUT is slower on this CPU implementation**, despite lower error; GPU one hardware bilinear lookup may differ but not assumed. 9 bands may be enough for moderate color; 15 positive bands strongest inexpensive reference for general author spectra, 31 for high quality. Use pair33 when finite authored repeated glass palette and strict color/quality earns actual device acceptance; LUT17 when per-material interpolation bound/visual approval allows. Keep ordinary RGB baseline for materials without spectra, not pretend physical color accuracy. No automatic global replacement or speed promise.

Native acceptance: actual real DirectionalLight3D and optional physical sky; direct source spectral shape must be available/authored **independently** of RGB color, matching actual sun direction/energy/time, per-layer incidence and true shadow/occlusion. If engine has no spectral sky source, opt-in authored spectral scene profile and enforce live source consistency or use native fallback. Actual D3D12/FSR4/Vulkan images, sun rotates dawn/noon, actual moving opaque blockers, single/overlapping pane, measured sample spectra if user supplies licensed asset, matched path tracer, native LUT/band precision and cost. Add only after Cloud/PC coordination; no main/PC/engine changed here.

## Reproduce

```
python fetch_observer.py observer.csv
# Save earlier exact pinned geometry witness as glass_reference.py (link above).
OPENBLAS_NUM_THREADS=1 python witness.py observer.csv out glass_reference.py
OPENBLAS_NUM_THREADS=1 python controls.py observer.csv > controls.json
```
Actual Python/NumPy/Pillow cloud CPU runs. Official CIE table separately acquired with verified hashes, not committed; no glass/sun dataset. Raw numerical results, source and actual PNGs archived. No GPU/native implementation, spectra asset license not inferred from RGB, no PC.
