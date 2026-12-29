# Actual engine segment/box predicate fixture — SOURCE ONLY, native run pending

Parent study: [proof-segment-box-predicate](../README.md), review commit 1cbfea997a39a51e9b3ae1edaba640ce6d59bf6d. No core changes. This fixture invokes actual public `AABB.intersects_segment(from,to)` on a headless Godot/Mathdot build. That API is bound by [AABB::intersects_segment_bind](https://github.com/kasherdata/Mathdot/blob/mathdot-4.8/core/math/aabb.cpp#L419-L425) to the native predicate with an output intersection point; we inspect null/non-null, not its reported point/normal. Separate GDScript scalar binary64 implementation of the candidate filter checks whether the algebra and precision model transfer into an actual engine-run fixture. This is not a native C++ candidate patch, and not a native integer fallback; it refuses ambiguous cases and counts them rather than making a false classification.

## Run now (no generator required)
From any directory, point the actual **single precision** Mathdot/Godot editor executable at this project directory:
```
godot --headless --path /path/to/native-fixture --script res://validate_native.gd
```
Windows PowerShell example:
```
& $Godot --headless --path $Fixture --script res://validate_native.gd
```
Use the exact absolute executable/fixture paths on that computer. No project import/assets, Vulkan GPU or external tool needed. Capture stdout/stderr, executable SHA/build version, exit. One structured line `MATHDOT_SEGMENT_BOX_RESULT={...}` with version, expected/passed counts, per-family rows, mismatch examples. Exit 0 means expected baseline stage parity and candidate witness parity; exit1 means REVIEW mismatch, exit2 unsupported real_t double / invalid fixture. No baseline code fix or performance claim. Scope actual single-precision only; precision probe refuses double builds because golden upper corner intentionally uses binary32 rounding.

`cases.json` checked into fixture: 896 deterministic rows, 7 families×128; independent exact BigInt dyadic slab oracle on finite F32 represented endpoints and native F32 rounded upper corner. Input uint32 bit patterns, including small subnormal/extreme raw float values; GDScript decodes via PackedByteArray.decode_float and roundtrips input and box upper-corner words to verify provenance. Cases deliberately enriched for adverse native-stage and filter-refusal witnesses after first 64/family (not incidence estimates). Expected:
- 896 total / 472 exact hits.
- Native modeled arithmetic disagrees with exact answer in 183 rows. These are expected red *mathematical* witnesses, not fixture failure if native actual result matches modeled result. Report both numerical issue and model parity. Actual native code has not yet been run.
- 775 filter accepts, 121 explicit refusals, zero incorrect accepted against exact oracle. A refusal is not an exact fallback and never counted as a successful engine classification.
- Any native formula prediction mismatch, bit-provenance mismatch, candidate accepted-vs-oracle mismatch or candidate model mismatch is REVIEW, not a silent success. GDScript records nonfinite returned hit-point observations separately; this is out of candidate scope.

Independent generator includes original synthetic witness families, full 35,000 cases generated deterministically before subset selection; corrected native model's min/max updates use comparisons rather than JS Math.max/Math.min to match source NaN control flow. It generates standalone golden data, not candidate-produced labels. To regenerate or expand:
```
node generate_cases.mjs 128 > cases.json
# For full 35,000 fixtures use 5000:
node generate_cases.mjs 5000 > cases.json
```
On Windows PowerShell using native node with default output redirection encoding (if older PS writes UTF-16): use explicit UTF-8 `node generate_cases.mjs 128 | Set-Content -Encoding utf8 cases.json` or Node console redirection in modern pwsh. Checked-in compact file needs no Node. Use scratch copy if regenerating, not shared game directory.

The actual check isolates a real engine calculation; no test claims arbitrary scene/physics integration. If successful, record actual outputs and only then consider native filtered exact multi-limb fallback and output-bearing callsite audit. Real-time cost, native FP modes/compiler, double builds, integration and tests against alternate exact strategies remain pending. No PC or engine/main changes made in preparing these files.

## Initial native parse failure (preserved)
Root integrator reported actual native invocation of abad431891045b335b9d65e0482fab114f84c9d9 exited 1 before execution, parse error line 147: Expected variable name after 'var'. The GDScript reserved keyword `pass` had been used as a variable name. This successor renames it to `passed` only; no candidate formula, tolerance, fixture inputs, golden values or status logic changed. Native rerun remains pending.

## Native execution 08b6d1d (failed filter; baseline confirmed)
Actual root integrator native run exited 1. Native stage prediction mismatches: 0; original native disagreements against exact oracle: 183, matching the golden prediction. GDScript candidate wrong: 218; accepted 808 vs expected 775; refused 88 vs expected 121. This was a transcription error in the descending-axis transform: it swapped segment endpoints while negating them, thereby reversing the parameter only on some axes. Correct reflection negates each original endpoint in place and swaps only reflected box limits. The successor changes only these assignments; all golden data, thresholds, arithmetic comparisons and native observations remain unchanged. Rerun pending.
