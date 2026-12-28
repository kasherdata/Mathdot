# Frontier rendering follow-up (CPU research, HOLD)

These are deterministic synthetic numerical experiments, not renderer integrations or GPU benchmarks. No default settings change.

## Sparse reciprocal scalar response

Run `node sparse-reflection.js`. The same 18 nonnegative symmetric substochastic graphs (192, 768, 2048 nodes; local rings, shortcuts, weakly coupled pairs; open or closed by construction), each with 33 q values up to 0.9999, are shared by all methods. For closed graphs the exact stationary pole is separated. Reference is tight residual-energy-bounded PCG; 18 independent pivoted dense solves at n=192 agree within 1.54e-12 relative. All 594 queries for each of six compared methods are within 1% of the reference, all reported PCG iterations met their residual stopping condition. Intervals are exact-arithmetic bounds, not formally rounded intervals. Approximate scalar operation counts include hierarchy setup and work at every multigrid level; timings are single JS runs and allocation/cache costs are not fully modeled.

At n=2048 closed local ring, bounded prefix + fallback = 106.00M modeled arithmetic, warm Jacobi PCG 44.43M, adjacent Galerkin multigrid PCG 15.22M, strongest-neighbor aggregation 15.00M. The latter has 0.442% maximum error. At n=2048 closed shortcuts, prefix wins (0.827M versus 7.23M heavy-edge MG); near-pairs prefix 1.55M versus 8.46M heavy-edge MG, 24.13M adjacent. Convex interpolation table usually loses on this fixture. Strongest positive edge greedy coarsening removes dependence on adjacency ordering but is not permutation-invariant; a permutation stress test and stronger AMG baselines remain open. No general physical directional light transport established.

Recommendation: retain bounded prefix for easy cases, research selective multigrid fallback only after topology and equal-accuracy cost testing. Multishift Krylov and aggregation-based AMG are established techniques, not proposed as new mathematics. Primary references: Jegerlehner (1996) https://arxiv.org/abs/hep-lat/9612014 ; Frommer and Glässner (1998) https://doi.org/10.1137/S1064827596304563 ; Notay (2010) https://etna.ricam.oeaw.ac.at/volumes/2001-2010/vol37/abstract.php?pages=123-146 ; Napov/Notay https://doi.org/10.1002/nla.741 .

## Maximum-entropy angular glint moments

Run `node angular-glint.js` and `node angular-glint.js --held-out`. Store four complex circular moments (eight floats) of a normalized synthetic angular orientation distribution. Regularize with a uniform 1e-5 mixture. Fit AR(4) via complex Levinson; a Poisson/wrapped-Cauchy axial highlight becomes a rational function evaluated at rho exp(-i phi), normalized to peak 1. Compare direct discrete positive lobe summation, equal-storage histogram8, clipped Fourier4, Fejer4 and held-out nonlinearly fitted cluster4 (not mip-filterable). The initial 312,480 and held-out 186,000 comparisons reproduce the following scalar RMSE:

- Two-mode step at rho=.93: Fourier .074894 -> AR .00001104; crossing .8: .053704 -> .002457, temporal error .007379 -> .000675.
- Held-out rare crossing .88: .067957 -> .003888 versus cluster .001510; at .97 cluster also wins.
- Braids .88: .019859 -> .020409, temporal .004017 -> .006426; chirped .97 worsens, and five approximately equally spaced modes destroy information in the first four moments.

Stress checks: `node angular-glint-fp32-stress.js`, also `--input-only` and `--double`. Five independent families of 2,000 distributions each, 48 query angles/widths each, 480,000 queries per mode, rho up to .999, explicit Math.fround at each modeled scalar arithmetic operation vs rounded inputs only vs double. No fits rejected, nonfinite, or out-of-bounds values. Nonetheless worst absolute narrow-continuum error is .685 in FP32 vs .685 in FP64, two-mode worst .458 in both, mixed worst .620, proving the failure is mostly representation, not arithmetic. No GPU cost equivalence, no Marschner hair BSDF, no hair material implementation or visual evidence. Equal storage does not imply equal shader work. **HOLD** broad integration; only reconsider narrow authored distributions with error gating, physical lobe and real GPU comparison.

Initial metric order: hist8, clipped Fourier4, Fejer4, AR4 FP64 input, AR4 FP32 rounded input. Held-out order: hist8, clipped Fourier4, AR4 rounded input, cluster4. Stress uses a dynamic model fitted per footprint. All distributions and their ground truth are synthetic. Related primary sources: Burg (1975) https://sep.sites.stanford.edu/publications/theses/maximum-entropy-spectral-analysis-sep-6-1975 ; rational covariance extension https://epubs.siam.org/doi/10.1137/S0036144501392194 ; elliptical hair glints https://www.cs.cornell.edu/~pramook/papers/elliptical-hair.pdf ; position-normal distribution filtering https://doi.org/10.1145/2897824.2925915 .

This is independently written experimental code using established numerical mathematics; novelty of its graphics application is not established.
