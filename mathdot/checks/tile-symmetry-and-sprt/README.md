# Square tile symmetry and sequential / pairwise test verification

Status: review branch on top of `mathdot-4.8` (`be48cb01b2`), extending existing classes `MathdotShapes` and `MathdotStatistics` via standalone C++17 headers (`modules/mathdot/mathdot_tile_symmetry.h` and `modules/mathdot/mathdot_sprt_audit.h`) without modifying shared registration tables or default engine behavior.

## Scope and motivation

1. **General square-grid and $k$-color Wang tile symmetry (`MathdotShapes`):**
   `MathdotShapes.simplify_tile` handles an 8-bit (`0..255`) autotile neighbor mask. Tile authoring tools and procedural Wang tile sets also need canonical orbit representatives, stabilizer masks, and exact orbit counts for arbitrary $n \times n$ integer grids ($1 \le n \le 256$) and $k$-color 4-edge (`[N, E, S, W]`) or 4-corner (`[NW, NE, SE, SW]`) Wang tiles under both cyclic quarter-turns $C_4$ (`mirror = false`) and the full dihedral group $D_4$ (`mirror = true`).
2. **Truncated sequential test operating characteristics and seed-free constrained pairwise covering arrays (`MathdotStatistics`):**
   `MathdotStatistics.judge_early` uses a symmetric error bound without an exact truncation verifier, while `MathdotStatistics.cover_pairs` uses a random seed, lacks unary exclusion / self-pair validation, and can drop globally feasible pairs when one-pass greedy completion hits a 3-setting constraint dead end. Three additive static methods close these gaps:
   - `MathdotStatistics.audit_early_judge(fine_rate, bad_rate, alpha, beta, max_trials, true_rate)` computes exact finite-horizon absorption (`accept_fine`, `accept_bad`), truncation (`undecided`), `expected_trials`, asymmetric Wald bounds (`lower_bound`, `upper_bound`), and the exact minimum single-stage Binomial sample size `fixed_trials` ($\le 8192$, or `-1`).
   - `MathdotStatistics.cover_pairs_deterministic(choices, impossible)` produces a seed-free deterministic AETG pairwise covering array (`settings <= 64`, `total <= 512`) supporting unary exclusions `[s, c, s, c]`, rejecting malformed same-setting pairs `[s, c1, s, c2]` ($c_1 \ne c_2$), pre-filtering indirectly infeasible 2-way pairs via arc-consistent multi-setting backtracking, and recovering valid rows whenever greedy completion encounters a multi-setting dead end.
   - `MathdotStatistics.audit_pair_coverage(runs, choices, impossible, check_triples)` audits run validity, forbidden constraint hits, globally feasible vs covered 2-way pairs, and (when `check_triples` is true for `settings >= 3` and `total <= 128`) 3-way triple coverage.

No existing method signature, return value, project setting, import pipeline, or runtime rendering behavior changes.

## Primary mathematical sources

- William Burnside, *Theory of Groups of Finite Order*, 2nd ed., Cambridge University Press, 1911, https://doi.org/10.1017/CBO9781139237253 (Section 145, orbit-counting lemma and orbit-stabilizer identity $|G| = |\text{Orbit}_G(x)| \cdot |\text{Stab}_G(x)|$).
- Hao Wang, *Proving Theorems by Pattern Recognition — II*, The Bell System Technical Journal 40(1), 1–41, 1961, https://doi.org/10.1002/j.1538-7305.1961.tb03975.x (Section 4, edge-colored unit squares).
- Abraham Wald, *Sequential Tests of Statistical Hypotheses*, Annals of Mathematical Statistics 16(2), 117–186, 1945, https://doi.org/10.1214/aoms/1177731118 (Sequential Probability Ratio Test stopping thresholds $A = \ln((1 - \beta)/\alpha)$ and $B = \ln(\beta/(1 - \alpha))$).
- David M. Cohen, Siddhartha R. Dalal, Michael L. Fredman, and Gardner C. Patton, *The AETG System: An Approach to Testing Based on Combinatorial Design*, IEEE Transactions on Software Engineering 23(7), 437–444, 1997, https://doi.org/10.1109/32.605761 (Greedy candidate-row covering array construction).

All C++17 code in this package is an original clean-room implementation under Mathdot's MIT license.

## Equations and integer bounds

### Dihedral $D_4 / C_4$ action and Burnside orbit counts

Operations `0..3` are clockwise quarter turns (`R0, R90, R180, R270` forming $C_4$); operations `4..7` are reflections (`FlipH` left-to-right, `FlipV` top-to-bottom, `FlipMainDiag` transpose across NW–SE, and `FlipAntiDiag` across NE–SW). Composition `CAYLEY[g][h]` represents $g \circ h$ so left action satisfies `apply(apply(T, h), g) == apply(T, CAYLEY[g][h])` on $n \times n$ grids, 4-edge Wang tiles `[N, E, S, W]`, and 4-corner Wang tiles `[NW, NE, SE, SW]`. On a $3 \times 3$ grid, `[N, E, S, W]` matches border midpoints `(0, 1), (1, 2), (2, 1), (1, 0)` and `[NW, NE, SE, SW]` matches outer corners `(0, 0), (0, 2), (2, 2), (2, 0)` under all 8 operations.

For $k$ colors on 4 edges (or 4 corners), Burnside's lemma yields:
- Under $C_4$ (`mirror = false`):
  $$\frac{k^4 + k^2 + 2k}{4} = \frac{k(k + 1)}{2}\left(\frac{k(k - 1)}{2} + 1\right), \quad 0 \le k \le 77935.$$
- Under $D_4$ (`mirror = true`):
  $$\frac{k^4 + 2k^3 + 3k^2 + 2k}{8} = \frac{T(T + 1)}{2}, \quad T = \frac{k(k + 1)}{2}, \quad 0 \le k \le 92681.$$

Evaluating the factored triangular-number forms divides the even factor by 2 before multiplication, keeping every intermediate product within signed 64-bit `int64_t` up to the exact signed overflow thresholds (`77935` for $C_4$, giving `9,222,956,657,452,217,680`; `92681` for $D_4$, giving `9,223,212,803,777,019,531`). Inputs outside those bounds return `-1`.

### Exact 2D dynamic programming for truncated SPRT

At trial $t \in \{1, \dots, M\}$ ($1 \le M \le 4096$) with $w \in \{0, \dots, t\}$ wins under true win probability $p \in [0, 1]$, the log-likelihood ratio is:
$$S(t, w) = w \ln\!\left(\frac{p_{\text{bad}}}{p_{\text{fine}}}\right) + (t - w) \ln\!\left(\frac{1 - p_{\text{bad}}}{1 - p_{\text{fine}}}\right).$$
States reaching $S(t, w) \ge A = \ln((1 - \beta)/\alpha)$ absorb into `accept_bad`; states reaching $S(t, w) \le B = \ln(\beta/(1 - \alpha))$ absorb into `accept_fine`; surviving states propagate $(w \to w + 1)$ with probability $p$ and $(w \to w)$ with probability $1 - p$. Surviving mass at $t = M$ forms `undecided`, conserving `accept_fine + accept_bad + undecided == 1.0`. The reference `fixed_trials` scans $N = 1 \dots 8192$ using monotone critical-threshold tracking $k^*(N) \le k^*(N + 1) \le k^*(N) + 1$ and direct log-factorial small-tail ratio summation, avoiding both floating-point underflow at large $N$ and non-monotone Binomial power sawtoothing.

### Deterministic constrained pairwise covering array

Flattened setting-choice values (`settings <= 64`, `total <= 512`) are represented as 512-bit masks (`Mask512`, eight 64-bit words). Maintaining Arc Consistency (MAC / AC-3) with Minimum Remaining Values (MRV) variable ordering pre-filters all 2-way pairs for global multi-setting satisfiability (caching each witness row across all $\binom{K}{2}$ of its pairs) and recovers a valid full row whenever deterministic AETG greedy completion encounters a 3-way or higher-order constraint dead end.

## Standalone verification across three build modes

Run from the repository root with GCC (`g++` 14.2.0 tested on Linux x86_64):

```sh
g++ -std=c++17 -Wall -Wextra -Werror -O2 -I. mathdot/checks/tile-symmetry-and-sprt/oracle.cpp -o /tmp/oracle_o2
/tmp/oracle_o2

g++ -std=c++17 -Wall -Wextra -Werror -O2 -DNDEBUG -I. mathdot/checks/tile-symmetry-and-sprt/oracle.cpp -o /tmp/oracle_ndebug
/tmp/oracle_ndebug

g++ -std=c++17 -Wall -Wextra -Werror -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -I. mathdot/checks/tile-symmetry-and-sprt/oracle.cpp -o /tmp/oracle_san
ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1 /tmp/oracle_san
```

Observed output in all three modes (exit code `0`, zero warnings, zero ASan/UBSan findings):

```text
OK: D4/C4 Cayley (512 triples), 1218 exhaustive grids, 35088 exhaustive Wang tiles (k=1..8), 256x256 round-trip, 4x40000 SPRT DP cross-checks, 10x4=30 rows (720/720 pairs, 3202/7680 triples), 4-hero party=16 rows (76/76 pairs), 3-way CSP dead-end naive=31/32 vs backtracking=32/32, and 10 live -DNDEBUG negative mutation catches.
```

What the standalone oracle checks (without relying on `assert()`, so every check and negative control remains active under `-DNDEBUG`):
- Full $8 \times 8$ Cayley group axioms, inverse table, $C_4$ subgroup closure, involution reflections, 512 associativity triples, and faithful left-action homomorphism across $1 \times 1 \dots 5 \times 5$ grids, Wang 4-edges, and Wang 4-corners.
- Exact geometric agreement between $3 \times 3$ grid border midpoints / corners and Wang 4-edge / 4-corner actions under all 8 operations.
- Exhaustive orbit enumeration and stabilizer-subgroup checks on $2 \times 2$ ($k = 2, 3$) and $3 \times 3$ ($k = 2$) grids (`1,218` grid-group cases: 6/6, 24/21, and 140/102 orbits), exhaustive $k = 1 \dots 8$ Wang 4-edge and 4-corner deduplication against `count_wang_orbits` (`35,088` tile-group cases), 128-bit polynomial identity checks, exact 64-bit overflow boundaries (`77935`/`77936` and `92681`/`92682`), and $256 \times 256$ round-trips across all 8 operations.
- Exact 2D DP SPRT cross-checked against $4 \times 40,000$ deterministic trajectories, Type-I/Type-II error bounds at $p_{\text{fine}}$ and $p_{\text{bad}}$, $>44\%$ expected sample savings relative to `fixed_trials`, independent Pascal-triangle verification that `fixed_trials` passes while `fixed_trials - 1` fails, and positive `undecided` truncation probability at neutral midpoint drift.
- Deterministic pairwise covering on `10x4` (`30` rows, `720/720` pairs, `3202/7680` triples), a 4-role non-duplicate hero party (`16` rows, `76/76` feasible pairs, `0` forbidden hits), a 3-setting induced-infeasible pair filter (`18/18` feasible pairs), a 4-setting pure 3-way greedy dead-end counterexample where one-pass greedy drops a feasible pair (`31/32`) while CSP backtracking recovers `32/32`, unary exclusions `[s, c, s, c]`, and 10 live `-DNDEBUG` negative mutation controls.

## Limitations and remaining gate

- Grid canonicalization is bounded to square $n \times n$ grids with $1 \le n \le 256$; deterministic pairwise generation is bounded to `1..64` settings with total choices $\le 512$ (and triple auditing to `total <= 128`); `audit_early_judge` caps `max_trials` at `4096` and `fixed_trials` search at `8192`. Out-of-range or malformed inputs return empty containers or `-1`.
- The standalone C++17 headers and XML documentation were verified across `-O2`, `-O2 -DNDEBUG`, and `-fsanitize=address,undefined`; full engine SCons compilation and running `modules/mathdot/tests/test_mathdot_tile_symmetry_and_sprt.h` inside the native `--test` binary remain part of the maintainer integration gate.
