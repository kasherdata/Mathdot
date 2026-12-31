# Native projective-slope specular AA, standalone authored fixture

**Research source ready; native and hardware validation pending.** This is an
isolated actual Godot Forward+ scene and test harness, not an engine patch.
The preceding [CPU research](https://github.com/kasherdata/Mathdot/tree/review/projective-slope-specular-aa/mathdot/research/projective-slope-specular-aa)
restored very narrow polished glints with a guarded slope integral; on eligible
authored synthetic pixels tightened model RMS .00023–.00028 vs real
SS16 .02347–.02715. Calculated full screen RMS −86.7% vs modeled native
roughness limiter, −52.6% vs actual64 with ordinary SS16 fallback (whole screen
numbers combined original full measured residual sum and actual changed pixel
rerender). [Visual CPU crop](https://github.com/kasherdata/Mathdot/blob/review/projective-slope-specular-aa/mathdot/research/projective-slope-specular-aa/images/tight-zoom-frame0.jpg)
is not a native screenshot. This fixture is prepared to test actual native
pipeline and custom standalone shader honestly, not claim CPU gains on a GPU.

Main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger
184867dbd58008d5f5c85144749bffd0cbe3bf1d; FAILED_RESULTS
c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM_BOARD
166528b06d233a172ccf77c65566c048a87c9843; Cloud board
26846e25cb660817a0c97ec50171b00b88bd2875 /
8e893943355f27f1f5bf3eff9774ba147cc3e65f read. No production, claimed source,
main, native TAA, hair, F82, GI or reflections files touched.

## Actual native baseline and corrected premise

- [Actual Forward+ shader](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L1738-L1746)
  blob5eaa1e84add761eba8764fe8f1e913d3b71d8512, native derivative roughness
  limiter default amount .25, limit .18, isotropic roughness filtering after
  native material/geometry normals. RenderingServer.screen_space_roughness_limiter_set_active
  public API. Native scene uses actual built-in native GGX with ShaderMaterial
  supplying exact authored analytic normal, constant material values,
  **no custom light()**, real native limiter on/off. Also actual StandardMaterial3D
  native mesh-normal baseline, which differs slightly from analytic normal.
- **Critical native source nuance:** same shader lines1224–1234 computes
  view_highp = −normalize(vertex_interp) for non-multiview, with no special
  orthographic constant-V branch. Hence preceding ideal orthographic constant-V
  is not literal native view direction. Standalone specialist uses actual
  V=normalize(−VERTEX) in current view space and conservative direction change
  bound, distant orthographic camera z100 makes variation small not zero.
  No constant-view workaround or unguarded native equivalence.
- [Actual light shader](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl)
  blob249de218a977bc1e133ed1afed364803cd175cb7: isotropic GGX D,
  Hammon G, metallic Schlick F90=1; native energy compensation skipped by
  ambient_light_disabled render mode, matching custom direct-source model.
  StandardMaterial3D disables ambient light as well. No F82, clearcoat,
  anisotropy, textures/normals, environment, reflections, indirect light,
  shadow, physical units or extensions.
- [Actual directional-light storage](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/servers/rendering/renderer_rd/storage_rd/light_storage.cpp)
  blobc03644f24ff3d729179e580ac640a9be3b9fbe69: directional L is +basis.z
  in view space; with physical units disabled energy is multiplied by π.
  Actual DirectionalLight3D emits along −L, energy=.045/π, specular=1, white,
  no shadows. Standalone custom direct shade energy=.045 matches intended
  effective source energy. Exact native PBR/custom calibration compulsory,
  not guaranteed. Native source D uses 1−NdotH²; custom point mathematically
  equivalent cross product norm for precision; actual differences possible.
- Established exact GGX slope polygon mass:
  [Loubet et al. 2020, supplement §3](https://rgl.s3.eu-central-1.amazonaws.com/media/papers/Loubet2020Slope_1.pdf).
  [Tokuyoshi and Kaplanyan geometric projected-space AA](https://www.jcgt.org/published/0010/02/02/).
  Screen projective Jacobian/tighter correlated Hammon weight documented
  in preceding research; established polygon integral credited,
  no proprietary renderer copied.

## Native scene and hard provenance

Actual Godot SurfaceTool mesh geometry: base medallion, red central curved
button, three rings of 48 disjoint elliptical shallow paraboloid plates
with rotated positive curvature. Each actual plate is 64 angular segments
×12 rings, continuous triangle mesh with unit vertex normals of exact
heightfield h=−U(.5 pᵀA p+tilt·p); analytic raw normal (A p+tilt,1).
Native PBR exact-normal shader uses local patch affine field, actual mesh
visibility. StandardMaterial3D uses generated true vertex normals.
Native unshaded analytic point/specialist use same actual mesh and same
affine field. Actual pendant subpixel world translation and directional
light movement. No asset copies, no actual game footage.

Each tag owns one convex 64-gon inscribed in ellipse, rotated known axis,
disjoint from other plates and center gem, above broad base. Guard verifies
actual node transforms, camera projection/size/position, exclusive directional
light, actual per-material normal-map refusal, actual finite gradients,
patch center/radius separation and above-base/ outside-gem bounds,
actual camera project_position at one film pixel. Not general unknown-scene
detector. Same **authored affine raw normal field** evaluated directly
in fragment across all internal mesh triangles. Avoids unavailable native
primitive-ID/full-footprint buffer. Never extend arbitrary triangle normals
without complete real footprint provenance.

Specialist shader uses known orthographic screen-to-local U=.005m/film
pixel and explicit pixel step 1/scale, verifies actual viewport and dFdx/dFdy
axis/magnitude (derivatives are validation not provenance), four film corners
within conservative cos(π/64)−.00025 inner scaled ellipse. CPU actual mask
check verifies no accepted silhouette. No guessed texture normals.
Actual tessellated mesh triangle max gradient from cross products plus
.001 margin uniform; continuous piecewise-linear surface gives
δP≤U·pixel_step·sqrt(.5)·sqrt(1+max_gradient²).
Actual V change ≤δP/(||VERTEX||−δP). Directional H change
≤δV/(||L+V||−δV), angle2asin(δH/2), GGX D log derivative bound
2(1−α²)/α. Frozen-H affine raw-normal slope projective quadrilateral,
four edge atan2/divergence terms, determinant includes actual camera
pixel area. Correlated Hammon W bound
.5||n||⁵/[d(2(1−α)v+α(1+v/l)||n||)], exact convex norm interval;
expand raw view projection and Fresnel by δV/δH, D ratio by exp(±dlog).
Real alignment within pixel or center representative.
Require dmin>.7, NdotL/V lower>.55, dlog<.20, correlated weight interval
relative<.30, complete changing-view bound relative<.60,
α .003–.02, positive finite mass and stricter empirical FP32 cancellation
mass＞.001 sum abs terms (not F64 guard). Output accepted estimate or
identical actual point fallback, binary mask/bound diagnostic. Real native
FP32 outward certificate absent. Custom specialist is **unshaded direct
lighting only**, not native shader injection, native shadow/texture/IBL
integration or automatic engine material feature.

Negative fixtures: actual perspective camera, actual OmniLight3D instead
of directional, and tagged actual StandardMaterial3D with generated 2×2
normal texture, expected exit4 before capture. Runner asserts refusal.
Actual silhouette holdout: independent CPU mask check vs authored real patch
manifest/pose/all four corners, not forced arbitrary accepted pixel.
Normal-map custom shading not attempted after refusal. Native negatives
not executed yet.

## Modes and actual visual comparison

- native_limiter:1, native_off:1, native_taa:1, native_msaa8:1:
  actual built-in native PBR with authored normals, true native limiter
  on/off and temporal/MSAA comparators. standard_limiter:1, standard_off:8/16: actual StandardMaterial3D mesh normals, separate comparator.
- native_off:4/8/16: true large native SubViewport sample captures
  same native analytic normal PBR, limiter off. custom_point:1/4/8/16:
  same actual geometry and own unshaded point BRDF. specialist:1, mask:1,
  bound:1: actual custom GPU path/diagnostics. These use true enlarged
  viewport, not internal scaling_3d_scale (clamped2). Optional 32× if
  nonconverged, expensive and only explicit PC permission. 
- HDR readback RGBAH/F only, use_hdr_2d linear (pinned Viewport docs),
  no gamma PNG approximation, little-endian verified dimensions/bytes.
  Score actual high-res each in linear HDR box over pixel then c/(1+c),
  display sRGB. Native analytic metrics compared to actual native off high-res; StandardMaterial3D metrics use own standard_off high-res if present, never native analytic as truth;
  custom metrics to actual custom point high-res. Native limiter must visibly/numerically differ from native off1 (inactive comparison rejected). Native off1 vs custom
  point1 calibration requires tone RMS≤.003, worst1%≤.025. If fails,
  keep separate comparisons and refuse cross-pipeline superiority claim.
  High-res eligible 8× vs16× (or16× vs32×) convergence gate RMS<.02,
  else HOLD. Finite actual native reference may miss extremely narrow
  peaks, not ground truth.
- Mask binary RGB; any accepted outside conservative authored region hard
  failure; all silhouette candidates refuse; positive mask required.
  Same shader point fallback agrees outside mask ≤.002 normalized
  channel relative difference. Bound outside zero; actual HDR excess over
  bound+declared reference delta+.005 reported, no silent adjustment.
  Not FP32 proof. 
- External **hybrid** replaces verified accepted pixels in direct4× actual
  custom render (16 raster samples fallback) with specialist output;
  mirrors earlier quality study, offline only, not live native composite.
  Six-way actual comparison sheet, full/eligible RMS and worst1% and
  motion residual. Preserve actual quality/precision failures.

## PC Claude acceptance only when owner permits

Use isolated checkout, actual graphics session, existing matching official
4.8 and Mathdot builds independently. Python NumPy/Pillow. No editor.
Commands from this fixture directory (new output folders):

    python score.py --self-test
    python run.py --engine /absolute/path/godot --driver d3d12 --out /absolute/path/new_parse --parse-only
    python run.py --engine /absolute/path/godot --driver d3d12 --out /absolute/path/new_dx
    python score.py --captures /absolute/path/new_dx
    python run.py --engine /absolute/path/godot --driver vulkan --out /absolute/path/new_vk
    python score.py --captures /absolute/path/new_vk

Actual parser and shader compile gate. If failed fix fixture only and
record failure, don't alter engine defaults or threshold. Default fresh
process per job, 2 moving frames. 16× is 4096×3072 raster ~96 MiB one
RGBA16F readback,32× ~384 MiB; actual allocation much larger, optional
reference if needed and authorized. Add native_off:32, standard_off:32, custom_point:32 to jobs list explicitly. Avoid extreme game reference.
Separate no-readback native timestamp mode:

    python run.py --engine /absolute/path/godot --driver d3d12 --out /absolute/path/new_timing --bench --jobs native_limiter:1,native_off:1,native_taa:1,native_msaa8:1,custom_point:1,specialist:1,custom_point:4

24 warmup then160 timed, discard30, 130 retained median/p90 GPU and median
CPU viewport time. Positive timestamps mandatory, repeat reversed order
and drivers, complete live game cost/VRAM and frame time separately.
Includes actual standalone shader viewport, not offline hybrid/resolve
or native engine integration. Extra per-light ALU can be expensive:
four atan2/sqrt and interval/geometry guards. No speed inferred from
sample count. If worthwhile optional quality tier, actual native integration
requires provenance, precision, actual light/texture/shadow semantics and
fallback. Perspective, near point/area lights, normal maps, clipping,
interpenetration and silhouettes remain outside straightforward specialist.
Prior guarded perspective CPU admitted only14/96 ordinary cases.

## Verified here, no native claim

CPU score ownership/binary corruption/RMS preflight PASS, Python runner
AST PASS. Isolated translated GLSL shaderc compiles 28,788 SPIR-V bytes,
**not** native Godot parser or actual render variant. numeric.py separate
rounded F32-shaped shader simulation 2,048 authored cases with actual
changing-view vectors and true continuous heightfield screen quadrature;
1,261 source eligible,250 accepted both FP32/F64 gates identical, zero
unsupported/outside accepted. FP32 mass absolute max1.395e−6 vs F64;
estimate relative max8.027e−7; independent actual true view 128² Gauss
reference,64² vs128² HDR max .000647. Actual reference tone RMS .000466,
HDR max error .00603, zero interval excess even no slack. CPU measurements
only, not actual native GPU/FMA/mesh triangulation guarantee. 
Cloud Godot 4.8 binary6b1d9928d exists but read-only project prevents
native parser/shader/scene/capture. No owner PC or actual GPU used.
[Detailed preflight](preflight.json). Await real driver acceptance, HOLD
production.
