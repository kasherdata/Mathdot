# RGB9E5 HDR mip reconstruction and filtered cancellation — research-only HOLD

Primary format references: Khronos `EXT_texture_shared_exponent`, https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_shared_exponent.txt ; OpenGL core spec 4.6 §8.5.2 https://registry.khronos.org/OpenGL/specs/gl/glspec46.core.pdf ; Greg Ward, *HDR Image Encodings* https://www.anyhere.com/gward/hdrenc/hdr_encodings.html . Established shared-exponent arithmetic and original experiments, no novelty claim.

## Actual baseline

At Mathdot cad13e4cb427c7cc6aa01d75afb2def2966e7624, `core/math/color.h:140–175` implements `Color::to_rgbe9995` using float32 bias rounding; `core/math/color.cpp:464–474` decodes each 9-bit mantissa times 2^(exponent−24). `core/io/image.cpp:2116` selects PO2 mip routine for RGBE9995 and :4913–4914 averages four decoded source texels then recursively encodes each level. Actual baseline model f32 decode and left-associated f32 sum, then exact mathematical nearest-even exponent logic; independent float32-bias encoder 50,480 random/threshold cases agreed exactly. Not an actual native engine run. All finite packed uint32 codes valid, max65408, no alpha/negative/NaN/Inf representability.

## Exact base-source sums and constrained encoding

Each channel is integer (mantissa<<biasedExponent) in unit 2^-24. For a 4096² base map the largest possible sum is 18410715276690587648 < UINT64_MAX 18446744073709551615. Sum channels before any re-encoding, using four exact sums per parent, count=4^level. Independent direct source summation confirmed all1818 tested cells exactly. For each exponent 0..31, choose nearest-even mantissas independently, clamped to 511, comparing exact integer error numerator (decodedInteger*count−sum). Choose minimal sum of squared errors among candidates whose every channel is individually no worse than legacy; retain baseline on ties. BigInt used here; exact squared comparison may require wider integer arithmetic than uint64 in production. Unlike unconstrained squared minimization, this respects every channel even near shared-exponent carry. Packed 32-bit format unchanged. No reconstruction of original HDR signal before base quantization.

Scope: explicit offline authored packed linear RGB9E5 square power-of-two map ≤4096, exact original base samples; reject raw float HDR, signed, fractional, NaN/Inf, invalid size or packed values. Nine guard tests passed. No implicit import format change, no alpha or other color transfer, no claim about native GPU rounding.

## Why local optimality is not enough

At texel centers (source footprint mean reference) 56 generated maps across seven families,11928 nonbase mip texels: 1244 componentwise better,10684 equal,0 worse; normalized RGB RMSE .000421486→.000380632, unconstrained .000378621 but **53 cells** had individual channel regression. Strong checker/carry cases demonstrate exponent tradeoff.

For bilinear/trilinear samples, signs matter. Two neighboring baseline errors −1,+1 cancel at midpoint; candidate −1,0 is pointwise no worse but midpoint −0.5 is worse. In 28672 seeded fractional bilinear/trilinear queries across repeat and clamp, center-Pareto candidate had 7755 **component regressions**, worst example green absolute error .0313259→10.8212 in an HDR carry map. These are CPU ideal interpolation errors of the packed source mean reference; not screen-color or GPU claims.

A conservative exact convex-footprint certificate: for each channel let A_i,B_i denote signed baseline and candidate errors. If all A_i have one sign, |Σw_i B_i|≤Σw_i|B_i|≤Σw_i|A_i|=|Σw_i A_i| for any nonnegative normalized weights. If A_i have both signs, require B_i=λ A_i for a common |λ|≤1; zero A_i must map to zero. This is sufficient (indeed necessary for all arbitrary convex combinations in mixed-sign case, though actual bilinear weights are a subset). Ratios exact using integer error numerators; per-level counts cancel within B_i/A_i. Enumerate all possible adjacent mip 2×2 footprint unions by intervals between texel-center knots of each level on [0,1], for both clamp and repeat. Boundaries have zero weights or are limits; constant edge clamp included. Iterate rollback of all changed texels in any unsafe union until no changes. Monotonically reduces changes, baseline always feasible. Does not cover anisotropic or nonconvex reconstruction, sRGB, derivative effects, hardware rounding beyond common ideal convex weights.

220724 enumerated footprint checks, zero final certificate violations, zero filtered query regressions, at most two rollback passes. But only **24 of 1244 changed cells survived** (98.1% rolled back). This makes the conservative quality gate unappealing as broad texture replacement; sparse rare improvements may not justify offline work. Native renderer/default import **HOLD**. Point-only authored QA or direct discrete mip analysis remains legitimate. Need genuine authored workload proving worthwhile benefit and a native filter validation before considering promotion.

## Reproduce

`node fixture.mjs > fixture-results.json` (seeded 56-map experiment, CPU JS may take a minute); `node guard_fixture.mjs > guard-results.json` (integer bounds, direct sums, input rejects and cancellation witness). Combined results included. Research only, no engine/default changes.
