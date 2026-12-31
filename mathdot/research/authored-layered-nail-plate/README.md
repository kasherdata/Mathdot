# Authored curved nail plate optics and local pigment parallax
**HOLD full dielectric/volumetric geometry for production quality.** Ordinary strong painted glossy PBR on the same geometry looks cleaner in this experiment. Separately calculated local Snell pigment offset is a feasible specialist close-up approximation for known authored plate/base, but not native-rendered or GPU-tested. Neutral synthetic fingertip; no person, anatomy calibration, medical interpretation or private character asset.

## Reproduce actual visuals and calculation
Blender4.3.2 Cycles CPU four threads; ordinary path tracing (MNEE disabled) 320×320, 128 spp adaptive threshold .024, AgX, transparent background, no denoising.
```
blender -b -t 4 --python-exit-code 1 --python render.py -- /tmp/nail
python compare.py /tmp/nail
blender -b -t 4 --python-exit-code 1 --python render.py -- /tmp/nail-mnee --quick --mnee
python qa.py
```
`presentation.svg` 12 actual matched CPU stills: rows front, grazing side, free-edge/back lighting; columns opaque PBR, strong coat, actual curved dielectric with absorption and approximate surface edge scattering, full volumetric scatter/absorption. Camera, light, finger, closed plate geometry, base pigment and cuticle identical across controls; camera/light change together between rows, no continuous motion validation. Independent front thin-layer repeat seed tests the render noise. `mnee-negative.svg` real 32-spp 256px front negative approximate MNEE sampler test.
 
## Authored scene/model
Neutral synthetic tapered fingertip with rounded nail shape, low skin lip and dorsal nail bed. Closed authored curved nail plate from parametric grid100×64,13,130 vertices/13,128 polygon faces (~26,256 triangles), separate pigment bed6,565 vertices/6,400 faces. This is intentionally dense CPU reference, not a game mesh prescription.
- Plate vertical thickness .360–.535mm by author function, geometry width ~12mm. Edge extends from contact region into free tip, all materials share geometric thickness. Underlying base painted pinkish pigment/longitudinal variation, deliberately lighter basal/tip tints for strong artistic surface-only controls. Ordinary PBR same color generator, with second control additional thin glossy coat and slight SSS.
- Actual rough dielectric IOR1.50 and roughness .12, 6% diffuse near-surface component; simpler layered control adds authored edge-dependent diffuse and absorption only (not true bulk scattering). Full volume mode uses authored 420–1570/m scattering, 120/m absorption parameter and anisotropy. Values not fit to measured keratin; not a physiological or medical reference. Intersections and underlying geometry contact approximate; source body synthetic. Source color and refraction deliberately separated.
- Blender MNEE shadow caustics documented as approximate (errors on rough/curved surfaces, one refractive BSDF and shadow-only limitations). Quick MNEE image goes substantially darker with residual speckle; this is not a successful variance reduction or physically reliable reference. Keep ordinary path tracer for comparisons.

## Actual measured visual results (negative)
Painted with coat renders clean soft rosy color and bright longitudinal gloss on same curved solid plate. Actual dielectric versions show color/edge differences but **obvious MC grain persists** even at128spp, and no convincing practical fidelity win. Physical edge thickness visible equally in opaque controls because actual silhouette mesh is shared. Front central ROI x115..204 y80..207, display-space difference vs thin-layer: opaque RMS.11424/MAE.09728; coat .11073/.09455; full volume .05040/.03501; independent thin-layer repeat .06406/.04811. Volume-vs-thin lower than actual noise scale, paint has genuinely different mean appearance but no measured real-material reference to call it less correct. 
Whole opaque-overlap RGB RMS against volume (opaque, coat, thin): front .13381,.13110,.07793; grazing .10649,.10350,.06223; edge .09657,.09219,.05004. These are differences only, not accuracy or perceptual score. Actual CPU render times ~7–8s ordinary PBR/coat,22–42s dielectric, 35s thin independent seed repeat. No native or GPU performance claim; noise dominates actual layered images and visual judgment favors ordinary coat under tested budget.

## Separate calculated geometric parallax (not a shader or image improvement)
For an authored smooth 2D elliptical cross-section with Rx7.3mm,Rz5.6mm, inner base ellipse and outer vertically offset by known .36–.535mm thickness, cast camera ray through a clear dielectric IOR1.5. Use Snell in local surface frame: D=−cosθ_t N+sinθ_t T, sinθ_t=sinθ_i/1.5. Exact smooth inner ellipse intersection solves At²+2Bt+C=0; stable first positive root t=C/(-B+sqrt(B²−AC)). 942 independent Brent numerical roots vs exact formula max discrepancy2.50e−10µm. No iterative path tracer needed for this restricted cross section. Simpler tangent-plane approximation t=h N_z/cosθ_t, h vertical thickness (use normal thickness for general formulation), pigment x approximately P_x+tD_x.
16,000 deterministic accepted rays restricted to authored plate region, angle≤85°, valid lower-plane hits; three explicit unsupported outside/overthick/reversed cases refuse. Not generic curved 3D plate, contact/free-edge region, rough microfacet direction undersampling, arbitrary refracted background or volumetric scatter.
| authored cross-section | mean zero-offset error µm | mean local plane error µm | local max µm |
|---|---:|---:|---:|
| central,≤50° |152.959|1.417|16.991|
| edge,≤50° |221.125|6.072|35.044|
| central,50–85° |320.130|7.049|39.138|
| edge,50–85° |244.807|14.816|60.502|
At macro 29mm/320px the source position deviation from painted zero-offset is mean1.69–3.53 pixels, local plane approximation mean .0156–.1635px. This is geometric authored pigment location only, **not actual rendered color accuracy**. Known synthetic sinusoidal base pigment amplitude .1, fixed ideal box footprint .090625mm, pitch .5mm: zero-offset color RMS .0941 vs plane .00816. For 1mm pitch .0903 vs .00431. For .5mm footprint/pitch .5mm, authored sine averages identically to near-zero in both; large scale sampling can suppress the benefit. Actual texture gradients, source/view/roughness distributions and nonplanar refraction require stronger filtering. The uniform box average uses fixed local displacement, no real GPU texture filter or changing ray across footprint.

Possible quality tier: ordinary opaque glossy painted plate remains strong default. On explicitly authored known thin pigment layer (not unknown subsurface anatomy), cache normal, thickness, pigment coordinates, optional guarded tangent Snell pigment lookup for closeups where texture is genuinely resolved. Apply only central, front-facing attached region; outer/free edge, unknown geometry, roughness/multiple scattering should use conventional authored texture or accurate specialty method. Need actual shader/scene GPU A/B and proper optical energy/transmission; this is not claimed new math, near-real-time physical layer or measured nail realism. No engine edits, PC or native GPU.

## Primary public context
- [Nail anatomy](https://www.sciencedirect.com/science/article/pii/S0738081X13001351), 2013, laminated keratinized plate over base; anatomical context only, our synthetic shape and optics not calibrated.
- [Rendering of Wet Materials](https://graphics.stanford.edu/~henrik/papers/egwr99/), Jensen/Legakis/Dorsey 1999, optical distinction of surface layer and subsurface scattering; not directly nail modeling.
- [Blender 4.3 manual, Cycles Caustics](https://docs.blender.org/manual/en/4.3/render/cycles/object_settings/object_data.html), explicit acknowledged approximation of MNEE, including brightness and curved-surface errors.
- No measured optical nail data claimed; THz/diagnostic wavelengths not suitable as visible rendering coefficients. No code or assets from other research copied.
Fresh ledger184867db, failures c7d37281, Cloud boardfa90cf6 and SWARM166528b0 read before work. Own review branch only, no shared/source files.
