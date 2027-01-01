# GLn collection interpolation: endpoint-constrained motion packets

**HOLD only for smooth known scalar animation chunks, reject any general replacement.** Conditional ordinary polynomial compression may be useful if byte accounting and real animation tests justify it. No engine implementation, real asset, rendered visual, runtime or GPU test. Existing ordinary per-key animation compression and adaptive Hermite fitting are required stronger production baselines.

## Exact source screen

Public source [constantterm/gln pinned 9924a353b78b2920c20fdf585ae0e302d6206451](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451), six selected interpolation paths, 597 returned lines. All six distinct from separately verified 4,252 archival selected module paths and last two six-path study lists. The absent historical purported final checkpoint of 50 means no canonical increment is justified. Earlier Fekete sampling of irregular parameter domains (4252 intake index references 3952 checkpoint) and gapped spectral projector study are related, but this investigation is a scalar temporal packet with continuous source-curve and endpoint velocity checks, not new node optimization or projection. No Lean execution or proof verification. Additional spectral source titles were triaged and excluded from this selected batch.

| Path | Exact blob | selected source range and constraint |
|---|---|---|
| AutomorphicForms/GeneralLinear/Proofs/EigenvectorFromZeros/Polynomials/LagrangeWeights.lean | 77f1390a6264224228bc4a2a92464bc72c8c43b5 | 1–96, esp. 42–51 leading-coefficient identity via distinct nodes and exact Lagrange weights, 53–95 recurrence from root product; no floating point conditioning guarantee |
| ArtinConjecture/AllFields/BaseChange/LefschetzCongruence/IndexCongruence/NewtonInterpolation.lean | af3ec74bf8f0654508cc6be96d595b847f61dfea | 1–130, esp. 65–115 exact divisibility and Newton residual extension under equivariant K-theory; no GPU polynomial theorem |
| ArtinConjecture/AllFields/EveryField/Analysis/Analyticity/Interpolation.lean | f6f7a887fcccf094837f937c8b557c0afc78bf6a | 1–130, esp. 50–64 finite-dimensional interpolation by evaluation-dual bases; other estimates over p-adic fields are not floating-point real error bounds |
| ArtinConjecture/AllFields/EveryField/Operators/EulerCycles/Interpolation/LagrangeInterpolation.lean | b6df24d5cc83279935b0fc479cab021f7c5dd28f | 1–106, esp. 19–35 finite-dimensional interpolation via evaluation-kernel reduction, 37–55 tensor/separable multi-variable factor reconstruction; integral p-adic assumptions |
| AbcConjecture/Foundations/Spectral/Degeneration/Interpolation.lean | e01a1491377ccea13c6ea5dea6f3a185fac2b333 | 1–65, esp. 11–40 exact rational Lagrange cardinal functions and coefficient reconstruction for degree below node count |
| AutomorphicForms/GeneralLinear/Proofs/EisensteinSums/VerticalStrips/Interpolation.lean | 3f8bc226577009eab938f0382b5962754ea21e6b | 1–70, esp. 11–31 holomorphic strip family under explicit hypotheses and uniqueness, not real sampled animation approximation |

## Finite engineering analogy

Use eight independent known scalar data values per normalized 1-second chunk. Ordinary degree-seven Chebyshev-Lobatto interpolation preserves endpoint positions but not endpoint velocity; even smooth low-frequency motion can have visible velocity jumps across chunks. The source-inspired residual factorization uses known endpoint values and first derivatives to build the usual cubic Hermite H(t). A polynomial with the same endpoint values and first derivatives can be written as

`P(t) = H(t) + t²(1−t)² R3(t)`

where R3 is the ordinary degree-three interpolation of `(source(t)-H(t))/(t²(1−t)²)` at four implicit interior Chebyshev nodes. It matches eight scalar observations, including four endpoint value/derivative data. The four interior residual values can be recovered from the stored source values; no time-node metadata needed for fixed duration. This is conventional endpoint Hermite polynomial interpolation written in factored residual form, not new mathematics. Actual runtime decode/storage not benchmarked. Multi-axis rotation, contact constraints, skeleton skinning, drift and cyclic consistency are outside this model.

Continuous source-curve guard: source is a fixed represented piecewise cubic Hermite spline, not an unknown true movement. Subdivide each interval in the union of source and approximation knot times into four pieces, use normalized parameter u and convert the finite difference polynomial to degree-seven Bernstein coefficients using b_i = sum_{j<=i} a_j choose(i,j)/choose(7,j). The convex-hull property bounds max absolute positional error by max absolute coefficient on each subinterval in ideal exact arithmetic; the computed floating version requires outward-rounding allowance before any rigorous shipping certificate. Sample-based validation alone cannot certify unseen positions.

## Calculated evidence

Run `node packet_curve.js`. V8 JavaScript binary64, xorshift32 seed 20270101. 240 original 1-second scalar position curves, 48 each broad sinusoid, damped ease, two-band high frequency, rapid tanh ease, contact kink. Freeze each to 25-node cubic Hermite source before comparison. Six candidate/ordinary packets x240, 2001 dense samples and all-subinterval Bernstein coefficient bound; zero observed bound violations (1e−8 m test tolerance). All models store eight scalar units excluding fixed duration/header except ordinary preset selection adds two bits. No timings, true codec capacity or implementation. Cubic8 = not-a-knot uniform 8 samples, ordinary Hermite4 = four uniform value/tangent pairs; Cheb4 knot preset alternative and best of 4 fixed Hermite layouts by bound are stronger conventional controls.

| Method | ≤1 mm bound (240 cases) | mean per-track RMS (mm) | max endpoint velocity error (cm/s) | max position error (mm) |
|---|---:|---:|---:|---:|
| Cheb8 interpolation | 91 | 12.0275 | 224.40 | 258.03 |
| ordinary cubic8 | 58 | 10.1927 | 391.22 | 223.85 |
| ordinary Hermite4 | 38 | 16.8670 | <2.06e−13 | 296.22 |
| endpoint constrained hybrid 8 | 74 | 19.1836 | 4.21e−11 | 320.08 |
| ordinary nonuniform Hermite4 | 31 | 21.6105 | <5.74e−13 | 520.70 |
| ordinary best of 4 Hermite presets +2 bits | 46 | 12.7616 | <1.34e−13 | 207.88 |

All admissions were broad or damped cases. On those two smooth categories (96 curves), hybrid certified 39/48 and35/48 respectively, ordinary Hermite4 24/48 and14/48, ordinary best-of-four24/48 and22/48, ordinary cubic8 34/48 and24/48, plain Cheb8 43/48 and48/48. Hybrid smooth mean RMS .8219/.4894 mm; ordinary Hermite4 1.5970/1.7113 mm and best preset 1.5701/.5185 mm. Smooth plain Chebyshev gives best position accuracy but large endpoint velocity discrepancies (up to11.84 cm/s broad and3.92 cm/s damped), while unconstrained ordinary cubic has larger endpoint discrepancy. The hybrid retains endpoints and velocities in ideal arithmetic and near floating roundoff here. **No models pass 1 mm for the two-band, rapid ease or contact cases.** Hybrid globally worse; a guard with ordinary fallbacks is mandatory, and fallback at runtime should not alter game authority or time sampling.

At 14 m with 1080px vertical resolution, 40° vertical FOV, 1 mm is about0.1px in orthogonal projected extent; a velocity discontinuity is not captured by this single-frame tolerance. Smooth slow authored scalar tracks (decorative object motions) may be compressible without visible loss, rather than look better; actual rig/animation semantics, quaternion rotational error, source curve interpolation, per-packet durations/header/tangent metadata, quantization and CPU decode cost must be validated. Could add derivative interior and acceleration bounds, but no reason to extend proof or fit blindly. Strong adaptive piecewise spline/ordinary compression should be timed on actual assets first. HOLD narrow.

Independent Node.js runtime rerun: same 36 summary rows, all admission counts and zero observed bound violations identical; maximum difference in RMS/max positional metrics 1.85e−13/4.09e−14 mm and endpoint velocity 7.97e−12 cm/s, not bit-identical due transcendental floating implementation. Rerun JSON included.

Coordinator independently ran Node packet_curve.js and reproduced the archived Node rerun JSON byte-for-byte.
