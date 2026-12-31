# Controlled successor: co-located pose/material parity

Research fixture successor to [side-by-side posed test](https://github.com/kasherdata/Mathdot/tree/77e267a67042a4ad8c1ad4b7a763048ef87adb4c/mathdot/research/rd-affine-tangent-frame-posed). No native execution by author, no engine/PC/main changes.

Root reports actual Radeon side-by-side results: baseline/review-off exact across all seven; all three eligible reflected diagnostic frame comparisons become exact on (MAE51.33/51.33/51.67→0), proper/refusal/keep/no-skeleton unchanged. Actual lit StandardMaterial3D MAE for reflected4 123.68→0, reflected8_negative_w109.65→14.031, reflected8_encoder_seam98.54→14.009. The latter two fail original strict MAE<=3. Bright on-case means skin165.68 vs reference151.65, and154.55 vs140.54. We do **not** relax threshold or pretend those are passes.

Plausible confound in original fixture: reference and posed mesh at x±.9 use different view-space vertex positions and hence different view vectors even in orthographic projection: [Forward+ scene shader L1195–1202 and L1352–1357](https://github.com/kasherdata/Mathdot/blob/69cc7266db2acd907e181ea7fb2acfae6c8fc546/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L1195-L1202) explicitly normalizes vertex position toward eye. StandardMaterial3D metallic_specular default .5, and direct lighting can have view-dependent BRDF. The diagnostic q vector is exact despite old material residual; dark clipped case cannot expose such photometric confound. This is a hypothesis, not established by old measurements alone. It warrants a controlled comparison before diagnosing remaining shader math.

## Control changes (no thresholds relaxed)

- Both actual skinned and unskinned reference share exactly world origin, pose-transformed geometry, UVs, winding, viewport, camera, light, material instance and screen-center ROI x160/y80. Activate only one by visibility at a time. Wait four process/post-draw frames after each change. Capture static reference **before and after** every skin capture; require repeat ROI byte-identical, testing temporal drift. Both scripts identical across projects.
- Three passes per case: original analytic TBN debug green lobe, identical original StandardMaterial3D normal map/default specular, and a duplicate StandardMaterial3D with only `specular_mode=SPECULAR_DISABLED` and `metallic_specular=0` to isolate direct diffuse. This extra control is not a replacement for the original lit gate. Geometry, lighting, UV signs, culling and texture all unchanged.
- Preserve seven cases, expected baseline directional reversal, corrected diagnostic MAE<=2 and actual **both** lit/default and diffuse-only MAE<=3, baseline contrast>5 in both material passes. Preserve exact baseline/review-off and proper/refusal/keep/no-skeleton patch parity, exact static reference parity and actual pose matrix parity. If diffuse-only passes but original lit still fails, report a remaining lighting/specular issue; if both fail despite exact diagnostics, investigate actual material normal path/backface or geometry precision. If reference repeat fails, do not attribute the difference to tangent correction.
- No comparison uses pixels at different perspective or projection positions. Pixel patch bytes 15×15 RGB logged, directional sign evaluated relative to analytic reference. Input location difference removed; same camera/light/environment settings as original, shadows off.

## Run

```
BASE_GODOT --path mathdot/research/rd-affine-tangent-frame-posed-colocated/off --rendering-method forward_plus --script res://test.gd > base_colocated.log
REVIEW_GODOT --path mathdot/research/rd-affine-tangent-frame-posed-colocated/off --rendering-method forward_plus --script res://test.gd > review_off_colocated.log
REVIEW_GODOT --path mathdot/research/rd-affine-tangent-frame-posed-colocated/on --rendering-method forward_plus --script res://test.gd > review_on_colocated.log
python mathdot/research/rd-affine-tangent-frame-posed-colocated/verify_pose.py base_colocated.log review_off_colocated.log review_on_colocated.log
```
Actual RD GPU, same renderer/adapter, three separate processes, UTF-8 logs. Exits2 on dummy renderer. Original default-off setting omitted, true opt-in separate project. Baseline root 69cc7266, integrated review 0f26a1e; no code beyond fixture changes. Expected output includes each diagnostic/lit/diffuse ROI pair and reference-repeat metrics, actual pose/analytic bitangent and native setting detection. A rigorous pass is success across all original + extra controlled gates; any unresolved difference remains a HOLD for posed acceptance. No broad claim on spatially varying weights, morphs, real asset rigs, Compatibility or Mobile.
