# Neural Deformable Optimizer Incremental-Potential Witness (`nedo-incremental-potential`)

Standalone, zero-conflict C++17 reference header and verification harness studying the **Neural Deformable Optimizer (NeDO)** iterative primal framework (`arXiv:2612.31513v2`, 22 Dec 2026) for implicit-Euler cloth and deformable simulation:

1. **Implicit-Euler incremental potential $G(\mathbf{X})$ and exact analytic gradient $\nabla_{\mathbf{X}} G(\mathbf{X})$:** combines mass-weighted inertia $\frac{1}{2 h^2}\|\mathbf{X}-\mathbf{Y}\|_M^2$, codimensional Stable Neo-Hookean membrane elasticity (without logarithmic singularity so crushed or degenerate triangles remain smooth), discrete 3D hinge dihedral bending, $C^2$ cubic contact $k_c \max(r_c - d_p, 0)^3$, Vertex Block Descent (VBD) adaptive gravity warm-start initialization, and per-iteration Planar Divide-and-Truncate (`DAT`) sphere and half-space truncation $\mathrm{T}(\Delta\mathbf{X})$.
2. **`SO(3)`-equivariant vector-channel NeDO-v2 iterative optimizer (`Safeguarded-SO3-NeDO`):** reads **only** vertex gradients of $G(\mathbf{X})$ and applied post-DAT position updates over a sliding window of $k_{\mathrm{his}} = 3$ steps (normalized by current mesh-wide $\mathrm{RMS}(\mathbf{g}^{(k)})$ and previous global scale $s^{(k-1)}$), aggregates 1-hop mesh-edge neighbor means ($n = 1$), updates a multiplicative global scale $s^{(k)} = s^{(k-1)} \exp(l^{(k)})$, synthesizes Section-5 secant preconditioning + multi-step conjugate-gradient momentum + 1-hop multi-band smoothing weights, and enforces an optional non-intrusive monotone $G$-descent safeguard.

This folder touches no shared engine source, module registration tables, project settings, shaders, or defaults. All measurements below come from standalone CPU C++17 tests and must not be read as physical GPU frame-rate claims.

---

## Evidence & Decision Summary

| Capability / Design Question | Verdict | Measured CPU White-Box Evidence & Engine Boundary |
|---|---|---|
| **`SO(3)`-equivariant vector-channel NeDO loop with post-DAT history & monotone $G$-safeguard** | **ADOPT candidate** (opt-in deformable solver architecture) | Analytic $\nabla_{\mathbf{X}} G$ matches a 4th-order central finite-difference oracle to **`1.19e-10`** across stretched, buckled, `100:1` mass-ratio, and active-cubic-contact cloth patches. Using **1 gradient evaluation per step and 0 Hessians**, `Safeguarded-SO3-NeDO` fits inverse-curvature preconditioning exponent **`q = 1.084`** (vs `0.000` for GD), beats exact-line-search GD by **`1,796x`** on a nonlinear hanging sheet (`7.32e-05` vs `1.32e-01` relative energy gap at 30 steps) and **`43,173x`** on `100:1` heavy-hem cloth (`8.86e-08` vs `3.83e-03`), recovers `96.66%` of the energy gap from a `0.2x` crushed mesh, maintains exact `SO(3)` + $\mathbb{R}^3$ equivariance (**`3.59e-14`**), and slides smoothly around an off-center sphere with **`0.0` penetration** at every iterate. |
| **Coordinate-wise ReLU / LayerNorm MLPs or unsafeguarded multiplicative step scales** | **REFUSE for deterministic game engines** | Coordinate-wise activations and 3-axis LayerNorm in global $(x, y, z)$ coordinates drift by **`1.14e-02` m** under rigid scene rotations (`> 3.1e11x` worse than radial `SO(3)` vector channels). Appendix D Table 5 ablations diverge as reported (`5.94e8x` blowup for per-node multiplicative scale; `214x` blowup for `RMS(Delta x)` update normalization). Under a `10,000x` cross-substep stiffness spike, unsafeguarded scale carry-over overshoots $G$ by **`956x`**, whereas the non-intrusive monotone $G$-safeguard keeps every step strictly non-increasing and reduces $G$ to `0.0478x`. |
| **One-shot post-DAT filtering or recording untruncated pre-DAT proposals in history** | **REFUSE (contact locking & history poisoning)** | On an off-center sphere under vertical gravity, `One-Shot + Post-DAT` stops where the vertical ray hits the upper slope (`slide_x = 0.0000 m`, `G = 0.7562`). Recording *untruncated* pre-DAT proposals into NeDO history floods secant curvature and momentum with phantom inward normal motion (`G = 7025.76`), whereas recording actual *post-DAT* displacements (`Algorithm 1`) slides tangentially down the $+x$ slope (`slide_x = +0.0269 m`, `G = 0.4377`, `0.0` penetration). |
| **Paper's 45K-triangle real-time GPU garment timings (`0.37 ms/iter` on RTX 4090)** | **HOLD — CPU white-box study only** | Physical GPU performance in `arXiv:2612.31513v2` relies on FP16 tensor cores, CUDA Graphs, and GPU broad-phase collision detection (`53.5%` of step time) + GPU DAT (`11.4%`). Those GPU kernels and full self-collision triangle-triangle CCD/DAT pipelines are not benchmarked in this standalone CPU study. |

### Why Three Safeguards Are Mandatory for Game Engines

1. **`SO(3)` Radial Vector Gating Instead of Coordinate-Wise MLPs:** Game characters, vehicles, and world chunks rotate arbitrarily. A solver whose hidden layers apply coordinate-wise `ReLU` or Cartesian `LayerNorm` produces visibly different cloth drapes when the character faces north versus northeast (`1.14 cm` drift in 11 iterations). Restricting nonlinearities to $SO(3)$-invariant inner products, norms, and Vector-RMS LayerNorm preserves rotational and translational equivariance to `3.59e-14`.
2. **Non-Intrusive Monotone $G$-Descent Safeguard:** Full line search on every step can stagnate asymptotic residual decay (`arXiv:2612.31513v2`, Fig. 30), but zero safeguard blows up by `956x` when a game script activates a stiff tether, ragdoll clamp, or impact penalty `10,000x` stiffer than the carried-over scale $s^{(k-1)}$. Checking $G(\mathbf{X}_{\text{cand}}) \le G(\mathbf{X}^{(k)})$ and backtracking *only* on energy overshoot leaves normal iterations untouched while guaranteeing unconditional energy stability.
3. **Post-DAT Applied Displacement History + $\Pi_s$ Scale Correction:** Constrained sliding removes inward normal motion at every step. Feeding the *actual* truncated update $\delta\mathbf{X}^{(k)} = \mathbf{X}^{(k+1)} - \mathbf{X}^{(k)}$ and damping $s^{(k)}$ by the truncation survival ratio keeps the history aligned with the tangent manifold of active colliders.

---

## Verified Primary Sources

1. Jingyu Zhou, Chenyang Zhou, Junjie Cao, Miles Macklin, and Anka He Chen, *"Neural Deformable Optimizer"*, **arXiv preprint** `arXiv:2612.31513v2` (22 Dec 2026). URL: [https://arxiv.org/abs/2612.31513v2](https://arxiv.org/abs/2612.31513v2)
2. Anka He Chen, Ziheng Liu, Yin Yang, and Cem Yuksel, *"Vertex Block Descent"*, **ACM Transactions on Graphics (TOG)** 43(4), Article 116 (2024). DOI: [10.1145/3658179](https://doi.org/10.1145/3658179)
3. Chris Giles, Elie Diaz, and Cem Yuksel, *"Augmented Vertex Block Descent"*, **ACM Transactions on Graphics (TOG)** 44(4) (2025). DOI: [10.1145/3731208](https://doi.org/10.1145/3731208)
4. Breannan Smith, Fernando de Goes, and Theodore Kim, *"Stable Neo-Hookean Flesh Simulation"*, **ACM Transactions on Graphics (TOG)** 37(2), Article 12 (2018). DOI: [10.1145/3180491](https://doi.org/10.1145/3180491)

---

## Files

- `nedo_optimizer.h` — Pure C++17 standard-library header (76-column Godot MIT header, zero `<cassert>` reliance): `ClothMesh` builder with rest triangle frames and oriented interior hinges, implicit-Euler potential $G(\mathbf{X})$ and exact analytic $\nabla_{\mathbf{X}} G(\mathbf{X})$, VBD adaptive gravity warm-start, Planar-DAT and Ray-DAT collider truncation operators, and the `SO(3)`-equivariant vector-channel `nedo_step` optimizer with ablation flags for Table 2 and Appendix D Table 5 controls.
- `oracle_and_bench.cpp` — Self-contained 4-suite C++17 verification and benchmark program (120 runtime assertions + JSON output validation, zero `assert()` calls so `-O2 -DNDEBUG` executes every invariant and all 10 live negative mutation controls).
- `results.json` — Deterministic structured metrics emitted identically across `-O2`, `-O2 -DNDEBUG`, and `-O1 -g -fsanitize=address,undefined`.

---

## Key Quantitative Results (`results.json`)

### 1. Suite 1 — Analytic $\nabla_{\mathbf{X}} G(\mathbf{X})$ vs 4th-Order Central Finite-Difference Oracle ($\epsilon = 10^{-5}$)

| Configuration | $G(\mathbf{X})$ | $\|\nabla_{\mathbf{X}} G\|_2$ | Max Abs Error vs FD4 | Relative $L^2$ Error vs FD4 |
|---|---:|---:|---:|---:|
| `stretched_membrane_3d` | `3.69874552` | `23.658809` | `5.340e-11` | `8.700e-12` |
| `buckled_hinge_shell` | `3.85949542` | `53.363207` | `7.210e-11` | `3.166e-12` |
| `mass_ratio_100_to_1` | `7.23171887` | `220.477711` | `1.187e-10` | `1.731e-12` |
| `active_cubic_contact` | `2.02320326` | `44.973806` | `3.700e-11` | `2.702e-12` |

### 2. Suite 2 — Section 5 Convergence (`(G^(K) - G*) / (G^(0) - G*)`), Curvature Exponent $q$, and 6-Band Modal Removal

Classical baselines `GD` and `PCG` are granted exact Hessian-vector products and refined line searches (as in Section 5 of `arXiv:2612.31513v2`), while `Safeguarded-SO3-NeDO` uses **1 gradient evaluation per iteration and 0 Hessians**:

| Scenario | Iterations $K$ | `GD` (Exact LS) | `Jacobi` | `PCG` (Hessian + Exact LS) | `Safeguarded-SO3-NeDO` (`0` Hessians) |
|---|---:|---:|---:|---:|---:|
| `quadratic_I_plus_kL_kappa_100` | 30 | `1.216e-01` | `3.078e-01` | `0.000e+00` | **`1.934e-08`** |
| `quadratic_I_plus_kL_kappa_1000` | 30 | `7.721e-01` | `8.534e-01` | `1.055e-15` | **`5.770e-03`** |
| `quadratic_I_plus_kL_kappa_10000` | 185 | `9.111e-01` | `9.444e-01` | `0.000e+00` | **`1.021e-02`** |
| `nonlinear_hanging_sheet` | 30 | `1.315e-01` | `1.687e-01` | `3.804e-07` | **`7.323e-05`** |
| `heavy_hem_mass_ratio_100to1` | 30 | `3.826e-03` | `5.604e-04` | `1.962e-12` | **`8.862e-08`** |
| `flattened_0p2x_mesh_recovery` | 35 | `8.590e-01` | `6.385e-02` | `1.330e-02` | **`3.338e-02`** |

- **Eq. 13 Fitted Curvature Exponent (`100:1` graded heavy-hem mesh):** `q_NeDO = 1.084` (self-organized Jacobi-scale preconditioning from gradient/update history alone) vs `q_GD = -0.000`.
- **Table 3 Six-Band Modal Stiffness Removal (120 exact Hessian eigenmodes at $\mathbf{X}^*$, 20 modes/band from softest Band 1 to stiffest Band 6):**
  - Band 1 (`18.2%` energy): `NeDO = 0.20`, `PCG = 0.30`, `GD = 0.14`
  - Band 2 (`52.0%` energy): `NeDO = 0.57`, `PCG = 0.72`, `GD = 0.40`
  - Band 3 (`4.6%` energy): `NeDO = 0.61`, `PCG = 0.63`, `GD = 0.65`
  - Band 4 (`10.8%` energy): `NeDO = 0.84`, `PCG = 0.83`, `GD = 0.96`
  - Band 5 (`9.2%` energy): `NeDO = 0.86`, `PCG = 0.78`, `GD = 0.89`
  - Band 6 (`5.2%` energy): `NeDO = 0.83`, `PCG = 0.33`, `GD = 0.12`

### 3. Suite 3 — Figure 3 Contact-Locking vs Per-Iteration Post-DAT, `SO(3)` Equivariance & Appendix-D Instabilities

| Test | Measured Result |
|---|---|
| **Off-center sphere (`G_init = 1.0982`) — `One-Shot + Post-DAT`** | Locks on upper slope: `G = 0.7562`, tangential slide `dx = 0.0000 m`, `0.0` penetration |
| **Off-center sphere — `NeDO + Untruncated Pre-DAT History`** | History poisoned by phantom inward displacements: `G = 7025.76` |
| **Off-center sphere — `Safeguarded-SO3-NeDO + Post-DAT History`** | Smooth tangential slide: **`G = 0.4377`**, **`dx = +0.0269 m`**, **`0.0` penetration** at all 35 iterates |
| **Rigid `SO(3)` rotation + $\mathbb{R}^3$ translation equivariance** | **`3.586e-14`** max vertex error vs **`1.137e-02`** orientation drift for coordinate-wise ReLU/LayerNorm |
| **Appendix D Table 5 instabilities** | Per-node multiplicative scale blows up **`5.94e8x`**; `RMS(Delta x)` normalization blows up **`2.14e2x`** |
| **`10,000x` cross-substep OOD stiffness spike** | Unsafeguarded blows up **`956.0x`**; `Safeguarded-SO3-NeDO` stays **strictly monotone** down to **`0.0478x`** |

### 4. Suite 4 — Live `-DNDEBUG` Negative Mutation Controls (`10/10` Caught)

1. `missing_inertia_gradient` — Caught by 4th-order FD oracle (`fd4_max_err = 7.539e-01`).
2. `coordwise_relu_so3_drift` — Caught by rigid `SO(3)` equivariance gate (`coordwise_drift = 1.137e-02`).
3. `per_node_multiplicative_scale_explosion` — Caught by energy stability audit (`blowup_ratio = 5.937e+08`).
4. `pre_dat_untruncated_history_poisoning` — Caught by sphere contact potential gate (`delta_G_penalty = 7025.3209`).
5. `old_rms_gradient_norm_secant_break` — Normalizing historical gradients by old $\mathrm{RMS}(\mathbf{g}^{(k-j)})$ instead of current $\mathrm{RMS}(\mathbf{g}^{(k)})$ caught (`G_old_rms_minus_curr_rms = 8.253e+04`).
6. `pinned_vertex_displacement_leak` — Disabling Dirichlet pin mask caught (`max_pin_disp = 3.413e-03`).
7. `disabled_dat_penetration_leak` — Disabling Planar-DAT on sphere drop caught (`max_sphere_penetration = 8.677e-02`).
8. `unsafeguarded_10000x_ood_spike_blowup` — Disabling monotone $G$-safeguard on `10,000x` spike caught (`9.560e+02x`).
9. `cubic_contact_gradient_sign_flip` — Flipping $\nabla E_{\text{cubic\_contact}}$ sign caught by FD4 oracle (`fd4_max_err = 3.284e+01`).
10. `zero_history_khis0_momentum_collapse` — Setting $k_{\mathrm{his}} = 0$ (Table 2 ablation) collapses momentum & scale adaptation (`rel_gap_khis0 = 0.9949` vs `khis3 = 0.0021`).

---

## Reproduction

Verified on Linux x86_64 with `g++ (Debian 14.2.0-19) 14.2.0` across all three build modes (`0` warnings, `0` sanitizer errors, byte-identical JSON across all three modes):

```sh
# 1. Optimized build
g++ -std=c++17 -Wall -Wextra -Werror -O2 \
  mathdot/research/nedo-incremental-potential/oracle_and_bench.cpp \
  -o /tmp/nedo_oracle_o2
/tmp/nedo_oracle_o2 --json-out /tmp/nedo_results_o2.json

# 2. Release -DNDEBUG build (verifies zero reliance on assert())
g++ -std=c++17 -Wall -Wextra -Werror -O2 -DNDEBUG \
  mathdot/research/nedo-incremental-potential/oracle_and_bench.cpp \
  -o /tmp/nedo_oracle_ndebug
/tmp/nedo_oracle_ndebug --json-out /tmp/nedo_results_ndebug.json
diff -u /tmp/nedo_results_o2.json /tmp/nedo_results_ndebug.json

# 3. AddressSanitizer + UndefinedBehaviorSanitizer build
g++ -std=c++17 -Wall -Wextra -Werror -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer \
  mathdot/research/nedo-incremental-potential/oracle_and_bench.cpp \
  -o /tmp/nedo_oracle_san
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1 \
  /tmp/nedo_oracle_san --json-out /tmp/nedo_results_san.json
diff -u /tmp/nedo_results_o2.json /tmp/nedo_results_san.json
```
