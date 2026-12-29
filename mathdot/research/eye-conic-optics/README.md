# Authored conic eye optics: independent ray-reference and close-up visual comparison

**Research / Claude implementation handoff.** No engine code edits, GPU/owner PC usage, or private assets. Tests ran on CPU in the cloud. Base Mathdot revision `2d19cc1ad9dba91e749861890afaf864251eeff7`.

## Why this specifically matters for character quality

At angled close-up, real irises and pupils appear through a curved transparent cornea, not merely as painted flat eyes. A generic screen-space refraction pass may displace unrelated scene color and cannot reconstruct an occluded iris. The desired rendering feature is an authored eye-local optical map, preserving gaze, pupil, limbal ring and viewing-angle parallax, independent of the screen texture. Public references:
- [Epic eye shading overview](https://dev.epicgames.com/documentation/en-us/unreal-engine/shading-models-in-unreal-engine) describes an eye-specific material tightly coupled to geometry and iris shape/distance. Feature benchmark only; no proprietary source read or copied.
- [Disney Research, High-Quality Capture of Eyes](https://studios.disneyresearch.com/2014/11/19/high-quality-capture-of-eyes/) documents person-specific sclera, cornea and iris geometry; from a 2014 graphics research publication. 
- [François et al., Image-based modeling of the human eye, IEEE TVCG 2009](https://doi.org/10.1109/TVCG.2009.24) investigates optical iris morphology and refraction (bibliographic record [here](https://pubmed.ncbi.nlm.nih.gov/19590107/)). 
- [Chiang et al., Plausible Iris Caustics and Limbal Arc Rendering, SIGGRAPH 2018](https://history.siggraph.org/wp-content/uploads/2022/09/2018-Talks-Chiang_Plausible-Iris-Caustics-and-Limbal-Arc-Rendering.pdf) motivates anatomical anterior segment shapes and explicit illumination phenomena. This work does **not** model caustics or the limbal arc.

## Actual baseline in current public Mathdot/Godot source

`scene/resources/material.cpp`, blob `36b9f8800e24eb5a8f5454c19b8f9591f261c207`: lines 1797–1812 form the view normal (possibly normal-mapped) and subtract normal.xy times an authored scalar from SCREEN_UV. Lines 1815–1827 sample depth at the offset, fade displacement according to depth difference, fetch screen texture (roughness-dependent mip), include it in emission and use the transparent material path. StandardMaterial3D's generic refraction is not a Snell-based anatomical iris ray map. See [Godot official material manual](https://docs.godotengine.org/en/4.6/tutorials/3d/standard_material_3d.html).

Our comparator is a **strong functional abstraction** of the normal-based screen offset with oracle-provided iris color on a projected plane, not the actual GPU pipeline and not a claim about its precise emitted colors. Calibrate scalar offset by least squares on two training views (0°,20°) of the first synthetic eye; test other geometry/view conditions without retuning. It gets an advantage of perfect projected iris color access despite screen-space visibility limitations. We do not model actual screen depth fade, camera FOV, roughness mip, alpha sorting or occlusions.

## Eye-local candidate mathematics

Use authored anterior and posterior corneal conics (axisymmetric shape, asphericity Q with 1+Q>0, apex z0 and curvature radius R). For w=z−z0, the implicit surface is

F(x,y,w) = x²+y²+(1+Q)w²+2Rw=0.

The front branch sag is w = −r²/(R+√(R²−(1+Q)r²)), r²=x²+y². Restrict both surfaces to their authored caps. Plug ray O+tD into the implicit form for quadratic A t²+B t+C=0; choose nearest positive root using q=−(B+sign(B)√(B²−4AC))/2, roots q/A and C/q (stable sign, finite/zero guard). Reject invalid domain, back-facing intersection and singular ray. Geometric normal is normalized gradient (x,y,(1+Q)w+R). Apply Snell's vector refraction at both interfaces (air→cornea, cornea→aqueous), then intersect the resulting transmitted ray with the authored iris plane. Uphold finite discriminants and positive directed distances; reject total-internal-reflection radicand <0, don't clamp it to fabricate transmission. The visual eye is the iris texture at that coordinate, rather than a sample from already composed screen color. An opaque single-pass eye-local material can represent the visible result while adding separate physically plausible corneal reflection in later implementation.

Independent numerical reference scans the explicit sag graph with 256 steps then 56 binary refinements of the first bracketed crossing; evaluates normals through explicit sag derivatives and computes the refracted direction with a tangent basis and scalar Snell angle. It does **not** solve the analytic ray quadratic. It is a bounded synthetic oracle; its finite bracketing may miss truly tangential/numerically tiny crossing intervals outside tested grid.

## Reproduction and results

Python 3 + NumPy; Pillow for comparison only. Run in a disposable copy:

```
python probe.py > generated-results.json
python controls.py > generated-controls.json
python guard.py > generated-guard-results.json
python visual.py > comparison.svg
```

5 authored eye shell geometries × 6 orthographic view angles (0°,15°,30°,45°,60°,70°) × 65×65 sample rays = 126,750 queried rays. 46,091 reference-visible iris rays. Example cornea anterior R 7.8 mm, Q −.2, posterior R 6.5 mm, Q −.15, axial shell thickness .55 mm, iris plane 3.1 mm behind anterior apex, iris radius 5.6 mm, cap radius 5.8 mm, indices 1.376 and 1.336. Other synthetic R/Q/radii/thickness/depth/indices vary; these are illustrative authored parameters rather than clinical measurements. No fit to actual game or human geometry.

| Method | Iris coordinate RMS (mm) | Max (mm) | Pupil crossings classified wrongly | Visible iris rays erroneously beyond iris rim | Extra apparent iris rays outside reference shell domain |
|---|---:|---:|---:|---:|---:|
| No refraction | 1.247894 | 7.323827 | 3264 | 4600 | 1400 |
| Calibrated single screen-normal offset | .779690 | 5.700464 | 1720 | 1670 | 2937 |
| One Snell interface (effective aqueous index) | .013104 | .061174 | 46 | 71 | 2475 |
| Analytic two conic interfaces, float64 | 6.78e−15 | 4.14e−13 | 0 | 0 | 0 |
| Analytic two conic interfaces, float32 model | 3.66e−6 | 1.33435e−4 | 0 | 0 | 0 |
| Guarded hybrid (below) | .007792 | .055261 | 24 | 23 | 0 |

RMS over common reference-visible rays; all four primary methods retained all 46,091 common rays. Count extra iris samples on valid reference paths but beyond oracle iris rim separately (calibrated screen method 6, remaining methods 0, in raw JSON); the final column is **outside reference's optical shell domain**. Two-interface analytic and float32 models had zero differences in full valid path domain vs independent reference. F32 profile is NumPy arithmetic, not GPU/FMA or shader compilation. No-index-change controls at 0°,30°,60° match straight geometry to <1e−14mm; equal internal indices make the second interface optically redundant and one-interface comparison agrees to <7e−14mm on valid path overlaps. This checks physical invariants independently of the headline comparison.

![Synthetic eye comparison](comparison.svg)

The same original procedural iris texture, pupil radius, approximate sclera fill, decorative catchlight and display conversion are used in every panel. The SVG is a 0°,45°,60° orthographic comparison of optical coordinates, **not** a fully lit/photorealistic eye. Download/open locally if a hosting viewer suppresses embedded image data. Texture is illustrative rather than an anatomical model.

## Optional guarded one-interface model: potentially useful only after GPU/quality testing

Don't use the fast one-interface path unconditionally: although shared-ray coordinate error is small, it predicts 2,475 extra iris rays whose posterior cap/domain would actually refuse. Conservative admission was derived using the known monotonic posterior sag: march a provisional *segment endpoint* at the lowest cap sag along the first corneal transmitted ray, no root solving. If initial and endpoint radial positions lie within cap, the convex radial norm bounds the entire segment by max endpoint radius. Check the initial ray position is above the posterior sag graph and endpoint no higher than its lowest admissible cap depth. A smaller local radius bound gives a minimum posterior z above the iris plane, so the posterior crossing precedes iris intersection. Bound maximum posterior normal tilt by arctan(rmax / sqrt(Rp²−(1+Qp)rmax²)); combined with ray tilt, require strictly below the critical incidence when internal index decreases. These are conservative domain checks with explicit margins, not a proof of coordinate-error bound. Candidate uses one-interface if admitted, otherwise exact two-interface. Accepted 32,793/46,091 reference-visible iris rays (71.15%), zero extra invalid-domain admission over entire modeled grid; 24 pupil and 23 iris crossings remain wrong due approximate optical coordinates. It is not yet an attractive general accelerator: guard adds arithmetic/square roots/angles, may cost more than direct second quadratic. For low-LOD consider an offline certified subset with projected texture-footprint error tolerance, not auto-select on an unproven visual threshold.

## Claude implementation/real GPU acceptance

1. **Asset contract first.** A separate cornea cap and eye-local coordinate frame, explicit anatomical optical axis and authored anterior/posterior conic parameters, iris plane and UV map, per-eye gaze transform and pupil radius. Respect authored limits; scaled/skinned/deformed or painted-on eye mesh with no such mapping must retain current material. Rigid or uniformly scaled eye transform first; for arbitrary deformed/nonuniform mesh, a spherical/conic optics approximation is not validated. Do not infer person-specific geometry from this synthetic example, replace entire eye meshes automatically or change hero identities.
2. Opt-in custom eye shader prototype: get rasterized front point and geometric normal in eye-local millimetres (verify against conic shape); compute posterior conic hit and refraction then iris UV, with explicit fallback at invalid paths. Using rasterized front position/normal saves front quadratic. Preserve normal-mapped texture for other material detail but don't let pore/noise normals define optical shell; avoid spurious screen refraction or opacity as a workaround. Keep existing physically plausible Fresnel/roughness reflection, direct diffuse iris illumination and eyelid shadow separately; iris optical focus/incident caustics, limbal arc, eyelid contact and pupil deformation remain future work.
3. A/B actual already-authored hero eye only if compatible: 0,15,30,45,60°, close, medium, gameplay distance; gaze moves horizontally and vertically, blink, crossing hair/eyelid/weapon occlusion, pupil dilation, camera motion and temporal AA off/on. Same iris texture and color, gaze and lighting. Compare against offline path-traced geometry matching the authored eye, not our abstract screenshots. Inspect pupil centroid/shape, limbal transition, specular highlight shape, no unwanted screen color/eyelid bleed, consistent shadowing, material identity. Non-SSS/normal materials and incompatible eyes must remain unchanged.
4. GPU timing should measure actual eye shader with visible-pixel coverage, one vs two interface, actual texture filter Jacobian/LOD stability and branch divergence. Per covered fragment with front position provided, exact path adds two Snell computations, one posterior quadratic, iris-plane division and 2D texture sample; no ray tracing BVH or screen texture dependency. An approximate one-interface adds one Snell and iris coordinate but fails unsupported shell boundary domain unless guarded. This is a conceptual operation count only, not demonstrated FPS improvement. Start with exact path for close-ups; use lower cost paths only when measurable image quality permits. 
5. Edge/adversarial tests: near-tangent root discriminants, cap seam, numerical scale, 16/32-bit storage, very near perspective camera, extreme pupil dilation, real optical asphericity beyond covered domain. Current 30-case test only covers exact authored rotational conics, orthographic views and planar iris. Preserve explicit refusals and no default changes until hardware and actual assets establish benefit.

No runtime integration, no claims of new optical laws or photorealistic output. 
