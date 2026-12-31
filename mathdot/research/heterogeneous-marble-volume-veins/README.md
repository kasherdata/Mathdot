# Heterogeneous translucency in carved marble/calcite-like stone
Research only; no engine/production change. Synthetic authored model, not calibrated marble or measured hardware.

## Why this is visually relevant
A carved stone medallion with millimetre-scale thickness variation can transmit warm grazing/back lighting through thin edges, while its internal veins shadow and color light differently from a painted surface. Usual surface PBR and spatially uniform subsurface profiles are strong defaults; neither can be assumed to reconstruct an unknown 3D mineral structure from an albedo texture. This is an author-supplied material volume, not procedural recovery of a real asset.

## Reproduce
Blender 4.3.2 Cycles CPU, 4 threads, transparent PNG, AgX. Run:
```
blender -b -t 4 --python-exit-code 1 --python render.py -- /tmp/marble --presentation
python compare.py /tmp/marble
blender -b -t 4 --python-exit-code 1 --python render.py -- /tmp/marble-motion --motion
python compare.py /tmp/marble-motion
python diffusion.py
python boundary.py
```
Model: watertight 72mm medallion, 57,346 vertices, 57,600 faces, eight carved petals, edge chips and taper (roughly 1.1mm rim, 8–10mm core). Identical geometry, camera, procedurally authored co-registered 3D vein material and grain bump for every control. PBR opaque vs Principled random-walk SSS weight .75 (radius RGB=(1,.9,.72) and scale1.6mm) vs rough dielectric+homogeneous scattering/absorption with surface vein tint vs same glass/12% microcrystal layer and heterogeneous 3D scattering/absorption. Volume scatter/absorption parameters are deliberately synthetic authored values, **not** measured marble coefficients. Front, grazing side and warm back light. Moving side-light fixture is prepared but was not executed. Path tracing is cloud CPU and finite-sample/no denoiser: volume grain is sampling noise, not actual material texture. No render time / quality claim for native Mathdot. Native uniform screen-space SSS is not identical to Blender's random-walk control.
 
## Separately calculated diffusion model
Steady, positive finite volume diffusion solves −div(D∇u)+a u=s on a 2D slab with absorbing boundary exit flux. Face conductances are harmonic; output flux and absorption balance to ~4.2e−13. Millimetre-scaled synthetic absorption/scattering-like parameters are used only as inputs to this model, not fit to the rendered medallion. 32 configuration/source families assess resolved periodic layers vs uniform arithmetic diffusivity, scalar training-fit, laminate tensor (across-layer harmonic, along-layer arithmetic), and empirical fitted two-class surface tint. Effective anisotropic diffusion supports fine layer texture transport but cannot alone recover local surface phase. Across axes and phases, at .4mm strong contrast the median held-out raw profile error was 37.50% arithmetic, 32.94% fitted scalar, 23.27% tensor, 19.32% fitted surface baseline. For moderate contrast, empirical surface baseline 6.86% beats tensor 16.57%. No claim of a universally improved tensor.

For vertical veins meeting a planar surface, local exit flux is approximated by macro gradient times local normal conductivity. Multiply homogenized flux by D_z(x)/D_eff,z, optionally renormalize each exit profile to preserve predicted average escape. This is a boundary-layer approximation, not a full heterogeneous transport solution. It is positive and requires explicit authored vein field and orientation. Fine layers and smoothly varying source support its central hypothesis. At .025mm resolution, held-out sources:
- Strong vertical .2mm pitch, phase 0, .2mm pixel-footprint relative L2 errors: 16.24% arithmetic scalar, 1.60% tensor, 12.98% fitted isotropic surface, 0.347% fitted tensor+surface, 0.346% normalized physical correction. Thus the strong empirical tensor texture is effectively as good as the physical gain, and can win elsewhere.
- Strong vertical .4mm pitch, phase 0: 28.54%, 23.85%, 14.18%, 4.74%, 4.71% respectively.
- Strong vertical .8mm pitch: physical boundary correction roughly 10–12%, no longer reliably accurate, and 3.2mm coarse/high-contrast cases commonly lose to empirically fitted surface controls. The test does not establish practical quality for arbitrary mineral swirls, 3D objects, rough surface boundaries, or directional single scattering.
- Raw flux discretization convergence remains limited (~12.55% for .05 vs .025mm strong .4mm vertical pointwise profile; at .1mm spacing ~19.87% using aligned setup). Thus the .025mm reference is a resolved finite-grid calculation, not proof of full continuum accuracy. The simple 8-sample pixel convolution has zero padding at slab boundaries; all models use the same definition.

Actual presentation.svg is the matched 12-panel 256×256 Cycles CPU render (64 samples PBR/SSS, 128 samples volume). Visual result: backlighting through true internal heterogeneous vein volume darkens the carved core and brightens thin rim relative to painted veins with homogeneous volume. Internal contrast is distinct, but opaque PBR/SSS has much clearer high-frequency surface veins under front light, and volume CPU rendering remains conspicuously noisy, even after several minutes. This is a physical specialty reference, **not a polished photoreal improvement**. Moving light code is unexecuted. HOLD runtime until a denoised/converged reference and practical directional transport appear demonstrably better at real-time cost.

Full results are in diffusion-results.txt. A possible authoring offline path: calculate spatially varying diffusion or bake directional transport for genuinely translucent assets with known thickness/vein structure; optional high-quality runtime could evaluate coarse anisotropic diffusion plus local boundary gain when fine-aligned lamina assumptions hold. A spatially heterogeneous full solver/reference remains best at coarse veins, sharp boundaries, irregular thickness, or complex lighting. Ordinary PBR/SSS remains default; no global engine change, no claimed near-real-time algorithm. GPU costs, texture footprint, and native rendered validation remain unknown.

## Public references
- Jensen, Marschner, Levoy, Hanrahan, [A Practical Model for Subsurface Light Transport (SIGGRAPH 2001)](https://graphics.stanford.edu/~srm/publications/SG01-subsurf-abstract.html). Measured marble example in paper lists reduced scattering 2.19/2.62/3.00 mm⁻¹ and absorption .0021/.0041/.0071 mm⁻¹, RGB IOR 1.5; do not treat authored synthetic volume parameters as these measured quantities.
- Arbree, Walter, Bala, [Heterogeneous Subsurface Scattering using the Finite Element Method](https://pubmed.ncbi.nlm.nih.gov/20855913/), primary paper: spatially varying material transport, not copied implementation.
- [Modeling and Rendering of Weathered Stone](https://graphics.cs.yale.edu/publications/modeling-and-rendering-weathered-stone), primary author page for physical appearance context.

No external textures, character assets, or copied proprietary implementations. Checked pinned main/failure and coordination board, no production edits.
