# Source-conditioned thin-film preintegration — HOLD general / authored soap specialist

2027-01-01. All results are calculated synthetic optical models. No actual shader, game screenshots, GPU duration, source change, or actual metallic/microfacet material claim. Distinct from previously merged thin-film Fourier preintegration and held thickness-footprint studies.

## Existing ordinary baseline first

Mathdot main RESEARCH_LEDGER.md blob 7876c5c119c9d5bb488342dc75c928ca3c48b357 records the merged `thin_film` shader piece (Windows Radeon RX 9060 XT parity Vulkan/D3D12; analytic preintegration, average test reflectance error .001 oil on water and .003 for bubble and scalar F0 iron proxy). It also records held two-node Gaussian quadrature for thickness footprints. Main `mathdot/research/FAILED_RESULTS.md` c7d37281d2a4489cb4f1eae6caff17fdd07e90d5 did not list this specific source-spectrum problem. Main `mathdot/checks/applied-research-3/run.py` blob a4ab5fc3a9023ea46f99fc2cb0d591132d1060b1 defines the optical reference over 380–780nm using Wyman fits, positive refractive indices, normalized RGB spectral weights. `main.gd` fixture sets ALBEDO to `mathdot_thin_film(...)` with no actual wavelength-dependent light field. Not a full microfacet integration. Main `thin-film-phase-footprint` README blob 913bd8a887b482d1454e4552df2380cc41ccfdaf concerns a lossless normal angle film averaged over thickness; do not redo.

Primary sources:
- Belcour & Barla (2017), [A Practical Extension to Microfacet Theory for the Modeling of Varying Iridescence](https://doi.org/10.1145/3072959.3073620), [author page](https://belcour.github.io/blog/research/publication/2017/05/01/brdf-thin-film.html), [author slides](https://belcour.github.io/blog/slides/2017-brdf-thin-film/slides.html): spectral preintegration, approximation of slowly varying source spectrum over each sensitivity.
- [KHR_materials_iridescence](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_iridescence/README.md), uses microfacet Fresnel, strength and thickness textures; a standard authoring route. Do not confuse ordinary dyed silk sheen with actual coherent thin films.
- Kneiphof, Golla & Klein (2019), [real-time iridescent IBL](https://cg.cs.uni-bonn.de/backend/v1/files/publications/kneiphof_2019.pdf), DOI:10.1111/cgf.13772, §3.1 Eq. 1, §§4.1–4.2 and Fig. 7, Table 1, conclusion: distribution of environment-light directions rather than only perfect reflection reduces unrealistic saturation at rough surfaces; published method uses nine additional environment texture channels and derivative/normal optical path mapping. Reported examples GTX1080 2560×1440 Beethoven 3.49→3.62ms, flat plane 3.08→3.19, pathological random plane 4.04→5.41. Not our tests and not hardware transfer. This strong existing technique is the better starting point for any actual rough IBL enhancement; no IBL reimplementation here.
- Wyman/Sloan/Shirley (2013), [analytic CMF approximations](https://www.jcgt.org/published/0002/02/01/), Eq.4 fits. CIE official [1931 CMFs](https://www.cie.co.at/datatable/cie-1931-colour-matching-functions-2-degree-observer) and [standard illuminants](https://www.cie.co.at/publications/colorimetry-part-2-cie-standard-illuminants-0); Planckian radiator ≠ exact daylight D65 or real candle SPD.

## Test

Use the same modeled signed normalized linear RGB weights as the existing exact white-film reference (Wyman analytical CMFs, XYZ→linear sRGB, divide each weight row by its integral so equal-energy white=1). Spectral Airy single lossless film for both polarizations, incident air n0=1, Fresnel amplitude real, no absorption, clamp only for presentation. Four synthetic pairs (nfilm,nbase): bubble (1.33,1), oil-water (1.46,1.33), oxide-dielectric proxy (2.1,1.55), lacquer-dielectric proxy (1.65,2.15). They are illustrative and not measured optical spectra. The oxide/lacquer proxy names must not imply measured iron or any real substance.

Ten authored Planckian lights 1900,2150,2600,3200,3600,4500,5500,6200,8000,10000 K. Each normalized so peak incident RGB channel is 1, not auto white balance/perceptual equal luminance. For each synthetic material and temperature, six projected 16×16 repeated angle frames, 2×2 source subsamples per output pixel. Thickness smooth authored 100–800nm pattern, varying incidence cos roughly .08-.95. Total 61,440 distinct footprint queries, 184,320 channel outcomes per method; frame repeats compare same sample geometry, no time performance test. The first raw comparison and corrected replay from equivalent arithmetic produced identical first three comparator aggregates. Display error through simple clamp and sRGB code conversion, no exposure, game grading, physically rendered surface/view, environment reflection, actual visibility or tone mapping. Normal incidence profile is not a BRDF lobe. Reference is dense *discrete* 401 wavelengths, no independent experimental truth.

Methods in order:
1. Stronger-than-ordinary authored color texture: exact spectral response at fixed cos=.75 per thickness, exact source spectrum, so no angular shift. Huge errors expected under our deliberately moving incidence; this is not an evaluation of real artists.
2. White-film exact spectral response at true angle and thickness, clamp each channel, multiply exact incident RGB. This is an optimistic baseline for existing neutral-preintegrated thin-film, not a claim existing analytic numerical error is zero.
3. Five preintegration spectral nodes, temperatures 1800/2600/4000/6500/11000 K, linear interpolation in 1/T. Evaluate node responses at true angle/thickness exactly (ideal LUT), interpolate linear reflected RGB. No node spatial lookup error included.
4. Same nodes, correct incident colors: if mixed incident channel q>1e-4, multiply interpolated reflected channel by actual incident / q; otherwise ordinary baseline. This adjusts nonlinearity of normalized Planckian nodes. Note the 1900K out-of-gamut actual negative blue must be refused in the **strict gate**; raw candidate still shown diagnostically. Known authored spectrum mandatory.

Because reflectance R(λ)∈[0,1], signed per-channel weights W give D=W·(S_exact−k S_mix) with k=incidentExact/incidentMix. Then |Σ D R|≤max(Σ max(D,0),Σ max(−D,0)). This is an exact-real discrete-source bound on any lossless or passive spectral reflectance in the represented domain, **not a numeric/FP32/hardware certificate**, and no direct perceptual bound. Precompute per-light CPU; strict gate accepts only all actual channels>1e-4 and finite bound≤.01 per channel. The normalized equal-energy RGB basis is signed. At 1900K actual blue −.000867 (out of representable positive RGB); do not force physical spectral reconstruction from displayed light color. Metameric sources can share a tristimulus and differ after selective reflectance, so arbitrary light RGB is fundamentally insufficient. If exact known discrete source spectra are always available at authored fixed temperatures, preintegrate each exactly; this is simple established authoring.

## Calculated results (stored JSON)

Code RMS (fixed author texture / neutral spectral film / raw five-node interpolation / corrected five-node):
- All 78.30 / 3.609 / 4.549 / 1.634. Corrected result is optimistic ungated across all temperatures including out-of-gamut. Channel fraction >8 codes 2.956% neutral vs .379% corrected; >32 codes .254% vs .100%. Worst error 60.05 vs 48.54 codes.
- Bubble 100.26 / 6.920 / 4.529 / 3.181. At 1900K 11.63→9.46 but refused; 2150K 10.32→3.05. At 5500K 3.67→.228. 
- Oil-water 80.71 / 1.044 / 4.291 / .474.
- Oxide-dielectric illustrative 54.51 / .925 / 4.801 / .291.
- Lacquer-dielectric illustrative 70.63 / 1.501 / 4.559 / .493.

Strict source gate (positive channels + max known linear bound .01) accepts 2600,4500,5500,6200,10000K; 5/10 temperatures, 30,720 projected pixel queries. Admitted-only ordinary→corrected 2.918→.108 code RMS, bubble 5.676→.208, oil-water .682→.0295, oxide .588→.0250, lacquer 1.018→.0449. Conservative hybrid ordinary where refused: overall 3.609→2.961; bubble 6.920→5.639 (engine relevance only as a future actual game-size A/B). Others ordinary already close, no substantial practical visible win. Bound is over a continuous range of passive R values for *finite represented spectrum*; table interpolation over thickness/angle untested.

## Disposition

**HOLD general.** If actual soap bubbles, thin specialized decorative films or authorable known lights are important, visible difference might be validated with an actual texture and baseline `thin_film` in native Forward+ game-size pictures. Otherwise existing shader sufficiently accurate. A simple fixed-material LUT 5 temperatures×64 angle×128 thickness×RGB16F costs 245,760 bytes; two endpoint lookups plus light-side normalization. Not tested image precision, mip generation, phase interpolation, actual texture compression, shader ABI, true color gamut mapping, rough microfacet IBL, absorbing metal optical constants, source naturally varying independently of nominal color temperature, or runtime performance. If authored light exactly hits node, direct per-source lookup simpler still. Correct previous raw candidate: it lost to neutral overall before explicit incident matching. No broad graphics or novelty claim.

Reproduction (Node.js, no dependencies):
```
node witness.mjs > replay.json
node bounds.mjs > bounds-replay.json
```
Actual in-memory JS result and bounds preserved in results.json/source-bounds.json. Scripts re-saved, syntax check only if host available. No PC or repo writes.


Coordinator re-ran both archived scripts. All numerical comparison fields match within 1.04e-13 absolute (bounds ≤2.23e-16) and identical categorical structure. Still modeled, no rendering or performance claim.
