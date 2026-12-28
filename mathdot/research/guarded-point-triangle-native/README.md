# Opt-in native guarded point–triangle distance QA candidate

Based on [Bosun's witness](https://github.com/kasherdata/Mathdot/blob/7df6d469a98356061a34e3b6bce1555cc23f42b9/mathdot/research/bosun-mathlab/point_triangle_distance_witness.mjs) and [independent interval/edge-tube research](https://github.com/kasherdata/Mathdot/tree/830b5922cf3e5ff0cadc5147295a006b66c15efb/mathdot/research/guarded-point-triangle-distance). This branch adds the bounded pure C++ header and explicit MathdotTriangleDistance ClassDB wrapper; no Face3/default/collision/rendering changes. No native compilation or execution was available to the author of the branch: **native validation pending**. Do not merge solely on synthetic JS evidence.

Input: PackedFloat64Array exactly 12 finite values, order P,A,B,C XYZ. query(points,normalized_abs_tolerance,relative_tolerance=0). Only success returns normalized distance and squared-distance lower/upper bounds. Feature may independently remain UNCERTAIN. The native gate is stronger than prior JS test: width <= absolute normalized tolerance + relative tolerance times the *lower* bound, computed with outward rounding. No scalar is returned on tolerance refusal. Status INVALID_INPUT, UNSUPPORTED_ARITHMETIC, REFUSED_TOLERANCE, OK. A certified BOUNDARY means projection outside, not closest edge/vertex identity; exact boundaries commonly uncertain.

Actual distance = normalized * 2^scale_exp; squared distance exponent doubles. scale_exp can exceed binary64's representable exponent. Do not directly exponentiate when overflow is possible. Norm-scale absolute tolerance does not imply a physical distance guarantee; choose user tolerance in normalized units and inspect scale. The exact represented local inputs are certified, not intended pre-quantization world geometry. No closest point, signed distance, general collision or topology claim.

Core assumptions: binary64 IEEE round-to-nearest, gradual underflow, no FTZ/DAZ or fast-math. The code refuses compiled fast-math flags and unsupported runtime arithmetic; uses volatile elementary operation barriers. Overflow in optional tightening paths uses fallback; unbounded/unsupported core arithmetic refuses. Safety takes priority over exact acceptance agreement with the earlier JS experiment. No mutable FP mode.

## Native headless gate

After compiling the review engine, run from repository root:

```sh
godot --headless --path mathdot/research/guarded-point-triangle-native --script res://test.gd > native.log
python mathdot/research/guarded-point-triangle-native/verify_native.py native.log
```

On Windows use the real built executable and a UTF-8 stdout log (PowerShell 7 or cmd redirection). Log is not committed here because it has not been run. Test checks ClassDB, malformed inputs, strict refusal/no scalar, zero degenerate exact case, 1,434 regular queries across twelve synthetic modes with permutations plus seven finite extreme cases. It requires all 120 ordinary random queries accepted, at least 90% regular acceptance, zero wrong feature confirmations, and no false interval when scale matches the fixture. Separate Python verifier recomputes **exact** Fraction geometry for every supplied binary64 input and validates all returned squared and distance intervals at their actual reported scales, strict width, all expected labels and fixture bounds. Fixture stores exact little-endian binary64 hex rather than decimal floats and generated from independent BigInt rational geometry. No native asset/mesh coverage or native performance claim yet.

The deterministic source generator `generate_oracle.mjs` yields the combined 1,441 cases; split at index 720 for the two files. It embeds the original synthetic geometry code from the independent research, including exact rational containment logic. It performs no network/system calls.
