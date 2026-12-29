# R16F upload/reference parity diagnosis (CPU witness, GPU UNRUN)

Pinned receipt/base: 2d19cc1ad9dba91e749861890afaf864251eeff7. Original GPU receipt preserved in GPU_FIXTURE_RESULTS.md and FAILED_RESULTS.md; original run.gd blob b6494efed30c5344533ff19d6b5c2e9a770fb179; fixture.glsl 3201b971106a07846c56d56a992f847f8b6c73e9; frozen.cpp 9bb853660d06892ac5577a4f9493c6f66d8f0cf7; fixture.json 7d008c28eaa6b158dace7bc75c23abd9c57d7991. No production files or default changes.

## Verified mismatch

Host run.gd originally encoded the R16F upload with PackedByteArray.encode_half. core/io/marshalls.h explicitly delegates to Math::make_half_float (blob 6c6efca78a5e294df5b2f9285722db53fd008297). core/math/math_funcs.h (blob 438521b4d2541d42f40b4bfb1998277b1052e546) discards 13 mantissa bits in the normal-number case; no round-nearest step. frozen.cpp instead uses C++ _Float16 conversion from binary32, rounding nearest even. All nonzero normalized byte heights here are normal binary16 values. Layer 4 uses exact dyadic constants and is unaffected.

Independent witness generates periodic texture from frozen formulas, implements both binary16 bit conversions and searches all segment-boundary intervals for first intersection via quadratic reconstruction and monotone bisection. It does not implement the tested DDA shader. Results (double arithmetic, not actual Vulkan): 123/256 normalized byte codes differ; max depth difference 0.00048828125. Across all 213 promoted R16F expected rows, RN reproduces every frozen root within 6.17e-14, while truncation changes 111 by at least 2e-5, with max 0.0006906077348065587. Excluding seam row 211 (which refused on GPU) leaves exactly 110, matching the published receipt count and discrepancy magnitude. Original manual residual against shader-read heights was 5.6e-6. This is a demonstrated fixture representation mismatch, not evidence that the shader algorithm itself passed.

Corrected run.gd uploads explicit RN-even half words via encode_u16; frozen expected data, shader, fallback, all status gates, and numerical thresholds are unchanged. Host metadata continues to derive from actual encoded data. The lookup table covers all 256 normalized byte heights. Layer 4 constants 0x3500, 0x3700, 0x3a80, 0x3c00 are exact. Run the existing GPU fixture unchanged on hardware when available; this is not yet a GPU result or parser result.

## Separate seam failure: HOLD

Rows 197, 204, 211 have input (128,0,-3,-2) and first roots in (2/3,1), while identical geometry row 218 has first root at 0 and passes. Both formats refused the first three. Mathematical boundary times are 1/3, 1/2, 2/3, 1 (simultaneous final boundary). Shader rejects a near tie when te<1. A hypothetical one-ulp downward error in hardware evaluation of 3/3 or 2/2 at the last boundary would trigger that rejection before the final cell; this is an explanation consistent with the symptom, not a measured hardware fact or proof of causation. Instrument failed rows' t, tx, ty, te, and precise refusal branch separately, then compare original input and periodic rebasing controls. No change to seam threshold, expected status count, or refusal behavior. Retest expectation is that R16F root discrepancy disappears while all seam failures remain tracked until explained.

Reproduce the CPU witness from this directory: node witness.mjs. No hardware or user PC was used.
