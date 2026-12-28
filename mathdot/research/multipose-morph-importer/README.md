# Offline exact projected orientation validator for explicit glTF morph-pose envelopes

Standalone Python 3.12 standard-library research tool. It reads one explicitly selected mesh primitive in a local self-contained GLB and a local authored pose envelope; it writes a JSON report only when requested. It does not edit assets, infer pose weights/ranges, open external buffer URIs, contact a network, invoke asset tools or change the engine. No game asset validation yet.

## Getting started

From this folder run:

    python -B test_cli.py -v
    python -B fixtures.py --directory synthetic-fixtures
    python -B morph_orientation.py --glb synthetic-fixtures/hidden.glb --poses synthetic-fixtures/hidden.json
    python -B morph_orientation.py --glb synthetic-fixtures/mild_stride.glb --poses synthetic-fixtures/mild_stride.json --out report.json

The generator requires a **new** directory; report files use exclusive creation and cannot overwrite any existing file. Omit --out for stdout. The two input paths must be owner-authorized local files. Reports stay local unless an owner explicitly requests sharing; they contain selected primitive/triangle IDs and rational-weight witnesses but no vertex coordinates, asset names, material data or raw geometry. Do not upload private assets to Mathdot.

Manifest example (two POSITION morph targets, three authored states):

    {"mesh":0, "primitive":0, "reference_pose":0,
     "poses":[["0","0"],["1","0"],["0","1"]]}

An authored state may combine target weights, e.g. ["1/2","1/4"]. The exact domain examined is the convex hull of these explicitly supplied per-target vectors. A pose manifest weight is a bounded integer or p/q string with power-of-two denominator at most 2^24 and value in [0,1]. JSON fractional numbers, negative/extrapolated target weights, and unspecified defaults are deliberately unsupported. This tool checks mesh-local coordinates before any skin or node transformation, not runtime animation.

## What the result means

- projected_positive: all legal convex blends retain strictly positive signed area in the selected fixed local projection.
- projected_nonpositive: a specific legal convex blend has projected area <=0. The output includes a witness supported on at most three authored states, with exact rational weights. This is **not** a verdict of 3D inversion. A legitimate rotation to an edge-on projection can give zero; see rotation_projection_only synthetic control.
- unknown: reference triangle degenerate in exact stored coordinates, unsupported/malformed input, or a work budget exhausted; never certify UNKNOWN as positive.

Process exit codes: 0 only if every triangle certifies positive, 1 if nonpositive witness exists and no unknowns, 2 if any unknown or unsupported input/output failure. In mixed results inspect the report; 2 does not discard already identified nonpositive triangles. complete means no UNKNOWN, not that all triangles passed. Output report gives aggregate counts, reason counts, bounded details, and local work units.

**No claims about 3D inversion, self-intersection/global injectivity, normal orientation under arbitrary rotation, hardware interpolation, skin/joint transforms, animation splines, independent morph weight boxes or extrapolation.** The author must choose an explicit envelope of corresponding poses and a fixed oriented local tangent projection for which projected sign stability matters.

## Method

Primary format source: [Khronos glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html), §3.7.2.2 morph target displacement semantics, §3.6 binary storage/accessor concepts, and §4 binary GLB structure. For each finite FLOAT32 bit pattern with exponent e and fraction f, the exact value is a signed integer multiple of 2^-149: subnormal f, normal (2^23+f) shifted left e−1. Exponent 255 is rejected. No arbitrary quantization/float subtraction. Use common denominator of explicit dyadic weights, compute exact posed edge vectors from base edges and morph-delta edges, and remove a common positive power-of-two factor from all edge coordinates before determinant tests. Lost precision before import cannot be reconstructed.

For each triangle use the exact cross product of the reference pose edges: choose dominant absolute component, then cyclic projection axes (drop X→YZ, Y→ZX, Z→XY) and swap the two axes when that reference component is negative, so the reference projected determinant is positive. Zero reference cross means UNKNOWN.

The determinant over arbitrary convex blends has a minimum on at most three authored poses: identify 2x2 matrix entries a,b,c,d, x=(a+d,b-c), y=(a-d,b+c), so 4det=||x||^2−||y||^2. Fix x of a minimizing blend, maximize convex ||y||^2 on the weight polytope subject to sum and two x-coordinate equalities. A maximizing extreme point has support <=3. See [the preceding multi-pose exact research](https://github.com/kasherdata/Mathdot/tree/review/multipose-morph-orientation/mathdot/research/multipose-morph-orientation) for proof and synthetic V8 oracle. This Python port tries a sufficient common-cone check, all negative cross-coefficient edge checks, then negative-coefficient graph wedges or full triples adaptively, checking exact stationary determinants. This retains exact mathematical classification on supported integer data, not a claim of runtime speed or novel theorem. The related polynomial coefficient method is inspired by Johnen, Remacle and Geuzaine, [Geometrical validity of curvilinear finite elements](https://doi.org/10.1016/j.jcp.2012.08.051), with a different parameter domain.

## Supported input and limits

Scope: GLB version 2 with exactly one JSON followed by one internal BIN chunk, one inline buffer, selected uncompressed TRIANGLES primitive (indexed unsigned byte/short/int SCALAR, or sequential indices), non-normalized dense FLOAT32 VEC3 POSITION and morph POSITION deltas. Buffer/view/accessor lengths, alignment, stride, component types, count, index bounds and finite numeric data checked. Required extensions, compressed primitive/view, sparse or normalized accessors, missing referenced position and malformed data yield UNKNOWN. A used morph target lacking POSITION is conservatively rejected in this first scoped implementation (glTF permits targets affecting only other attributes). Unused missing POSITION deltas contribute zero. Other attributes, node transforms/weights, animations, skinning, unrelated assets and material/image URIs are deliberately not loaded, validated or resolved. This is not a general glTF conformance checker, nor are external resources fetched even if paths are present.

Limits include 128 MiB GLB, 4 MiB GLB JSON, 64 KiB manifest; 200k vertices, 32 morph targets, 64 authored poses, 2M aggregate position components, and 100k maximum triangles. Defaults: 10k maximum triangles, 2k triple checks per triangle, 2M global work units, 100 nonpositive/unknown detail entries. CLI exposes --max-triangles, --max-triples, --max-work, --max-report within fixed ceilings. Global work units bound logical steps, not actual wall time or all parsing allocation costs; hard input limits also apply. If selected primitive exceeds triangle limit it is refused rather than partially overrunning the cap. Triple-cap exhaustion returns UNKNOWN for that triangle; global work exhaustion marks all remaining triangles UNKNOWN. No strict positive area margin beyond sign in this version. No native/real-character performance claim.

## Verified synthetic evidence

On cloud Python 3.12.16, the exact source files (SHA-256 in results.json) were materialized in a temporary directory, and:
- Six unittest methods passed, including no-overwrite CLI report check, budgets, JSON/chunk rejection, and 100,000 finite/nonfinite binary32 patterns checked against Fraction exact interpretation.
- Independent all-support Fraction Gaussian-elimination KKT oracle: 120 m=4..7 cases (24 positive, 96 bad), zero disagreements, all bad witnesses re-evaluated directly.
- Actual separate CLI subprocesses: generated all 23 original GLB/manifest fixtures, all 23 expected exit codes matched. Three positive, four projected nonpositive, two unknown and fourteen deliberately rejected malformed/unsupported input cases.
- Hidden-interior and hidden64 fixtures detect the pair-safe failure; in the three-state case weights exactly 1/2, 11/42, 5/21 provide a negative determinant. Pure rotation triplet has exact zero-area interior. The rotation_projection_only control deliberately flags a 90° edge-on endpoint even though its 3D triangle remains nondegenerate during linear interpolation, establishing why the result must not be named 3D inversion.
- Positive interleaved stride and explicit dyadic authored weights, subnormal geometry whose naive float32 area would underflow, degenerate reference and lost‑input‑precision unknowns, plus malformed/external/sparse/compressed/index/accessor/weight data tested. No external file read was attempted by the parser.
- All cases are generated on demand from fixtures.py; no copyrighted/real meshes, no GPU or native Mathdot tests. Keep as opt-in research utility until actual authorized assets establish applicability and useful performance.
