# Variable-mass aggregate diffusion, interval guard and strong PCG controls

**Research only, HOLD.** Parent: 2d19cc1ad9dba91e749861890afaf864251eeff7. No engine defaults, core, or renderer changes. Hosted JavaScript Float64 run; no user hardware. Run `node witness.mjs` (no dependencies).

## Connection and theorem (exact real arithmetic)

Combines root's S5 repeated diffusion residual certificate with existing MathdotLocalDiffusion operator and native max-norm residual audit (modules/mathdot/mathdot_local_diffusion_math.h at parent, lines 101–120, 137–175, 185–265). Native API accepts an arbitrary RHS b, not automatically a previous concentration. For diffusion steps take b=Mx_prev with positive masses m_i. Let A=M+τL, L symmetric nonnegative weighted graph Laplacian, τ≥0. A is a strictly diagonally dominant M-matrix; at a maximum absolute component of e, |(Ae)_i|≥m_i||e||∞. Thus ||e||∞≤max_i|r_i|/m_i. Moreover A^-1 M is max-norm nonexpansive, so per-step errors accumulate additively.

For an authored fixed partition a(i), define group mass M_a=Σ_i m_i, group concentration bar_a=Σ_i b_i/M_a, cross-group rate q_ij (here group-indexed q_ib)=Σ_{j in b}w_ij/m_i, and group-average rate Q_ab=Σ_{i in a}m_i q_ib/M_a. Gap bounds l_ab≤q_ib−Q_ab≤h_ab are computed once from the actual topology/masses. For coarse candidate y, normalized coarse defect d_a=bar_a−y_a−τΣ_b Q_ab(y_a−y_b). Define per-group forcing deviations v_i=b_i/m_i−bar_a, with range [vmin_a,vmax_a]. Then the exact fine normalized residual for candidate P y equals

r_i/m_i = v_i + d_a − τ Σ_b (q_ib−Q_ab)(y_a−y_b).

Interval arithmetic over cross-group gaps, including signs of coarse differences, encloses every row. The max absolute endpoint certifies the fine max norm. This requires no global Gram matrix; after topology preprocessing, only coarse adjacency and O(n) RHS deviation scans. If the input is already represented groupwise, the deviation term is identically zero, allowing a fully coarse step. This is a specialist guard for authored approximately lumpable diffusion; not a general reduced solver. Constant fields are a degenerate control (ordinary constant detection can skip work too).

## Numerical experiment

7 deterministic graph families × 4 seeds × 4 forcing types × 10 successive steps: 1120 cases, 430 accepted, zero observed interval/trajectory violations. Each step matches fixed tolerance 1e-4 (global 1e-3 over 10 steps). Fine reference is previous-state initialized Jacobi-PCG at 1e-11 true residual target, not exact arithmetic; tolerance for observed violation 1e-10 residual and 1e-8 accumulated trajectory. Direct baseline is previous-state initialized Jacobi-PCG at 9.8e-5, stronger than the native zero start. Warm comparator initializes from coarse candidate instead and charges the coarse calculation. The point/rough inputs deliberately violate groupwise representation; moderate and strong perturbations violate rate similarity. Dense synthetic rank-one cross-block controls and sparse paired controls are not actual game/mesh topologies. No timing claim or actual native solver run.

Maximum accumulated error observed 0.00012132627399638433; maximum accumulated observed residual bound 0.0007721354347256466. Model work counts vertex/edge visits per fine operator, dense coarse entries per coarse operator, coarse interval/RHS passes, and once-per-10-step topology setup (see code; does NOT count all individual vector arithmetic, allocations, or language overhead; sparse coarse estimate also emitted separately). Work ratios <1 are lower. Guard failures fall back to previous-state PCG. The last audit is charged to each PCG. No actual edge sweep is needed by the ideal guard, but the experiment independently measures one to check its bound, excluded from candidate work. Production will need conservative floating rounding intervals (native fine audit already has outward allowance; this coarse guard does not yet). Allowance/range/staleness safety must be established before using it to replace any native audit.

| family/input | accepted | fine audit alone accepts (of 40) | guard+fallback / direct | coarse warm PCG / direct |
|---|---:|---:|---:|---:|
| exact/smooth | 40/40 | 40 | 0.064 | 0.256 |
| exact/rough | 0/40 | 0 | 1.064 | 0.858 |
| exact/point | 0/40 | 0 | 1.085 | 0.968 |
| weak/smooth | 40/40 | 40 | 0.066 | 0.263 |
| weak/rough | 0/40 | 0 | 1.066 | 0.854 |
| weak/point | 1/40 | 1 | 1.076 | 1.005 |
| moderate/smooth | 0/40 | 0 | 1.066 | 0.623 |
| moderate/rough | 0/40 | 0 | 1.065 | 0.838 |
| moderate/point | 1/40 | 1 | 1.077 | 0.995 |
| strong/smooth | 0/40 | 0 | 1.064 | 0.877 |
| strong/rough | 0/40 | 0 | 1.064 | 0.906 |
| strong/point | 0/40 | 0 | 1.087 | 0.956 |
| sparse/smooth | 0/40 | 0 | 1.335 | 1.363 |
| sparse/rough | 0/40 | 0 | 1.333 | 1.352 |
| sparse/point | 0/40 | 0 | 1.464 | 1.635 |
| paired_exact/smooth | 40/40 | 40 | 0.356 | 0.538 |
| paired_exact/rough | 0/40 | 0 | 1.355 | 1.289 |
| paired_exact/point | 0/40 | 0 | 1.474 | 1.635 |
| paired_weak/smooth | 28/40 | 34 | 0.671 | 0.519 |
| paired_weak/rough | 0/40 | 0 | 1.335 | 1.237 |
| paired_weak/point | 0/40 | 0 | 1.452 | 1.597 |

Sparse paired-exact smooth work ratio 0.356 including setup; paired-weak smooth 0.671, coarse-warm PCG 0.519: a stronger baseline beats the pure guard on weak but nonexact sparse graph. Irregular sparse smooth is slower (1.335) and never accepted. Dense rank-one cases give exaggerated wins and are not representative of meshes. Six paired-weak smooth cases that fine residual accepts are rejected by interval guard: useful cost/strictness tradeoff. Counter-controls support an explicit authored/group-rate metadata gate; do not add coarse setup just to rediscover it each solve. No automatic mesh partitioner implemented. Later compare with native local edit route, true block-Jacobi/AMG, native fine audit and actual mesh-derived volumes; if these beat the specialist path, retain as math note only. All topology/mass/tau changes invalidate cache; on unsupported/nonfinite, use native path. Counters use measured binary64 bounds, not real-arithmetic inflation; this is not a certified binary64 result. No code integration recommended.
