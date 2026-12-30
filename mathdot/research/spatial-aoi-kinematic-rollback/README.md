# Morton Spatial AoI with Schmitt/Minkowski Visibility, Pontryagin Kinematic & Cadence Anti-Cheat, and Dual-Trajectory Causal Partial-Rollback Witness

Clean-room, self-contained C++17 header-only research witness (`authority_rollback.h`) and 4-suite verification / `-DNDEBUG` live-mutation oracle (`oracle_and_bench.cpp`) evaluating three server-authority building blocks for competitive multiplayer synchronization.

## Integration Scope & Relationship to `mathdot_network.h`

`modules/mathdot/mathdot_network.h` already provides three wire-level transport and reconciliation primitives:
- `MathdotStateCoder`: closed-loop ACK-confirmed 2-tick integer linear prediction and binary arithmetic delta coding over flat numeric channels;
- `MathdotStateDiff`: Invertible Bloom Lookup Table (IBLT) symmetric set-difference reconciliation across two entity-state lists;
- `MathdotRepair`: systematic $\mathrm{GF}(2^8)$ Reed-Solomon packet erasure repair (`make_repairs` / `restore`).

This study (`mathdot/research/spatial-aoi-kinematic-rollback/`) makes **zero modifications to shared engine files** (`SCsub`, `register_types.cpp`, or `modules/mathdot/`) and isolates three upstream server-authority layers with zero overlap against `mathdot_network.h`:

1. **Morton Z-Order Spatial Area-of-Interest (AoI), Dual-Threshold Schmitt Hysteresis & RTT-Horizon Fog-of-War Pre-Replication (`MortonCodec`, `MortonSpatialIndex2D`, `SchmittAoiTracker2D`, `FogOfWarPreReplicator2D`)**
   - `MathdotStateCoder` and `MathdotStateDiff` encode or reconcile a caller-supplied entity list without deciding which world entities belong in a client's replicated interest set or whether occluded entities behind walls may be withheld without corner pop-in.
   - Provides 64-bit 2D (`32 bits/axis -> 64 bits`) and 63-bit 3D (`21 bits/axis -> 63 bits`) parallel bit-dilation Morton Z-order codecs plus a path-compressed linear Morton quadtree with exact tight-AABB circle pruning and enclosed-subtree fast-accept (`500/500` queries = `100.000000%` exact recall vs $O(N)$ brute-force over `4,096` entities, pruning per-entity distance checks by `58.8320x`, whereas a naive single Morton Z-prefix range lookup drops recall to `40.8500%` across Z-curve quadrant seams).
   - Layers a dual-threshold Schmitt-trigger AoI tracker combining an outer radial deadband ($r_{\mathrm{enter}} = 100\text{ m} < r_{\mathrm{exit}} = 108\text{ m}$), a view-cone angular deadband ($\cos 55^\circ > \cos 65^\circ$), and an inner omnidirectional acoustic proximity ring ($r_{\mathrm{ac,enter}} = 18\text{ m} < r_{\mathrm{ac,exit}} = 21\text{ m}$): suppresses `ENTER`/`EXIT` boundary chattering `261.6797x` (`33,495 -> 128` transitions) and cuts spawn-keyframe burst traffic `131.09x` (`1,610,784 B -> 12,288 B`) while replicating `16/16` close-range rear ambushers (`0/16` without the inner acoustic ring).
   - Proves an exact 2D Thales-disk quadratic interval visibility solver for the Minkowski-expanded RTT reachability disk $D(\mathbf{c}, \rho)$ with $\rho = r_{\mathrm{body}} + v_{\max} \tau_{\mathrm{horizon}}$ (`200/200` multi-wall scenes matching a `2,049`-ray front-cap oracle), achieving **`0 / 120` corner-emergence pop-in** and **`0 / 120` deep-occluded wallhack leaks** (vs `120 / 120` corner pop-in for zero-horizon center-ray or unexpanded body LOS, and `120 / 120` wallhack leaks for unoccluded Euclidean radius AoI).

2. **Discrete Pontryagin $K$-Step Damped Kinematic Reachability & Server-Clocked Leaky-Bucket Token-Cadence Anti-Cheat (`PontryaginKinematicValidator`, `LeakyBucketCadencePolicer`)**
   - Server-authoritative multiplayer requires validating both *spatial displacement per command step* and *command arrival cadence* before accepting client movement updates.
   - Derives the exact closed-form discrete Pontryagin $K$-step reachability ball $\overline{B}(\mathbf{x}_K^{\mathrm{free}}, R_{\mathrm{pos}}(K))$ for semi-implicit Euler damped kinematics $\mathbf{v}_{k+1} = \gamma \mathbf{v}_k + h \mathbf{u}_k + \mathbf{J}_k$, $\mathbf{x}_{k+1} = \mathbf{x}_k + h \mathbf{v}_{k+1}$ under $\|\mathbf{u}_k\|_2 \le a_{\max}$ and known authoritative knockback impulses $\mathbf{J}_k$ (`2.073473e-14 m` max error against unrolled $K$-step bang-bang simulation across `128` $(\gamma, K)$ pairs).
   - Accepts `500 / 500` (`0` false positives) legitimate knocked-back trajectories where naive steady-speed caps falsely rubber-band `499 / 500` players, while catching `100 / 100` overspeed/teleport hacks and `100 / 100` from-rest instant-top-speed acceleration dashes (`0 / 100` caught by naive steady-speed caps) and projecting invalid states orthogonally onto $\partial B(\mathbf{x}_K^{\mathrm{free}}, R_{\mathrm{pos}}(K))$ within `1.609823e-15 m`.
   - Pairs spatial validation with an exact integer-nanosecond server-clocked GCRA / leaky-bucket cadence policer ($\tau_{\mathrm{burst}} = 160\text{ ms}$, $+0.5\%$ crystal skew margin): absorbs repeated `150 ms` Wi-Fi packet-clumping stalls with **`0 / 360,000` false positives** across `100` 60-second traces (`180,961` false drops under a zero-burst inter-arrival check) while detecting **`100 / 100` (`100%`)** of `+5%` (`63.0 Hz`) tick-stuffing time-dilation speedhack traces and capping effective throughput to `60.4500 Hz`.

3. **Dual-Trajectory (`Old U New`) Space-Time Causal Light-Cone Partial Rollback & Homomorphic `LtHash256` (`CausalRollbackArena2D`, `LtHash256`)**
   - When a late authoritative input arrives at tick $t_0 = t_{\mathrm{now}} - W$, resimulating the entire world scales as $O(N W)$ even when only one local collision cluster is causally reachable.
   - Implements a deterministic fixed-point integer (`10` fractional bits, libm-free integer square root) 2D collision arena of `256` circular bodies across `16` spatial chambers (`W = 16` ticks = `4,096` full-world body-steps per rollback) paired with a 256-bit homomorphic world digest `LtHash256` over $(\mathbb{Z}_{2^{64}})^4$ supporting $O(|D|)$ incremental dirty-body updates.
   - Without any knowledge of chamber/island IDs, `Old U New` light-cone rollback expands the active set $A_t = D_t \cup \mathrm{OldCone}(D_t) \cup \mathrm{NewCone}(D_t)$ strictly from recorded old contacts $E_t^{\mathrm{old}}$ and local $3 \times 3$ uniform spatial-hash cells $E_t^{\mathrm{new}}$, achieving **`240 / 240` (`100%`) bit-exact full-world state and `LtHash256` equivalence** across `80` `avoided-old-collision`, `80` `created-new-collision`, and `80` `multi-hop-chain` (depth $\ge 2$) trials while reducing simulated body-steps by **`72.0810x`** (`983,040 -> 13,638` body-steps).
   - Explicitly demonstrates why one-sided partial rollback fails: `New-Only` desyncs on `80 / 80` `avoided-old-collision` and `80 / 80` `multi-hop-chain` trials (`160` desyncs total, leaving phantom ghost knockback on un-hit victims), while `Old-Only` desyncs on `80 / 80` `created-new-collision` and `80 / 80` `multi-hop-chain` trials (`160` desyncs total, missing momentum transfer to newly struck bodies).

---

## Mathematical Formulations

### 1. Thales-Disk Exact Minkowski Visibility & Schmitt Deadband Bounds

- **Schmitt Deadband Chattering Bound:** With radial thresholds $r_{\mathrm{enter}} < r_{\mathrm{exit}}$, view-cone thresholds $\cos_{\mathrm{enter}} > \cos_{\mathrm{exit}}$ ($\theta_{\mathrm{enter}} < \theta_{\mathrm{exit}}$), and inner omnidirectional acoustic ring $r_{\mathrm{ac,enter}} < r_{\mathrm{ac,exit}}$, every full cycle `OUTSIDE -> INSIDE -> OUTSIDE` requires radial excursion $\ge r_{\mathrm{exit}} - r_{\mathrm{enter}}$ (or $\ge r_{\mathrm{ac,exit}} - r_{\mathrm{ac,enter}}$) or angular excursion $\ge \theta_{\mathrm{exit}} - \theta_{\mathrm{enter}}$. Bounded jitter strictly smaller than half the deadband triggers at most one subscription transition over arbitrary horizons.
- **Exact Ray-Entry & Thales-Disk Reduction for Fog-of-War Pre-Replication:** Let an enemy of physical radius $r_{\mathrm{body}}$ and top speed $v_{\max}$ lie at $\mathbf{c}$ with delivery-plus-interpolation horizon $\tau_{\mathrm{horizon}}$, yielding Minkowski reachability disk $D(\mathbf{c}, \rho)$ of radius $\rho = r_{\mathrm{body}} + v_{\max}\tau_{\mathrm{horizon}}$. For observer $\mathbf{o} \notin D(\mathbf{c}, \rho)$ at distance $L = \|\mathbf{c} - \mathbf{o}\|_2 > \rho$ and half-angle $\alpha = \arcsin(\rho / L)$, a point of $D(\mathbf{c}, \rho)$ has unobstructed line of sight from $\mathbf{o}$ if and only if some front-cap angle $\delta \in [-\alpha, +\alpha]$ at ray depth $t_{\mathrm{disk}}(\delta) = L\cos\delta - \sqrt{\rho^2 - L^2\sin^2\delta}$ is unblocked. In the observer-aligned orthonormal frame $(\hat{\mathbf{e}}_1, \hat{\mathbf{e}}_2)$ where $\mathbf{o} = (0, 0)$ and $\mathbf{c} = (L, 0)$, a wall segment point $\mathbf{w}(u)$ blocks the front cap if and only if it lies inside the closed Thales disk $\|\mathbf{w} - (L/2, 0)\|_2^2 \le (L/2)^2$ and outside the open reachability interior $\|\mathbf{w} - (L, 0)\|_2^2 < \rho^2$. Every non-zero point in that region satisfies $w_x > 0$, yielding exact branch-cut-free polar intervals $[\delta_a, \delta_b] \subseteq (-\pi/2, +\pi/2)$ merged in $O(M \log M)$.

### 2. Discrete Pontryagin $K$-Step Reachability & GCRA Cadence Policing

- **Pontryagin $K$-Step Damped Ball:** Unrolling $\mathbf{v}_{k+1} = \gamma \mathbf{v}_k + h \mathbf{u}_k + \mathbf{J}_k$, $\mathbf{x}_{k+1} = \mathbf{x}_k + h \mathbf{v}_{k+1}$ ($0 < \gamma \le 1$, $\|\mathbf{u}_k\|_2 \le a_{\max}$) over $K \ge 1$ steps yields geometric kernel weights $c_k(\gamma, K) = \sum_{j=0}^{K-1-k} \gamma^j$ and decomposition:
  $$\mathbf{x}_K^{\mathrm{free}} = \mathbf{x}_0 + h \gamma c_0(\gamma, K)\mathbf{v}_0 + h \sum_{k=0}^{K-1} c_k(\gamma, K)\mathbf{J}_k,$$
  $$R_{\mathrm{pos}}(K) = h^2 a_{\max} \sum_{k=0}^{K-1} c_k(\gamma, K) = \begin{cases} h^2 a_{\max}\dfrac{K(1 - \gamma) - \gamma(1 - \gamma^K)}{(1 - \gamma)^2}, & \gamma \ne 1, \\[8pt] h^2 a_{\max}\dfrac{K(K + 1)}{2}, & \gamma = 1. \end{cases}$$
  By Pontryagin's Maximum Principle, co-state-aligned constant thrust $\mathbf{u}_k^* = a_{\max}\hat{\mathbf{d}}$ attains every boundary point $\mathbf{x}_K^{\mathrm{free}} + R_{\mathrm{pos}}(K)\hat{\mathbf{d}}$, and orthogonal projection $\mathbf{x}_{\mathrm{auth}} = \mathbf{x}_K^{\mathrm{free}} + R_{\mathrm{pos}}(K)\frac{\mathbf{x}_{\mathrm{client}} - \mathbf{x}_K^{\mathrm{free}}}{\|\mathbf{x}_{\mathrm{client}} - \mathbf{x}_K^{\mathrm{free}}\|_2}$ is the unique Euclidean closest physically reachable position.
- **GCRA / Leaky-Bucket Zero-False-Positive Induction:** With effective minimum period $T_{\mathrm{eff}}$ and burst tolerance $\tau_{\mathrm{burst}}$, accepting arrivals $t_n^{\mathrm{arr}} \ge \mathrm{TAT}_n - \tau_{\mathrm{burst}}$ and updating $\mathrm{TAT}_{n+1} = \max(t_n^{\mathrm{arr}}, \mathrm{TAT}_n) + T_{\mathrm{eff}}$ satisfies $\mathrm{TAT}_n \le n T_{\mathrm{eff}} + D_{\max}$ by induction whenever $n T_{\mathrm{eff}} \le t_n^{\mathrm{arr}} \le n T_{\mathrm{eff}} + D_{\max}$. Hence any honest stream with FIFO network clumping $D_{\max} \le \tau_{\mathrm{burst}}$ incurs zero false rejections across arbitrarily many consecutive stalls, while any sustained rate with period $T_{\mathrm{cheat}} < T_{\mathrm{eff}}$ overflows deterministically at rate $(T_{\mathrm{eff}} - T_{\mathrm{cheat}}) > 0$ per packet.

### 3. Exact `Old U New` Space-Time Causal Light-Cone Partial Rollback

- **Exact Single-Tick Causal Expansion:** In a two-stage deterministic tick (per-body integration $\tilde{\mathbf{S}}_t[i] = f_{\mathrm{self}}(\mathbf{S}_t[i], \mathbf{u}_{t,i})$ followed by canonical antisymmetric pairwise collision resolution over overlapping Stage-A neighbors), every clean body $z \notin D_t$ has $\tilde{\mathbf{S}}_t^{\mathrm{new}}[z] = \tilde{\mathbf{S}}_t^{\mathrm{old}}[z]$. Therefore $\mathbf{S}_{t+1}^{\mathrm{new}}[z]$ can differ from $\mathbf{S}_{t+1}^{\mathrm{old}}[z]$ only for $z$ in the dual-trajectory active expansion:
  $$A_t = D_t \;\cup\; \{ z : \exists u \in D_t,\; (u, z) \in E_t^{\mathrm{old}} \} \;\cup\; \{ z : \exists u \in D_t,\; (u, z) \in E_t^{\mathrm{new}} \}.$$
  Resolving only $w \in A_t$, advancing $D_{t+1} = \{ w \in A_t : \mathbf{S}_{t+1}^{\mathrm{new}}[w] \ne \mathbf{S}_{t+1}^{\mathrm{old}}[w] \}$, and patching the 256-bit world digest $\mathcal{H} \in (\mathbb{Z}_{2^{64}})^4$ homomorphically via $\mathcal{H}^{\mathrm{new}} = \mathcal{H}^{\mathrm{old}} + \sum_{w \in D_{\mathrm{end}}} (H(w, \mathbf{S}^{\mathrm{new}}[w]) - H(w, \mathbf{S}^{\mathrm{old}}[w]))$ guarantees bit-exact identity with full-world rollback in $O(\sum_t |A_t|)$ body-steps.

---

## Measured Results Summary (`results.json`)

| Suite & Metric | Measured Result | Baseline / Negative Trap |
| --- | --- | --- |
| 2D 64-bit / 3D 63-bit Morton bijection | `2,048 / 2,048` & `2,048 / 2,048` exact | `2,047 / 2,048` corrupted under 32-bit dilation overflow |
| Morton quadtree circle-query recall (`4,096` entities, `500` queries) | `100.000000%` (`500 / 500` exact ID lists, `58.8320x` check pruning) | `40.8500%` recall on single Z-prefix seam trap |
| Schmitt dual-threshold AoI chatter (`128` entities, `1,200` ticks) | `128` transitions (`12,288 B` keyframes, `261.6797x` suppression) | `33,495` transitions (`1,610,784 B` keyframes) single-threshold |
| Inner omnidirectional acoustic ring rear-ambush coverage | `16 / 16` (`100%`) replicated | `0 / 16` (`0%`) without inner acoustic ring |
| Analytic Thales-disk vs `2,049`-ray visibility oracle | `200 / 200` (`100%`) scene agreement | — |
| RTT-horizon Minkowski fog-of-war (`120` corner + `120` deep trials) | `0 / 120` pop-in, `0 / 120` wallhack leaks | `120 / 120` center-ray pop-in; `120 / 120` radius-only leaks |
| Pontryagin closed-form vs unrolled $K$-step bang-bang (`128` cases) | `2.073473e-14 m` max discrepancy | — |
| Honest authoritative-knockback trajectories (`500` trials) | `0 / 500` (`0%`) false positives | `499 / 500` (`99.8%`) false positives under naive speed cap |
| From-rest instant-top-speed dash & overspeed hacks (`200` trials) | `200 / 200` (`100%`) caught (`1.609823e-15 m` projection error) | `0 / 100` instant dashes caught by naive steady-speed cap |
| Server-clocked leaky-bucket cadence (`150 ms` clumps vs `+5%` hack) | `0 / 360,000` honest FP; `100 / 100` `+5%` traces caught (`60.4500 Hz` max) | `180,961 / 360,000` false drops under zero-burst inter-arrival |
| `Old U New` causal light-cone partial rollback (`256` bodies, `240` trials) | `240 / 240` (`100%`) bit-exact state & `LtHash256`; `72.0810x` fewer body-steps (`13,638` vs `983,040`) | `Old-Only`: `160 / 240` desyncs; `New-Only`: `160 / 240` desyncs |
| Live `-DNDEBUG` negative mutation controls (`0` `<cassert>`) | `10 / 10` caught across `-O2`, `-O2 -DNDEBUG`, and `ASan+UBSan` | — |

---

## References

- Morton, G. M. (1966). *A Computer Oriented Geodetic Data Base and a New Technique in File Sequencing*. IBM Ltd. Technical Report, Ottawa (technical report; no Crossref DOI assigned).
- Gargantini, I. (1982). An effective way to represent quadtrees. *Communications of the ACM*, 25(12), 905-910. DOI: `10.1145/358728.358741`
- Schmitt, O. H. (1938). A thermionic trigger. *Journal of Scientific Instruments*, 15(1), 24-26. DOI: `10.1088/0950-7671/15/1/305`
- Lozano-Perez, T. (1983). Spatial planning: A configuration space approach. *IEEE Transactions on Computers*, C-32(2), 108-120. DOI: `10.1109/TC.1983.1676196`
- Turner, J. S. (1986). New directions in communications (or which way to the information age?). *IEEE Communications Magazine*, 24(10), 8-15. DOI: `10.1109/MCOM.1986.1092946`
- Jefferson, D. R. (1985). Virtual time. *ACM Transactions on Programming Languages and Systems*, 7(3), 404-425. DOI: `10.1145/3916.3988`
- Bellare, M., & Micciancio, D. (1997). A new paradigm for collision-free hashing: Incrementality at reduced cost. *Advances in Cryptology — EUROCRYPT '97*, Lecture Notes in Computer Science, 1233, 163-180. DOI: `10.1007/3-540-69053-0_13`

---

## Reproducible Verification

Compiled and verified across three strict ISO C++17 build configurations (`g++ 14.2.0`) with byte-identical `results.json` output (`sha256`: `4977ca24310c2d7003484c1cef40216554c5d848b46a3b5f4ef6f359d0cf883f`, `diff -u` exit `0`, `504 / 504` runtime checks passed, `0` failures, `10 / 10` live `-DNDEBUG` negative mutation controls caught without `<cassert>`):

```bash
g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic oracle_and_bench.cpp -o bench_o2
./bench_o2 --write-json results_o2.json

g++ -std=c++17 -O2 -DNDEBUG -Wall -Wextra -Werror -pedantic oracle_and_bench.cpp -o bench_ndebug
./bench_ndebug --write-json results_ndebug.json

g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -Wall -Wextra -Werror oracle_and_bench.cpp -o bench_san
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1 ./bench_san --write-json results_san.json

sha256sum results_o2.json results_ndebug.json results_san.json
diff -u results.json results_o2.json
diff -u results_o2.json results_ndebug.json
diff -u results_o2.json results_san.json
```

## Decision Summary

- `morton_quadtree_schmitt_aoi_and_minkowski_fog_of_war`: **ADOPT_CANDIDATE_UPSTREAM_SPATIAL_FILTER_FOR_MATHDOT_NETWORK**
- `pontryagin_damped_reachability_and_leaky_bucket_cadence`: **ADOPT_CANDIDATE_SERVER_AUTHORITY_VALIDATOR**
- `old_union_new_causal_light_cone_rollback_with_lthash256`: **ADOPT_CANDIDATE_PARTIAL_ROLLBACK_KERNEL**
- `duplicate_state_coder_iblt_diff_or_block_repair`: **REFUSE_ALREADY_COVERED_BY_MATHDOT_NETWORK**
- `single_threshold_aoi_naive_speed_cap_one_sided_rollback`: **REFUSE_PROVEN_FAILURE_MODES**
- `jolt_3d_manifold_warm_start_partial_rollback`: **HOLD_REQUIRES_SOLVER_CACHE_ISOLATION_STUDY**
