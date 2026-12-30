# Fencing-Epoch Authority Seam Handover, Rollback-Idempotent Audio/VFX Event Algebra, and TTI-Clamped $C^1$ Cubic Hermite Projectile Splice Witness

Clean-room, self-contained ISO C++17 header-only research witness (`handover_splice.h`) and 4-suite verification / `-DNDEBUG` live-mutation oracle (`oracle_and_bench.cpp`) evaluating three distributed handover and client-prediction presentation layers for multiplayer simulation.

## Integration Scope & Relationship to `mathdot_network.h`

`modules/mathdot/mathdot_network.h` already provides three wire-level transport and set-reconciliation classes:
- `MathdotStateCoder`: ACK-confirmed 2-tick integer linear prediction and binary arithmetic delta coding over flat numeric state channels;
- `MathdotStateDiff`: Invertible Bloom Lookup Table (IBLT) symmetric set-difference reconciliation across two entity-state lists;
- `MathdotRepair`: systematic $\mathrm{GF}(2^8)$ Reed-Solomon packet erasure repair (`make_repairs` / `restore`).

This study (`mathdot/research/seam-handover-event-projectile-splice/`) makes **zero modifications to shared engine files** (`SCsub`, `register_types.cpp`, or `modules/mathdot/`) and isolates three orthogonal authority-handover and rollback-presentation layers with zero overlap against `mathdot_network.h`:

1. **64-Bit Fencing-Epoch Authority Leases & Dual-Zone Ghost-Buffer Seam Handover (`FencingLeaseStateMachine`, `StorageFenceWatermark`, `DualZoneSeamSimulator2D`)**
   - `MathdotStateCoder` and `MathdotStateDiff` encode or reconcile state payloads between two peers, whereas partitioned multi-zone servers must transfer exclusive write authority across spatial zone boundaries without split-brain double-mutations, cross-seam interaction blindspots, or handoff movement freezes.
   - Packs a 48-bit monotone fencing epoch and a 16-bit zone owner identifier into a single 64-bit atomic lease key `(epoch48 << 16) | owner16` (`128 / 128` exact round-trip bijections and lexicographical order matches) driving a three-phase lease protocol (`prepare_handoff`, `append_inflight_delta`, `commit_handoff`, `abort_handoff`, `validate_fenced_write`).
   - Prevents **`100%` (`0 / 400`)** of split-brain double-mutations and stale-epoch overwrites under $\pm 45\text{ ms}$ clock skew, $60\text{--}220\text{ ms}$ garbage-collection stalls, and packet reordering (where `100 ms` wall-clock TTL leases suffer `400 / 400` split-brain double-mutations), and blocks **`100%` (`0 / 200`)** of `A -> B -> A` rapid zone-bounce zombie overwrites (`200 / 200` corrupted under owner-only checks without monotone epochs).
   - Pairs Schmitt seam hysteresis ($\pm H_{\mathrm{seam}} = \pm 1.5\text{ m}$, suppressing boundary ping-pong handoffs **`973.9615x`** from `25,323 -> 26`) with an exact dual-zone ghost-overlap strip $W_{\mathrm{ghost}} \ge H_{\mathrm{seam}} + v_{\max}\tau_{\mathrm{handoff}} + r_{\mathrm{interact}}$ and in-flight delta streaming: achieves **`100.000000%` (`1,177 / 1,177`)** cross-seam hit recall, **`0` freeze ticks**, and **`0.000000 m`** trajectory discrepancy against a single-server oracle (vs `1,177` missed hits for zero-ghost hard seams, `993` missed hits for an undersized static `r_interact`-only strip, and `1,368` freeze ticks / `1.5297 m` trajectory lag for stop-and-wait handoff locks).

2. **Rollback-Idempotent Audio/VFX Event Cancellation Algebra & `48 kHz` Raised-Cosine Click Suppression (`RollbackTranscriptReconciler`, `CascadingRollbackVoiceDeck`, `RaisedCosineEnvelope`)**
   - When client-side prediction rolls back and resimulates ticks $[t_{\mathrm{rb}}, t_{\mathrm{now}}]$, naive side-effect emission stacks duplicate audio voices (`3,900` duplicate voices across `150` rollback bursts), while tick-indexed event keys `(source, ability, tick)` falsely retract and retrigger `1--2 tick` (`16.7--33.3 ms`) jittered events inside the human Haas precedence fusion window (`900 / 900` double-transient flams).
   - Defines a deterministic tick-invariant causal-key differential transcript reconciler $\mathcal{R}(E^{\mathrm{old}} \to E^{\mathrm{new}})$ partitioning events into `keep_warped` ($|t_{\mathrm{new}} - t_{\mathrm{hw}}| \le \tau_{\mathrm{Haas}} = 35\text{ ms}$, `0 / 900` intra-Haas retriggers), `retract_fade` ($C^1$ raised-cosine fade-out), and `spawn_seek` (exact elapsed playback cursor $\Delta\tau_{\mathrm{seek}} = t_{\mathrm{now}} - t_{\mathrm{new}}$ with `0.000000 s` cursor error vs `0.3594 s` desync under zero-seek restarts).
   - Anchors Haas comparisons to immutable hardware-committed playback timestamps and separates uncommitted intra-frame staged voices from DMA-committed voices, achieving **`150 / 150` strict idempotence** and **`120 / 120` bit-exact $6$-fold cascading rollback telescoping** ($\mathcal{T}(\dots\mathcal{T}(\mathcal{S}_0, E^{(1)})\dots, E^{(6)}) \equiv \mathcal{T}(\mathcal{S}_0, E^{(6)})$ with `0` orphan fade voices and `0 / 120` cumulative Haas staircase drift escapes vs `120 / 120` unanchored drift escapes).
   - Certifies via exact `48 kHz` DFT spectral analysis (`2,048`-sample frame, cross-checked against direct $O(N^2)$ DFT within `1.0881e-12`) that a `5 ms` (`240`-sample) $C^1$ raised-cosine cancellation envelope $w(u) = \frac{1}{2}(1 + \cos(\pi u))$ suppresses `[4 kHz, 20 kHz]` click-splatter energy by **`65.8070 dB` minimum (`71.5687 dB` mean)** across all `64 / 64` carrier-frequency and interruption-phase trials (`26.1274 dB` cleaner than a $C^0$ linear ramp fade).

3. **Time-to-Impact (TTI)-Clamped $C^1$ Cubic Hermite Predictive-to-Authoritative 3D Ballistic Projectile Splice (`BallisticTrajectory3D`, `HermiteProjectileSplicer3D`)**
   - Visual projectiles spawned immediately on client fire must hand over smoothly onto the server-confirmed 3D ballistic trajectory $\mathbf{p}_{\mathrm{auth}}(t)$ upon confirmation arrival at $t = t_s$ while landing at the exact authoritative impact point at $t = t_{\mathrm{impact}} = t_s + T_{\mathrm{rem}}$.
   - Combines TTI horizon clamping $T_b = \min(T_{\mathrm{nom}}, \kappa T_{\mathrm{rem}})$ ($\kappa \in (0, 1]$) with the cubic Hermite defect-decay kernel $\boldsymbol{\delta}(s) = (1-s)^2(1+2s)\mathbf{e}_0 + s(1-s)^2 T_b \dot{\mathbf{e}}_0$ over $s = (t - t_s)/T_b \in [0, 1)$ (`0` for $s \ge 1$).
   - Across **`360` 3D vacuum and linear-drag ballistic trajectories** (`120` close-range with $T_{\mathrm{rem}} < T_{\mathrm{nom}}$, `120` mid-range, and `120` long-range), achieves **`0.000000 m` $C^0$ handover pop**, **`0.000000 m/s` $C^1$ velocity kink** at both handover ($t_s$) and lock-in ($t_s + T_b$), and **`0.000000 m` terminal 3D impact error** (`0 / 360` misses), while certifying closed-form excursion and corrective-acceleration bounds on `360 / 360` trajectories.
   - Explicitly contrasts four broken alternatives: `HardSnap` (`0.9506 m` mean / `2.0181 m` max $C^0$ pop), `LinearPositionLerp` (`12.1616 m/s` mean / `49.3548 m/s` max $C^1$ velocity kink), `ExponentialDecay` (`360 / 360` non-zero terminal impact misses up to `1.2284 m` plus `9.1170 m/s` mean initial velocity kink), and `UnclampedHermite` (`120 / 120` close-range terminal impact misses with `0.5313 m` mean / `1.4378 m` max error).

---

## Mathematical Formulations

### 1. Monotone Fencing-Epoch Leases & Dual-Zone Ghost-Overlap Bound

- **Monotone Lease Fencing Impossibility of Split-Brain Writes:** Pack epoch $e \in [1, 2^{48}-1]$ and zone owner $z \in [1, 2^{16}-1]$ as $F(e, z) = (e \ll 16) \mathbin{|} z$. Because `commit_handoff` advances $e_{k+1} = e_k + 1$ only after replaying all in-flight preparation deltas and `abort_handoff` advances $e_{\mathrm{resumed}} = e_{\mathrm{staged}} + 1 > e_{\mathrm{staged}} > e_k$, every distinct authority tenure receives a strictly increasing epoch. Downstream stores tracking watermark $(e^*, z^*, q^*)$ accept token $(e, z, q)$ if and only if $e > e^*$ or $(e = e^* \land z = z^* \land q > q^*)$. Consequently, once any write at tenure $e_{k+1}$ commits, every delayed, reordered, or GC-stalled write from any earlier tenure $e_j < e_{k+1}$ (including `A -> B -> A` zombie packets with $z_j = z_{k+1}$ and aborted target packets at $e_{\mathrm{staged}}$) satisfies $e_j < e^*$ and is rejected unconditionally without synchronized wall clocks.
- **Dual-Zone Ghost-Overlap Completeness & Schmitt Deadband:** Across seam plane $d(\mathbf{x}) = (\mathbf{x} - \mathbf{x}_{\mathrm{seam}})\cdot\hat{\mathbf{n}} = 0$ with Schmitt ownership handover thresholds $\pm H_{\mathrm{seam}}$ ($H_{\mathrm{seam}} \ge 0$), every full `L -> R -> L` ownership cycle requires displacement $\ge 2 H_{\mathrm{seam}}$. An entity owned by Zone $L$ initiates handoff upon crossing $d > +H_{\mathrm{seam}}$ and travels at most $v_{\max}\tau_{\mathrm{handoff}}$ before `commit_handoff` completes, reaching at most $d(\mathbf{x}_A) \le H_{\mathrm{seam}} + v_{\max}\tau_{\mathrm{handoff}}$. Any entity $B$ owned by Zone $R$ within interaction radius $\|\mathbf{x}_B - \mathbf{x}_A\|_2 \le r_{\mathrm{interact}}$ satisfies:
  $$|d(\mathbf{x}_B)| \le H_{\mathrm{seam}} + v_{\max}\tau_{\mathrm{handoff}} + r_{\mathrm{interact}} \le W_{\mathrm{ghost}},$$
  requiring post-trigger margin $W_{\mathrm{ghost}} - H_{\mathrm{seam}} \ge v_{\max}\tau_{\mathrm{handoff}} + r_{\mathrm{interact}}$ (and $W_{\mathrm{ghost}} \ge v_{\max}\tau_{\mathrm{handoff}} + r_{\mathrm{interact}}$ for any $H_{\mathrm{seam}} \ge 0$). Mirroring $|d(\mathbf{x})| \le W_{\mathrm{ghost}}$ into the opposite zone's ghost buffer guarantees `100%` cross-seam hit visibility and pre-warmed zero-freeze handoff.

### 2. Hardware-Anchored Rollback Event Algebra & $C^1$ Raised-Cosine Spectral Decay

- **Hardware-Anchored $M$-Fold Telescoping Identity:** Partition live voice state at commit time $t_{\mathrm{now}}$ into hardware-committed voices $\mathcal{H}_0$ (immutable DMA anchor $t_{\mathrm{hw}}(k)$ and baseline attributes committed prior to $t_{\mathrm{now}}$) and uncommitted intra-frame staged voices $\mathcal{U}$ (zero DMA samples emitted). Defining each rollback step $\mathcal{T}_{t_{\mathrm{now}}}((\mathcal{H}_0, \mathcal{U}), E^{(m)})$ by matching $E^{(m)}$ strictly against $\mathcal{H}_0$ using $|t^{(m)}(k) - t_{\mathrm{hw}}(k)| \le \tau_{\mathrm{Haas}}$ while replacing $\mathcal{U}$ makes $\mathcal{T}_{t_{\mathrm{now}}}$ independent of intermediate staged states $\mathcal{U}_{1}, \dots, \mathcal{U}_{M-1}$:
  $$\mathcal{T}_{t_{\mathrm{now}}}\bigl(\dots\mathcal{T}_{t_{\mathrm{now}}}(\mathcal{S}_0, E^{(1)})\dots, E^{(M)}\bigr) = \mathcal{T}_{t_{\mathrm{now}}}(\mathcal{S}_0, E^{(M)}), \qquad \mathcal{T}_{t_{\mathrm{now}}}(\mathcal{S}_0, E^{(0)}) = \mathcal{S}_0.$$
- **$C^1$ Raised-Cosine Cancellation Envelope:** Over fade duration $T_{\mathrm{fade}} > 0$ with normalized time $u = (t - t_{\mathrm{now}})/T_{\mathrm{fade}} \in [0, 1]$,
  $$w(u) = \frac{1}{2}\bigl(1 + \cos(\pi u)\bigr), \qquad w(0) = 1,\quad w(1) = 0,\quad w'(0) = w'(1) = 0.$$
  Because $w \in C^1(\mathbb{R})$ has continuous value and first derivative at both endpoints (whereas a hard step has a $C^{-1}$ jump and a linear ramp has $C^0$ slope kinks $\mp 1/T_{\mathrm{fade}}$), its spectral sidelobes decay at $-18\text{ dB/octave}$ ($O(\omega^{-3})$) vs $-6\text{ dB/octave}$ ($O(\omega^{-1})$) for a hard step cut.

### 3. TTI-Clamped $C^1$ Cubic Hermite 3D Ballistic Defect-Decay Splice

- **Exact $C^1$ Boundary & Finite-Time Impact Conditions:** Given predicted and authoritative 3D ballistic trajectories $(\mathbf{p}_{\mathrm{pred}}, \mathbf{v}_{\mathrm{pred}})$ and $(\mathbf{p}_{\mathrm{auth}}, \mathbf{v}_{\mathrm{auth}})$ at handover $t_s$ with remaining flight time $T_{\mathrm{rem}} = t_{\mathrm{impact}} - t_s > 0$, define initial defects $\mathbf{e}_0 = \mathbf{p}_{\mathrm{pred}}(t_s) - \mathbf{p}_{\mathrm{auth}}(t_s)$, $\dot{\mathbf{e}}_0 = \mathbf{v}_{\mathrm{pred}}(t_s) - \mathbf{v}_{\mathrm{auth}}(t_s)$, and clamped horizon $T_b = \min(T_{\mathrm{nom}}, \kappa T_{\mathrm{rem}})$ with $\kappa \in (0, 1]$. Setting $\mathbf{p}_{\mathrm{vis}}(t) = \mathbf{p}_{\mathrm{auth}}(t) + \boldsymbol{\delta}(t - t_s)$ where for $\tau \in [0, T_b)$ and $s = \tau / T_b$:
  $$\boldsymbol{\delta}(\tau) = (1 - s)^2(1 + 2s)\,\mathbf{e}_0 + s(1 - s)^2\, T_b\,\dot{\mathbf{e}}_0, \qquad \dot{\boldsymbol{\delta}}(\tau) = -\frac{6s(1 - s)}{T_b}\,\mathbf{e}_0 + (1 - s)(1 - 3s)\,\dot{\mathbf{e}}_0,$$
  and $\boldsymbol{\delta}(\tau) \equiv \mathbf{0}$ for $\tau \ge T_b$, satisfies $\boldsymbol{\delta}(0^+) = \mathbf{e}_0$, $\dot{\boldsymbol{\delta}}(0^+) = \dot{\mathbf{e}}_0$, $\boldsymbol{\delta}(T_b^-) = \mathbf{0}$, $\dot{\boldsymbol{\delta}}(T_b^-) = \mathbf{0}$, and (since $T_{\mathrm{rem}} \ge T_b / \kappa \ge T_b$) $\boldsymbol{\delta}(T_{\mathrm{rem}}) = \mathbf{0}$. Moreover, $\max_{s\in[0,1]} |(1-s)^2(1+2s)| = 1$ and $\max_{s\in[0,1]} |s(1-s)^2| = \frac{4}{27}$ yield uniform excursion and acceleration bounds:
  $$\|\boldsymbol{\delta}(\tau)\|_2 \le \|\mathbf{e}_0\|_2 + \frac{4}{27}\, T_b\, \|\dot{\mathbf{e}}_0\|_2, \qquad \|\ddot{\boldsymbol{\delta}}(\tau)\|_2 \le \frac{6}{T_b^2}\|\mathbf{e}_0\|_2 + \frac{4}{T_b}\|\dot{\mathbf{e}}_0\|_2.$$

---

## Measured Results Summary (`results.json`)

| Suite & Metric | Measured Result | Baseline / Negative Trap |
| --- | --- | --- |
| 64-bit `(epoch48, owner16)` lease packing & order | `128 / 128` exact | — |
| Stressed handoffs (`400` trials, $\pm 45\text{ ms}$ skew, $60\text{--}220\text{ ms}$ GC) | `0 / 400` split-brain, `0 / 400` stale overwrites | `400 / 400` split-brain under `100 ms` wall-clock TTL |
| `A -> B -> A` rapid zone-bounce delayed packet trials (`200`) | `0 / 200` zombie overwrites | `200 / 200` overwrites under unfenced owner-only check |
| Schmitt seam hysteresis (`64` entities, `1,000` ticks) | `26` handoffs (`973.9615x` suppression) | `25,323` ping-pong handoffs at zero hysteresis |
| Dual-zone ghost strip cross-seam hit recall (`1,177` hits) | `100.000000%` (`1,177 / 1,177`, `0` missed) | `1,177` missed (zero-ghost); `993` missed (`r_interact`-only) |
| In-flight delta-forwarded handoff kinematics | `0` freeze ticks, `0.000000 m` oracle error | `1,368` freeze ticks (`1.5297 m` lag) stop-and-wait lock |
| Rollback event idempotence & voice uniqueness (`150` trials) | `150 / 150` exact, max `1` voice/key | `3,900` duplicate chorus voices under naive re-emit |
| Intra-Haas (`<= 35 ms`) 1--2 tick jittered events (`900` events) | `0 / 900` retriggers (`keep_warped`) | `900 / 900` double-transient flams under tick-keyed IDs |
| Historical `spawn_seek` playback cursor accuracy | `0.000000 s` max error | `0.3594 s` desync under zero-seek restart |
| $6$-fold cascading rollback telescoping (`120` chains) | `120 / 120` exact, `0` orphan fades, `0` drift escapes | `120 / 120` cumulative `+90 ms` escapes if unanchored |
| `48 kHz` `[4 kHz, 20 kHz]` HF click suppression (`64` trials) | `65.8070 dB` min, `71.5687 dB` mean vs hard step | `+26.1274 dB` cleaner than $C^0$ linear ramp fade |
| TTI-clamped $C^1$ Hermite 3D projectile splice (`360` shots) | `0.000000 m` $C^0$ pop, `0.000000 m/s` $C^1$ kink, `0.000000 m` impact error | Hard-snap: `0.9506 m` pop; Lerp: `12.1616 m/s` kink; Exp: `360 / 360` misses; Unclamped: `120 / 120` close misses (`0.5313 m` mean) |
| Live `-DNDEBUG` negative mutation controls (`0` `<cassert>`) | `10 / 10` caught across `-O2`, `-O2 -DNDEBUG`, and `ASan+UBSan` | — |

---

## References

- Gray, C. G., & Cheriton, D. R. (1989). Leases: An efficient fault-tolerant mechanism for distributed file cache consistency. *ACM SIGOPS Operating Systems Review* (SOSP '89), 23(5), 202-210. DOI: `10.1145/74850.74870`
- Lamport, L. (1998). The part-time parliament. *ACM Transactions on Computer Systems*, 16(2), 133-169. DOI: `10.1145/279227.279229`
- Plimpton, S. (1995). Fast parallel algorithms for short-range molecular dynamics. *Journal of Computational Physics*, 117(1), 1-19. DOI: `10.1006/jcph.1995.1039`
- Schmitt, O. H. (1938). A thermionic trigger. *Journal of Scientific Instruments*, 15(1), 24-26. DOI: `10.1088/0950-7671/15/1/305`
- Jefferson, D. R. (1985). Virtual time. *ACM Transactions on Programming Languages and Systems*, 7(3), 404-425. DOI: `10.1145/3916.3988`
- Litovsky, R. Y., Colburn, H. S., Yost, W. A., & Guzman, S. J. (1999). The precedence effect. *The Journal of the Acoustical Society of America*, 106(4), 1633-1654. DOI: `10.1121/1.427914`
- Haas, H. (1972). The influence of a single echo on the audibility of speech. *Journal of the Audio Engineering Society*, 20(2), 146-159 (English translation of 1951 *Acustica* dissertation; legacy AES E-Library archive entry without Crossref DOI).
- Harris, F. J. (1978). On the use of windows for harmonic analysis with the discrete Fourier transform. *Proceedings of the IEEE*, 66(1), 51-83. DOI: `10.1109/PROC.1978.10837`
- Ferguson, J. C. (1964). Multi-variable curve interpolation. *Journal of the ACM*, 11(2), 221-228. DOI: `10.1145/321217.321225`

---

## Reproducible Verification

Compiled and verified across three strict ISO C++17 build configurations (`g++ 14.2.0`) with byte-identical `results.json` output (`sha256`: `09a8c93983ec7461993e5d797d807113adc0f09b6227ff0f612aa4c8737dea97`, `diff -u` exit `0`, `386 / 386` runtime checks passed, `0` failures, `10 / 10` live `-DNDEBUG` negative mutation controls caught without `<cassert>`):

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

- `fencing_epoch_leases_and_ghost_overlap_seam_handover`: **ADOPT_CANDIDATE_ZONE_AUTHORITY_HANDOVER_LAYER**
- `causal_key_rollback_event_reconciler_with_raised_cosine_fade`: **ADOPT_CANDIDATE_PRESENTATION_ROLLBACK_RECONCILER**
- `tti_clamped_c1_cubic_hermite_ballistic_projectile_splice`: **ADOPT_CANDIDATE_PREDICTED_PROJECTILE_HANDOVER_KERNEL**
- `duplicate_state_coder_iblt_diff_or_block_repair`: **REFUSE_ALREADY_COVERED_BY_MATHDOT_NETWORK**
- `wall_clock_ttl_leases_hard_audio_cuts_and_unclamped_or_lerp_splices`: **REFUSE_PROVEN_FAILURE_MODES**
- `multi_bounce_ricochet_contact_event_splicing`: **HOLD_REQUIRES_DISCRETE_BOUNCE_TOPOLOGY_MATCHER**
