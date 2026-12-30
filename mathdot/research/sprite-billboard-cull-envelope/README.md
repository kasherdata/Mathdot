# Sprite3D billboarding and nonuniform-transform frustum envelope

Research-only branch against Mathdot 80acbce3de5f80060be41e9946275293a84d410a. Actual Godot 4.8.stable.official.6b1d9928d headless Sprite3D AABB and Camera3D frustum data, source-faithful CPU reconstruction of shader geometry and renderer AABB predicate. **No actual GPU pixels, renderer cull call, matched Mathdot executable, or game assets.** Distinct from prior occluder topology, compression seams, skin/morph/LOD and Gram shear studies.

## Direct source mismatch

- `scene/3d/sprite_3d.cpp` blob `4b9fa0fc8bb3303494f4ac68e17c01baecdbe4c0` identical official/current. Lines123–138 write rectangle position (axis Z conventional sprite); 235–254 write vertices. 257–273 constructs billboard local box from max coordinate extent. 278–283 writes mesh custom AABB and sets Sprite3D AABB. Line303 calls standard 2D material factory with billboard switches.
- `scene/resources/material.cpp` current blob `36b9f8800e24eb5a8f5454c19b8f9591f261c207`, upstream `6e95cbf5bc2e34848ef9925a85286fd4bc80007f`: billboard shader at current1245–1293 identical entire block at upstream1239. For full billboard: replaces authored basis with MAIN_CAM_INV_VIEW_MATRIX columns; retains scale by length of each MODEL_MATRIX column, not authored rotation. Fixed-Y uses normalized horizontal cross axis and world up. Current3103–3109 identical upstream3078–3084: 2D material builder enables keep scale for billboards.
- `servers/rendering/renderer_scene_cull.cpp` blob `1b887997a6b6b551646fddcb1a6a5cb214ab8dbc` identical, 1735–1737 applies authored instance transform to local AABB. 2029–2031 reads custom or mesh storage bounds. 2950–2957 main frustum test gates ordinary submission.
- `servers/rendering/renderer_scene_cull.h` current blob `32e9687f4754f5a3efcbe16306e8d4e1094d71b2`, upstream `7d33f931d0d8088f0708c3b57f90c01875b6139d`: current251–293 stores min/max and rejects if the nearest box corner has signed outward plane distance >=0. Current adds SIMD but its predicate is the same as upstream scalar218–233.

These are different transformations. The camera-facing shader can put the major scaled rectangle axis where the authored model rotation puts its minor axis. A frustum containing the actual billboard quad may reject its original world AABB. The fact that the local cube fails to cover arbitrary world-oriented corners alone **does not establish main-camera false culling** for centered identity/uniform-scale sprites; camera-aligned side-plane constraints may still be safe. The research instead demonstrates the robust anisotropic rotated counterexample.

## Actual native receipt + clipped quad witness

Cloud headless creates white opaque 200×200 image, Sprite3D pixel_size=.01 (2×2 local), positive scales, axis Z, fixed-size disabled, no extra cull margin, actual camera75° vertical fov, square512×512 viewport at world origin looking −Z. Eight ordinary cases. Native Sprite3D and transformed AABBs, node basis and actual six Camera3D planes in native-results.json; model reconstructs camera-facing quad vertices using the exact shader equations and clips polygon against all six planes, measuring positive 3D world area. This is not image/raster coverage, nor an executed renderer draw test.

- Main witness center (0,6,−5), scale(.1,4,.1), roll90°: actual native local cube [-1,1]³; authored transform world box y[5.9,6.1], x[−4,4], z[−5.1,−4.9]. Source shader billboard instead has y[2,10], x[−.1,.1], z=−5. Top plane nearest native box distance +1.5761014; all points of native box outside that plane. Clipped source-shader quad world area .36732699 (>0). Strong margin, not boundary rounding.
- Symmetric right-edge witness same .36732699 area and +1.5761014 native separation; fixed-Y top same; offset(20,30) top clipped .127327 area and +1.53404 separation.
- Disabled billboard at same authored anisotropic transform is correctly outside; unrotated anisotropic top correctly accepted; contained anisotropic inside correctly accepted; uniform rotated far top correctly outside. No claim universal failure.

## Mathematical envelope (candidate, no patch)

Let local axis-Z rectangle endpoints (x0,x1),(y0,y1), authored basis columns B_i, retained positive shader scales s_i=||B_i||₂ and translation o. Full billboard world vertex is o + R_cam diag(s_i) p, where p=(x,y,0) and R_cam orthonormal. Thus its distance to origin is independent of camera orientation and equals sqrt((s_x x)^2+(s_y y)^2). Maximum occurs at a rectangle corner. Choose A=max(|x0|,|x1|), D=max(|y0|,|y1|), radius r=hypot(s_x A,s_y D). Then o+[-r,r]^3 is the exact smallest **axis-aligned all-orientation** symmetric bound for that arbitrary-camera model. No per-frame camera norm calculation. Use robust hypot/outward rounding; verify supported finite ranges and exact sprite axis/flags. For each camera alone the exact box has center o+R_cam diag(s_i) p_center and extent sum |R_cam,ij|s_j h_j, which can be much tighter but needs multi-view and shadow correctness.

Fixed-Y normal horizontal direction with unit x-axis and world y-axis, sprite z=0: cylinder horizontal radius r_x=s_x A, y interval [o_y+s_y y0,o_y+s_y y1]. Its exact all-yaw bounding box is xz=[o-r_x,o+r_x], y interval above. More efficient than naively inflating all axes. Restrict to conventional axis Z and shader-defined finite cross products (camera direction near pole needs separate treatment). Full/fixed-Y formulas handle arbitrary model rotations and scales including shear insofar as shader uses column lengths; validated sweeps only rotated positive scales (not shear). Reflection/negative scale, non-Z axis, custom shaders, fixed-size screen sprites, nonorthonormal camera, zero/overflow scales, parent animation and multiple cameras/shadow passes are unvalidated. Main-camera full uniform special case may use current valid frustum bound, but do not extend that conclusion to ray queries, occlusion, shadow frusta and other camera orientations.

Renderer currently consumes local AABB & model transform. Do not just replace local max by local hypot under anisotropic rotation: same mismatch remains. Potential future correct architecture: explicitly store a billboard all-camera world-envelope bound and rebuild whenever sprite geometry/model transform changes, without altering shader positions. If restricted to invertible transforms and existing custom local AABB mechanism, preimage of a world sphere has local coordinate support r ||row_i(B⁻¹)||, but transforming that local box back generally causes more inflation and requires inversion/conditioning guard. It is only a fallback design; not implemented. Existing manual extra cull margin can cover selected scenes but is not a universal correction, and may overinflate much more.

## Deterministic 18,000-case model comparison (not native sweeps)

Each of six families 3,000: varied rectangles/centers, scales and model z rotations where eligible; actual native camera planes held constant. Full and fixed-Y candidates use above world box, compared to existing formula and strongest camera-specific exact box. Truth is positive polygon area clipped across all planes, not just a corner test.

| Family | Visible | Existing false rejections | New false rejections | Existing→new false accepts | Exact per-camera box false accepts |
|---|---:|---:|---:|---:|---:|
| uniform |1080|0|0|559→566|0|
| rotated aniso |1302|4|0|788→804|0|
| offset aniso |1272|4|0|1205→1252|0|
| fixed-Y |1273|13|0|529→342|0|
| disabled |1377|0|0|67→67|67|
| identity aniso |1302|0|0|615→809|0|

Mean volume ratio new/old across nondegenerate boxes: full rotated 2.83×, offset 3.01×, fixed-Y .94×, identity aniso 5.86×. Disabled zero-volume surface ratio undefined (model accumulator gives zero, not a volume reduction). Full candidate is quality/correctness, potentially extra CPU/GPU draws; fixed-Y candidate both fixes false rejects and reduces false accepts in this model. Camera-specific support is the sharper benchmark but not integration-ready. All candidate false rejections zero in this screen; exact finite target arithmetic and actual culling/rendering not yet verified.

## Future acceptance

Matched native implementation and framebuffer test: compare ordinary visible and IGNORE_ALL_CULLING or strongly enlarged bound reference for these cases; transparent and alpha modes, rotating parent with anisotropic scaling, variable fov/aspect, ortho, animated sprite/frame/atlas and offsets, multiple cameras and light shadow cull. Check cull dependencies and actual false negatives, compare camera-specific vs static envelope overhead; GPU timing only in real eligible game scene. Keep unsupported cases explicitly separate; camera-dependent/fixed-size behavior is not solved here. Labels have similar code at `scene/3d/label_3d.cpp` lines630–646 but actual rendered storage bounds differ; no Label3D finding claimed.

Reproduce in a disposable cloud test directory:
- godot --headless --path . --script qa.gd
- save the JSON output line as native-results.json; node geometry-model.cjs

No source code change or default recommendation. This is a verified native geometry/plane counterexample plus source-model culling diagnosis and bounded mathematical repair design.
