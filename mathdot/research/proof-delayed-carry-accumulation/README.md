# Proof technique inventory III: activation, precision and delayed carry

**Source:** OpenAI, *The extended Riemann hypothesis for Dedekind zeta functions* (11 December 2026), [official PDF](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [searchable mirror](https://4unitmaths.com/erh-openai.pdf#page=1). Line numbers refer to 9377-line extraction; page numbers are printed pages.

| Location | Technique interpreted | Scope of possible transfer |
|---|---|---|
| §11.2.1, p75, lines4773–4817 | Use intercept sensitivity to assign demand only to active facets, control peak deficit | Active-set sensitivity under changing bounds, not a collision theorem |
| §11.2.2, p76, lines4818–4843 | Certificate contributions weighted by individual activation | Resource budgeting where weights are independently justified |
| §12.1.1, pp78–79, lines5005–5078 | Cover variable scales with tent profiles; shared intercept shift avoids charging every subdivision | Hierarchical local bounds; no inherent renderer gain |
| §13.2, p87, lines5586–5600 | Vary precision by digit position; account separately for carry | Precision selection for bounded integer accumulation |
| §14.1, pp89–90, lines5702–5707,5751–5767 | Distinguish aggregate carry and successive digit carries; independently budget | Delayed carry in split fixed-point integer sums |
| §14.3, pp91–93, lines5810–5815,5952–5959 | Separate different residual-error sources before cancellation | Error budget bookkeeping |

Much of these sections relies on arithmetic tensor functionals with specialized asymptotic limits; there is no demonstrated direct graphics/physics application of the actual theorem. This is a deliberately limited analogy with established fixed-point and multiword summation techniques. It is not novel mathematics and does not imply a gain over strong existing accumulation methods.

## Candidate: deterministic nonnegative additive sums with a certified count and amplitude bound

Assume explicit authored input grid 2^-24, finite nonnegative input weights, known count bound N<=8192 and maximum term cap M, declared absolute **pre-output** quantization error tolerance E. For scale 2^p, 0<=p<=24, quantize each term to nearest integer with ties up. Then total quantization error is bounded by N*2^(-p-1), or exactly zero when p=24 on this admitted grid. Let Qmax=ceil(M*2^p). Use one unsigned 32-bit accumulator if N*Qmax<=2^32-1.

If no one-limb plan satisfies E, split each quantized integer q into (q mod B, floor(q/B)), B=2^b. Sum the low and high limbs independently, carrying only at the end. The sufficient overflow guards are N*(B-1)<=2^32-1 and N*floor(Qmax/B)<=2^32-1. Positive sums make the intermediate accumulation order irrelevant. Reconstruct integer total as low+B*high, then rescale; no signs or unknown counts permitted.

Plan search tries one limb first, largest admitted p; then two limbs with highest admitted p and descending b from31. Refuse unavailable plans. No production enforcement against parallel producer overflow is designed here; actual dispatch must certify allocation/count and magnitude before executing, not rely on seeing overflow afterwards. Source uses BigInt as independent exact integer model, not an implementation of GPU arithmetic or atomics. Final quantization to correctly rounded binary32 is computed with exact integer bit length and tie-to-even; actual GPU conversion from split limbs requires independent validation (including avoiding double rounding), and final f32 rounding is **additional** to the pre-output tolerance.

Potential narrow use: deterministic scatter-based additive HDR particle or light splats, where exact count/cap is already supplied. Two limb updates could cost twice as many atomic additions plus bandwidth. No suggestions to replace conventional raster blending or existing optimized pairwise/compensated reductions.

## Reproduce

`node probe.mjs`: deterministic exact dyadic-grid oracle, 768 sum fixtures over six families; F32 serial in input/reverse/shuffled order, pairwise and Kahan comparisons. Two refused families (256 fixtures) demonstrate overflow/precision tradeoff. 512 accepted, half one limb and half two; zero pre-output bound violations, overflow, or order mismatches. Source and negative controls are independent of Mathdot engine.

- Bright+faint and dense HDR: exact pre-output sums, final max abs error .003884 and .001953, identical to Kahan; naive forward .015674/.077942, pairwise .011431/.004700.
- Uniform LDR one-limb: max pre-output .000019014 within certified cap .000061035; max final .000027537, worse than Kahan .000007749.
- Tiny-only exact: all baselines already match.
- No accepted fixture beats Kahan; 411 ties, 101 worse. No hardware timing.
- Explicit 512-term cap1 tiny case: total 0.000030517578125 can be entirely lost to quantization yet meet allowed absolute error. Absolute error is not relative accuracy. Signed or unsupported-grid terms, unplanned count/cap, impossible overflow/precision budget refuse.
- For refused extreme and overwide cases, even ideal F32 display rounding may dominate; the underlying integer truth comparison is exact up to BigInt difference. Floating output errors larger than pre-output tolerance are not successes against an overall tolerance.

**HOLD:** deterministic commutative accumulation can be useful when exact authored metadata is cheap and existing parallel accumulation is genuinely non-deterministic. No measured performance, extra atomics/memory caveat, and no overall accuracy improvement over Kahan here. Require real scatter workload, numeric GPU conversion, exact bounded input metadata, final rounding and actual frame time before any implementation. 
