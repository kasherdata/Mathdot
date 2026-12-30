# Google sparse nonnegative convolution: exact native particle sort guard

**Research only.** Optional workgroup sortedness guard for native GPU view-depth particle sorting if real captured keys show local coherence. Exact modeled key/payload preservation; no native/GPU timing, no engine edits/PC. Strong random/reverse counterexamples show overhead if enabled indiscriminately. Do not replace native order with stable radix without separate equal-depth rendering decision.

## Actual proof receipt

Google DeepMind formal-papers-2026 at f9d1bd914e884d4f49573abc7aa3f2ba82fec413, arXiv:2608.16123v1, Trevor Vaughn, [A Simple Las Vegas Algorithm for Sparse Nonnegative Convolution](https://arxiv.org/abs/2608.16123). Publisher README blob 710f6be5b87253eac44c7b0fade871740af9ff09 identifies exact nonnegative integer sparse vectors/hashed bucket moments, exact complex FFT operation model and Las Vegas unbounded randomized algorithm. Actual source modules under `arxiv/2608.16123/Papers/arxiv_2608_16123/`:
* `DenseFFT.lean` f05aecef7d7251d13a3e7f80418be8032336e6aa L401–523, `variance_identity_general` and full proof of `singleton_test_general_iff`: all positive weighted coordinate points coincide iff exact integer moment variance vanishes (requires injective coordinate map for singleton support); sum of nonnegative weighted squared coordinate differences. This motivated checking whether a bucket or workgroup is uniform.
* `IsolatedRecovery.lean` 561de4a88608e00efa1697a36ec0c2cecb14d0d3 L1060–1094 selected proof of `mass_certificate_iff`, exact recovered list completeness via positive mass. Not a particle raster blending theorem.
* `Defs.lean` 7ddd1e0cc629562cf9db528497217cdd453bdde9 selected definitions of support/norm/convolution L59–204. Real-valued depth keys and float32 arithmetic do not inherit integer certificates.

No token sorry/admit/axiom/unsafe found in selected module texts; publisher claims standard Lean axioms, dependencies not audited and no untrusted Lean executed or proof independently validated. Exact hash/FFT randomized convolution not ported to renderer. The safe finite transfer is a stronger ordinary monotonicity test, not a new theorem. Prior documented P2 lane coverage 823/11003 (822 original unique + previous 2505.21546); this one additional source screened yields 824 in that lane, pending owner consolidation. Other README-only sources are not counted.

## Native source

Mathdot pinned 80acbce3de5f80060be41e9946275293a84d410a:
* `servers/rendering/renderer_rd/shaders/effects/sort.glsl` 34a7200744c80482c81041ff67fef7baf0743da1 L32–55 group size512, 256 workers, keys/payload vec2; L65–109 block shared loads, 45 compare stages, comparisons exchange only if earlier key larger; L127–142 global step; L159–200 inner shared loads and nine local compare stages. Existing comparator does not use payload as tie breaker.
* `servers/rendering/renderer_rd/effects/sort_effects.cpp` 527e244356c8aacc964efcb41187f6d269b0fa16 `sort_buffer` (L56 onward) dispatches block, progressive global merge stages and inner completion, barriers between dispatches. Read actual source; model only legal populated ranges, not actual native GPU bounds or padded group execution.
* `servers/rendering/renderer_rd/storage_rd/particles_storage.cpp` 7a401bfec9ffa49dcd7b467ded7d61229a99438e L1248–1270 sort only view-depth draw order, L1319–1344 fill/sort/copy pipeline.
* `servers/rendering/renderer_rd/shaders/particles_copy.glsl` a7dcd7bec3f27f6184a446a1ba4ae445fdb7f720 L103–106 key dot(depth direction, particle position), payload original particle index, L120–122 reads payload order. Transparency rendering order can affect final color at equal depth. No generic GPU sort feature claim.

## Guard and arithmetic boundaries

Paper singleton moment identity with exact weights implies constancy, but naive floating variance is unsafe: two distinct finite positive binary32 values can yield rounded 2*(a²+b²)−(a+b)²=0. Original V8 model 1200 distinct near-equal pairs, 539 false zero, due cancellation. Do not port this as a uniform-key or sortedness certificate.

A stronger direct test is after shared local load, compare each adjacent legal key pair for nondecreasing order and check every legal key finite. If all adjacent comparisons satisfy x_i <= x_(i+1), transitivity gives x_i <= x_j for every earlier/later position, including every comparator pair in source block or inner stage. Therefore every existing exchange is no-op (even equal keys, payload unchanged). No metadata beyond shared data; all threads need the same reduction result and barrier-safe uniform decision. If accepted, leave global backing data unchanged and omit local comparisons/stores; if refused, exact existing sorting. Nonfinite explicitly refuses: adjacent-only > test erroneously accepts [2,NaN,NaN,1], yet actual legal modeled source network swaps first/last IDs. Signed zero equality tested and preserves payload. No concurrent data mutation allowed between check and stage.

Nominal guard cost <=511 adjacent comparisons per full 512 group + finite checks and workgroup reduction. Model two extra uniform barriers to illustrate a low-overhead implementation (e.g. subgroup reduction then portable group vote; not a measured or assumed available implementation). A generic 9-level shared reduction could erase inner-stage advantage; atomics may contend. Real GPU subgroup sizes/barrier requirements must be handled explicitly. Guard only block and inner local passes; no global merge reordering or skipping on unstable data. Scope current view-depth use, no cross-dispatch changes or unsupported GPU code.

A standard stable radix sort is a strong alternative for arbitrary/random finite keys: 4 8-bit passes over 32-bit keys plus prefix/scatter, but extra global storage/bandwidth and native output tie behavior differ. We compare exact bitonic output with stable independently sorted key/index order: 55,172 differing payload positions across 48 tied-key cases. All distinct-key cases can use normal monotonic numeric order; no radix implementation or speed claimed here. Equal-depth source-over compositing of red and blue alpha .5 over black gives (.25,0,.5) vs (.5,0,.25) depending order. Preserve payload permutation for exact mode, not merely sorted key sequence.

## Reproduction

`node witness.js`; deterministic seeded original JS reproduces source comparator schedule for block/inner/global valid key ranges, plus independent stable numeric sort and arithmetic variance witness. 240 layouts: n=127,511,512,513,1024,2048,4093,8192; 10 distributions, three repeats. Half/partial groups handled by legal count only. 1,021,200 exact key+payload comparisons from block-only guard and both local guards: **zero differences** to unguarded network. Finite baseline outputs all nondecreasing. 24 nonfinite-control cases, contained groups with nonfinite refuse; no assumed correct NaN sort order. Four other explicit controls in JSON.

Each family 24 layouts, 2,002,437 unguarded network comparator calls:
| mode | omitted comparisons (both local guards) | net comparison proxy incl guard | local stage barrier proxy reduction (2 extra/group) |
|---|---:|---:|---:|
| sorted / flat | 91.49% | 81.37% | 89.09% |
| coherent small jitter | 33.47% | 23.35% | 26.55% |
| rare inversions | 34.16% | 24.04% | 27.27% |
| locally sorted shuffled runs | 63.89% | 53.76% | 60.00% |
| quantized random | 4.95% | -5.18% | -3.52% |
| random / reverse / two interleaved clusters | 0% | -10.12% | -8.73% |

All local stages omitted on sorted/flat inputs; global step unchanged. For coherent small jitter almost all inner groups sorted (294/300, only tiny initial block accepted); rare inversions 300/300 inner. Initial block-only guard loses ~2.54% comparison proxy in these examples, while sorted runs save54.78%. Modeled skipped local global store entries 203,100 for sorted/flat, 148,971 for coherent, 152,043 rare inversions, 80,247 shuffled runs. These are requested entries and network stages, not measured memory traffic or timing. Finite checks and actual guard reduction shader cost not included in net comparison proxy. Pure random and reverse distributions should avoid this extra work. No claim real games have modeled coherence.

## Handoff / disposition

* Profile actual view-depth particle sorting in target scenes (number of rendered particles, amount vs visible, GPU time and key order coherence at load and inner completion). No scope expansion beyond source flags. Enable only where source-like coherence established or explicit opt-in; no generic default. Instantaneous guard is safe but always costs work on refusal. A cheap per-emitter historic hit-rate selector is possible only with bounded overhead and no correctness assumption: selector chooses to attempt check, never skips unverified.
* Prioritize first/inner stages separately based on measured accepted group rates. At full510-adjacent-ish comparisons vs 11,520 block comparators or 2,304 inner, ideal comparison-only break-even ~4.4% or ~22.2% acceptance; barrier/subgroup and cache overhead change this. Benchmark source baseline, block-only and inner-only, both, with random/control and genuine coherent particles, finite/nonfinite controls and partial workgroups. Actual GPU renderer, exact key and index buffers plus composited frames including equal-depth alpha and trails. Wave/subgroup portability and barrier rules, device support. Validate legal groups and exact dispatch semantics independent of mathematical guard. No generic bound on actual frame gain.
* If target scene uses random order or no substantial view-depth sort, HOLD. Positive exact-integer singleton result is a source technique not a justified floating shortcut; direct monotonicity certificate is stronger and safer.
