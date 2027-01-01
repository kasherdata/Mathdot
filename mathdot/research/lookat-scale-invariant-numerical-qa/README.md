# Basis / Transform3D look-at scale invariance: actual native failure and guarded wrapper (review only)

No production changes, no GPU/PC, no matched current full engine or core patch. Actual headless native CPU fixture on an existing Mathdot cloud binary with exact relevant source blobs, plus standalone GDScript guarded wrapper and independent exact represented-vector oracle.

## Provenance
Inspected local commit `06499e6729515a4cde5f71b9d46ec24371b5d7c2`; actual executable Mathdot v4.8.custom_build `edf98d6e890c844dd0e39c70e69ca526d1ce80a8`. Exact blob matches verified between local source/current review and executable's reported commit:
- `core/math/basis.cpp` b97626dce7e3654337d6fdbfb8b8ab645d6a80e3, 1056–1080 look-at, 97–108 orthogonal/orthonormal checks.
- `core/math/vector3.h` 7d8562651f0fde9b7053cc3fb07835e73fe973db, 372–380 arbitrary perpendicular, 529–568 finite/length² normalization.
- `core/math/vector3.cpp` 336cd9ba26e07b945eecb091ead91d2da9d71853, 149–150 componentwise approximate zero.
- `core/math/math_funcs.h` 438521b4d2541d42f40b4bfb1998277b1052e546, 577–582 abs(value)<CMP_EPSILON.
- `core/math/math_defs.h` f137e890aca5df633bd7260b8e8593788457caa4, CMP_EPSILON=1e-5.
- `core/math/transform_3d.cpp` a5b825be03fda5b0657d50ded80d1b1a5381f4ee, 79–94 uses Basis with target-origin.
- `scene/3d/node_3d.cpp` 25db43dcce15a36eafea91066a1b27819094f391, 1243–1260 actual look_at_from_position, then preserve original scale by set_global_transform + set_scale.
- `doc/classes/Basis.xml` 0918d90e785385723e20b8f92225813b05ec1d93, 216–231: forward sign convention, +Y as close to requested up as possible, returned basis orthonormal; vectors cannot be zero and shouldn't be collinear.
- `doc/classes/Transform3D.xml` 44843d29d54e82403e3a04ba6412fd637a8e7f24, 99–113 analogous orthonormal contract; `doc/classes/Node3D.xml` b95baf170589a0ef681b6e64259a1768fd529a48 actual caller documentation.

## Actual failures
Current Basis uses normalized target z (negative for camera front), raw x=up×z, then if **all absolute cross components** satisfy approxzero, chooses x=up.get_any_perpendicular(), not perpendicular to z. This absolute-scale check can misclassify clearly nonparallel scaled up vectors and flip roll or produce nonorthogonal basis. Ordinary native control: target (0,.8,.6), up (0,1,0), front=false, gives x=(-1,0,0), y=(0,.6,-.8), z=(0,-.8,-.6). Same target and up direction but accepted up magnitude 1.01e-5 (represented F32 value just above existing epsilon):
```
native x=(0,0,-1), y=(.8,0,0), z=(0,-.8,-.6)
native determinant 0.6400000453 and x·z≈.6
```
This is **not** nearly collinear (sin=.6; 36.87° between target and up). Actual Transform3D returns same bad basis. Actual Node3D with original positive scale (2,3,4) restores scale but recomposition produces forward along +Y instead of target; aim error 36.87°. This is a visible camera/character orientation defect.
Second case target(.6,.8,0), same up magnitude, front=false: native determinant1, looks in correct direction, but x and y reversed versus unit up control, i.e. **180° roll**. So checking determinant alone misses issue.
At accepted very large finite target or up vectors, real_t F32 length² overflow yields zero normalized axis and can create determinant zero. Exact represented input is finite; no claim about lost coordinates or input subtraction at distant origins. Existing invalid/approxzero checks and genuine collinear fallback remain deliberate compatibility controls.

## Mathematical reference and narrow guard
For valid finite represented input directions t,u with sin angle clearly separated from zero, set z=±t/||t|| (+ if model_front, − otherwise), x=±(u×t)/||u×t||, y=z×x. Positive rescaling of t or u does not change these directions. The signed cross is perpendicular to z and up; y is the normalized projection of u onto plane perpendicular to z, so satisfies orientation contract. Determinant +1 in exact arithmetic. For binary32 finite components, products of two represented values fit exactly in binary64 mantissa (≤48 significant bits) and exponent range (max magnitude ~2^128, cross product ~2^257; min component differences and products remain representable in F64). Cross subtraction near cancellation is favorable for closely matching products; exact Fraction oracle nevertheless used to audit represented cross and angle. Scalar double max-scaled norm avoids squared length overflow/underflow. Reorthogonalize x via y×z before packing.

The standalone wrapper uses legacy native Basis call first (so existing warnings still emitted), then:
1. Retain legacy for existing approxzero/nonfinite inputs; do not reinterpret current invalid behavior.
2. Mark risk for actual legacy raw cross approxzero or nonfinite, normalized target invalid, or final basis not orthonormal/proper (dot/norm/determinant tolerance).
3. Only for marked finite valid input with robust sin angle >4e-5, compute independent scalar-F64 basis, verify proper basis, and change only if legacy invalid or component difference>1e-5. Hold genuinely near-collinear or uncertain inputs exactly. No claim to resolve arbitrary near-collinear roll continuity.
4. Otherwise return existing Basis bits. Strong alternative max-scaled FP32 normalization + cross also tested; less accurate near angular threshold. 
Potential narrow future source review: retain original ordinary branch and evaluate the risk before issuing actual collinear warning; if safely nonparallel, recover from robust scalar basis instead of going through wrong fallback, otherwise preserve current warning/fallback. Do not globally normalize up or alter all ordinary result bits. Target F32 build scope; F64 engine build requires separate safe range/scaling proof and validation. No source implementation here. Added ordinary validity checks have unmeasured cost; no speedup claim.

## Reproduce native and oracle
```sh
python generate.py > native_fixture/cases.json
mathdot --headless --path native_fixture --script res://probe.gd
mathdot --headless --path native_fixture --script res://guarded_probe.gd
python analyze.py native_fixture/cases.json native_fixture/native_receipt.json native_fixture/candidate_receipt.json > result.json
```
Both scripts executed on same existing Mathdot build above, exit0, 1,670 rows each. This is not a compiled patched engine: guarded_probe.gd is actual native GDScript scalar-F64 wrapper, native Basis columns, and Node3D current scale-handling analogue for changed cases. Original native caller calls source method. Both deliberately include invalid cases and near-parallel warnings. Native 626 WARNING,28 ERROR (approxzero target/up or equal origin/target controls); wrapper 548 WARNING,20 ERROR (same intentionally invalid domain; original legacy called first, changed Node path avoids duplicate caller logs). No crash, no rendering.

Fixed seed 76131; 500 ordinary random plus 8 explicit ordinary controls; positive scale random across 2^-16 to 2^126, clear false-absolute branches, huge target/up, true and near-collinear both front signs, explicit invalid zero/approxzero, and 320 ramp controls. Oracle uses exact Fraction on represented F32 directions, normalized exact cross direction, stable direction angle atan2 norm(cross)/dot. Eligible if existing componentwise approxzero precondition passes, sin>4e-5. A wrong eligible result exceeds orthonormal/determinant error1e-5 or any axis direction error .001 rad. Native columns preserved in original receipt, narrow guard actual native wrapper checked bitwise for unchanged output.

| actual counts | value |
|--|--:|
| total rows | 1,670 |
| invalid held | 12 |
| true parallel/angular-uncertain held | 168 |
| eligible | 1,490 |
| native wrong eligible basis | 536 |
| native nonorthonormal among eligible | 512 |
| native aim/roll wrong eligible | 527 |
| wrapper actual changed | 536 |
| wrapper unchanged eligible bits | 954 |
| held bits unchanged | 180 |
| wrapper wrong eligible / unexpected bit changes / regressions | 0 / 0 / 0 |
| ordinary controls | 508, no native failures or changes |

Stable all-FP32 normalized variant: zero eligible failures at tolerance, worst up/roll angle .000442 rad. Independent scalar F64 direct candidate (all eligible) worst axis error <4.5e-8 rad after pack. Guarded wrapper retains native ordinary accuracy, max axis error4.2e-5 rad, max orth error6.66e-6. Native caller subset 94 eligible: Transform3D exactly matched Basis in all94; actual Node3D wrong36 and aim wrong32 after scale restoration. Wrapper Node analogue wrong0/aim wrong0, max axis error1.86e-7 rad, preserves scale. Ordinary/held original Node behavior not rewritten.

## Time-continuity controls
Target and up **directions fixed**, only positive magnitude of up traverses 1.0001e-5…3e-5 in 64 steps:
- Nonorthogonal case (0,.8,.6), both fronts: native max axis jump90°, determinant .640000019→1.000000048; wrapper max jump0°, proper determinant throughout.
- Roll case(.6,.8,0), camera front: native max axis jump180° despite determinant constant1; wrapper0°. Model-front sign happens to align fallback in this example; native0° also, preserves unchanged.
- Target magnitude ramp 2^62…2^66 for 32 steps, both signs: legacy determinant1→0, degenerate step reported by max-jump sentinel π, not a physically measured angle; wrapper determinant1, jump0.
These are actual native sustained direction controls, not an extrapolated game/camera frame.

## Raw receipts
Both original JSON receipts included as gzip/base64 parts purely to keep textual GitHub files bounded. Reassemble:
```sh
cat native_receipt.part*.b64 | base64 -d | gzip -d > native_fixture/native_receipt.json
cat candidate_receipt.part*.b64 | base64 -d | gzip -d > native_fixture/candidate_receipt.json
```
SHA256 cases 2335214eeebff6bf3b0e9c5f2e453be63837316023c7dd2bca3217b1f8026972 (local generated finite input); native 7498b49c6fa1e9ccefde4917a607005c1f082969aa98f8f59f127256ccf81760; candidate 3974ccab55d505c098766ecfe876b523d2746b1cf9589b28a5b66e39b72ba663. Exact source blobs above. 
**Decision:** confirmed actual correctness defect with narrow F32 finite nonparallel candidate and native wrapper evidence. Recommend independent review of source guard/warning compatibility, genuine collinear and double build policy, and matched current patched/unpatched native engine tests before any production change. No core edits or default switch.