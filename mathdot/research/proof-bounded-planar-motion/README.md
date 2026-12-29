# Proof technique inventory V: path displacement and bounded planar endpoint integration

**Source:** OpenAI, *The extended Riemann hypothesis for Dedekind zeta functions* (11 December 2026), [official PDF](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [searchable mirror](https://4unitmaths.com/erh-openai.pdf#page=1). Extraction 9377 lines. These are targeted observations, not a complete proof verification.

| Location | Technique interpreted | Transfer boundary |
|---|---|---|
| §20.5.1, p135, lines8657–8660 | Coordinate lower and upper bounds compose over additive decompositions | Conservative path bounds |
| §20.6.1, pp137–138, lines8773–8823 | Trace contributing paths; compare clock displacement with each local step; keep denominator far from zero | Use actual prefix state, not just net endpoint |
| §20.6.2–20.6.3, pp138–139, lines8824–8867 | Separate fast/slow windows; rule out contributions by per-path support | Exact circuit analysis, not a transferable rendering guarantee |
| §20 conclusion, p142, lines9077–9083 | Combine earlier error budgets and retain independent contribution | Proof-specific arithmetic comparison |
| Appendix A, pp142–143, lines9106–9141 | Smooth short-interval weighted counts; shrinking support changes frequency range | Classical analysis insight, no direct engine transfer shown |

Most of this end portion is specialized arithmetic. The following is an analogy to classical planar rigid-transform integration and Taylor bounds; it is not a novel theorem or application of the Riemann hypothesis.

## Bounded planar local-motion endpoint

Assume an explicitly authored planar trajectory of N 2D local translations v_i and yaw increments. Angle units 2^-16 rad, translation units 2^-12 world units, prefix yaw theta_i before applying v_i, endpoint translation S=sum R(theta_i)v_i and final heading sum of yaw (exact integer units, unchanged). For endpoint prediction only, center around a single yaw a, use t_i=theta_i-a. In the centered frame approximate R(t)v by v+tJv or (1-t²/2)v+tJv, then sum and rotate by a once. J is 90-degree rotation.

Taylor integral remainder bounds vector errors by ||v|| |t|²/2 and ||v|| |t|³/6 because all derivatives of rotation have operator norm1. Sum L1-length upper bounds times individual powers (integer exact moment guard), or cheaper total L1 length times max centered deviation power (one bound). Midrange yaw minimizes maximum deviation, weighted mean minimizes weighted squared bound; implemented anchors rounded to admitted angle units, so bound uses actual chosen anchor. Final yaw unchanged. A cheap hybrid uses midrange max bound, linear then quadratic, otherwise cached exact baseline. Zero translation and constant heading use ordinary trivial special cases, not claimed as approximation wins.

The rational bound is exact for represented input; trigonometric output and comparison arithmetic in this JS model use binary64. No outward error certification, F32/native runtime guarantee or repeated-batch drift bound. Tolerances are endpoint position only, not maximum deviation along path, collision, physics constraints, scale or 3D rotation. Do not use for collision sweeping or gameplay state unless path correctness separately established.

## Reproduce

`node probe.mjs` and `node probe.mjs heldout` use two deterministic seeds, eight motion families, 128 batches per family, variable 16–64 increments. Total 2,048 independent batches, two tolerance decisions per batch =>4,096, seven guard combinations and hybrid. No observed bound violations comparing binary64 output against direct trig to 1e-12. Candidate output numerical error not mathematically certified at machine precision.

Heldout tolerance .001 world units: tiny jitter 128/128 accepted; steady turn 90/128 midrange cheap hybrid (weighted moment quadratic127/128, first-anchor linear0/128), oscillating127/128 hybrid (weighted moment quadratic128/128), full cancellation and alternating large headings 0/128. Repeated ±large yaw with net heading zero demonstrates why endpoint-angle-only guard is invalid: two forward translations separated by near-pi rotation yield almost-zero net displacement, but naive endpoint heading rule predicts length2, ~2 units error. Guard refuses. Midrange anchoring improves acceptance, moment guard costs extra passes.

Counts of nontrivial sine/cosine *pairs* only, not real timing; final rotation cost common, zero steps excluded where appropriate. Strong cached-prefix baseline and recurrence with cached angle-increment rotations also tested. On heldout .001 steady-turn, hybrid 2,188 vs per-batch unique prefix4,911, but only801 distinct increments shared across entire family; oscillation186 vs5,124 prefix, 3,697 distinct increments globally; tiny jitter128 vs4,471 prefix, but only100 distinct increments globally. Recurrence error vs direct <=2.91e-15 across heldout. Known bounded angle grid permits lookup caching, which further undermines approximate path justification. Extra guard, arithmetic, and memory/perf costs not measured. Failed guard keeps exact computation; zero movement can avoid all rotation work even in baseline.

## Concrete engine source check and disposition

At Mathdot base [0e7158da](https://github.com/kasherdata/Mathdot/tree/0e7158da41660fb060b143fc79013a26df18935b), [scene/animation/animation_mixer.cpp](https://github.com/kasherdata/Mathdot/blob/0e7158da41660fb060b143fc79013a26df18935b/scene/animation/animation_mixer.cpp#L1389) local root motion at 1444,1460,1475 uses weighted motion transformed by quaternion inverse, not summing this SE(2) batch. [core/math/quaternion.h lines94–105](https://github.com/kasherdata/Mathdot/blob/0e7158da41660fb060b143fc79013a26df18935b/core/math/quaternion.h#L94) quaternion vector transformation uses cross products, not trigonometric evaluation at each application.

**HOLD / do not modify engine animation mixer.** The actual source does not match the assumed costly raw-angle batch; the stronger recurrence or lookup baseline may be cheaper in any appropriate procedural planar case. Only reconsider an explicit workload needing approximate visual endpoint prediction from repeated raw-yaw batches, with native benchmark and outward precision first. No current FPS or fidelity improvement demonstrated. 
