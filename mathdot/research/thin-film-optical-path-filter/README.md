# Thin-film interference coatings — optical-path tables, footprint filtering and shared dielectric transform

**Research-only handoff for Claude/owner.** Current Mathdot source and swarm board fetched before branching from `ac0e24adbae937785a19ff09f02256884a2acc6b`. No engine/importer/shader changes, no owner PC/GPU usage, no private assets, no main/shared ledger/board changes. Goal: physically coherent color change with view/light and authored nanometre film thickness for selected coated jewelry, tinted clear finishes, varnish-like interference or stylized pearlescent accents. Distinct from F82 direct metal Fresnel and previous internal-reflection slab research: this is *coherent electromagnetic thin-film interference*, not thickness-based volumetric absorption or a separate macroscopic clearcoat lobe.

## Source and public research context

Current `scene/resources/material.h` blob `9287a7dc17b0ea57cbc4de4edf47612a02967548` and `material.cpp` blob `36b9f8800e24eb5a8f5454c19b8f9591f261c207` contain clearcoat and anisotropy but no iridescence field in inspected files. `material.cpp` line 953 explicitly excludes clearcoat from current F82 option. Shared direct-light include `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl` blob `2449897c99e8b445f24aef0a15e0639c1e0cc0d0` lines 207–218 use a second clearcoat microfacet lobe with fixed Schlick Fresnel .04→1 times authored clearcoat and reduce base lobe by 1−Fr. This is valid as an *incoherent/macroscopic coating model*, but there is no coherent wavelength/thickness film phase in the inspected path. Don't change existing clearcoat semantics. Core `modules/gltf/gltf_document.cpp` blob `43b67c65b9a012782096439007d79837a35645c7` and built-in extension registrations in `modules/gltf/register_types.cpp` blob `b8c4c45822816e7084ab0bf33f403b54841cb042` do not contain KHR_materials_iridescence; external/custom plugins are possible; no native import execution, no total conformance claim.

- [Belcour & Barla, A Practical Extension to Microfacet Theory for the Modeling of Varying Iridescence, SIGGRAPH 2017](https://belcour.github.io/blog/research/publication/2017/05/01/brdf-thin-film.html), [paper DOI](https://doi.org/10.1145/3072959.3073620): thin-film Fresnel and spectral preintegration/anti-aliasing in microfacet shading. This motivates our independent Airy/Poisson math, not a copied implementation or comparison against their exact shader.
- [Khronos KHR_materials_iridescence](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_iridescence/README.md): independently authored strength, film IOR and thickness in nm. The specification discusses real-effective-IOR approximation and acknowledges true metal uses complex IOR. [Khronos advanced material overview](https://www.khronos.org/gltf/pbr/) distinguishes macroscopic second clearcoat from thin-film phase. These are prospective authoring/import semantics, not a claim that this research implements the glTF extension.
- [Johnson & Christy, Optical Constants of the Noble Metals, 1972](https://doi.org/10.1103/PhysRevB.6.4370): measured complex n,k. Au/Ag/Cu visible subset in `optical-data.json` from [refractiveindex.info CC0 database](https://refractiveindex.info/about) with source file links. Real-object oxidation, alloy, surface roughness and deposition geometry vary; measured thin-film optical constants are not a complete model of game jewelry.
- [Wyman, Sloan, Shirley, Analytic CIE XYZ Approximation 2013](https://www.jcgt.org/published/0002/02/01/) used for approximate spectral-to-display projection.
- [Epic public material layering/structural color discussion](https://dev.epicgames.com/community/learning/courses/Emv/unreal-engine-a-deep-dive-on-substrate-materials/qEOY/unreal-engine-theory-behind-f0-f90-and-specular-color) as feature motivation only. No proprietary code used.

## Coherent reference, independent validation, and GLn/Poisson synthesis

Assume air front, transparent real nondispersive coating index n1, fixed substrate complex n2(λ) (real for dielectrics), flat local parallel interfaces. Incident microfacet cosine μ, transverse propagation constant √(1−μ²), longitudinal k_zj=√(n_j²−1+μ²) with physical passive branch. Define optical round-trip path τ=2 d k_z1, d nanometres. Phase exp(i 2π τ/λ). Interface amplitudes a=r01, b=r12 per s/p polarization from ordinary electromagnetic admittance Fresnel (a real for audited coating). Wave sum

r=(a+b exp(iφ))/(1+a b exp(iφ)); R=|r|²

with average of s and p for unpolarized light. Measured metals use complex n2 and passive extinction; don't assume effective real IOR. Independent characteristic-matrix input-admittance construction (sine/cosine layer transfer) checks Airy reflection amplitude magnitude rather than reciting same formula. 380–780nm at 2nm intervals, linear interpolation of measured optical data; approximate CIE observer, channel-normalized equal-energy white, signed linear-RGB results preserved in numerical metrics. Spectral R≥0 and ≤1; projected RGB may be out of display gamut. Apply display clip/tonemap only to visuals; actual engine gamut policy needs separate validation. Not a full spectral renderer: arbitrary RGB illumination cannot reconstruct spectral response (earlier spectral skin work proves metamer ambiguity).

8 palettes: 3 ordinary dielectric interfaces, one high-contrast dielectric, measured Au/Ag/Cu and one synthetic nondispersive complex metal. 563 seeded point samples per palette, μ∈[.05,1], thickness 0–1200nm. All spectral R within [0,1] (max .999064), independent matrix vs Airy max abs 2.44e−14, zero-thickness bare interface max ≤1.12e−15, matching film/front index (no optical phase-inducing interface) max ≤2.56e−15. Spectral-grid convergence 2nm→1nm max abs RGB .000202 on selected point cases. No absorbing film, anisotropy, thickness-sized real surface topology, multiple macroscopic layers, polarization-dependent scene light, wave diffraction, spatial optical coherence between different pixels, or true microfacet roughness integration. This is a local coherent interface Fresnel reference.

**Poisson kernel / GLn cross-lane synthesis:** let q=ab, A=(1−a²)(1−|b|²), B=A/(1−|q|²). Then for |q|<1,

R = 1−B [1+2 Re Σ_(k≥1) (−q)^k exp(i k φ)].

This follows directly from the reciprocal denominator's geometric Poisson expansion. For uniform optical-thickness footprint τ±h (incoherent power average across film patches, each ray coherent through one film), harmonic k multiplies sinc(2π k h/λ), with sinc(x)=sin(x)/x. Repeated complex coefficient products eliminate phase atan. Absolute spectral remainder ≤2B|q|^(K+1)/(1−|q|). Average both polarizations; RGB absolute remainder uses sum of absolute color projection weights multiplied by spectral envelope. This is a deterministic tail bound in exact arithmetic for passive interfaces with |q|<1; refuse unstable/invalid denominators. Do not force one harmonic count at grazing or assume metal complex coefficients wavelength independent.

2,560 uniform-footprint cases (320/palette, 0–300nm half-width restricted inside 0–1200nm range, random μ/center). Independent thickness quadrature 160 vs320 points convergence max RGB .0000124, refined checks **zero observed geometric-tail violations** including tiny K64 tails. Earlier 64/96-point quadrature discrepancy ~.0000366 caused false apparent violations at high K when theoretical tail below quadrature error; kept both raw logs. Tail-based admit threshold .005 RGB absolute:
| Max harmonics K | Admitted /2560 | Largest admitted actual error |
|---|---:|---:|
| 1 | 712 | .002517 |
| 2 | 1167 | .000902 |
| 3 | 1637 | .001309 |
| 4 | 1876 | .002472 |
| 6 | 2193 | .000245 |
| 8 | 2292 | .0000164 |
| 16 | 2457 | .00000234 |
| 32 | 2554 | .00000246 |
| 64 | 2560 | .0000000571 |

This is a conservative **conditional** bound, not every material cheaply evaluable. K2 admits all tested samples in two low-contrast dielectrics, none in measured copper, synthetic fixed complex metal and high-contrast glass; measured Au 65/320, Ag 195/320. Measured dispersive complex q varies wavelength, so these direct Fourier integrations are offline references; not a practical per-light spectral loop.

## Strong existing material comparator

Isolate Fresnel shape at heldout angles, not total GGX/clearcoat BRDF. Generously fit stock-inspired Schlick RGB F0 and separate fixed-.04 clearcoat strength independently at each authored thickness using 7 training angles, then 6 held-out angles. Real native material has no coherent phase or thickness-driven F0 by default; this oracle-fit control is stronger than a single material. Compare even a three-band optical calculation (620,540,450nm treated as RGB) and measured bare substrate. Do not claim a comparison to actual glTF/Belcour renderer code.

| Method vs spectral thin film | Mean relative L2 | Worst relative L2 | Worst abs RGB |
|---|---:|---:|---:|
| Fitted native-style Schlick/clearcoat | 8.374% | 15.236% | .290218 |
| Bare substrate | 19.059% | 59.743% | .422322 |
| Three-band optical Fresnel | 7.797% | 20.733% | .341320 |

Strong metal assumption counterexample: reconstructing real dielectric IOR per RGB F0 and performing full spectral integration for each effective channel exactly matches audited nondispersive dielectrics to numerical precision, but measured gold 10.12% rel L2 and measured copper 13.06% (silver .866%). Freezing measured substrate n,k at 550nm fails gold 37.81%, copper 28.43% (silver .599%). This is not a defect claim about glTF conformance; it demonstrates why actual complex dispersive palette is important for jewelry. Use measured palette only where author explicitly chooses material and data assumptions.

## Tier A — one material texture sample with optical-path coordinate

For nondispersive film, optical path τ aligns spectral phase across view angles. The table coordinates are square-root-warped incident μ and linear τ (rather than physical thickness d), so wavelength fringes don't shift across adjacent angular cells. For fixed complex dispersive substrate palette, include actual angle-dependent amplitudes in table generation. Test 1,000 independent seeded μ,d queries/palette, FP16 texels + ideal bilinear filtering. Both coordinate types same memory.

| Angular×thickness/optical nodes | d-table mean rel L2 | τ-table mean rel L2 | d/τ worst abs RGB |
|---|---:|---:|---:|
| 17×257 | .2776% | .2204% | .05070 / .07312 |
| 33×257 | .1111% | .1217% | .05001 / .07242 |
| 33×513 | .07192% | .05448% | .00938 / .01270 |
| 33×1025 | .06606% | .04514% | .00409 / .002881 |
| 65×513 | .03101% | .03081% | .00932 / .01244 |
| 65×1025 | .02262% | .01915% | .00357 / .002719 |

Optical alignment is **conditional, not universally superior**. At 33×257 ordinary thickness performs better on mean and worst; at 33×513 most measured metal palettes improved mean, but synthetic reflective complex metal has narrow peaks with .0127 maximum abs error; more phase-axis samples matter more than additional angle rows in high-reflectance case. 33×1025 optical table (~264KiB RGBA16F) keeps worst tested error below .003; 17×257 (~34.1KiB) adequate only if palette-specific quality test passes (three ordinary dielectrics max .00423, gold/copper may fail worst-error tolerance). Adjust author quality tiers, no universal selection from mean L2. One bilinear fetch plus sqrt of k_z and angular coordinate; actual GPU filtering/FP16 arithmetic not tested. Explicit domain d 0–1200nm, μ≥.05, film IOR constant per palette; outside domain use original material or separately validated higher quality, don't clamp to fake a solution.

## Tier B — uniform footprint filter using DC-subtracted antiderivative

A thin-film thickness texture can shimmer under minification because reflectance is nonlinear in optical path. Raw mean thickness cannot represent an unresolved *distribution*. For an explicitly uniform, contiguous path interval [τ−h,τ+h] (e.g. locally linear thickness across a simple pixel footprint and roughly fixed μ), its exact average is antiderivative difference /2h. Absolute cumulative integral F=∫R grows with optical path and FP16 difference suffers cancellation. Fourier DC is phase-average D(μ)=Σ color projection of (1−B) averaged polarizations. Instead tabulate the small oscillatory integral G=∫(R−D)dτ normalized by maximum τ; reconstruct average as D+[G(upper)−G(lower)]/interval width in normalized coordinates. Do **not** blur μ with ordinary mipmaps; use axis-aware 2D lookup. Precompute dense 4097 optical samples and compare integral to 2049 grid (max normalized cumulative residual discrepancy 1.496e−6).

Fixed table grid tested with actual F16 quantization and ideal linear weights:
- Max normalized absolute cumulative node rounding .00024414 vs residual .000001907 (~128× smaller). The difference's **quantization-only** bound is 2e/normalized interval width (+ DC rounding for residual); zero observed bound violations; this is not a bound on underlying interpolation/optical model error.
- Across 8 palettes×320 held-out footprints (10 half-width target strata .1–400nm, truncated into valid range), broad d-halfwidth ≥30nm, 33×513: mean-thickness max RGB error .33711, two-point raw quadrature .22431, four-point raw .13806, absolute integral .00830, DC-residual integral .000975. This is why wide footprint must not just average a few points on oscillatory material.
- Narrow footprint G subtraction still fails: residual across all widths max .01868 (33×513) and raw absolute max .22904. Use two-point Gaussian quadrature of raw Fresnel LUT for narrow path, residual integral for wide. Threshold sweep 10/25/50/100/180nm in optical-path **half-width**. 25nm branch on 33×513 max .002824 over all cases, averaged MAE .0001501; 17×257 max .01094, 33×257 max .01029. Threshold is an empirical candidate chosen from disclosed sensitivity sweep rather than analytic universal guarantee. Revalidate on actual workload; don't claim every possible interval safe.
- Separate translating linear thickness ramp: 12 cases (4 palettes ×3 footprint widths), 3 view angles ×65 frames. Compare frame-to-frame RGB differences vs direct exact box reference. Mean-only max temporal RMS error .018121, DC-residual filter .0001902; average across cases ~122× lower. Max absolute color error .190286→.004914. This is synthetic controlled temporal approximation, not proof of real TAA, gameplay stability or FPS.
- Strong negative: two equally weighted discrete thickness patches with same mean and variance as a uniform interval can differ up to .180784 RGB from uniform box. Therefore a mean texture plus variance/mip alone does not identify correct distribution. Require authored near-linear/uniform footprint, or separately represent distribution / use physical multisampling. Do not replace all texture filtering with this method.

Tier B 33×513 raw + residual tables each ~132.3KiB plus tiny DC 1D table. Narrow path nominal 2 bilinear fetches, wide 2 residual samples + DC lookup; no per-pixel spectral integration. Can amortize DC by shared angle data or packing only after actual shader design/precision test. User can choose lower-point or high-quality filtered palette; not necessarily lower GPU time than existing no-iridescence effect.

## Tier C — universal nondispersive dielectric GLn transform, certified table approximation

When substrate and film IOR are real and nondispersive, Fresnel coefficients are wavelength independent. For any real nondispersive IOR pair, use common equal-energy color transform

K(u)=Σ_λ W_λ cos(2πu/λ),
J(u)=Σ_λ W_λ (λ/(2π)) sin(2πu/λ).

Then average harmonic k at optical τ±h via K at center (point), Gaussian 2-point of K for narrow interval, or [J(k(τ+h))−J(k(τ−h))]/(2kh) for wide interval. This shares two 1D spectral transform tables across materials instead of requiring a film-specific 2D array or dynamic spectral loop. Film/substrate IOR and thickness remain artist-adjustable; measured complex/dispersive metals explicitly excluded. Use per-harmonic coefficient recurrence and select lowest K whose **combined** geometric tail plus table/footprint error certificate ≤.005 per RGB channel.

Certification for fixed discrete spectral observer:
- Linear interpolation error of K ≤ Δu²/8 Σ |W|(2π/λ)^2 plus exact represented F16 node max error. J error analog with Σ|W| 2π/λ plus F16 node error (J encoded /160).
- Uniform-average difference of two J endpoints yields at most e_J/(kh). Narrow 2-point Gauss uniform-average error ≤ (kh)^4/270 max |K''''|, with |K''''| bounded by Σ|W|(2π/λ)^4; add K interpolation/quantization error.
- Multiply each vector error bound by absolute combined polarization harmonic coefficient, sum with Poisson remainder. Select whichever narrow/wide error estimate is lower per harmonic. Refuse out-of-domain transform argument, ill-conditioned amplitude, unsupported dispersive/absorbing film and any bound exceeding tolerance. These bounds are on the represented discrete spectral function and ideal interpolation/evaluation; no claim of exact floating point shader guarantee, full-spectrum colorimetry or arbitrary illuminants.

4097 nodes each on 0..48,000nm for K/J, nominal 64 KiB total two RGBA16F tables common across compatible palettes. Test four known dielectric palettes + 12 held-out randomly chosen real IOR pairs (film 1.25–2.45, substrate 1.1–2.2), 2,048 random μ/thickness/box cases. All 2,048 admitted by K≤8 and combined bound .005; 1,058 at K1, 535 K2, 380 K4, 75 K8. Independent direct 128-point spectral box reference: max admitted error .002135, zero observed certificate violations. 8193/16385 nodes very similar actual max errors, little additional benefit at tolerance because Poisson truncation dominates. Useful genuine reusable mathematical transform, **not automatically cheaper** than Tier A: up to two filtered samples per harmonic (point can one), real Fresnel interface arithmetic and certificate selection. It earns quality/dynamic flexibility when many authored dielectric IOR pairs or changing uniform film footprints justify shared table, not a general metallic replacement. For pure point lookup with fixed palette prefer one texture. Actual GPU texture precision/coordinate error/FMA not modeled, and dynamic branch overhead/latency must be measured.

![Synthetic coated-ring and box-filter comparison](comparison.svg)

Smooth synthetic rings with same analytic geometry/white studio environment, fixed clearcoat fit at representative 350nm vs exact spectral Airy vs optical LUT and thickness variation. Bottom color strip compares mean-only, uniform-box reference and residual filter. Decorative environment and display tone mapping shared. Not a full native lit asset, directional GGX integration, measured object or actual captured jewelry. Download SVG locally if host blocks embedded image data.

## Reproduction

Python 3 + NumPy; Pillow for visual only. Run from disposable checkout/copy:
```
python probe.py > regenerated-base.json
python refined.py > regenerated-refined.json
python lookup.py > regenerated-tables.json
python universal.py > regenerated-universal.json
python fine.py > regenerated-fine-and-temporal.json
python visual.py > regenerated-comparison.svg
```
CC0 optical data subset and provenance included; probe embeds same numbers. Committed filter results compact rows include explicit column names, rounded to ten significant digits; scripts regenerate full raw output. No runtime shader file or native GPU test.

## Claude/owner quality & performance handoff

1. Explicit authored material opt-in. Film thickness in nm, uniform scalar film IOR, actual substrate optical palette (selected measured Au/Ag/Cu or identified dielectric), strength/coverage. Preserve existing F82/clearcoat/ordinary metal materials; don't activate merely from base color or generic clearcoat. If considering KHR_materials_iridescence importer, audit proper extension semantics/required-vs-optional and dynamic textures separately, preserve material identity and exact fallback; no guessing unsupported feature.
2. Coherent film modifies the **same local microfacet Fresnel factor**, not additive emissive or an independent macroscopic clearcoat highlight. Use incident microfacet angle L·H (or V·H reciprocal) and consistent geometric microfacet frame. Energy R∈[0,1] per wavelength; ensure diffuse/transmitted/absorbed allocation consistent with existing base layer; no arbitrary double Fresnel or base addition. Signed spectral-projected RGB requires appropriate gamut/energy strategy after reference compare. Roughness/layer normal, multiple interfaces, anisotropy, IBL/angular integration, area lights and multi-bounce GGX still require separate A/B. In particular ordinary prefiltered environment reflection times a view-angle color is not a validated film IBL solution. Start direct punctual lights and compatible smooth/low-roughness material; keep unsupported indirect/area cases explicitly existing.
3. Tier A fixed-material one lookup, Tier B filtered uniform/simple authored thickness footprint, Tier C mathematically conditional dynamic real dielectric shared transform. Higher quality may cost more, adjustable explicit material switch; prefer texture path when visually similar. Validate actual texture channel packing linear-vs-sRGB, FP16 formats, texel centers and mip disable, input range/angle fallback, shader arithmetic and normal-map consistency. Thickness distribution must be known/approximated with validated condition before use of uniform filter; otherwise point/other physical multiscale mode, not a silently assumed Gaussian/box.
4. Hardware A/B later by Claude on real compatible hero jewelry/metal/lacquer/cloth trim, same camera/light/exposure; rotate object under neutral directional/area/colored light; compare thickness sweep, camera subpixel motion and real TAA, alpha/shadows/occlusion, metals/dielectric negative controls, film factor=0 and thickness=0 exact baseline parity. Start with path-traced coherent reference on controlled slab/ring matching actual optical coefficients then actual game scenes. Compare actual GPU timestamps/frame p50/p95 and real visual difference at current GPU-limited 160fps (~6.25ms). Raw cost: Tier A one filtered texture+sqrt; Tier B two/three texture samples adaptive; Tier C up to 8 harmonics ×2 transforms, real interface sums and bound decision. No claim of faster hardware, user may prefer quality at measured cost; preserve default stock speed and label tradeoffs. These optical tests satisfy a research gate, not a production merge gate.
5. Engine source and shared coordination files remain untouched; no external engine code, no private assets. No promise to reproduce proprietary shading or actual hardware color/FPS.

