# Ordinary first: costume-sized velvet sheen — HOLD new shader

**Decision:** no new fabric BRDF/prototype. An original 640×480 folded burgundy costume swatch (~190×250 px) was actually rendered in Cycles in 3 light/view poses with ordinary PBR, brighter artist-tuned ordinary rough/aniso, and established Principled multiple-scattering sheen. The unzoomed ordinary was visually already very close. The actual render and geometric AOV provenance are maintained separately by [Rig reference branch](https://github.com/kasherdata/Mathdot/tree/review/velvet-drape-source-reference/mathdot/research/velvet-drape-source-reference). This is not a physical measured velvet, not actual Godot imagery, and no native GPU test or PC use.

## Measured CPU actual render vs actual established sheen

| RMS of Reinhard linear-toned RGB, opaque cloth | Front fit | Opposite held-out | Grazing held-out |
|---|---:|---:|---:|
| Actual ordinary Cycles PBR | .003983 | .001800 | .001321 |
| Actual brighter artist ordinary (satin-like) | .015617 | .015567 | .009611 |
| Godot source-shaped tuned GGX+rim/aniso | .003124 | .002728 | .003279 |
| Existing Mathdot documented Lambert+cloth_sheen | .004759 | .004066 | .004498 |
| Existing Mathdot sheen increment on actual ordinary base (optimistic) | .001464 | .000655 | .000963 |
| Known Charlie increment on actual ordinary base (optimistic) | .001136 | .000786 | .001151 |
| Known Charlie source-shaped base + albedo scaling | .002784 | .001770 | .001718 |

Zero actual ordinary opaque pixels exceeded .03 max-channel toned error in any pose. Rig independently saw ordinary vs reference as close at real 1:1 scale (covered display-code RMS 3.63/1.45/.945). No compelling visible need for another shader. Existing piece numerically beats new known Charlie increment on both held-outs, with qualified **optimistic** actual-base overlay, not implemented native composition. Documented existing custom light replaces ordinary direct GGX, which explains larger direct fit error and is not recommended as universal material replacement.

Only first pose 5,000 deterministic opaque pixels trained all fits; two light/view controls frozen. Original actual geometry, normals/tangent, position, visibility proxy from calibrated actual white Lambert AOV. Actual finite 4° light and source-shaped CPU center direction are not identical; source ambient is common simple modeled constant, not native IBL. Partial edges retained actual PBR, actual scene context untouched, stats include mask and full frame, no inflated effect via crop. Fit values are diagnostic, not artist presets. All existing source references and future negative controls in [proposal](https://github.com/kasherdata/Mathdot/tree/review/ordinary-first-fabric-sheen-proposal). No new method before ordinary visual win; no physical fabric/satin/black cloth universal claim or native shader timing.

## Existing native source / math controls

Pinned main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb. Actual Forward+ direct source `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl` blob 249de218a977bc1e133ed1afed364803cd175cb7 lines 196–199 view-rim and 276–287 anisotropy. Existing merged `modules/mathdot/mathdot_shaders.cpp` cloth_sheen formula: positive sine-power distribution with fuzz clamp .2–1, visibility denominator, no whole-material energy compensation. Published mathdot/checks/applied-research-2/README.md tested native control. Independent positive quadrature shows extreme white sheen alone max 1.00883752 at fuzz .2, N·V=.0001 (256×1024), while tested practical μ≥.02 grid max .89846. Do not claim universal 98% or full-material energy theorem; existing documentation's restrained sheen color and actual overlay fit .102/.013/.022 is much lower. Known public Charlie also has extreme low-r grazing >1; fitted roughness constrained ≥.30. See raw numeric receipts.
 
Primary references: [Conty and Kulla 2017](https://fpsunflower.github.io/ckulla/data/s2017_pbs_imageworks_sheen.pdf), [KHR_materials_sheen](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_sheen/README.md), [Disney 2022 multiple-scattering sheen](https://disneyanimation.com/publications/practical-volumetric-sheen/), used by [Blender Principled reference](https://developer.blender.org/docs/release_notes/4.0/shading/), not Charlie or actual measured sample. Existing piece one power plus direct lobe, no new cost/claims. StandardMaterial ordinary artist roughness/anisotropy first; existing MathdotShaders cloth_sheen optional on authored fabric if actual real game needs, preserve GGX separately if custom shader is used. No new implementation.

Reproduce `python brdf.py`, `python compare.py /path/to/rig/out` (NumPy/SciPy). Actual input hash in comparison JSON. Before any future native work, actual intended character garment and moving lighting must visibly fail strongest ordinary or existing Mathdot on actual Forward+ at 1:1, not merely a reduced numerical metric. Source-only review branch; board read fresh before push. No production edits.
