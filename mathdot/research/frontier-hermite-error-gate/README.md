# Continuous Hermite curve reduction by acceleration energy

Research inspiration: Alpöge–Claude Lean formalization, [PackingAndSobolev.lean](https://github.com/lsernau/grh-lean/blob/main/grh/src/Lib/General/Analysis/PackingAndSobolev.lean), New.sobolev_trace and New.sobolev_trace_cube bound point values with derivatives. Below is an independent classical Green-function analysis, not a result imported from the number-theory proof.

For a C1 vector-valued piecewise cubic Hermite f over span h, subtract the endpoint chord to obtain zero boundary error. The Dirichlet Green kernel has nonnegative magnitude G_t(s)=s(h−t)/h for s<=t and t(h−s)/h otherwise. Integral G=t(h−t)/2 <= h²/8; integral G²=t²(h−t)²/(3h) <= h³/48. Triangle inequality and Cauchy–Schwarz give

    E∞ <= min(h² max||f''|| / 8, sqrt(h³ integral||f''||² / 48)).

For one cubic segment acceleration is affine with endpoints a,b; the energy is exactly h*(||a+b||²/4+||a−b||²/12). A segment tree holds nonnegative energy sums and acceleration maxima. When the guarded bound increases monotonically as endpoint extends, binary-search longest admissible span. Preserve the original cubic segment whenever even its chord fails tolerance; exact-original fallback is essential. No claim of rotational, skeletal or hierarchy/world-space error control.

Run: `node run.cjs > results.json`. 400 synthetic nonuniform Hermite clips, 180 source segments each, four motion families, three tolerances, five modes. Root independently reran full fixture, 6,000 random span checks, 188,610 guarded accepted spans checked against dense independent cubic samples; no observed violations at 1e-10, max observed rounding excess 1.736e-16. Conventional sample8 missed 48 tolerance violations (max 1.00556×); endpoints-only can miss unit excursion with equal endpoints and opposing velocities.

| Selector | Retained intervals | Exact original fallback |
|---|---:|---:|
| Global sup acceleration | 103413 | 45331 |
| Local sup acceleration | 60362 | 16283 |
| Local energy only | 59767 | 16501 |
| Hybrid min(local sup,energy) | 58904 | 15721 |
| Sampled 8 (unsafe) | 54911 | 14524 |

Hybrid retains 43.0% fewer intervals vs global and 2.42% fewer vs local sup, 11.5% fewer for localized bursts at tolerance .02. Sampled method scanned 6,723,788 original segments; hybrid 315,289 tree queries are not directly comparable in time. Interval count is a proxy only, not serialized byte savings or real performance. Affine clips reduce to one span each.

**HOLD offline prototype.** The mathematics is real-arithmetic; need outward-rounded accumulators/slack, ensure actual importer stores true C1 Hermite data, compare true native evaluator and serialization, no extrapolation across discontinuities, preserve mixed original/linear interpolation. No runtime or default change yet.
