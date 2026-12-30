# GL_n proof-technique transfer: finite nearest-shadow texel pushforward

**Research only, specialist HOLD pending GPU validation.** Mathdot base ac0e24adbae937785a19ff09f02256884a2acc6b (source read only); independent from approximate cumulative PCF budget and native zero-contribution gates. No user PC, main/shared file or engine edits. Run `node witness.mjs`. Actual GPU timing not measured.

## Public GL_n source reviewed as text only

The anonymous GL_n corpus pinned commit [9924a353b78b2920c20fdf585ae0e302d6206451](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451) advertises major Langlands/Riemann/etc results in README. No endorsement of theorem status, no Lean execution or dependency/build/axiom verification.

- [GaussianModel/SteinbergForms/Canonical/Atoms/Tubes/Bernstein.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergForms/Canonical/Atoms/Tubes/Bernstein.lean), blob fc210dd8530c38e11ef337d7b75f33d0d4e20172, lines 101–140 and 173–203. Read actual proof body: defines finite smear average, uses lower bound of finite expectation, chooses index via high sum of two smears, obtains a finite sample permutation π for nearby transformed points, and rewrites expectation by `Fintype.expect_equiv` at lines200–202. This pairs samples before applying pointwise near-bound rather than requiring fixed index identity.
- [GaussianModel/SteinbergForms/Canonical/Atoms/Tubes/IntegratedBernstein.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergForms/Canonical/Atoms/Tubes/IntegratedBernstein.lean), blob bb3ddec015800dc6b78e5c51c566aa0c4d197c5a, lines20–26 and183. Actual `mean_comm` proof rewrites a finite-selector empirical mean as sum over preimage probabilities and uses linearity of Weight map_sum/const_mul. Both files have no local literal sorry token in fetched text, but imported assumptions/proofs and corpus-wide sorry placeholders unverified. The transfer is this elementary finite pushforward/smearing technique, not application of p-adic Bernstein or claimed grand theorem. Similar finite regrouping is standard mathematics.

## Native nearest PCF discovery and exact transfer

`servers/rendering/renderer_rd/forward_clustered/render_forward_clustered.cpp:5504–5511` currently sets shadow sampler min/mag **NEAREST**, compare GREATER. The bilinear intuition is wrong for actual source. `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl:314–414` samples a fixed equal-weight Vogel kernel with pixel/TAA rotation, same compare depth per light; spot PCF around884, omni PCF around630 has different projected-chart flip and atlas mapping. Directional PCF caller `forward_clustered/scene_forward_clustered.glsl:2607–2660` shrinks radius by split distance ratio only when blend_splits false; with blend_splits true radius factor becomes1; actual layer/radius/camera/chart prevalence must be measured. `renderer_scene_render_rd.cpp:47–58,1190–1218,1240–1265` generates Vogel points with angle2.4, radius sqrt(i+.5)/sqrt(K); local quality soft low K4/R2, medium K8/R2, high K16/R3, ultra K32/R4. Directional settings separately specified; exponent/radius/light-specific scale varies, not universal.

For K original nearest taps with same fixed compare depth, valid native texel ID map b(i), comparison f(b)∈{0,1}. Exact pushforward identity:
`sum_i f(b(i)) / K = sum_{texel z} count{i:b(i)=z} f(z) / K`.
Under actual binary nearest comparison, integer sums K≤32 exactly representable in Float32; grouped multiply count×binary and sum yields same integer before native reciprocal and half conversion. No interpolation approximation. This only preserves actual native filter result, not physical shadow correctness; verified nearest comparison/range and same depth/atlas chart required. Degenerate K=0 native single center remains untouched.

Conservative support disk AABB with margin m: floor(center−radius−m) and floor(center+radius+m) same cell in both dimensions→one exact compare (choose original center or representative only if safe). Otherwise generic hash/dedup expensive, naive per-pixel subgroup divergence can eliminate gain. Better **radius-uniform fixed grid**: if r+m<.5 texel per axis, support spans at most 2×2 integer cells (four compares); if r+m<1, at most3×3 (nine). For anisotropic rx/ry combine caps independently (actual model isotropic). Use only if capacity<K. Determine integer counts per tap after actual original source float projection; if a tap is **ambiguous near integer coordinate** under device precision envelope, do not group it, sample original coordinate individually. Safe taps use grouped count; representative can be original safe coordinate in each cell or exact validated center. Fixed-cap loop plus ambiguous tap loop; empty grid slots may be skipped only if coherent/no cost or use no contribution. Optional subgroup-all valid one-cell route avoids mixed wave divergence but active mask, index/light order, backend subgroup capabilities require native audit. Radius-uniform gating by light and split avoids per-pixel where possible. Omni chart flip: only if entire original projected disk provably remains one chart and final scaled atlas texel guard holds; otherwise native function including flip. No grouping across cascade blend, shadow depth/bias changes, PCSS blocker/penumbra, different light/atlas layers, FSR or unsupported samplers.

## Counterchecks and work proxies

43,200 independent native-Vogel-coordinate queries, K=4/8/16/32, nine radii .06–4 texels, 1200 samples each. Explicit rounded f32 kernel and projection arithmetic approximation and texture size4096/3072; actual sampler hardware not tested; nearest floor model. Random hash binary depth pattern and varied compare depth intentionally harsh. Exact pushforward zero disagreement, bound AABB zero out-of-bounds. Hypothetical separate device rounding to nearest 1/256 texel before nearest ID makes naive grouping disagree in **100** queries: cannot assume ideal mathematical floor. A margin1/128 illustrative model admits 29753 fully safe queries, zero alternate-quantization disagreements. Hybrid grouping safe taps plus evaluating ambiguous originals individually exact across all43,200 in that model. Margin actual hardware spec/phase/fma/addressing precision unknown; calibrate/prove device bounds and fallback, do not extrapolate model margin. Integer-rounding/nearest tie convention, normalized-to-texel scale, clamp/border wrap, atlas padding, compare operation and texture residency/format must match native source.

| K | radius texels | unique texel fraction | fast one-cell fraction | any unsafe tap fraction | naive guarded-grid lane ratio |
|---:|---:|---:|---:|---:|---:|
| 16 | 0.06 | 0.076 | 0.748 | 0.218 | 0.269 |
| 16 | 0.125 | 0.089 | 0.564 | 0.324 | 0.374 |
| 16 | 0.25 | 0.121 | 0.223 | 0.380 | 0.455 |
| 16 | 0.4 | 0.167 | 0.026 | 0.385 | 0.506 |
| 16 | 0.6 | 0.226 | 0.000 | 0.400 | 0.582 |
| 16 | 1 | 0.366 | 0.000 | 0.395 | 0.745 |
| 16 | 2 | 0.826 | 0.000 | 0.406 | 1.000 |
| 16 | 3 | 0.999 | 0.000 | 0.373 | 1.000 |
| 16 | 4 | 1.000 | 0.000 | 0.389 | 1.000 |
| 32 | 0.06 | 0.038 | 0.757 | 0.216 | 0.241 |
| 32 | 0.125 | 0.046 | 0.552 | 0.396 | 0.416 |
| 32 | 0.25 | 0.063 | 0.242 | 0.530 | 0.554 |
| 32 | 0.4 | 0.088 | 0.027 | 0.621 | 0.656 |
| 32 | 0.6 | 0.122 | 0.000 | 0.654 | 0.706 |
| 32 | 1 | 0.207 | 0.000 | 0.637 | 0.747 |
| 32 | 2 | 0.505 | 0.000 | 0.627 | 1.000 |
| 32 | 3 | 0.867 | 0.000 | 0.655 | 1.000 |
| 32 | 4 | 0.996 | 0.000 | 0.629 | 1.000 |

Five synthetic projected shadow raster sequences 64×40×6 each; moving phase and Vogel rotation, directional unblended split shrink factors [1,.43,.16,.06] (plausible **not measured**), blended no shrink, integer-aligned far phase positive control, nominal spot, constrained tiny omni with disk-edge refusal. 15,360 pixels per scenario. Compare against direct native-nearest all K, fixed4/fixed8 Vogel kernels at same radius and source lower quality R2 (in JSON), exact grouping. **No visually rendered scene or native GPU timing**; artificial hash depth tests preserve exact relation but not real shadow distributions. Lane ratios relative K; wave proxy 8×4 screen group (32 lanes), wave-max counts only slowest branch, wave-branch more pessimistic sums per divergent path maximal sample count. Does not account area cache, actual GPU tex fetch latency, ALU counter/loop/branch cost, occupancy, dynamic indexing/SSA, wave64, depth/geometry subgroup, actual shader sample order and mixed lights. Grouped safe+ambiguous model exact branch sums; subgroup-all fast one-cell chosen only when whole wave qualifies; lane column counts fixed grid even in that special case, conservative. Do not infer frame gains.

| scenario | K | unique proxy | naive lane | naive wave-branch | uniform grid lane | uniform grid wave-branch | fixed4 / fixed8 shadow RMSE |
|---|---:|---:|---:|---:|---:|---:|---:|
| directional_unblended | 16 | 0.446 | 0.729 | 1.328 | 0.641 | 0.702 | 0.0541 / 0.0324 |
| directional_blended | 16 | 0.999 | 1.000 | 1.000 | 1.000 | 1.000 | 0.0816 / 0.0492 |
| aligned_far | 16 | 0.063 | 0.063 | 0.063 | 0.250 | 0.063 | 0.0000 / 0.0000 |
| spot_nominal | 32 | 0.996 | 1.000 | 1.000 | 1.000 | 1.000 | 0.0877 / 0.0511 |
| omni_disk_guard | 16 | 0.141 | 0.536 | 1.408 | 0.355 | 0.581 | 0.0286 / 0.0151 |

Naive per-pixel conditional shadow grouping **regresses** wave-branch proxy in mixed phase: 1.33× directional and1.41× omni, despite lane savings. Radius-uniform fixed grid + separately sample ambiguous taps improves modeled wave-branch to .70 directional split and .58 constrained omni; fully aligned tiny directional positive control .0625 (all waves qualify); ordinary radius3/4 effectively no collisions, correctly refuse. Native lower-quality filters reduce sample counts but change filter output; grouped route preserves all K shadow outputs exactly on eligible branch. Most interesting actual path far-directional no-blend only if telemetry finds radius<1 and significant PCF-pass time. Grid count ALU and dynamic branching may still erase GPU gains; profile. If a device cannot certify safe nearest IDs, original all-tap fallback.

## Secondary bilinear math (NOT current native sampler)

For hypothetical future linear-comparison filter with all taps inside one verified bilinear cell, f(u,v)=a+bu+cv+duv, |d|≤2 for four corners in [0,1]. Average depends on μu, μv, E[uv]; at mean error≤2|cov(u,v)|. Exact two interior samples use x0=min u, x1=max u, p=(μu−x0)/(x1−x0), y0=μv−Cov/(x1−μu), y1=μv+Cov/(μu−x0). Conditional y values are positive weighted means, stay within original y bounds (if denominator0 choose one); reproduces expected u,v,uv. 10k F64 witness max error 4.996003610813204e-16, zero covariance bound violations; hypothetical nearest1/256 coordinate rounding model max 0.002028717631285315, bounded by1/256 from separate axis Lipschitz. Four compare corner fetches and aggregate quantized barycentric weights another robust control if device certifies phase precision. Native NEAREST invalidates bilinear scheme, do not introduce simply for this result.

## Claude handoff

Research actionable only after actual profiler confirms high-quality PCF (not PCSS) is meaningful GPU cost and far unblended or small kernels common. Instrument radius distribution, split blend, actual comparison output, device shader ISA and wave occupancy (Vulkan/D3D12), verify bitwise filter parity in guarded eligible cells plus adversarial phase and moving camera, atlas boundaries/cascade split/omni flip, high frequency shadow masks. Compare actual K4/K8 quality settings at equal total GPU frame/time and true visual quality. Use radius-uniform fixed-grid path to avoid divergence, preserve native all-tap fallback and existing exact-zero gate. No global speed claim. If source runtime shows nominal large kernels dominate, don't implement.
