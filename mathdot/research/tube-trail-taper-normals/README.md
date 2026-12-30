# TubeTrailMesh tapered rest normals and discrete profile alternatives

Research-only at Mathdot 80acbce3de5f80060be41e9946275293a84d410a. Actual official Godot 4.8.stable.official.6b1d9928d native procedural TubeTrailMesh/CylinderMesh arrays and native ArrayMesh candidate normal roundtrips. No matched Mathdot executable, actual GPU trail rendering, animation/deformation, skinning result, lit image, PC, or production edits.

## Source mismatch with strongest native comparator

TubeTrailMesh represents variable-width tube; radius is baseline radius multiplied by sampled unit Curve value (doc/classes/TubeTrailMesh.xml blob `4717b8230d3e26661ca5ccc4f7e3089391579a7d`, lines7,21–34). It can be used for trails but the issue exists in its undeformed generated geometry independently of GPU particle skinning.

Pinned `scene/resources/3d/primitive_meshes.cpp` current blob `5e3aedf01f57c30fd5cd91a3214910a3b3787f64`, upstream `37e424e4e294432c097eb4733cea41f558759c3d`. Entire relevant TubeTrail side 2508–2599 and Cylinder side 1117–1165 byte-identical at same line numbers. TubeTrail side loops define v (2543–2548), radius = baseline times curve.sample_baked(v) (2557–2560), actual position (2568–2569), but emit purely radial normal (x,0,z) (2570) regardless radius profile. Cap normals generated separately and correct (2601 onward). Cylinder computes side_normal_y=(bottom_radius−top_radius)/height (1119), emits normalized (x,side_normal_y,z) (1144). For a linear positive-radius taper, the TubeTrail geometry is the same frustum as existing CylinderMesh and should have the same smooth rest-frame side normals. Docs permit negative curve values with inverted faces; this witness intentionally restricts to finite positive radius and depth.

Mathematics: p(u,v)=(r(v) sin(2πu), d(0.5−v), r(v) cos(2πu)). Differentiate u and v, outward normal proportional to (sin(2πu), r'(v)/d, cos(2πu)) for r(v)>0,d>0. Constant radius gives current radial normal; linear taper has known constant slope matching CylinderMesh. No new theorem or generic skinning normal claim.

## Actual native receipt, positive-radius profiles and strong controls

84 configurations: constant12; linear24; quadratic24; smoothstep24. Each uses radius1, heights .2,1,4, radial8/24, sections2, section_rings2/8 (total rings4/16), profile endpoints .2→1 or reverse; constant .6. Native Curve.sample_baked values and represented ring radius read back. Quadratic and smoothstep use known cubic Hermite/free-tangent profiles in the full domain. Native sampled profile residual ≤2.04e-5 quadratic and4.30e-5 smoothstep; linear≤1.20e-7. All cap geometry positive. Existing CylinderMesh direct equivalents for constant and linear, same radii/depth/radial/longitudinal counts.

| Family | Current native max side angular error vs analytic authored normal | Current native >15° side vertices | Central sampled slope native roundtrip | Angle-bisector native roundtrip |
|---|---:|---:|---:|---:|
| constant |.003709°|0|max .003712°|same |
| linear |75.965°|2992|max .005588°, 0 >15°|same |
| quadratic |82.876°|3128|max45.013°, 68 >15°|same max/count |
| smoothstep |80.539°|2856|max68.206°, 408 >15°|same max/count |

Angles are per-vertex normalized normal vs analytic surface-of-revolution gradient, not actual rendered pixels. Existing linear CylinderMesh baseline itself max .005588°, side position corresponding difference ≤1.20e-7. Candidate-vs-equivalent-Cylinder angular discrepancy ≤.003247° native. This largely rules out intentional approximation or native packing as explanation for the large taper error. Native caps all variants max .000875°; no opposed triangle centroid normals observed (not winding inversion). Flat case already excellent; avoid changing it.

Narrow candidate creates actual ArrayMesh from native arrays, only replacing side normals using represented neighboring ring radii. Native readback confirms identical complete index arrays, vertex positions, UV1, bone indices and packed weights across all 84 pairs; tangents same submitted input, extra re-pack max component difference4.42e-5. Cap normals left unchanged. No actual rendering, skin matrices or trail effects tested. Constant radius correction unnecessary; direct source could preserve existing raw attributes and avoid extra roundtrip.

Three separate native singular cases 0→1,1→0,0→0: source unit-depth cone directional limit normal mismatch 45° for two nonzero tapers (Cylinder controls near .0043°), all-zero has128 degenerate triangles; candidate **refuses zero-radius or negative/sign-changing radius** because position-defined radial orientation/normal is singular. Renderer behavior at singular apex and allowed inverted faces separate. A future cone-specific directional limit can use azimuth row index like Cylinder, not divide by zero. No need to change this existing contract as part of positive-radius fix.

## Choose only the proven linear specialization first

For a recognized positive constant/linear profile with finite depth, exact tangent slope s=(r_end−r_start)/d. For constant preserve existing output. For linear use normalization once (a=1/sqrt(1+s²), n=(a x,a s,a z)); unlike current TubeTrail, matches existing CylinderMesh. Can recognize exact authored two-point domain[0,1] linear Curve with documented linear tangent modes and verify representable sampled row radii/slopes fit required normal-angle error within selected tolerance; if slopes differ, refuse exact linear classification. No generic detector implemented in engine. Precompute per-row r once instead of existing source inner-loop curve.sample_baked(v) repeated radial_steps+1 times for same row, supporting later normal calculation. This reduces sampled call count algebraically, not measured engine speed.

For arbitrary positive nonlinear profiles, there are two **different targets**, and a universal change is not supported:
- Sampled faceted tube longitudinal bands have slopes s_j=(r_{j+1}−r_j)/(y_j−y_{j+1}). At a shared row the adjacent meridian normals have angles θ0=atan(s_{j−1}), θ1=atan(s_j) relative to radial direction. The angle midpoint θ=(θ0+θ1)/2 minimizes worst angular distance to both incident band normals (triangle inequality; exactly midpoint). This is a smooth local approximation to actual piecewise conic bands, not true derivative of the author's smooth curve. Endpoint uses single band. Central slope instead uses averaged adjacent longitudinal differences. Neither proves correct at intentionally sharp curve knots.
- Native verified central/bisector roundtrips above strongly improve most errors but can make coarse endpoint normal less accurate vs intended analytic profile (e.g. smoothstep endpoints have zero derivative although first/last band is sloped). For quadratic, existing max error to adjacent-band smooth normals82.648°, central18.432°, bisector13.283°; smoothstep existing80.489°, central18.206°, bisector14.001°. This metric excludes azimuthal triangulation error, focuses longitudinal slope. It supports an optional piecewise-band smoothing mode, **not default nonlinear correction**. Coarse endpoint analytic errors remain significant.

## Extra bounded polynomial derivative synthesis (CPU model only)

For four equally spaced ring radii and a known single cubic profile segment, exact cubic-interpolation derivative weights at the four nodes in units of spacing h=1/m:
- left endpoint (−11,18,−9,2)/(6h)
- second (−2,−3,6,−1)/(6h)
- third (1,−6,3,2)/(6h)
- right endpoint (−2,9,−18,11)/(6h).
These are exact on any degree≤3 polynomial; multiply by 1/d for normal slope. Use nearest four consecutive rows within same verified cubic segment, no knot crossing. Evaluation on native sampled radii (double CPU arithmetic, no native candidate re-pack) gives max derivative-normal angle .000079° linear, .070670° quadratic, .209038° smoothstep; known analytical profiles as truth. Observed max radius residual E to those authored analytic profiles supplies deterministic exact-arithmetic slope bound E·sum|w_i|/d; all tested residual bounds contained true discrepancy. Max bound .010876 quadratic/.022927 smoothstep; no claim arbitrary curve has this E or that finite target arithmetic automatically enclosed. A source polynomial coefficient directly differentiated from verified native Curve semantics could be a stronger approach for same authored target. This derivative estimates smooth intended shading, not physically exact piecewise represented geometry; near coarse endpoint it may disagree with incident band normals and need denser geometry/explicit artistic preference. Do not substitute universally for bisector or current radial method. No production integration.

## Reproduction and native follow-up

`qa.gd` creates positive cases plus native central/bisector correction roundtrips and Cylinder controls. `singular.gd` only constructs native zero-radius controls (no candidate). `analyze.py` reads native JSON line; `cubic-slope.py` uses native radii for separate mathematical CPU model. Run in disposable headless cloud project:
- godot --headless --path . --script qa.gd > run.log
- godot --headless --path . --script singular.gd > singular.log
- python3 analyze.py run.log
- python3 analyze.py singular.log
- python3 cubic-slope.py run.log

Native representative raw receipt (ordinary linear taper), native-derived summary and aggregate metrics included; entire synthetic arrays regenerate. Future matched native implementation should test same positive linear profiles, native caps, geometry/UV1/UV2/tangent sign/bone and weights, source curve/frame changes, singular/negative and authored nonlinear cases separately. Actual lit normal-mapped materials/trails under particle transforms/skeleton animation and renderer timing need GPU validation; no new default or production change.

Source/docs pinned current branch and public upstream official source.
