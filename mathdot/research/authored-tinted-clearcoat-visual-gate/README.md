# Authored tinted clearcoat at gameplay size – HOLD extra two-angle runtime
**Ordinary material first, actual CPU visual only.** 15 matched Cycles 64spp 256² images, ~85px original object widths, original decorative curved wood lid and domed enamel metal plaque. No closeup or mesh reduction, no private assets. [Actual unscaled comparison sheet](sheet.svg), [display differences](metrics.json).

Read left to right: native-style untinted ordinary clearcoat, same authored normal-incidence baked substrate tint + ordinary clearcoat, stronger artist-tuned baked control with wood substrate specular scalar reduced from .5 to .25, standard Blender tinted coat (view-corrected), two-angle central-light Beer reference inside identical Blender coat closure. Three fixed camera/light setups: normal view24°/sun31°, held-out light grazing68°, held-out view grazing63°. Real finite-size sun 2°, dim ambient and ordinary path lighting; exact central-direction approximation therefore not physically exact multi-light or environment transport. Physical authored normal-thickness .45–1.7mm wood and .438–1.64mm metal, invented channel per-mm absorption respectively [.105,.35,.95] and [.74,.18,.55], IOR1.5, coat roughness .17. Geometry and maps matched, no arbitrary texture enhancement.

**Taste judgement at 1:1:** ordinary authored baked color improves dramatically over *untinted* raw control, but that is not a feature win. Green enamel is already convincing with same-source baked base tint and white coat. Amber wood becomes slightly richer with true underlying closure attenuation; ordinary tuned base+spec not identical but already pleasing and very close. Existing Blender view-only coat tint vs two-angle is visibly almost indistinguishable under all three views. HOLD extra two-angle runtime integration and broad photorealism claim; if user specifically wants tint within clearcoat, consider a narrowly authored optional single-view tint first only after actual Godot material A/B. No recommendation to change ordinary materials or ship another runtime pass. Strongest ordinary control is the author-baked color + scalar substrate spec reduction. Untinted raw not a fair high-quality comparator.

## Why this is a distinct useful visual check
Independent source check [Blender 4.3.2 Cycles SVM closure.h lines 224–249](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/closure.h#L224-L249) confirms standard Coat Tint evaluates a Beer attenuation exponent 1/mu_t(view), assumes outgoing direction follows same path angle, and lacks multiple internal bounces. Also corresponding OSL lines153–165. Standard CoatTint=exp(-2 tau) encodes normal round-trip attenuation. For true one-entry/one-exit planar local layer at given external directions, mu_t(x)=sqrt(1-(1-x²)/eta²), A=exp[-tau*(1/mu_t(L)+1/mu_t(V))]. Feed exp[-tau*(1+mu_t(V)/mu_t(L))] into Blender's CoatTint to recover the central-direction ideal absorption under its existing view exponent, preserving same underlying and top coat closures. This validates only the angular absorption factor for authored local one-pass substrate under primary directional light (not actual full refracted transport, physically accurate rough bounces, exact Fresnel entry/exit or arbitrary indirect light). Blender's actual PBR closure differs from Godot. No native GPU, engine or full volumetric proof. No spectral wavelength conversion, true colored light transport, or measurement of real resin.

In 3 views actual full-image pair RMS display codes (ordinary / light-grazing / view-grazing): ordinary normal-baked 4.55/1.76/3.11; tuned baked 2.74/1.22/2.03; native Blender view-only tint .314/.632/.518. Fixed broad wood ROI pair RMS 11.05/4.13/7.47 -> tuned6.63/2.74/4.76; metal ordinary and tuned near .89/1.19/1.33. Pair differences to analytical primary-light target, not true reference error; includes finite sampling, floor and ROI coverage. Native standard Blender coat uses actual optical tint and exact same path-lighting closure as analytic target except attenuation exponent. Strong physical full layered multiple scattering reference belongs to separate math lane; no new runtime model here.

Read fresh current ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d, failed results c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, Cloud c94de157031c6217a30061a0c46c0d710d0cf839, SWARM 166528b06d233a172ccf77c65566c048a87c9843. Separate cross-synthesis lane compares native Godot source shape, exact one-way/return terms, stronger conventional baseline and energy. Owner-ordered first ordinary gameplay-scale gate; no later macro, volume or fabric renders because ordinary adequate.

## Reproduce
```
blender -b -t 4 --python-exit-code 1 --python gate.py -- /tmp/clearcoat
blender -b -t 4 --python-exit-code 1 --python tuned.py -- /tmp/clearcoat
python compare.py /tmp/clearcoat
```
Original authored procedural RGB/optical thickness, no external imagery. Shader trees generated directly from public mathematical definitions, no copied engine code. Actual CPU render receipts:

```
RESULT ordinary raw 3.529900328000167
RESULT ordinary baked 3.683583717000147
RESULT ordinary coat_view 4.853382700999646
RESULT ordinary two_angle 4.203514955999708
RESULT light_grazing raw 2.7631227010001567
RESULT light_grazing baked 2.8539698039999166
RESULT light_grazing coat_view 2.534234134000144
RESULT light_grazing two_angle 2.9194526410001345
RESULT view_grazing raw 2.7941957889997866
RESULT view_grazing baked 3.307891008000297
RESULT view_grazing coat_view 2.4647969260004174
RESULT view_grazing two_angle 2.521454616000028
META {"depth_mm_wood": [0.4500000007538769, 1.699999999246123], "depth_mm_metal": [0.4377340164568125, 1.6399899624436358], "sigma_per_mm": [[0.105, 0.35, 0.95], [0.74, 0.18, 0.55]], "eta": 1.5, "coat_roughness": 0.17, "resolution": [256, 256], "ortho_width": 0.445, "seed": 199, "spp": 64}

RESULT ordinary baked_tuned 2.6576432390002083
RESULT light_grazing baked_tuned 4.1985249859999385
RESULT view_grazing baked_tuned 3.0680524290000903
META {"depth_mm_wood": [0.4500000007538769, 1.699999999246123], "depth_mm_metal": [0.4377340164568125, 1.6399899624436358], "sigma_per_mm": [[0.105, 0.35, 0.95], [0.74, 0.18, 0.55]], "eta": 1.5, "coat_roughness": 0.17, "resolution": [256, 256], "ortho_width": 0.445, "seed": 199, "spp": 64}

```
