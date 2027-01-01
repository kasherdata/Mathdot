# Independent affine determinant sign stress — review only

This reproduces an independent precision caveat on Bosun MathLab PR #2 at
`c18203fd72d7ccf564c31a2882d6653ba7470fd0` and its
`affine_tangent_frame_witness.mjs` (blob
`05a052a3588a5c803124dce8f3c51f3ab89f13e5`). It does not run the submitted
script or claim its native/GPU parity. Mathdot already has a separate opt-in
native tangent-frame implementation and actual renderer validation.

Run `node sign_stress.mjs`; the independent hosted V8 run gave the exact
counts in `results.json`. Seed 0x516a7742, LCG, six groups each 1,000
matrices U diag(±1, .8, s) V with independently generated orthonormal
right-handed factors. Alternating reflection signs are known by construction.
Normalize each source matrix by its largest absolute coefficient, round
every coefficient to binary32, and use that represented matrix for the
precision oracle. Decode each finite binary32 coefficient as an integer
multiple of 2^-149 using its actual exponent/mantissa bits; BigInt cross and
dot compute the determinant numerator, whose sign is exact. Binary64
determinant sign was checked independently and agreed on all 6,000 inputs.
The approximate candidate computes binary32 cross/dot via individually
rounded products, subtractions and additions, **not fused multiply-add**.
The illustrative threshold 1e-10 is applied to the binary64 determinant on
the rounded normalized input, not as an implementation of the full PR's
frame algorithm. The source sign loss count compares exact represented
sign to the original known sign; it is not a candidate arithmetic failure.

At s>=1e-7 all four groups had zero arithmetic sign discrepancies and
source sign losses. At s=1e-8 all 1,000 pass the illustrative determinant
threshold, but 124 binary32 computed signs disagree with the exact
represented sign (98 computed zero), Separately, 32 matrices changed source sign upon input rounding. At s=1e-9, 981 pass the
threshold, of which 362 have wrong computed signs. Across all 1,000 at
that scale, 376 computed signs disagree, 305 computed zero, and 332
represented signs differ from the source sign.

This is a deliberately ill-conditioned, synthetic, nonrepresentative
corpus. It is not a proposed shader, actual GPU precision result,
certification of the existing native guard, measured renderer defect or
performance claim. A scalar determinant threshold calibrated in binary64
is not itself a binary32 error bound near singularity. KEEP defaults:
archive the corroborating offline research; investigate actual native
arithmetic/conditioning/guard behavior before broadening adoption. No
engine code or default changes.
