# Visible authored woven-yarn microgeometry

**Quality-first art experiment, not engine integration.** Original two-color damask/satin-inspired motif, dielectric gold-colored and teal silk-like yarns, no photographed/real textile fit or copyrighted pattern. Distinct from Rig angular weave BRDF approximations and Cloud CLOTH dynamics. Actual over/under geometry, fiber-lobe twist, spatial depth, pores, shadowing and silhouette, the same ordinary anisotropic GGX throughout. No PC/GPU/engine/main/shared edits or arbitrary missing-detail claim. Applies only when projected yarn/fiber detail is resolvable, especially magnified edges, near-camera crossings; distant game views should use ordinary native textures.

## Pictures

[**Actual macro/grazing visual comparison**](results-twisted/compact-comparison.jpg) · [full 7-tier close/grazing/macro panels](results-twisted/full-comparison.jpg) · [grazing motion](results-twisted/motion-comparison.jpg). Every actual panel 256px, 2×2 supersampling, matched camera/liight/material. CPU ray render, not illustration or hardware screenshot. [First parallel-lobe geometry comparison](parallel-first/compact-comparison.jpg) retained; straight ridges looked ribbon/basketlike. True lightly twisted lobe bundle now shows diagonal winding grooves and fine specular variations under the same light. Flat pattern is visibly flat; exact normal-map grooves appear but do not change edge geometry. Strong projected heightfield already quite good at macro, but false solid columns at grazing edge; actual geometry reveals interwoven volumes, real gaps. Synthetic macro cloth swatch intentionally magnified, not measured silk.

## Physical envelope and actual ray intersections

16×16 original crossings. Binary satin over/under pattern plus original medallion inversion and shared raised motif offset +.055 pitch. Centerline crimp plateau extends .40 pitch either side of each crossing, quintic smooth transition in between, represented finite piecewise-linear segments; optional smooth yarn, 3-lobe union and twisted ring-six+core union. Fiber envelope maximum half-width .385 pitch, adjacent parallel neighbors have ≥.23 cross clearance. At every overlap of crossing yarns, both in same crossing plateau and same emboss offset, opposite ±.135 center heights; fine vertical radii + helix offset max .110, total .220 against .270 separation gives **≥.050 pitch vertical clearance**. Piecewise-linear interpolation preserves those bounds. Same-yarn lobes deliberately overlap as a coarse envelope union, not simulated actual microfilaments. Not textile mechanics or fold/stretch.

Finite swept ellipses with linear centerline offsets support stable analytic quadratic ray intersection after clipping segment. Normals from actual surface gradient, tangent from centerline, original authored colors; same ordinary dielectric anisotropic GGX (.14/.36 along/across yarn, no measured scattering/SSS). Top 768² map is genuine projection of exact same high geometry; flat PBR, normal-map CPU model, high-step heightfield raycast+shadow (stronger than standard POM because raycast shifted silhouette), smooth real yarn with/without shadows, 3-lobe and twisted 7-lobe reference. Heightfield has 512 steps+bisection; no new solver. Prior FAILED_RESULTS exact POM on cobbles did not visibly improve Godot, not repeated here.

**Measured CPU** 256 random rays vs independent 4096-step occupancy sweep+16 bisections: 193 common hits max discrepancy 1.0133e−8 pitch, no brute-only or analytic-only, no >1e−4 discrepancies. Same-map heightfield384/768: 198 common hits max8.868e−7 pitch, no hit disagreements. Not all-ray proof or GPU fixture. Original 2K? No external textures; map generated from actual authored geometry. Occupied top 93.30%, visible height −.1470…+.29997 pitch. R16 maps range −.26…+.32 with separate mask.

## Measured CPU visible quality

Applies to **this authored synthetic weave, same lights/views**. Normalized linear RGB RMS vs actual twisted 7-lobe geometric reference (defined reference, not photograph):

| representation | close | grazing | macro | grazing coverage RMS | false-front / missing-front |
|---|---:|---:|---:|---:|---:|
|flat pattern|.14990|.21650|.24427|.26788|213 / 5231|
|normal map CPU|.11087|.21172|.17748|.26788|213 / 5231|
|strong heightfield+microshadow|**.02011**|**.02141**|**.02746**|.12153|1157 / 1|
|smooth actual yarn, no shadow|.09417|.08523|.12861|.03711|38 / 222|
|smooth yarn + geometry shadow|.04835|.06076|.06832|.03711|38 / 222|
|3-lobe actual yarn+shadow|.05106|.05866|.06838|**.02800**|82 / 84|
|twisted 7-lobe geometric reference|0|0|0|0|0 / 0|

High-res actual heightfield cuts macro RGB error ~88.8% vs flat, and beats coarse geometry in color because it bakes the true fine twist detail. True geometry improves grazing coverage: heightfield .1215→smooth .0371 (−69.5%) or3-lobe .0280 (−77.0%); heightfield solid columns 1157 false-front pixels vs38/82. Actual smooth geometry self-shadow improves macro RGB .12861→.06832 (−46.9%). So use actual geometry selectively for edge/void/undercut and visible crossings; baked height+normal already strong for appearance. Not universal geometry RGB improvement.

Measured subpixel camera/light motion residual RMS vs fine geometry: flat .06629, normal .06667, strong heightfield .01622, smooth no shadow .04341, smooth+shadow .03768,3-lobe .03556. Heightfield best approximate RGB motion too; actual geometry reference exact by definition. Grazing geometry reference shadow key-light hit fraction .0934 vs heightfield .2481 (heightfield solid-column over-occlusion), smooth .1070 and3-lobe .0924. Real texture filter/lighting/motion may differ.

## Adjustable cost (calculated mesh counts, measured CPU timings, no GPU claim)

Actual CPU 256²×4 rays/pixel each: close smooth+shadow .652s,3-lobe .795s, twisted reference1.802s, strong fixed-step heightfield28.756s; grazing .194/.341/.915s and heightfield7.484s. Single cloud, analytic rays vs literal dense raymarch, **not native POM-performance comparison or GPU speed claim**. CPU counters in results.json. Calculated mesh-equivalent 12-sided ring, no caps: 58,368 triangles smooth,313,344 3-lobe,2,333,184 twisted for 16×16 micro swatch; actual analytic renderer doesn't instantiate mesh. Do not globally apply millions of triangles to cloth garment. Suggested design screen footprint (not measured switch): ordinary texture/normal/height below 1–2 px yarn footprint; near-visible edge/void or resolved crossings geometry, fine-lobe tier only if resolved. Actual game/GPU acceptance needed. Geometry must map to deformed cloth in future; no Cloud CLOTH changes.

## Reproducible assets / code

```sh
c++ -O3 -std=c++17 -fPIC -shared weave.cpp -o weave.so
OPENBLAS_NUM_THREADS=1 python render.py --pilot
OPENBLAS_NUM_THREADS=1 python render.py
```

Original code; NumPy/Pillow tools. Output results-twisted actual material maps: [RGBA albedo](results-twisted/top-albedo-rgba.png) sRGB, [normal](results-twisted/top-normal.png) linear, [R16 height](results-twisted/top-height-r16.png) linear range −.26…+.32, [mask](results-twisted/top-mask.png). Map data generated from actual authored high geometric source. Roughness/anisotropy constant ordinary authored GGX model; CPU also uses exact per-point tangent orientation, not encoded in these PNGs, so future native anisotropic weave needs tangent mapping, not assume these alone reproduce CPU. Exact hashes artifact-manifest.json. Original parallel version source preserved commit 4e4e0a408208b12bc9346a2e19fc2a81ee2b38d9, earlier results and picture separately archived. Read pinned RESEARCH_LEDGER f67696bf5ccdf2aa0294187ba9ac1fa6fc1423f2 and FAILED_RESULTS c7d37281d2a4489cb4f1eae6caff17fdd07e90d5 and current Cloud board 329ca543aa3904f4911b45afa74a137e6a0056d1 before new work (CLOTH claimed; not touched). Main advanced after branch base, only own review branch changed. Public literature links PLAN. No copied sources, no private assets, no GPU/PC. Recommend authored native height/normal relief first, near-edge real yarn geometry optional quality tier, fine twist only macro. HOLD default runtime implementation until real material and GPU validation.
