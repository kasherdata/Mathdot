# GLn collection: bounded band classification and ordinary texture mip thresholds

**REJECT as new general graphics technique.** Ordinary exact mip thresholds dominate. This is a selected-source review and calculated synthetic classification only, not a measured engine visual or GPU result.

Public source pin [constantterm/gln 9924a353b78b2920c20fdf585ae0e302d6206451](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451). All six paths below disjoint from separately recovered 4,252 canonical path/blob identities (85 archival checkpoints), the previous six nested convex projection source paths, and six recent GLn targeted study source lists. Missing purported final 50 historical paths (checkpoint 4302) preclude a claim of disjointness from every previous selection, so no canonical count increment. 612 returned actual selected source lines across six paths, five with argument bodies and one with conditional proposition definitions only. No Lean execution, proof verification or theorem result.

| Source path | Exact blob | Selected lines & scope |
|---|---|---|
| AbcConjecture/Foundations/Places/Alphabets/BitApproximants.lean | ab79610cf01f320ed0fe2cf9f30902a9006ec749 | 1–78, esp. 52–64 finite alphabet bit approximation convergence under model continuity assumptions; no universal image-codec or finite error rate |
| AbcConjecture/Foundations/Places/BinaryApproximation/Distance.lean | eda27adbf0747e2d2679f698d675e1ead5d1ff79 | 1–160, esp. 15–36 entropy distance via common refinement; 79–97 first piece integral; 99–149 finite union of exact breakpoints induction, not arbitrary texture interpolation |
| AbcConjecture/Foundations/JetTheory/Bands/Kinks/MeasureUniqueness.lean | 52db19f5d86f65357bf8cd420afffd2440ae3201 | 1–160, esp. 16–48 integrated positive-tail derivative determines cumulative mass under exact identities/support. This duplicates the general hinge/quantile theme studied previously, no new claim |
| ForMathlib/Analysis/Integral/StepApproximation.lean | a22cb28fd7b2b2a08686b0b028bf5fc3795d1ffe | 1–76, esp. 19–38 nonnegative level indicators and bounded residual; 41–74 positive local-average convergence almost everywhere, no finite GPU bound |
| AutomorphicForms/GeneralLinear/ArchimedeanModels/RieszSmoothing.lean | 6382d5fffdc7e1b47556666667214566cbc840b0 | 1–22, esp. 18–20 conditional smoothing/representation proposition only; not a proved kernel implementation |
| AbcConjecture/Foundations/Places/Degeneration/RayDefect.lean | 9963a628c164c8667e6ee65d204bf80a41ca7171 | 1–116, esp. 19–39 sandwich threshold shifts and band spread; 49–61 stability away from boundary, 63–91 integrated defect bound; vanishing mass requires no atom at threshold |

The last source motivates guarding a discrete mip request against a bounded approximate footprint, **not** directly transferring its lattice or measure theorem to a GPU. If ratio r of texels per screen pixel is positive and log2(r) is approximated by q with |q−log2(r)| ≤ e, then an integer mip request floor(log2(r)) is deterministic if floor(q−e)=floor(q+e). For per-page finest mip request across many samples the minimum preserves the max error bound. The actual finest mip policy may differ; we only test this stated convention. A naive round-to-nearest mip profile can select one level too coarse near integer thresholds. Guarding can avoid errors when bounded; however ordinary exact thresholds are comparably simple and stronger.

## Calculated synthetic experiment

Run `python lod_gate.py` (NumPy); 3,200 original synthetic pages ×64 positive local fronto-parallel ratios, seed 20270101. Base ratio 2**uniform(-2,8), local variation up to ±20%. Finest request is floor(log2(min ratio)). Quantize each exact represented log to quarter, eighth and sixteenth-octave grid; error bound e=0.5/steps. The approximate coarse classifier is admitted only if lower and upper floors identical.

| Appoximate steps/octave | Guard passes | Wrong ungated requests (all 1 level too coarse) |
|---|---:|---:|
| 4 | 2376/3200 | 404 |
| 8 | 2774/3200 | 215 |
| 16 | 2978/3200 | 105 |

Zero observed wrong guarded classifications; all fallback needed near integer boundaries. Ordinary exact binary exponent of positive floating ratio via frexp yields all 3,200 correct, zero refusals. This comparison is calculated, not an operation-cost/timing benchmark: approximations here require computing actual logs in reference. Ordinary exponent/threshold inequalities already avoid logarithm evaluation. Geometry, anisotropy, mip gradient conventions, texture residency budget, perspective/grazing surfaces, virtual texture page transitions and driver behavior not modeled. If source ideal ratio itself is wrong, this certificate is not sufficient. No reason to build a new general mip method from this source; retain threshold regression controls and use ordinary derivative-aware mip choices and conservative texture-streaming hysteresis.

Coordinator independent replay of Python witness produced byte-identical results.txt.
