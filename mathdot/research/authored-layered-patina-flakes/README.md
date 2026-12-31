# Authored layered virtual patina and flaking on curved bronze armor

**Result: optional hero-asset geometry specialist; HOLD general/default integration.** No GPU or Godot engine run. This is a stylized, original virtual material, not a photograph, chemistry model, measured copper optics, or a real-life substrate treatment. The flake layout is deliberately coarse and chipped at armor-art scale, not a photoreal reconstruction of a specific asset. Use explicit authored layer geometry only for deeply flaked paint/shells with visible curled lips, undercuts and direct microshadow at grazing/close camera distances. Ordinary flat or normal PBR is still preferable at distance and for smooth stains; texture-only relief is a strong alternative for much of the color.

## Reproduce
```sh
c++ -O3 -std=c++17 -fPIC -shared tracer.cpp -o tracer.so
OPENBLAS_NUM_THREADS=1 python render.py
```
Python NumPy and Pillow. Deterministic hash intentionally wraps uint32, and NumPy may print a scalar multiplication overflow warning. Raw results, 768² same-source top PBR maps and labeled 256² 4 rays/pixel sheets are included. No external source textures, engine code or production assets used.

## Prior/technique
Dorsey and Hanrahan, [Modeling and Rendering of Metallic Patinas](https://graphics.stanford.edu/papers/patina/) (layered appearance and weather fields); Jakob et al., [A Comprehensive Framework for Rendering Layered Materials](https://research.cs.cornell.edu/layered-sg14/). Prior Mathdot work on material blending/roughness mip and relief is separate: this independent mesh adds an actual thin exposed shell, side faces, underside, and gaps not present in any single-valued heightfield. No claim of a new optical BSDF or unique research novelty. Prior records read: main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb, ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d, failures c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, Cloud board 329ca543aa3904f4911b45afa74a137e6a0056d1.

## Actual comparison
All tiers use the same stylized material, ordinary metallic-roughness GGX and studio illumination. Three matched views and two grazing-motion phases. Reference is the original curled geometry with direct hard microshadow, not measured physical ground truth. Other tiers: (1) flat color PBR, (2) same 768² baked tangent normal PBR, (3) unusually strong 512-step top heightfield ray intersection+bisection+shadow, (4) equal-poly raised level flakes with shadow, and (5) curled flakes without shadow. (3) uses a solid volume below its top and cannot encode undercuts; its grazing silhouette discrepancy is a negative control, not a claim about all possible parallax implementations. Curled bare shell floats above substrate by construction: it is *not* a contact-constrained fracture simulation.

### Measured CPU, reference-relative errors (linear RGB RMS)
| View | Flat PBR | Normal PBR | Strong heightfield | Level raised | Curled no shadow |
|---|---:|---:|---:|---:|---:|
| Plate close | .01856 | .01695 | .01042 | .00979 | .01028 |
| Grazing | .02634 | .02658 | .01557 | .01429 | .00948 |
| Macro chipped edges | .03482 | .03437 | .01534 | .01715 | .01462 |
| Motion phase difference | .011190 | .011232 | .007057 | .006977 | .004086 |

Grazing coverage RMS: flat/normal .06323, strong heightfield .19647, level raised .04640, true curl without shadow 0 (same geometry as reference). False foreground grazing: 47/47/2621/8/0. At near macro, ordinary normal map dominant visible material disagreements 8,803, strong heightfield 2,911, level raised 3,435, actual curl 0. That last equality is tautological geometry reuse, and only its omitted shadow is separately measured. In ordinary close view, heightfield improves RGB but makes false outer silhouette 573 pixels vs 5 flat; undercut/side effects are not universally visible. Full actual reference shadow-hit rate 6.17%, 9.28%, 6.99% for the three views. All comparisons use identical virtual lighting except explicit no-shadow modes. Top map represents 32.19% exposed bronze, 18.76% oxide and 46.66% paint top over its square, no underside or paint edge at vertical top projection. Actual top relative height range [-.00435045,.03651463].

### Geometry and work
Measured code constructs 63,094 base triangles and 100,774 total triangles for 133 separate virtual paint flakes. Geometry is ~1.60× simple sampled solid base, but both mesh tiers deliberately over-tessellate the base. The exact non-penetration calculation bounds concave macro interpolation error by K times squared flake diameter and substrate perturbation by its max stored vertex height; float64 authoring requests .0003 virtual units clearance. This is a calculated sufficient bound, not a runtime-certified FP32 engine test or evidence of natural adhesion. Shrink inside disjoint clipped Voronoi cells prevents projected overlap. Actual audit 128 generic rays, 99 shared BVH/brute hits, zero disagreements, max distance delta 0; 103 common 384/768 top hits, zero hit disagreements, max delta 1.86e-7. The standalone CPU reference rendered .585–1.247s/view, normal .261–.312s, and strong serial heightfield 7.277–11.715s; these are not GPU/raster performance comparisons. Direct triangles on native GPU and texture/microshadow in rasterizer have entirely different costs. No native hardware parity, fps, temporal AA or POM cost claims.

### Native acceptance proposal
For authored hero armor, keep conventional material at medium/distant projected scale and opt-in separate flake meshes near camera, with baked normal+height as lower-quality LOD. Require shared maps and UV/tangent conventions, immutable parent depth, no intersecting shell under deformation, backface/two-sided material checks, correct shadow bias and clipping; independently test actual grazing silhouette, glints and moving direct shadow, TAA/FSR, mesh LOD transition, shadow maps and many instances in both target backends. Direct native texture/map path, ordinary artist-authored mesh flakes and POM are strong baselines. Do not choose a geometry quality tier solely on this CPU render time. Reuse original source art or explicit authored layer masks; no guessing hidden real geometry. 
