# Authored virtual reflective phase grating: structural color with finite incoherent light

**RESEARCH, optional visible material candidate; HOLD device integration and general physical calibration.** This is a distinct phase-height and broadband optical-material experiment, not an optimization of the previous finite equal-groove Fejér footprint. No real fabrication instruction, physical optical component design, external code execution, native device test, or engine change.

## Actual public body reading and current state

- [Werner, Velinov, Jakob, Hullin (2017), Scratch iridescence](https://3dgraphics.guru/pdf/WVJH17_SIGGRAPHASIA2017.pdf), §3.2 and §4.1–4.2, PDF lines170–208: scalar far-field reflectance by local optical transfer-function Fourier transform, Gaussian coherent footprint, incoherent pixel intensity combination; assumptions include no self-occlusion, homogeneous base and separability for scratch extension. Here the Gaussian window is an explicit model of an authored local field, and incoherent source is integrated separately. Do not double count the same light-source coherence as both.
- [Stam, GPU Gems chapter 8](https://developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/chapter-8-simulating-diffraction), §8.1.2 lines25–49 and §8.2 lines98–117: integer diffraction-order wavelength mapping and anisotropic zero-order term. Our order baseline is stronger than equal weights: it uses Bessel efficiencies and matched finite Gaussian illumination broadening, but infinitesimal order widths rather than finite local phase patch.
- [Clausen et al., JCGT 13(1), 2024](https://jcgt.org/published/0013/01/01/), §3 Eq1–2 PDF lines217–224 and §4 data-derived speckle fit lines381–386,531–543: rough conductive surfaces need measured wavelength shifts and statistical speckles beyond GGX. Their rough-surface calibrated model is not the explicit periodic phase profile here; this work does not reproduce their aluminum measurements.
- [NIST DLMF §10.12](https://dlmf.nist.gov/10.12), 10.12.2–3 Jacobi–Anger identities, [§10.74](https://dlmf.nist.gov/10.74) numerical Bessel caveats, [Wyman–Sloan–Shirley 2013](https://www.jcgt.org/published/0002/02/01/), actual Eq4 analytic CIE approximate XYZ functions. Implemented independently; no third-party code copied.
- Prior [exact finite Fejér footprint](https://github.com/kasherdata/Mathdot/blob/acbeb559d5c53c844f319e70ee63fb6d1b417e12/mathdot/research/finite-grating-fejer-footprint/README.md) assumes equal amplitude finite order count, rectangular aperture sinc² and uniform phase box, explicitly excludes partial coherence, arbitrary height-phase efficiency and spectral/angular mapping. This study instead forms coherent **complex** phase amplitudes of a known sinusoidal authored virtual surface, squares them, and analytically averages independent Gaussian angular source intensities. No replacement of prior technique.
- Read current stable ledger blob f67696bf5ccdf2aa0294187ba9ac1fa6fc1423f2 and FAILED_RESULTS c7d37281d2a4489cb4f1eae6caff17fdd07e90d5 at bf41ec6f404134866689e719403b9dfd13d73247, all five applied research batches baseline. Existing thin-film and deep relief pieces are distinct; ordinary POM, sky/HG and half GGX earlier failed meaningful general visible-gain gate. Board blob f76a70a36bbc23cbae8fa59f1650c40594c8b953 read; only new research folder changed.

## Mathematics

Virtual scalar phase factor exp(iβ cos(2πy+φ)) where y is dimensionless local tangent coordinate in periods and β represents height-dependent reflected phase delay. In actual wave theory β depends on wavelength and cosines of incident/outgoing angles. We introduce a Gaussian window y~N(0,ρ²), ρ equal modelled coherent patch scale in periods, and p=angular tangent mismatch in period/wavelength cycles (outward light/view vectors sum). Then

A(p)=E[exp(iβ cos(2πy+φ)−i2πpy)]
     =Σ_m C_m exp(−a²(p−m)²/2), a=2πρ, C_m=i^m J_m(β)e^(imφ).

Intensity is |A|², never sum of individual amplitudes as energies until coherent cross terms are accounted. For a Gaussian incoherent source distribution in p of standard deviation τ, independent intensity average has closed finite/infinite expansion with each pair (m,n):

C_m conj(C_n) exp(−a²(m−n)²/4) / sqrt(D) × exp(−a²[p−(m+n)/2]²/D), D=1+2a²τ².

This follows by completing the square in the product of the two lobe Gaussians and convolving the remaining Gaussian with source density. Diagonal terms alone give weighted positive orders, with absolute omitted-pair bound sum over m<n of 2|C_m C_n| exp(−a²(m−n)²/4−a²[p−(m+n)/2]²/D)/sqrt(D). For ρ=2.2 and M=14, Cauchy and Σ|J_m|²≤1 yield uniform cross-term bound 29 exp(−(2πρ)²/4) <6e−20. In this regime the positive finite-width Bessel order sum is numerically equivalent within a bound to full pair expression. For shorter patches it is not generally equivalent; retain cross terms or direct reference.

For Bessel series truncated at |m|≤M and |β|/2=h<M+2, absolute amplitude tail ≤2 exp(h²) h^(M+1)/(M+1)! /(1−h/(M+2)), from the ordinary series bound on J_m. Squared intensity error ≤2δ+δ² for amplitude tail δ. Cached coefficient interpolation for visualization step 1/512 in β: |d²exp(iβ cos θ)/dβ²|≤1, piecewise-linear interpolation therefore pointwise transfer-amplitude difference ≤step²/8 before finite order truncation, same bound after normalized Gaussian field integration. Exact-real certifications, not F32/error-rounded GPU proof.

For fixed β, Parseval yields ∫ over all real p of (a/√π) I(p) dp=1, unchanged by incoherent Gaussian averaging. Second independent Gaussian along groove direction gives separable normalized angular tangent-plane density. Physical outgoing direction hemisphere is only subset of tangent chart; per-view β variation, masking, Fresnel, vector waves, multiple scattering, near-fields and real source geometry are not captured by this scalar verification. Thus no claim of universal energy conservation for arbitrary production BRDF or physically measured material. Do not add this as unconstrained extra energy on top of full GGX; reserve a bounded reflectance fraction and verify hemisphere energy under actual angle-dependent model before implementation. Never infer virtual microscopic grating from ordinary color/normal texture.

## Numeric and visual results

`node check.mjs`: 288 actual centered scalar CPU queries with β∈{0,.6,2.8,5.4}, 4 patch sizes, 3 source spreads, 2 phases, 3 mismatch coordinates. Independent direct finite Gaussian field phase quadrature, then emitter intensity quadrature. Initial emitter 49 samples dramatically under-resolves sharp peak (max .02142 error), refinements 1440 spatial ×241 source nodes reduce max error to 1.149e−7. 192/288 diagonal bound admits ≤.001, zero observed violations (96 refused), no negative intensities. 24 normalized density integrals over [-18,18] p, max deviation 4.3e−15 in FP64. These are calculated scalar reference tests, not scene radiance or device performance. Full rows archived. Strong infinite-order finite-light baseline is meaningful but visibly narrower than finite patch for small source.

`node check.mjs --varying`: 144 additional CPU queries with actual β varying with source incident cosine and clipped hemisphere, 361 source nodes. Fixed-beta Gaussian model error RMS .000116 (source std .009, clip0), .001868 (std .065, clip up to1.04%), .002692 (std .18, clip up to19.83%). Absolute max .000574, .006856, .009400, respectively in unnormalized 1D intensity. Broad/grazing conditions unsuitable for general fixed-beta output; use full source angle integration or refuse. Broad illustration below deliberately demonstrates model trend, not calibrated grazing BRDF.

`node check.mjs --spectral`: 240 deterministic angular/material CPU queries with independent 1nm integration; 6nm XYZ RMS .0000822/.0000409/.0000351 across narrow/medium/broad source, 30nm .01665/.00604/.00123; narrow max XYZ errors .000846 vs .2095. Therefore quality tier uses dense spectrum or adaptive/spectral LUT test; coarse 30nm can miss strong narrow colored lobes despite small average display difference. Separate CIE fit errors and display gamut not included.

### Original 128² per swatch, matched views, actual CPU visual

Each PNG has four left-to-right panels: **ordinary anisotropic GGX → strong ideal order baseline → finite local wave model 61 wavelength samples → coarse 13-sample wave**. Matched geometry, light-source distribution and display transform; GGX integrates 7×7 Gaussian angular samples. Aperture along groove and finite source footprint matched for order and wave. Material is virtual ornament with deliberately varying authored tangent direction; no physical component specification. Ordinary GGX uses fixed-spec reference, not a fit to a real measured sample. Near-white colors under extended source are physically expected qualitative result, not measured validation. Display linear spectrum → approximate CIE XYZ → linear sRGB → same exposure/shoulder/gamut clamp. Views change direction with shape held fixed.

- [narrow source view 1](narrow-view1.png)
- [narrow source view 2](narrow-view2.png)
- [medium source](medium-source.png)
- [broad source](broad-source.png)

Observed narrow angular source produces multicolored curved highlight fringes unavailable from ordinary GGX; finite patch brings thicker smoother central specular and fringe shapes vs ideal infinitesimal orders. Extended source blurs/weakens colored structure, while GGX remains achromatic; physically explicit material detail should not be always-rainbow. All four original binary PNGs fetched by exact commit and checked byte-for-byte. Numeric display-code RMSE (compared with 61-bin finite local scalar model) shown below; not quality vs a real photographed material:

```json
[
  {
    "source": 0.009,
    "view": 0.1,
    "res": 128,
    "w": 527,
    "h": 134,
    "methods": [
      "GGX",
      "ORDERS",
      "WAVE",
      "COARSE"
    ],
    "rmseOrder": 10.32560714766664,
    "rmseCoarse": 1.2562888205098364,
    "n": 11896
  },
  {
    "source": 0.009,
    "view": 0.2,
    "res": 128,
    "w": 527,
    "h": 134,
    "methods": [
      "GGX",
      "ORDERS",
      "WAVE",
      "COARSE"
    ],
    "rmseOrder": 10.20746734497567,
    "rmseCoarse": 1.0598144555140612,
    "n": 11896
  },
  {
    "source": 0.065,
    "view": 0.1,
    "res": 128,
    "w": 527,
    "h": 134,
    "methods": [
      "GGX",
      "ORDERS",
      "WAVE",
      "COARSE"
    ],
    "rmseOrder": 1.7692087930536962,
    "rmseCoarse": 0.4214863591537705,
    "n": 11896
  },
  {
    "source": 0.18,
    "view": 0.1,
    "res": 128,
    "w": 527,
    "h": 134,
    "methods": [
      "GGX",
      "ORDERS",
      "WAVE",
      "COARSE"
    ],
    "rmseOrder": 0.25502130577202503,
    "rmseCoarse": 0.15791882290913567,
    "n": 11896
  }
]
```

## When applicable / next step

Optional named structural color or optical engraving material for intentionally authored decorative virtual surfaces; not arbitrary metal/cloth, no universal use and no runtime speed claim. For visible game evaluation compare current measured anisotropic/iridescent material, author-correct spectral or wave-optics reference, multiple emitter angular footprints/motion, curved normal/frame seams, grazing mask and measured per-channel energy. Strong ordinary finite-order LUT with adaptive spectral integration is likely sufficient when known many periods; short-patch coherent case requires cross terms. Appearance is added beyond ray-optic GGX, but do not claim superiority to existing wave optics or actual photorealism; no production merge pending physical calibration and real hardware acceptance. 
