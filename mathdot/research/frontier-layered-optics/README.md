# Order-aware translucent materials (CPU research prototype)

A two-flux Kubelka–Munk optical layer is described by positive absorption and scattering. Composition order matters: two materials with the same total absorption/scattering need not reflect the same amount from either face. A signed commutator moment h = sum over j>i of (s_j a_i - a_j s_i) retains some of that order. Compress the full stack to total A,S,h, then construct two *positive* synthetic layers with first-layer absorption A(1+h/(AS))/2 and scattering S(1-h/(AS))/2, and the complements behind. The bound |h|<=AS ensures positive coefficients. This matches first totals and second-order commutator; unlike raw truncated Magnus exponentiation it never creates negative coefficients. This is an original experimental approximation based on existing mathematics, not a new theorem.

Explicit authored routing (maximum 4 floats per channel plus a material tag): asymmetric offset/graded layers use the 3-float surrogate; symmetric sandwiches use a palindromic outer/inner/outer representation with four coefficients; arbitrary heterogeneous materials retain ordinary two-half compression. No automatic classifier is established. For symmetric h=0 stacks the 3-float moment is information-insufficient; a uniform slab and a sandwich can share A,S,h but have different responses. At fixed optical scale a precomputed response is cheaper.

Run `node benchmark.js`. Seed 517807: 700 independently generated synthetic profiles across 7 material families, 40 scale-varying frames each; oracle 96 positive layers composed using analytic two-flux formulas. Independent incremental first-order micro-layer plus repeated doubling converges to the analytic layer oracle (actual max discrepancy 3.56e-5 at 12 doublings, 1.69e-6 at 16, 1.43e-7 at 20; different seeded scales). Errors score front reflectance, back reflectance and transmittance, temporal residual changes, worst case and passivity. 28,000 frames / 27,300 transitions. All methods in final comparison passive; raw truncated Magnus rejected during discovery for nonpassive results.

| Mode | Floats/channel | RMS | Temporal RMS |
| --- | ---: | ---: | ---: |
| Homogeneous | 2 | .100751 | .009704 |
| Two halves | 4 | .075097 | .007304 |
| Optimized two-layer split | 4 | .065078 | .006318 |
| 3 halves | 6 | .043524 | .004210 |
| 4 halves | 8 | .034066 | .003242 |
| Three-moment positive surrogate | 3 | .064496 | .006280 |
| Authored hybrid | up to 4 | .037114 | .003655 |

Hybrid 50.6% lower RMS and 50.0% lower temporal RMS versus equally sized two-half; not better than best 8-float baseline. Worst per-component error .44592 vs .58122: not universally small. Worker warmed CPU JS estimates 1.375 us/query route vs 1.255 two-half, 2.285 four-half; route setup ~13.3us/profile vs13.2; timing not reproduced in this committed error script, not GPU. Test with actual material geometry and measured biological absorption/scatter properties, float32, GPU cost, spectral fit and artist review before implementing an opt-in shader. Not a full leaf/skin/fur BRDF, directional single scattering or physical experiment.

Primary related literature: [Kubelka–Munk inhomogeneous optics](https://doi.org/10.1364/josaa.21.001942); [stacked-leaf experiments](https://opg.optica.org/josa/abstract.cfm?uri=josa-58-8-1023); [Magnus expansion](https://doi.org/10.1016/j.physrep.2008.11.001). No source engine changes.
