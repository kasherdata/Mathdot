# Netcode Rollback, State Reconciliation, and Lag-Compensated Hit Rewind Witness

Clean-room, self-contained C++17 header-only research witness (`netcode_sync.h`) and 4-suite verification / `-DNDEBUG` live-mutation oracle (`oracle_and_bench.cpp`) evaluating four applied-mathematics building blocks for deterministic lockstep/rollback engines and client-server multiplayer reconciliation.

## Integration Scope & Relationship to `mathdot_network.h`

`modules/mathdot/mathdot_network.h` already provides:
- `MathdotStateCoder`: deterministic bit-packed quantization and predictor-residual delta framing;
- `MathdotStateDiff`: Invertible Bloom Lookup Table (IBLT) symmetric set-difference reconciliation;
- `MathdotRepair`: systematic `GF(256)` Cauchy Reed-Solomon packet erasure coding.

This research study (`mathdot/research/netcode-rollback-reconciliation/`) introduces zero modifications to shared engine headers and covers four complementary control, synchronization, homomorphic digest, and continuous hit-rewind kernels:

1. **Discrete-Convex Input-Delay vs Rollback Control & Cristian-Mills / Jury Clock Pacing**
   - Exact tail-sum objective $J(d; R) = c_{\mathrm{lat}}\,d + c_{\mathrm{rb}}\,\mathbb{E}[\min((X_{\max}-d)_+, R)] + c_{\mathrm{stall}}\,\mathbb{E}[(X_{\max}-d-R)_+]$ across $P$-peer extreme-value barriers $F_{\max}(k) = \prod_{p=1}^P F_p(k)$, satisfying $\Delta^2 J(d; R) \ge 0 \iff c_{\mathrm{stall}} \ge c_{\mathrm{rb}} \ge 0$ (`64/64` distributions certified, `1.78e-15` max error vs brute-force expectation).
   - Exposes mean-RTT rank inversion: bursty Gilbert-Elliott Wi-Fi (`74.32 ms` mean RTT) requires $d^\star = 10$ ($J^\star = 12.11$ vs naive mean-RTT $J_{\mathrm{naive}} = 32.50$), whereas steady `145.00 ms` fiber achieves $d^\star = 3$ ($J^\star = 3.81$).
   - Minimum-RTT Cristian-Mills wedge filtering reduces asymmetric route and downlink-congestion offset skew by `97.94%` and `99.34%`, while Jury-certified bilateral delayed rift feedback ($0 < k < \sin(\pi / (4M + 2))$) with exact rational Bresenham remainder accumulation reduces `+500 ppm` 1-hour crystal drift from `108` ticks to `1` tick without limit-cycle oscillation.
2. **Abelian Homomorphic `LtHash256` over $(\mathbb{Z}_{2^{64}})^4$ & Two-Phase Dyadic-Radix Desync Localization**
   - Canonical length-framed `SplitMix64` / `ChaCha`-style 256-bit 4-lane wrapping word-ring accumulator supporting $O(1)$ entity insertion, deletion, mutation, and 8-shard parallel commutative merging across `10,000` entities and `5,000` mutations (`0` digest mismatches).
   - Eliminates `256/256` `GF(2)` XOR duplicate-record nilpotency cancellations ($h \oplus h = 0$) and `32/32` unframed variable-field concatenation collisions.
   - Two-phase dyadic temporal checkpoint bisection ($W = 256$ ticks) followed by radix-8 homomorphic tree drill-down (reconstructing the 8th child via Abelian parent subtraction) isolates single-bit entity desyncs in `1,298 B` total wire traffic (`362.81x` reduction vs a `320,000 B` full snapshot dump), providing fast coarse localization upstream of `MathdotStateDiff`.
3. **Zero-Order-Hold (ZOH) Critically-Damped Semigroup Reconciliation & Fritsch-Carlson Clamped Hermite**
   - Exact closed-form $2\times 2$ matrix exponential propagator $\Phi(\Delta t) = e^{A\Delta t}$ for $\ddot{\mathbf{e}} + 2\omega\dot{\mathbf{e}} + \omega^2\mathbf{e} = \mathbf{0}$ satisfies $\|\Phi(\Delta t_1)\Phi(\Delta t_2) - \Phi(\Delta t_1 + \Delta t_2)\|_F = 1.78\times 10^{-15}$ and remains unconditionally contracting across `250 ms` frame freezes (`2.89e-7` final ratio vs forward-Euler `150.1x` blowup).
   - Delta-form Fritsch-Carlson monotone-clamped cubic Hermite interpolation achieves an `8,398.10x` RMS accuracy improvement over $C^0$ linear interpolation on smooth 3D curved trajectories while reducing unclamped Hermite's exact $\frac{4}{27}\|\mathbf{v}_0\|\Delta t$ (`0.060000 m`) hard wall-stop overshoot to `0.000000 m`.
4. **Fractional-Tick Swept Capsule Lag Compensation with Cristian Causal Anti-Backtrack Clamping**
   - Sub-tick Hermite-rewound ray-vs-capsule intersection recovers `25/25` silhouette shots on a `24 m/s` mover (`2.01e-13 m` max hit-point error vs analytical truth), compared to `0/25` uncompensated server checks and `14/25` integer-tick-snapped rewinds.
   - Causal server-time window clamping deduced from the client's Cristian-Mills wedge estimate rejects `1,000 ms` backtrack-spoofed timestamps (`backtrack_violation = true`, `hit = false`).

## Reproducible Verification

Compiled and verified across three strict C++17 build configurations with byte-identical `results.json` output (`diff -u` exit `0`, `122/122` assertions, `0` failures, `10/10` live `-DNDEBUG` negative mutation controls caught without `<cassert>`):

```bash
g++ -std=c++17 -O2 -Wall -Wextra -Werror oracle_and_bench.cpp -o bench_o2
./bench_o2 --json-out results_o2.json

g++ -std=c++17 -O2 -DNDEBUG -Wall -Wextra -Werror oracle_and_bench.cpp -o bench_ndebug
./bench_ndebug --json-out results_ndebug.json

g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -Wall -Wextra -Werror oracle_and_bench.cpp -o bench_san
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1 ./bench_san --json-out results_san.json

diff -u results_o2.json results_ndebug.json
diff -u results_o2.json results_san.json
```

## Decision Summary

- `discrete_convex_delay_rollback_and_wedge_pacesetter`: **ADOPT_CANDIDATE_OPT_IN_NETCODE_CONTROL**
- `lthash256_and_two_phase_dyadic_radix_desync_localizer`: **ADOPT_CANDIDATE_COMPLEMENTS_MATHDOT_STATE_DIFF**
- `zoh_critically_damped_smoother_and_fritsch_carlson_hermite`: **ADOPT_CANDIDATE_OPT_IN_RECONCILIATION_VIEW**
- `fractional_capsule_rewind_with_cristian_causal_clamp`: **ADOPT_CANDIDATE_OPT_IN_SERVER_HIT_REWIND**
- `mean_rtt_delay_gf2_xor_digest_euler_lerp_unclamped_backtrack`: **REFUSE_PROVEN_FAILURE_MODES**
- `wan_kernel_socket_jitter_and_full_jolt_scene_rollback`: **HOLD_CPU_SYNTHETIC_CHANNEL_STUDY_ONLY**
