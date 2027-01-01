# $\mathrm{GL}_2$ Ramanujan–Petersson Spectral Geometry Witness (`ramanujan-lps-so3q`)

Standalone, zero-conflict C++17 reference header and benchmark witness evaluating two discrete constructions from $\mathrm{GL}_2$ Ramanujan–Petersson spectral theory for game-engine graph topology and cross-platform deterministic 3D rotations:

1. **Projective-line Lubotzky–Phillips–Sarnak (LPS) Ramanujan Schreier multigraphs $Y^{p, q}$ on $\mathbb{P}^1(\mathbb{F}_q)$:** `N = q + 1` vertices, fixed degree `p + 1`, seed-free $O(1)$ Möbius neighbor evaluation, zero cut-edge bridges, and certified two-sided spectral expansion $|\lambda_i| \le 2\sqrt{p}$ for all $i \ge 2$, compared against 2D periodic grids, 6-regular circulant ring-chords, and seeded random 6-regular multigraphs.
2. **Exact rational Lipschitz-quaternion 3D rotations $R(\alpha) \in SO(3, \mathbb{Q})$ and non-backtracking Hecke trees:** pure integer arithmetic (`0` floats, `0` `libm` calls, exact 128-bit verified $M^T M = d^2 I_3$ and $\det M = d^3$), compared honestly at equal sample counts $N \in \{30, 150, 750\}$ against Marc Alexa's (2022) continuous Super-Fibonacci $SO(3)$ spiral on `ZH3` / `SH9` ($\ell \le 2$) / `SH25` ($\ell \le 4$) spherical harmonic quadrature RMSE and minimum pairwise $SO(3)$ geodesic angle.

This directory touches no shared engine source, registration tables, shaders, or defaults. All findings below are standalone CPU C++17 measurements, not physical-GPU or shipping-game claims.

---

## Evidence & Decision Summary

| Workload / Capability | Verdict | Measured Evidence & Boundary |
|---|---|---|
| **Seed-free zero-bridge $(p+1)$-regular topological expanders $Y^{p, q}$** (dungeon / sector macro-connectivity, peer gossip overlays, multi-route networks without choke bridges) | **ADOPT candidate** (opt-in helper) | `100/100` graphs across $p \in \{5, 13, 17, 29, 37\}$ and primes $q \equiv 1 \pmod 4, q \le 197, q \ne p$ verified $(p+1)$-regular, symmetric, `1` component, `0` bridges, and $\max_{i \ge 2} |\lambda_i| \le 2\sqrt{p}$ (worst ratio `0.995794`). At $N = 198$ ($d = 6$), lazy gossip reaches $L^2 \le 10^{-3}$ in **`36` steps** vs `304` on an $11 \times 18$ 2D torus (`8.4x` faster) and `3,925` on a 6-regular ring-chord (`109x` faster). Matches seeded random 6-regular mixing (`38` steps) without a PRNG seed or retry pass. Restricted to vertex counts $N = q + 1$ with prime $q \equiv 1 \pmod 4, q \ne p$. |
| **Exact rational `SO(3, Q)` 3D rotations & non-backtracking Markov probe transitions** (cross-ISA lockstep simulation, drift-free rational frame composition, progressive Hecke probe walks) | **ADOPT candidate** (opt-in specialist) | `937` reduced rotations ($p = 5$, shells $L = 0..4$) and `197` reduced rotations ($p = 13$, shells $L = 0..2$) pass exact integer $M^T M = d^2 I_3$, $\det M = d^3$, GCD irreducibility (`denom == p^L`), pairwise distinctness, and exact quaternion homomorphism $R(q_1 q_2) = R(q_1) R(q_2)$ with `0` floating-point instructions. Empirical Hecke operator norms on $\ell = 1..4$ spherical harmonics satisfy $\|T_{p, \ell}\| \le \frac{2\sqrt{p}}{p+1}$ (`<= 0.5733 < 0.7454` for $p=5$; `<= 0.4454 < 0.5151` for $p=13$). Denominator grows as $p^L$, so long chains require bounded word depth (`L <= 16` in `int64_t`) or re-anchoring. |
| **Static arbitrary-$N$ floating-point $SO(3)$ minimum-spacing & low-degree SH quadrature** | **HOLD — KEEP SUPER-FIBONACCI** | Alexa's (2022) Super-Fibonacci spiral accepts any integer $N \ge 1$ and decisively outperforms algebraic Hecke tree shells on `SH9` ($\ell \le 2$) quadrature at all tested sizes (`2.9x` lower RMSE at $N=30$, `7.2x` at $N=150$, `32.8x` at $N=750$) and on both `SH25` ($\ell \le 4$, `18.5x` lower RMSE at $N=750$) and minimum pairwise $SO(3)$ geodesic spacing at $N \ge 150$ (`31.65 deg` vs `29.07 deg` at $N=150$; `19.28 deg` vs `12.97 deg` at $N=750$). Do not replace Super-Fibonacci for static floating-point $SO(3)$ sampling. |

---

## Verified Primary Sources

1. Alexander Lubotzky, Ralph Phillips, and Peter Sarnak, *"Ramanujan graphs"*, **Combinatorica** 8(3), 261–277 (1988). DOI: [10.1007/BF02126799](https://doi.org/10.1007/BF02126799)
2. Alexander Lubotzky, Ralph Phillips, and Peter Sarnak, *"Hecke operators and distributing points on the sphere. I"*, **Communications on Pure and Applied Mathematics** 39(S1), S149–S186 (1986). DOI: [10.1002/cpa.3160390710](https://doi.org/10.1002/cpa.3160390710)
3. Ori Parzanchevski and Peter Sarnak, *"Super-Golden-Gates for $PU(2)$"*, **Advances in Mathematics** 327, 869–901 (2018). DOI: [10.1016/j.aim.2017.06.022](https://doi.org/10.1016/j.aim.2017.06.022)
4. Marc Alexa, *"Super-Fibonacci Spirals: Fast, Low-Discrepancy Sampling of $SO(3)$"*, **IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)**, 8281–8290 (2022). DOI: [10.1109/CVPR52688.2022.00811](https://doi.org/10.1109/CVPR52688.2022.00811)

---

## Files

- `ramanujan_lps_so3q.h` — Pure-integer C++17 header (`0` floats, `0` `<cmath>` dependencies): Jacobi–Lipschitz generator solver $S_p$, homogeneous projective-line $\mathbb{P}^1(\mathbb{F}_q)$ Schreier multigraph builder $Y^{p, q}$ with fail-closed validation, `RationalRotation3` exact `SO(3, Q)` arithmetic (`__int128` GCD-reduced composition, overflow-safe `is_exact_so3()`, nearest-integer Euclidean vector rounding `rotate_i64_nearest`), and non-backtracking Hecke shell generator.
- `oracle_and_bench.cpp` — Self-contained C++17 verification & benchmark suite (no `<cassert>`, keeping all 19,023 assertions and all 10 negative mutation controls live under `-DNDEBUG`).
- `results.json` — Structured output emitted identically across `-O2`, `-O2 -DNDEBUG`, and `-O1 -g -fsanitize=address,undefined`.

---

## Key Quantitative Results (`results.json`)

### 1. Projective-Line LPS $Y^{5, q}$ Lazy-Gossip $L^2$ Mixing vs Baselines

Lazy walk operator $P_{\text{lazy}} = \frac{1}{2} I + \frac{1}{2d} A$, tracking worst starting-vertex $L^2$ distance to uniform $\max_{v_0} \|P_{\text{lazy}}^t e_{v_0} - \frac{1}{N}\mathbf{1}\|_2$:

| $N = q + 1$ | Topology Family | Degree $d$ | Bridges | $\max_{i \ge 2} |\lambda_i|$ | Walk Radius $\rho = |\lambda_2|/d$ | Step-16 $L^2$ Error | Steps to $L^2 \le 10^{-3}$ |
|---:|---|---:|---:|---:|---:|---:|---:|
| **42** | **LPS $Y^{5, 41}$** (seed-free) | 6 | 0 | `4.1563` ($\le 4.4721$) | `0.6927` | `0.02033` | **31** |
| 42 | 2D Torus ($6 \times 7$) | 4 | 0 | `3.8019` | `0.9505` | `0.05208` | 55 |
| 42 | 6-Regular Ring-Chord ($\pm 1, \pm 2, \pm 3$) | 6 | 0 | `5.6907` | `0.9485` | `0.14955` | 207 |
| 42 | Seeded Random 6-Regular (5-seed mean) | 6 | 0 | `4.3962` | `0.7327` | `0.02592` | 36 |
| **110** | **LPS $Y^{5, 109}$** (seed-free) | 6 | 0 | `4.2192` ($\le 4.4721$) | `0.7032` | `0.02431` | **35** |
| 110 | 2D Torus ($10 \times 11$) | 4 | 0 | `3.9190` | `0.9797` | `0.10457` | 123 |
| 110 | 6-Regular Ring-Chord ($\pm 1, \pm 2, \pm 3$) | 6 | 0 | `5.9544` | `0.9924` | `0.19257` | 1,289 |
| 110 | Seeded Random 6-Regular (5-seed mean) | 6 | 0 | `4.4188` | `0.7365` | `0.02421` | 37 |
| **150** | **LPS $Y^{5, 149}$** (seed-free) | 6 | 0 | `4.3416` ($\le 4.4721$) | `0.7236` | `0.03633` | **40** |
| 150 | 2D Torus ($10 \times 15$) | 4 | 0 | `3.9563` | `0.9891` | `0.11546` | 218 |
| 150 | 6-Regular Ring-Chord ($\pm 1, \pm 2, \pm 3$) | 6 | 0 | `5.9755` | `0.9959` | `0.19876` | 2,320 |
| 150 | Seeded Random 6-Regular (5-seed mean) | 6 | 0 | `4.4228` | `0.7371` | `0.02496` | 37 |
| **198** | **LPS $Y^{5, 197}$** (seed-free) | 6 | 0 | `4.3224` ($\le 4.4721$) | `0.7204` | `0.02810` | **36** |
| 198 | 2D Torus ($11 \times 18$) | 4 | 0 | `3.9190` | `0.9797` | `0.12199` | 304 |
| 198 | 6-Regular Ring-Chord ($\pm 1, \pm 2, \pm 3$) | 6 | 0 | `5.9859` | `0.9977` | `0.20279` | 3,925 |
| 198 | Seeded Random 6-Regular (5-seed mean) | 6 | 0 | `4.3929` | `0.7321` | `0.02694` | 38 |

### 2. Hecke Operator Spectral Norms on Real Spherical Harmonics ($\ell = 1..4$)

Verified via 272-node Golub–Welsch Gauss–Legendre $\times$ Fourier quadrature (`SH25` $25 \times 25$ Gram residual $4.44 \times 10^{-15}$):

| Prime $p$ | Degree $p + 1$ | $\|T_{p, 1}\|$ | $\|T_{p, 2}\|$ | $\|T_{p, 3}\|$ | $\|T_{p, 4}\|$ | Ramanujan Bound $\frac{2\sqrt{p}}{p + 1}$ |
|---:|---:|---:|---:|---:|---:|---:|
| **5** | 6 | `0.06666667` ($1/15$) | `0.49333333` ($37/75$) | `0.57333333` ($43/75$) | `0.55306667` | **`0.74535599`** |
| **13** | 14 | `0.12087912` ($11/91$) | `0.20202874` | `0.35041290` | `0.44539757` | **`0.51507875`** |

### 3. Equal-$N$ $SO(3)$ Comparison: LPS $p = 5$ Hecke Shells vs Alexa (2022) Super-Fibonacci

| $N$ | Method | Exact Rational (`0` Float) | Min Pairwise $SO(3)$ Angle | Mean Nearest $SO(3)$ Angle | `ZH3` ($\ell \le 2, m=0$) RMSE | `SH9` ($\ell \le 2$) RMSE | `SH25` ($\ell \le 4$) RMSE |
|---:|---|---:|---:|---:|---:|---:|---:|
| 30 | LPS Hecke $p=5$ ($L=2$, `denom=25`) | **Yes** | **46.148 deg** | 53.133 deg | 0.115287 | 0.126079 | **0.151370** |
| 30 | Super-Fibonacci (Alexa 2022) | No (`double`) | 43.602 deg | **59.216 deg** | **0.029369** | **0.043100** | 0.163184 |
| 150 | LPS Hecke $p=5$ ($L=3$, `denom=125`) | **Yes** | 29.067 deg | 33.118 deg | 0.055244 | 0.052705 | 0.052951 |
| 150 | Super-Fibonacci (Alexa 2022) | No (`double`) | **31.645 deg** | **36.382 deg** | **0.006242** | **0.007354** | **0.013044** |
| 750 | LPS Hecke $p=5$ ($L=4$, `denom=625`) | **Yes** | 12.971 deg | 17.695 deg | 0.027519 | 0.036273 | 0.032304 |
| 750 | Super-Fibonacci (Alexa 2022) | No (`double`) | **19.277 deg** | **24.903 deg** | **0.001052** | **0.001104** | **0.001749** |

*(Note the depth-$L=2$ crossover at $N=30$: octahedral symmetry of $S_5$ gives the 30-element Hecke shell a slight edge in minimum angle `46.15 deg` vs `43.60 deg`, before quasi-Monte Carlo Super-Fibonacci pulls decisively ahead on both minimum spacing and harmonic quadrature at $N = 150$ and $N = 750$.)*

### 4. Live `-DNDEBUG` Negative Mutation Controls (`10/10` Caught)

1. `missing_conjugate_symmetry` — Asymmetric dart perturbation rejected by $A = A^T$ audit.
2. `p_equals_q_singularity` — Singular $p = q = 5$ ($\det \phi_5(\alpha) \equiv 0 \pmod 5$) refused by builder and caught by `[0:0]` projective guard.
3. `infinity_pole_off_by_one` — Collapsing homogeneous pole `[1:0]` ($\infty$) onto vertex `0` caught by degree/symmetry/component audit.
4. `self_loop_plus2_degree_bug` — Misweighting undirected self-loops by `+1` instead of `+2` on $Y^{13, 5}$ caught by 14-regularity audit.
5. `backtracking_identity_collapse` — Disabling non-backtracking filter `g_next != inv(g_prev)` at $L = 2$ collapses `6/36` words to `denom = 1` identity.
6. `non_homomorphic_matrix_sign_flip` — Off-diagonal sign flip, $\det = -d^3$ improper reflection, and $q^{-1} v q$ anti-homomorphism transpose all caught.
7. `p_3mod4_acceptance_trap` — $p = 7 \equiv 3 \pmod 4$ refused and verified to yield `0` odd-$a_0$ / even-imaginary solutions (vs $p + 1 = 8$).
8. `non_ramanujan_ring_eigenvalue_escape` — 6-regular $N = 198$ ring-chord passes symmetry, regularity, connectivity, and 0-bridge checks, and is rejected solely by Cyclic-Jacobi spectral check ($\lambda_2 = 5.9859 > 2\sqrt{5} \approx 4.4721$).
9. `composite_1mod4_trap` — Composite $9 \equiv 1 \pmod 4$ (self-conjugate $(3,0,0,0)$ and mod-9 zero divisor) refused by generator solver, graph builder, and `mod_inv_i64`.
10. `single_bridge_regular_dumbbell_trap` — Connected symmetric 5-regular 14-node dumbbell graph passes regularity and connectivity and is caught solely by Tarjan's cut-edge bridge audit (`bridges == 1`).

---

## Reproduction

Tested on Linux x86_64 with `g++ (Debian 14.2.0-19) 14.2.0` across all three build modes (all exit `0`, zero warnings, zero sanitizer errors, byte-identical JSON):

```sh
# 1. Optimized build
g++ -std=c++17 -Wall -Wextra -Werror -O2 \
  mathdot/research/ramanujan-lps-so3q/oracle_and_bench.cpp \
  -o /tmp/ramanujan_oracle_o2
/tmp/ramanujan_oracle_o2 --json-out /tmp/results_o2.json

# 2. Release -DNDEBUG build (verifies zero reliance on assert())
g++ -std=c++17 -Wall -Wextra -Werror -O2 -DNDEBUG \
  mathdot/research/ramanujan-lps-so3q/oracle_and_bench.cpp \
  -o /tmp/ramanujan_oracle_ndebug
/tmp/ramanujan_oracle_ndebug --json-out /tmp/results_ndebug.json
diff -u /tmp/results_o2.json /tmp/results_ndebug.json

# 3. AddressSanitizer + UndefinedBehaviorSanitizer build
g++ -std=c++17 -Wall -Wextra -Werror -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer \
  mathdot/research/ramanujan-lps-so3q/oracle_and_bench.cpp \
  -o /tmp/ramanujan_oracle_san
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1 \
  /tmp/ramanujan_oracle_san
```
