# Authored leather welt and saddle-stitch detail
**Positive authored close-up asset quality specialist**, not general cloth physics or automatic seam reconstruction. Real geometry preserves raised stitch profiles, rounded layered seam edges and occlusion/shadow cues that strong same-source bump/color controls cannot fully reproduce at low grazing views. Whole-object baked seam already looks good; avoid indiscriminate dense geometry. 
No user/private assets: independent neutral cognac leather satchel, rounded body and curved flap, handle, buckle and strap, all macro geometry and simple procedural grain shared. The flap is a solid overlapping piece and a raised rounded decorative welt/piping element is separately authored; not a reproduction of real manufacturing pattern or physical sewing construction.

## Reproduce
Blender4.3.2 Cycles CPU, 4 threads, ordinary renderer, no post-denoise, AgX. Actual 384²/64spp stills for 4 views ×3 materials, and 256²/48spp prescribed five-camera-orbit samples ×2 materials. Python NumPy/SciPy/Pillow.
```
python raster.py /tmp/satcheltex
blender -b -t 4 --python-exit-code 1 --python render.py -- /tmp/satcheltex /tmp/satchel
blender -b -t 4 --python-exit-code 1 --python render.py -- /tmp/satcheltex /tmp/satchel --motion
python compare.py /tmp/satchel
python qa.py
```
Actual `presentation.svg` (1152×1640) and `orbit.svg` (1280×560). All authored source geometry, texture generator, matched rendering and QA scripts are independent. No source assets, no physical stitching/garment solver.

## Strong matched comparison
- Common rounded body, actual curved flap thickness3mm, common hardware/strap/handle, procedural leather grain. Same source UV seam paths, same color roughness target, same dark puncture masks for all modes.
- Baked control: 2048×1024 mask and 16-bit height textures from actual authored stitch/welt paths, local physical Jacobian metric rather than constant UV scale; bump on same leather grain normals, no baked lighting or texture hallucination. Raised thread material and local height projected into same UV. Color/roughness masks match authored thread and welt palette approximately, not exact directional BTF or mesh normal bake.
- Hybrid: true rounded welt with baked thread mask/height. Full: true welt and individual arched tapered-profile threads; remove corresponding color and bump masks to avoid double counting, retain common puncture shading. Raised welt approximate leather profile (width radius2.3mm, vertical radius1.2mm, center +.65mm above flap), source seam path baked and actual geometry use same authored path. Physical ribbon/native displacement/parallax alternatives not tested; strong texture baseline already competitive.
- Source welt length724.05mm, stitches 140 over684.16mm path, equal intended arclength pitch4.887mm with small authored jitter and slant. Actual stitch center chord4.509–5.253mm, base span2.682–3.671mm, median geodesic-polyline-like arch length4.188mm. Thread radius .340–.459mm. Geometry roots purposely extend under leather, max arch upper height1.513mm, sampled nearest welt-center distance≥4.260mm vs max combined radii2.759mm; not an exact self-intersection or physical sewing certificate.

## Actual measured images / visible scope
The four main rows front, grazing whole asset, front macro, grazing macro. Geometry reference by construction, not measured real satchel. Same paired camera/light/material context apart from changes required to represent seam geometry; display-space RGB differences measured over common opaque pixels, include unrelated unchanged areas and MC noise, not a perceptual score or mathematically exact normals. 
| matched view | baked vs full RMS | hybrid vs full RMS |
|---|---:|---:|
| whole front | .02062 | .00975 |
| whole grazing | .02516 | .01439 |
| macro | .03068 | .02063 |
| macro rim | .05013 | .02733 |
At whole view the baked control is convincingly detailed already, little visible benefit. Macro full stitches appear arched individually with naturally varied continuous curved profiles, especially along rounded path; baked stitches look flattened. At grazing macro, opaque geometric thread loops become dark ring/edge highlights and cast actual local shadows, while painted/bump dashes remain flat. Hybrid real raised rounded welt preserves much of the visible edge relief without explicit thread cost. Fraction with >.1 absolute max-channel difference in macro rim: baked3.15%→hybrid.958%; macro face baked4.11%→hybrid.944%. Small changed area is exactly the authored detail and should not overstate whole-object quality. 
Prescribed orbit at 8,22,36,50,64° with fixed camera target/light, five actual rendered stills of baked vs full. Matched per-frame RGB RMS .02238,.02119,.02674,.03519,.03936, consistent with view-dependent geometric differences; not continuous animation, temporal metric or ghosting test. Leather grain and hardware stay common. 
CPU render times approx7.2–18.5s per 384-square still and4.1–6.5s per orbit frame; no GPU/native timing claim.

## Calculated local chart metric and costs (separate from renders)
For local panel parameterization p(u,v), use Jacobian J=[p_u,p_v] and metric G=JᵀJ, nearest segment in UV under metric G:
```
s = clamp(dᵀGΔ/(dᵀGd),0,1)
distance ≈ sqrt((Δ−s d)ᵀ G (Δ−s d))
```
This is local linearized chord metric to define material footprints for same authored seam path; not globally exact geodesic, mesh normal or true stitch occlusion. 12,000 independent random small offsets around actual curved seam path, evaluated direct curved surface chord distance vs constant UV and local metric: constant error median .01708mm,p95 .25269mm,max1.57909mm; local metric median .000164mm,p95 .009207mm,max .12646mm. Curvature/UV boundary changes still matter; for strongly deformed panels update metric or use author rest mapping/true geometry. This directly improves strong baked authoring seam texture correspondence even if explicit geometry not used. No general UV distortion or native shader claim.
- Actual welt 8,856 vertices and 8,856 polygon faces, explicit thread 11,200 vertices/10,360 polygons, ~20k added vertices (~38k triangulated faces, caps included) per deliberately dense experimental satchel. Hybrid keeps only welt geometry. Ordinary maps 2048×1024 per unique flap, raw channels substantial; texture data uses sparse masks and heights, possible atlas/compression/native GPU filtering untested. No fixed memory/cost advantage asserted.
- At whole .34m orthographic span/384 px, author thread diameter .77–1.04px and welt diameter5.20px; macro .105m/384, thread2.49–3.36px and welt16.82px. Pitch whole5.52px, macro17.87px. This is ideal perpendicular footprint only; at grazing real thickness/occlusion persists even when planar footprint foreshortens.
- Projected feature size and view can guide optional tier, not rigorous visibility or TAA/popping criterion. Native mesh material should be author-owned and seam curves implicitly attached to panel. Evaluate projected height/shadow/texture mip at same camera and light, preserve connection under deformed cloth, pressure and camera motion. Prefer painted at gameplay distance; hybrid welt geometry when thickness/shadow visible; full thread geometry only for character closeups/hero props when justified. Use actual TAA/MSAA cadence and hard transition/hysteresis tests; no generic automatic LOD rule. No cloth dynamics, topology retarget, or physical manufacturing validity.

## Public primary context
- Cirio et al., [True Seams: Modeling Seams in Digital Garments](https://gabrielcirio.gitlab.io/projects/trueseams/trueseams.html), 2022: much stronger seam assembly using overlapping folded real patterns and mechanical behavior; our decorative static asset is narrower and independent.
- [Automating the Handmade](https://research.pixar.com/docs/2018.SiggraphTalks.BGKMX.pdf), 2018, Pixar production seam texture UV/parameterization context. No copyrighted source, texture or assets copied.
- [Generating Seams and Wrinkles for Virtual Clothing](https://research.polyu.edu.hk/en/publications/generating-seams-and-wrinkles-for-virtual-clothing-2/), 2008, geometric seam tension puckering along mesh paths; not implemented here.
- Prior Mathdot geometric relief and fabric yarn research considered; distinct coarse authored leather accessory seam profiles, no Cloud cloth solver/source overlap. Actual shader and native scenes remain future work.
Fresh ledger184867db, failed c7d37281, Cloud board90baed4f and SWARM166528b0 read before new work. Own review branch only, no PC or engine/shared file modifications.
