# Authored virtual oval and clipped off-axis bokeh

**Decision:** useful optional cinematic look when the author wants anamorphic-style oval and off-axis cat-eye highlights, not a universal improvement to all cameras. This is an authored geometric effective pupil, not a real calibrated lens, physical construction, aberration or screen-space hidden pixel reconstruction.

Primary sources: Kolb, Mitchell and Hanrahan, [A Realistic Camera Model for Computer Graphics](https://www-graphics.stanford.edu/papers/camera/gamma-corrected/) SIGGRAPH 1995 describes distributed rays through stops and lens elements; Pharr, Jakob and Humphreys, [Physically Based Rendering, Realistic Cameras](https://pbr-book.org/3ed-2018/Camera_Models/Realistic_Cameras), §§6.4.5–6.4.7 actual pupil-bounds sampling, zero contribution from blocked rays, radiometric area and angular factors. Those are strong established models; no claim of new optics. Here only a synthetic positive virtual pupil is modeled. Equal weight over the pupil is deliberately simpler than PBRT radiometry (cosine-fourth factor, sensor distance/exposure and aberrations omitted). The GRH intake's positive integration/support idea is relevant conceptually; no theorem reliance.

## Independent finite geometry

An ordinary parallel-focus paraxial camera has chief direction q=(qx,qy,1), focus depth Z and aperture position A=(Ax,Ay,0). Ray direction is (qx−Ax/Z,qy−Ay/Z,1), so at any depth z it intersects xy=A + z(qxy−A/Z). For an isolated front-facing planar emitter, its blur support is the affine image of the pupil (including the factor 1/z−1/Z in sensor coordinates). Therefore elliptical stretch is already exact for the **unclipped**, fully visible ideal planar case; no need to invent a new filter. A second pupil restriction changes that support, orientation and throughput with field position, which a simple global stretch cannot reproduce.

Normalized pupil D is unit disk intersect a disk of radius R=1.12 centered at −p; p=(1.25 qx/Q,1.25 qy/Q), Q=.65. Transform u in D to A=(.32 ux,.68 uy), hence pupil ellipse and offset elliptical stop; radius of circular equal-area control sqrt(.32×.68). This is a prescribed virtual field-dependent pupil, not a claim that those parameters map to a physical camera. Its normalized area fraction t=area(D)/π lies in [0,1], full when d=|p|≤R−1, zero for d≥R+1, standard two-circle overlap elsewhere. Constant field radiance C then yields tC, and no masked rays contribute energy. Independent chord integral and 2,965,504 dense membership checks at 181 displacements: max area formula discrepancy 1.57e−6 vs chord quadrature and max .0005393 vs Fibonacci samples. Our 96 proposal estimate has mean absolute area deviation .00824 and max .04155; 512 .00226/.01286, 2048 .000795/.00430. Analytic throughput can remove constant-field quadrature error if sampling uniformly within true clipped pupil and weighting by exact t; implementation would require proper sampling/PDF, not blind normalization. 

## Actual CPU ray render

Original scene: three opaque polished virtual colored spheres at z≈3.7–5.7, background at z=12 with discrete colored luminous discs (synthetic night-light grid, no imported assets). 128² per panel, same camera chief perspective, aperture area, fixed display mapping x/(1+x) then power 1/2.2. Frame0 focus near central sphere, frame1 camera translates laterally, frame2 focus shifts to8.5 while camera remains translated. No temporal interpolation, only separate ray-rendered snapshots. The actual rays intersect the nearest sphere or background; no spreading an already composited pixel across occluders.

![Frame 0](pupil-0.png)
![Frame 1](pupil-1.png)
![Frame 2](pupil-2.png)

Five columns, left to right:
1. ordinary circular 96 rays;
2. full oval 96 rays, *stronger than simple post-process stretch where occlusion exists*, and exactly the stretch support for isolated plane;
3. full oval 96 multiplied by exact field-dependent pupil throughput;
4. actual clipped pupil, 96 proposals, rejected rays zero;
5. same clipped pupil, 512 proposals denser reference.

Unclipped oval direct-ray baseline is intentionally stronger than a simplistic image-stretch filter. We did not implement a global warped image, since it changes sharp geometry and is strictly less appropriate here. Even adding analytic throughput preserves excessive highlight support near corners; only clipping actual pupil does cat-eye shape. This is not a defect of ordinary circular camera; controls intentionally specify different virtual optical looks. 

|Frame|ordinary circular RMS|full oval RMS|oval + throughput RMS|clipped96 RMS|clipped96 display RMS|
|--|--:|--:|--:|--:|--:|
|0|.34450|.34808|.16980|.05747|.04088|
|1|.34213|.34722|.17276|.05888|.04208|
|2|.85161|.78422|.29984|.03574|.01060|

Measured linear RGB RMS versus per-frame 512-proposal clipped reference; display RMS is separately computed after fixed tone map. Full oval+throughput mean brightness ratio vs ref 1.016/.989/1.015; clipped96 .999/.996/.999, so shape difference persists even matching mean energy. Fixed exposure mean pupil area .506979, roughly half total pupil accepted on this exaggerated field. This is intentional mechanical-style vignetting, not accidentally dropping energy or real calibrated lens falloff. Tuning exposure or per-pixel normalization changes creative look; if preserving true field throughput is desired, rejected rays must stay zero. 
Actual 44,040,192 aperture proposals in three five-method sheets, 29,306,829 traced scene rays after rejection. Additional first-frame 512 and 2048 proposals, 21,264,544 actual scene rays, reference difference RMS.01652 linear/.01190 display; not exact convergence. 
![Convergence 512 vs 2048](convergence-0.png)

Source-first original witness.cjs, actual result JSON and four byte-verified PNGs. Main witness generates the 3 standard sheets; additional convergence run calls render(0,"clipped",512) and render(0,"clipped",2048). Both finite reference and 96 rays show residual sampling noise, no sensor spatial AA. Real multilens models include more effects, including nontrivial pupil shape, pupil-dependent ray mapping and cosine radiometric weights; not claimed here.

### Practical scope and handoff

Optional named camera pupil/ellipse aspect, field clipping artist strength, exposure semantics. A strong engine baseline with existing gather/layered DoF and authored ellipse may achieve most of unoccluded look; use actual near/far layered occlusion where available, no reconstruction of hidden pixels from a single depth/color buffer. The user prioritizes visual quality, so accept optional cost where a real handheld/cutscene optics A/B benefits. Test equal output resolution, field-center/off-axis moving headlights and bright emissive lanterns, occluding foreground geometry, focus rack, exposure control enabled vs disabled, sample count/noise, GPU pass cost and temporal stability. Ordinary circular and ellipse are defaults/fallbacks for noncinematic scenes. Strong direct ray/path-traced reference if authored scene permits. Earlier circular bokeh cubature 7982b5... HOLD and centered reciprocal-depth studies address different problems; virtual tilt/swing dd0314... changes focal plane, not pupil shape. Layered DoF hidden-background restrictions remain. No actual PC/GPU/native performance, source mutation, physical optics fabrication, or claims of arbitrary optical simulation. Board 90baed4f86a73b159679b6b806a98e7293d97c13 (FINAL-PICTURE excludes existing DoF; MOTION-BLUR has post-DoF hook); main bf6c9467..., ledger184867db..., failures c7d37281... reviewed. Research-only.
