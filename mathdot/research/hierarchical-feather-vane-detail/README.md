# Hierarchical decorative feather vane detail
**Quality specialist, not a new general material rendering method.** Synthetic virtual decorative plumage model; no scan, animal measurement, or production asset. Makes an explicit optical geometry comparison distinct from existing hair fibers and woven yarn work. Existing published feather BSDFs are stronger general approaches than ordinary normal maps; this experiment is not a replacement.

## Reproduction and evidence
Blender 4.3.2 Cycles CPU, 4 threads, 384×384, 128 spp adaptive threshold .03, AgX, opaque rough dielectric pigment fibers, transparent background. Same deterministic geometry, assigned colors, lighting, camera and quill between models. Full render 3 ordinary whole views (front, oblique, back/rim-lit) + 2 near macro views (oblique and very grazing); no actual animated sequence. All image evidence is CPU rendered geometry, not image generation or native GPU.

```
python raster.py /tmp/feathertex
blender -b -t 4 --python-exit-code 1 --python render.py -- /tmp/feathertex /tmp/feather
python compare.py /tmp/feather
# whole views only, if avoiding macro:
blender -b -t 4 --python-exit-code 1 --python render.py -- /tmp/feathertex /tmp/featherwhole --whole
python compare.py /tmp/featherwhole
```

Actual repo sheets whole.svg (9 panels) and macro.svg (6 panels), both verified. Full presentation can be generated as a single 15-panel image; separate sheets avoid output truncation.

- Decorative feather ~106mm including tapered quill, vane around 92mm, author-procedural warm brown/tan bands, some sparse splits/microholes; mild curved surface.
- Reference explicit 410 tapered flattened barbs (54,120 vertices, 52,480 faces), 22,248 finer barbules (266,976 vertices, 222,480 faces), quill 800 vertices/792 faces, same quill for all. Tubes use 6 sides for barbs, 4 for finely spaced barbules, artist-selected roughness and pigment. **Reference not photogrammetric ground truth or measured feather scattering**. No interlocking hooks at microscopic scale, internal medulla, spectral/structural colors, keratin scattering measurements or multiple-scattering BCSDF, and no physical aerodynamic dynamics.
- Strong ordinary card: curved mesh and color/alpha/height textures at1536×3072 made by rasterizing the same projected authored fibrous curves, not a weaker generic texture. Mask equal authored geometry approximation but finite pixel roundoff, line-width discretization, approximate overlap order and only front-projected thickness, not actual BTF. Both color and coverage are seeded, corresponding physical patterns; height/bump approximates fine apparent normals. Bare barbs-only stronger intermediate baseline.

## Measured CPU visual result and scope
Actual alpha and composite display-space differences measured over union mask relative to explicit hierarchical geometry by construction, no perceptual theorem:
| View | Baked card coverage ratio / RGB RMSE | Barbs-only ratio / RGB RMSE |
|---|---:|---:|
| whole front | 1.021 / .0447 | .794 / .0603 |
| whole oblique | .977 / .0461 | .807 / .0654 |
| whole back/rim | 1.039 / .0676 | .797 / .0649 |
| macro near face | 1.019 / .1129 | .792 / .1377 |
| macro very grazing | .656 / .2950 | .891 / .1062 |

The close flat-card version convincingly reproduces the fine front pattern, so explicit geometry is not universally better. At very low viewing angle it loses real layer thickness and directional projected coverage despite the strong exact-author-origin texture; explicit barbs already preserve substantial geometry and tiny barbules recover cross-linked texture/actual layer silhouette. The macro image deliberately magnifies real authored fibers; actual feather as a decorative asset does not need these meshes for ordinary game-camera distances. Full images show conventional card suitable for most views, and dense reference comparatively stronger only when the camera approaches or views nearly tangentially. Unchanged broad differences in color/glint are not evidence of physically measured feather reflectance. Some stochastic sampling noise remains. CPU times approx1.35–10.35s per panel, not a practical real-time renderer benchmark or GPU speedup.

Calculated scale interpretation, separate from render measurements: whole ortho scale115mm/384≈.299mm per pixel. Authored barbs diameter .134–.200mm before taper (.45–.67px), barbules .046–.076mm (.15–.25px); card is appropriate. Macro ortho27mm/384≈.0703mm/pixel, barbs1.91–2.84px and barbules .65–1.08px before taper, now potentially resolvable. This simple estimate ignores perspective/foreshortening, sample coverage and directional fiber projection; it is not a guaranteed automatic detector or LOD threshold. The close grazing view is additionally sensitive to actual depth overlap.

## Practical native quality tier
Hold expensive full hierarchy for hero decoration viewed at very close macro scale where barbs and barbules become individually visible, especially low grazing view. Default to high-quality authored alpha/normal card at ordinary camera distances; intermediate explicit barbs with validated appearance shader/micro-detail are promising at grazing. At macro face-on, a fine card remains a serious alternative. Dense mesh cost is substantial (over 300k vertices per feather), textures also have real storage/coverage costs. Need actual GPU measurement before any implementation: instancing, alpha overdraw, MSAA/TAA motion/flicker, draw counts, vertex processing, texture memory, low-angle silhouette and transitions, animated feather deformation. Prefer explicit user-owned decorative authoring asset importer/quality tier if practical, not adding a speculative material to native renderer. No production code or GPU tested, no PC used.

## Stronger primary research context
- Padron Griffe, Muñoz, Jarabo, [A Surface-based Appearance Model for Pennaceous Feathers (2024)](https://juanraul8.github.io/feathers-rendering/) and [paper](https://onlinelibrary.wiley.com/doi/10.1111/cgf.15235): lightweight 2D textures, analytical geometric masking, and specialized fiber scattering account for barbs/barbules. This is an appropriate strong far-field comparator before proposing a new native solution; not implemented here.
- Baron et al., [Microstructure-based appearance rendering for feathers](https://www.sciencedirect.com/science/article/abs/pii/S0097849321002028), 2022, hierarchical substructure scattering and far-field appearance.
- Huang et al., [Rendering Iridescent Rock Dove Neck Feathers](https://light.informatik.uni-bonn.de/light.informatik.uni-bonn.de/rendering-iridescent-rock-dove-neck-feathers/index.html), calibrated optical BSDF/feather structure and measured appearance; intentionally **not** claiming this authored opaque pigment model recreates iridescence.
- [Modeling and rendering of realistic feathers](https://researchportal.hkust.edu.hk/en/publications/modeling-and-rendering-of-realistic-feathers/), 2002, authored shape + BTF. Stronger BTF than view-independent baked card, contrast with direct microgeometry.

No engine edits, no private assets, no source copied. Fresh Mathdot ledger184867db, failure c7d37281 and board d0d7b0f9 read before work, independent branch only.
