# Family125: exact small-budget metric medoid selection by certified proxy groups

Source: [Single-Exponential Recovery and Bounded-Price Strictness for Metric k-Median](https://github.com/openai/math/blob/main/preprints/Single-Exponential-Recovery-and-Bounded-Price-Strictness-for-Metric-k-Median-September-24-2026/paper.pdf) PDF blob `91f0e0cbd049fa5abfc88e6c86e761e411c7d702`. Read actual p.2 §1.1, Theorem1.1 introductory statement via PDF text streams; [Lean scope](https://github.com/openai/math/blob/main/lean/docs/125.md) describes exact-budget recovery from an anchor with sufficiently low proxy-assignment error and few missing distinct proxies. The paper assumes finite positive integral distances with polynomially bounded diameter in its refined recovery, and not merely arbitrary learned similarity. Its family also contains a separate general rational-metric approximation result. We do not implement either manuscript's randomized recovery, prove the approximation threshold, verify its formalization, or infer physical rendering properties from it.

## Proposed transfer (offline authoring, explicit metric only)

Select at most k existing representative assets/samples from explicit allowed facilities, e.g. reusable material prototypes, texture exemplar vectors, or light-probe candidate locations with a declared L1 metric and nonnegative importance weights. The tool minimizes total weighted nearest representative distance in that metric; the metric is not automatically a physical radiance error bound. This small exact solver enumerates facility subsets, using groups of clients with cheap certified bounds to avoid evaluating expensive full-client costs for every subset.

Let g be a group, r_g an actual representative client, W_g=sum weights, E_g=sum w_i d(x_i,r_g). For any nonempty facility subset S, triangle inequality implies |d(x_i,S)-d(r_g,S)|≤d(x_i,r_g). Thus its exact group cost C_g(S) lies between max(0,W_g d(r_g,S)-E_g) and W_g d(r_g,S)+E_g. Sum these lower and upper bounds across groups. Choose a promising subset using smallest upper bound, evaluate its true cost, then visit subsets sorted by lower bound, while lower bound <= incumbent. Exact best and deterministic lexicographic ties are preserved. A proxy-only minimum need not be the true minimum; verify rather than blindly adopting it. This follows elementary triangle inequality, inspired by the source's anchor/proxy concept, not a novel theorem or polynomial-time general k-median claim.

Fixed 16-unit grid groups, first point representative, fallback to ordinary exact enumeration if group count >n/4. This gate is heuristic work control, not a mathematical speed guarantee. Distances use exact integer L1 coordinates; nonnegative integer sample weights. Squared Euclidean distance is not admissible: x=0, r=1, facility=3 yields cost discrepancy 9−4=5 > d(x,r)=1 under squared distance. Nonmetric learned similarity, capacity/one-to-one assignment, arbitrary shader loss, or negative weights invalidate the proof. For real floating distances, use outward-certified interval costs and explicit tie handling before trusting a bound.

## CPU synthetic witness

Run `node test.mjs`. 48 deterministic cases with 384 weighted clients, 15 candidate facilities, k=4 (1365 subsets); baseline full exact enumeration with greedy incumbent and early partial-cost abort; candidate always exact; hybrid counts the proxy build and routes dense groups back to baseline. Every result and lexicographic subset matched. Independent 4D heldout 64 cases ×56 subsets verified all 3584 lower/upper bounds directly, zero violations. Aggregate table (distance-table lookup counts, not time; 8 cases per family):

| Family | Baseline | Candidate | Hybrid | Relative hybrid |
|---|---:|---:|---:|---:|
| Tight | 5636196 | 1071084 | 1071084 | 19.0% |
| Medium | 7545524 | 2366444 | 2366444 | 31.4% |
| Wide | 11746092 | 10536724 | 11746092 | 100% |
| Uniform | 14091936 | 15904388 | 14091936 | 100% |
| Outlier | 7939088 | 2967952 | 2967952 | 37.4% |
| Line | 11775624 | 6228848 | 6228848 | 52.9% |

Distance table construction and group distances tracked separately in results.json; candidate tight 50142 vs baseline 46080, hybrid refused dense 49152 vs 46080. Grid hashing, sort costs, memory and JS execution overhead not measured. Candidate sorts 1365 bounds per case, retains explicit subsets. Standalone diagnostic proxy-only cost calculation intentionally excluded from operational counts. Proxy-only was suboptimal in 19/48 cases, worst cost +4.445%; bound-gated verification avoids those errors. Uniform ungated was 13% more lookup work; density guard refused all 8 uniform and 8 wide cases. No engine, user assets, actual renderer, runtime or GPU testing. HOLD general integration; potential offline tool for a small fixed facility budget if benchmark against actual representative selection and tuned modern algorithms supports it. Never silently replace engine probe interpolation or palette semantics.
