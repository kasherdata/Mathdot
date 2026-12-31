# Boundary-aware inverse of a known two-tap operator

Canonical predecessor 3,452 @a7967dc038f9b8b7e3ef31cb27b97e10b2b9e553. GLn upstream constantterm/gln pin 9924a353b78b2920c20fdf585ae0e302d6206451, tree 67b01c7c25b2ab0d38bded4db7c131a31dd541ce; inspected AbcConjecture subtree 300b72e1f8b02303f16be1ec30e311b4d3841825. 80 pinned body fetches, all exact blob matched; 50 selected new disjoint source-body modules, 98 selected proof-body windows, 5459 LF split lines in retrieved selected files. Conservative path-reference dedup set 3,706 including all previous receipts and source-only archive 561, zero overlap. FNV-1a 64-bit UTF-16 LF-joined windows, exact line spans and blob identifiers. Not a whole-file manual review, formal proof verification, or upstream execution.

Fresh before work and archive: main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb ledger184867dbd58008d5f5c85144749bffd0cbe3bf1d, FAILED c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, SWARM166528b06d233a172ccf77c65566c048a87c9843; Cloud board21a24d76e4cb4ce16e7478375de83f663ee606e0 blob2d14e92e0778077b47344d749868113749e1262f unchanged. Source-only own review archive, no PC, engine or shared paths.

## Source mechanism

Actual [LinearFormLeftInverse.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AbcConjecture/Foundations/Preliminaries/HarderNarasimhan/LinearFormLeftInverse.lean#L10-L59) blob 589640d8129ecf8a542f23fc341090b912e24df3: L10–15 writes the adjacent-coefficient contraction of the linear-factor multiplication matrix; L17–36 and L38–52 build scaled left inverses summing geometric powers from opposite ends, with exact algebraic cancellation on multiplication; L54–59 combines scaled inverses when coefficients are coprime. Direct finite real triangular recurrences below are independent engineering derivations, not claims about the upstream general ring theorem. Other selected bodies include finite rank, curve/contact integration, Gaussian moments, covariance and bounded-step techniques; most have no demonstrated useful new rendering transfer.

## Known full padded 1D filter: ordinary directional solve, guarded

Let a known authored vector x have N entries, x[-1]=x[N]=0, and the available measurements comprise all N+1 outputs y[j]=b x[j]+a x[j-1], j=0..N, a,b finite, not both zero. This is linear-factor convolution. If |b|≥|a|, reconstruct forward x[j]=(y[j]−a x[j−1])/b for j=0..N−1. If |a|>|b|, reconstruct backward x[j]=(y[j+1]−b x[j+1])/a for j=N−1..0. Noiseless ideal parity; the excluded endpoint supplies an independent consistency check, not a substitute for a known input-error model.

For per-output error |η_j|≤δ and already exact outside state, define M=max(|a|,|b|)>0, m=min(|a|,|b|), q=m/M. The recurrence error obeys |e_j|≤δ/M+q |e_prev|, so the worst N-step ideal bound is δ/M × (1−q^N)/(1−q) for q<1, δ N/M for q=1. Coefficient and arithmetic error require their own bound and are not included. For large N and q<1, δ/(M−m) is a simpler conservative gate. Use known tolerance to admit a solve; near balance can amplify error substantially. No inference of hidden data from unknown coefficients, clipping, quantized nonlinear reconstruction, or missing/cropped boundaries. Native bilinear texture sampling usually does **not** give the required full padded known sequence.

Illustrative deterministic original JS arithmetic (no downloaded code execution): N64, δ=.001, 128 independent vectors per case, 32-bit LCG seed123456, multiplier1664525 increment1013904223, x and η uniform in [−1,1) and [−δ,δ). Construct original y and add bounded noise. Sequential seed retained across cases.

| b | a | ideal δ error bound | largest observed noiseless error | largest observed noisy error |
|---:|---:|---:|---:|---:|
| .75 | .25 | .002 | 0 | .00190534 |
| .25 | .75 | .002 | 0 | .00187298 |
| .51 | .49 | .04613608 | 7.77e−16 | .01610044 |
| .5 | .5 | .128 | 0 | .03002224 |

512 synthetic sequences, 32,768 reconstructed values per noisy/noiseless mode, zero bound violations. These are model arithmetic results, not measured CPU/GPU time or real asset improvement. Alternating-sign perturbations can realize the geometric growth; if a=b on an even periodic grid (no zero padding), an alternating vector lies in the nullspace, so exact inversion is impossible. Unknown initial boundary adds a q^j-amplified error term, and recovering from actual quantized textures would need exact format-specific error bounds. Positive a,b nonnegative and sum1 does not guarantee stable inverse at near equal mixture.

## Ordinary first / narrow applicability

Ordinary known-source data retention/direct bake and existing two-tap recurrence are the strongest comparison. A conventional tridiagonal least-squares QR/Cholesky approach uses **both** endpoints (also O(N) for the two-tap Toeplitz structure) and may markedly improve noisy estimates; regularization and constraints are standard. No advantage over this established approach established. A possible specialist is an offline known authored 1D channel or motion-sample preprocessing stage with all padded measurements deliberately retained and known unequal filter, not arbitrary image sharpening, texture super-resolution or interpolated skeletal motion; two separable axes only if both padded domains and error propagation are certified. For production evaluation first identify actual compatible input, same bytes/quality, direct retention/bake versus stable ordinary recurrence/least squares, measured reconstruction/wall clock, refusal on unknown inputs. **HOLD**, no engine changes or benefit claim.
