# Authored eye wetline optical detail — HOLD production geometry
Neutral synthetic eye-region close-up, unrelated to prior cornea-conic iris optics or Cloud Claude eye shader. No actual person, anatomical/medical model, diagnosis, character assets, or inferred hidden tissue. The idea of explicit waterline/tear meniscus geometry is established VFX practice, not a novel technique; this work checks whether the specific authored optical bridge is clearly preferable to a very strong ordinary painted/clearcoat wetline in matched CPU stills.

## Reproduce
Blender4.3.2 Cycles CPU, 4 threads, 320×320 128 spp with adaptive threshold .025, AgX, transparent background, no post-denoising:
```
blender -b -t 4 --python-exit-code 1 --python render.py -- /tmp/eye-wetline
python compare.py /tmp/eye-wetline
python qa.py
```
Actual `presentation.svg` 9 matched panels (front, oblique, low grazing light/views; dry, painted glossy, refractive bridge), `crop.svg` explicitly 2× nearest-pixel magnified crop of same source, NOT a new high-res image. Front geometry is repeated with independent Cycles seed for actual sampling-noise comparison; separate camera + light stills, no continuous animation or temporal validation. `results.txt` records actual CPU image and separately calculated geometry tests.

## Same authored swatch and controls
Ordinary coated spherical eyeball radius12.5mm, synthetic gold-brown radial pigment on sphere, simple coated PBR sclera/default iris (not conic cornea or actual eye reconstruction), procedural eyelid/orbit skin geometry and neutral matte pigment with slight SSS. Identical sparse 79 individually curved lashes, same lighting/camera, same eyelashes in every mode; no separate lash improvement claim. Neutral eye swatch only, no scans/real person.
- Matte marginal pigment on lower-lid-to-globe strip.
- Strong painted control: same authored strip support and base color, glossy coat IOR1.333, roughness .035.
- Closed authored rounded dielectric wet bridge on same underlying matte support, clear glass IOR1.333 roughness .026, buried lower surface connects approximate authored contacts. This is a stylized geometrical bridge, **not calibrated or exact concave physiological tear meniscus**. Actual shape intersects opaque skin/globe/support intentionally at contact; may cause sampling artifacts and has no precise interface geometry guarantee. No simulation of tears/drop flow, blinking, wetness state or medical measurement.

## Measured CPU visual result (negative/uncertain)
At 320-square, water bridge adds a subtle bright/dark lower rim with more visible scattering/reflection under grazing view, but is **conspicuously speckled/noisy** even at128 spp. The simple painted control produces a clean small specular stripe on lower lid without the conspicuous grain. I would prefer ordinary painted/clearcoat for this asset and frame budget; do not call this a production quality improvement. 
- Whole opaque-overlap display-space RGB RMS vs geometry: dry .01574, painted .01642 front; oblique dry .01348/painted .01243; grazing dry .01387/painted .01289. Values include many unchanged pixels and cannot establish physical accuracy.
- Front lower-rim ROI x36..283 y173..223: painted vs geometry RMS .04355, MAE .01291; dry vs geometry .04138/.01251. Two independent seeds of same geometry RMS .03348 and MAE .01433 in same ROI. Differences are comparable to finite-sample noise; no statistically converged visual advantage, no psychophysical error claim. A stronger high-sample actual dielectric reference and convergence/denoising controls would be needed before native integration. Distinct from previous corneal eye study; this negative result concerns only our lower-lid bridge.
- ~12.1–16.6s per 320px CPU panel on cloud, not native cost/FPS.

## Separately calculated geometry
- Authored projected XY footprint width .485–.690mm; at 33mm/320 ortho front scale ~4.7–6.7px (before foreshortening/occlusion). Exposed top minus authored support .0390–.1200mm (median .0746mm). Full closed volume thickness .091–1.072mm includes deliberately buried portion between lid and eye sphere, **not exposed optical thickness or measured tear film**.
- Fine strip grid160×12, two sides 4,186 vertices/4,184 polygon faces/approximately8,368 triangles; opaque strip support2,093 vertices/1,920 faces common to controls. Coarser grid80×6 would have1,134 vertices/~2,264 triangles, 40×4 410/~816. Independently calculated 8,000 off-grid parametric sample points, both possible triangulation diagonals: fine top positional max1.995µm, flat facet angular deviation max7.71°; 80×6 max6.512µm, angular9.92°; 40×4 max19.10µm, angular13.39°. Smooth normals differ, no actual coarser render, no highlight continuity or native cost certificate.
- Geometry is almost certainly unnecessary at gameplay camera distances where width is subpixel; optional author-controlled higher-quality eye wetline only if actual optical shape, motion/contact and view-dependent reflection are visibly validated. Existing texture/coat is a stronger practical default. Runtime transparency/refraction sorting, occlusion, environment probes/offscreen data, cost and TAA remain untested. No hidden image reconstruction, no GPU tests.

## Primary public references
- [Epic Digital Humans](https://dev.epicgames.com/documentation/en-us/unreal-engine/digital-humans?application_version=4.27), public documentation describes explicit lacrimal meniscus as established artistic geometry/material practice. Read public description only; no source code/assets copied.
- [High-Quality Capture of Eyes](https://studios.disneyresearch.com/2014/11/19/high-quality-capture-of-eyes/), Disney Research 2014: geometric and appearance distinctions of sclera, cornea, iris; our synthetic sphere intentionally does not reconstruct these measured components.
- [Realistic Eye Motion Using Procedural Geometric Methods](https://media.disneyanimation.com/uploads/production/publication_asset/66/asset/realisticEyeMotion.pdf), primary eye motion/skin context, not implemented.
- [Virtual eye region: development of a realistic model to convey emotion](https://www.sciencedirect.com/science/article/pii/S2405844019364382), 2019, author-modeled tear line and eyelash geometry; this implementation is independent.

No engine changes, no PC, no private user assets. Read fresh ledger184867db, failed c7d37281 and Cloud board8e893943/SWARM166528b0 before new work. Own independent review branch.
