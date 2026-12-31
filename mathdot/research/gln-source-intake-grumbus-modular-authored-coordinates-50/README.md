# GLn selected source intake: modular preservation of authored periodic coordinates — HOLD

Upstream pin 9924a353b78b2920c20fdf585ae0e302d6206451, root tree 67b01c7c25b2ab0d38bded4db7c131a31dd541ce. Previous canonical receipt 83d60674c81b0bff26e8a23a79451156742bce87 (3,852). Checked 80 exact module blobs against tree and actual file bodies, selected 50 previously unregistered paths against conservative union of 4,106 path-shaped prior receipt references (not a canonical count). 94 proof-body excerpt anchors; 7,056 LF split lines in selected files, not a claim every line was reviewed. FNV-1a64 over UTF-16 code units selected excerpt only; source whole-file Git SHA is primary identity. Mechanical lexical markers are not proof certification. No Lean execution, dependency validation or claim of proof validity.

## Ordinary method first
Use ordinary tile-local coordinates plus explicit integer tile phase, and standard fixed-point wrap for an authored periodic integer lookup. GLn [ForMathlib/Valuation/Congruence.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/Valuation/Congruence.lean#L54-L86) establishes strict valuation closeness for products, powers and polynomial evaluation under stated integrality assumptions. Its mathematical context is not float precision. Independent finite specialization uses reduction modulo M=2^k as a ring homomorphism, so for any integer-coefficient polynomial P, low k bits of P(x,y) computed from low k bits of x,y are exactly those of full evaluation. Equivalently changing x or y by multiples of M leaves phase unchanged. For k≤32, ordinary unsigned 32-bit wrap arithmetic with mask suffices (special-case full width), and independently determined tile phase can be retained without first forming a huge float. This is established modular arithmetic, not novel and not a reason to add a new engine system.

## Measured synthetic arithmetic
Two thousand deterministic large signed coordinate pairs per k, generated with 32-bit LCG then shifted by 42, offset by 2^73, with integer positions far beyond exact binary64 capacity. Polynomial P(x,y)=x²+3xy+5y³+7 (arbitrary authored periodic lookup, not a noise-quality claim). Reference BigInt exact result masked to low k bits. Candidate ordinary JS Math.imul wrapped products and low k mask using exact initially supplied residues. Float comparator intentionally naïve: cast huge coordinates to binary64 first then evaluate polynomial and positive remainder. This is a failure witness, not a strong ordinary baseline.

|k|ordinary integer mismatch / 2000|naive world float mismatch / 2000|
|---:|---:|---:|
|4|0|1500|
|8|0|1968|
|12|0|1998|
|16|0|2000|
|24|0|2000|
|30|0|2000|

No technique can restore coordinate bits lost *before* input residue extraction; separate local/origin arithmetic is necessary. Counterexample division: x=0 and x=M have same residue, yet floor(x/2) differs by M/2 modulo M. Non-power-of-two period generally not recovered from low k bits (0 and 16 modulo 3 differ despite equal low 4 bits). Nonintegral deformations, fractional UV, angle/sine, floor, comparisons, general hash mixing right shifts, and non-periodic content not certified by polynomial substitution. Spatial alias and unintended repetition can be severe: two points arbitrarily far apart on same residue class deliberately repeat; do not substitute this for collision/visibility/proximity. Actual asset coordinate precision, tile seamless design, derivative filtering and native data representation matter.

Ordinary robust explicit tile-relative position and integer phase already implement this observation. No measured speed/visible benefit or stronger method found; HOLD. No shader, engine change, private data or proof/GPU claim. This differs from earlier periodic Fourier footprint sampling and azimuth quotient: it is exact integer phase coordinate semantics only.

Coordination: fresh main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d; FAILED c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM 166528b06d233a172ccf77c65566c048a87c9843; Cloud board commit 21a24d76e4cb4ce16e7478375de83f663ee606e0, blob 2d14e92e0778077b47344d749868113749e1262f. No engine/claimed/stopped paths, PC, private assets or main changes. Isolated review source register only.
