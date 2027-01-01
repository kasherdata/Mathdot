# Integrated RD affine tangent-frame posed-material QA (unrun)

Standalone synthetic Godot projects for the native correction review [0f26a1e](https://github.com/kasherdata/Mathdot/tree/0f26a1e0073bd0539dcbc7a6dcbda5a2bf0f75b9). No game assets. Source fixed GPU kernel readback already passed root's actual Radeon test separately; this fixture tests whether the actual engine import/mesh skinning/raster/normal-map path exhibits the expected local orientation, and whether the **default-disabled integrated engine** is unchanged. Native execution/build is pending; the author did not use the PC.

## Launch three separate processes on the same GPU/driver

Use the unmodified baseline executable from main 69cc7266db2acd907e181ea7fb2acfae6c8fc546 and reviewed executable with 0f26a1e. From repository root (UTF-8 log files; Windows PowerShell 7 or cmd redirection):

```
BASE_GODOT --path mathdot/research/rd-affine-tangent-frame-posed/off --rendering-method forward_plus --script res://test.gd > base_off.log
REVIEW_GODOT --path mathdot/research/rd-affine-tangent-frame-posed/off --rendering-method forward_plus --script res://test.gd > review_off.log
REVIEW_GODOT --path mathdot/research/rd-affine-tangent-frame-posed/on --rendering-method forward_plus --script res://test.gd > review_on.log
python mathdot/research/rd-affine-tangent-frame-posed/verify_pose.py base_off.log review_off.log review_on.log
```

The **off** project omits the setting entirely, allowing the engine's true default false. The **on** project differs only by project name-independent rendering setting `mathdot/rd_affine_tangent_frame=true`, scripts byte-identical. Keep same actual renderer and adapter, no process-time setting mutation (restart-required compile). Use a real RD GPU renderer; dummy headless mode explicitly returns exit2. The scripted project uses a local offscreen SubViewport and quits after seven cases. No file writes by fixture, only structured stdout. If GPU rendering is unavailable, do not claim test pass. Root may repeat on Forward Mobile with a matching baseline on that renderer; Compatibility outside this option. Root can record actual logs externally.

## Geometry and analytic references

Each case builds one explicitly authored textured quad with vertices ±.55 in XY, +Z normal, known tangent and sign and UV coordinates consistent with the tangent/bitangent. Uses one full bone weight (four input influences, or **group 1** of eight input influences) and identity skin bind/rest. Sets the actual Skeleton3D pose scale and reads its global pose basis; determinant must match intended sign and magnitude (including near-singular). Mesh on left, static exact local affine reference on right. Static positions transformed by actual skeleton basis A, normal normalize(A^-T N), tangent normalize(A T), W'=W sign(det A), same UV and triangle winding. No-skeleton uses identical unskinned identity reference. Reflected winding has same back/front convention on each side (culling disabled); no attempt to fix general winding or singular mixed triangle signs.

Two passes per case:
1. A debug ShaderMaterial computes from engine's interpolated TANGENT/BINORMAL/NORMAL frame a tangent-space unit vector (0,.8,.6) and encodes it as ALBEDO q*.5+.5, unshaded. This diagnoses actual native TBN orientation, not merely integer sign in buffer. For reflected green lobe, the expected **dominant XY bitangent component** is determined analytically from transformed normal/tangent/handedness. Opposite handedness reverses that component; in the default wrong case, (mean skinned color - mean reference color) * sign(expected bitangent component) must be < -20 quantized byte units. This avoids assuming exact absolute sRGB/tone-mapped display color or front-face normal orientation. Corrected native debug should match static reference.
2. Actual StandardMaterial3D with constant generated 1×1 normal texture (RGBA8 bytes128,230,204,255), roughness1, directional light from roughly +X,+Y,+Z, low ambient, no shadow. Same material on both meshes; tests actual normal-map lighting. The static reference is expected to agree after correction, and baseline wrong reflections must provide sufficient light contrast to be a meaningful test. Debug mapping and lit material both matter.

SubViewport 320×160, orthographic camera identity orientation at +Z, size2, horizontal positions±.9 map to x88 and232, y80. 15×15 interior RGB patches in each rendered image, color converted to RGBA8, exact byte hex and mean RGB, MAE/RMSE/max (0–255) in log. Four frame-post-draw waits after material assignment. AA/TAA, directional shadows disabled; no temporal accumulation. Static reference and actual mesh positions match up to screen translation; patch sampling safely inside geometry. Images not stored. Diagnostic baseline dark/bright contrast is explicit; if it cannot be confirmed on actual GPU, fixture fails rather than infer success from source code.

| Case | Native option false | Native option true |
|---|---|---|
| proper4 | debug/lit match reference | match; exact off/on patch parity |
| reflected4 | reversed green component, lit mismatch | debug MAE≤2, lit MAE≤3 |
| reflected8_negative_w | reversed green component, lit mismatch | debug MAE≤2, lit MAE≤3 |
| reflected8_encoder_seam | reversed green component, lit mismatch | debug MAE≤2, lit MAE≤3 |
| near_singular_refused8 | ordinary path | exact off/on patch parity (does not require reference match) |
| keep_volume_reflected4 | nonlinear existing path | exact off/on patch parity |
| no_skeleton | debug/lit match reference | match; exact off/on patch parity |

The per-process script emits `MATHDOT_POSED_TANGENT_JSON` including mode, renderer, adapter, actual pose determinant/matrix, analytic bitangent, signed debug delta, both diagnostic/actual-lit patch bytes and metrics, failures. Normal-map default mismatch requires lit MAE>5; if contrast insufficient diagnose scene/driver, not mark success. Comparator requires no errors, exact base vs review-off skin and reference patch parity, exact unchanged-case review-off vs review-on skin parity and all static references unchanged, analytic orientation delta correct, corrected debug/lit match. On pass it reports exact changed-byte counts, maxima and MAEs. These thresholds tolerate minor oct quantization between posed and CPU static reference, but **not** default-output changes or refusal/keep-volume changes; if nondeterminism causes byte difference, record actual evidence separately rather than hiding the gate.

Limitations: synthetic single-influence rigid/nonuniform/reflective affine transforms, no mixed-sign triangles, spatially varying skin-weight gradient, nonlinear morph basis, arbitrary lighting or full character asset. Four/eight storage paths tested but no unequal-weight multilobe deformation. The near-singular case intentionally retains existing behavior; keep_volume is nonlinear and only parity is required. No claim for actual visual quality before successful native execution; no GPU timing (not a benchmark). This fixture is independent of fixed compute readback and additionally exercises actual skinned mesh, scene rendering, tangent frame use and StandardMaterial3D normal map.
