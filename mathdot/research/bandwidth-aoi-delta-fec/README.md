# Bandwidth-Constrained AoI Knapsack Scheduling, Closed-Loop Kinematic / SO(3) Manifold Coding, and Cross-Tick Cauchy FEC Witness

Clean-room, self-contained C++17 header-only research witness (`bandwidth_sync.h`) and 4-suite verification / `-DNDEBUG` live-mutation oracle (`oracle_and_bench.cpp`) evaluating three applied-mathematics building blocks for bandwidth-capped UDP multiplayer state synchronization.

## Integration Scope & Relationship to `mathdot_network.h`

`modules/mathdot/mathdot_network.h` already provides:
- `MathdotStateCoder`: closed-loop ACK-confirmed 2-tick integer linear prediction and binary arithmetic coding across flat scalar `PackedFloat64Array` channels with optional modular scalar `periods`;
- `MathdotStateDiff`: Invertible Bloom Lookup Table (IBLT) symmetric set-difference reconciliation;
- `MathdotRepair`: single-group (block) systematic `GF(256)` (`0x11D`) Cauchy Reed-Solomon packet erasure coding (`make_repairs` / `restore`).

This research study (`mathdot/research/bandwidth-aoi-delta-fec/`) introduces zero modifications to shared engine headers and isolates three genuinely complementary capabilities while explicitly refusing duplicate scalar DPCM or block-RS classes:

1. **Whittle / Age-of-Information (AoI) Kinematic-Distortion Priority Scheduling & 0-1 Knapsack MTU Packet Packing (`MtuKnapsackScheduler`)**
   - `MathdotStateCoder` encodes an entire array of objects at once without selecting which entity subset fits inside an unfragmented `1,200 B` UDP datagram under congestion.
   - Combines channel delivery probability $q_i = 1 - p_{\mathrm{loss}, i}$, perceptual AoI weight $w_i$, dead-reckoning discrepancy $\|\mathbf{p}_i - \tilde{\mathbf{p}}_i\|^2 + r_{\mathrm{rot}}^2 \theta_i^2$, and quadratic kinematic innovation growth into a broadcast Whittle/VoI priority utility $u_i$, packed under a `1,200 B` UDP MTU budget via exact $O(N B)$ dynamic programming (`64/64` trials matching $2^N$ exhaustive search within `1.14e-13`) and $O(N \log N)$ whale-guarded modified greedy (`256/256` trials satisfying $U \ge \frac{1}{2} U_{\mathrm{OPT}}$, achieving `0.9748` min and `0.9973` mean optimality vs `0.0105` for naive density greedy on a `12 B` crumb vs `1,196 B` keyframe whale trap).
   - Across a 300-tick, 180-entity (`36` maneuvering movers + `144` ambient props) `1,200 B` MTU simulation at `5%` packet loss, Whittle/AoI scheduling achieves `0.0058 m` (exact DP) and `0.0059 m` (whale-guarded modified greedy) mover tracking RMSE, improving `11.64x` over velocity-blind pure-AoI (`0.0687 m`) and `4,049x` over cyclic round-robin (`23.8967 m`).
2. **Closed-Loop Kinematic DPCM (`0` Drift) & Manifold `SO(3)` Quaternion Coding (`SmallestThreeQuat32`, `ClosedLoopKinematicCoder3D`)**
   - Scalar modular `periods` in `MathdotStateCoder` handle independent 1D periodic channels, which suffer from Euler chart gimbal singularities near $\pm 90^\circ$ pitch when applied to 3D rotations.
   - `SmallestThreeQuat32` (`2`-bit largest-component mode + `3 x 10`-bit uniform quantizers on $[-1/\sqrt{2}, 1/\sqrt{2}]^3$ with antipodal canonicalization $q_m < 0 \implies q \leftarrow -q$) achieves `0.2058 deg` max and `0.0884 deg` RMS geodesic error across `10,000` Haar-uniform `SO(3)` samples (`0/1,000` antipodal codeword mismatches) and `0.1938 deg` near $180^\circ$, eliminating naive drop-$q_w$ Jacobian blowup (`5.2678 deg`) and uncanonicalized hemisphere flips (`179.9999 deg`).
   - Closed-loop ACK-synchronized integer lattice prediction paired with geodesic `SO(3)` angular-velocity extrapolation and $\mathfrak{so}(3)$ logarithmic tangent-space ZigZag-ULEB128 varint residuals maintains `0.000500 m` max per-axis error (`0` cumulative lattice drift vs `2.4164 m` open-loop delta drift) and `0.1065 deg` max orientation error across `3,600` ticks at `12%` packet loss, compressing `28.00 B` raw float32 6-DOF entity poses to `7.01 B` (`4.00x`) while moving and `1.02 B` (`27.6x`) while stationary.
   - Tracks a constant-rate `6.0 deg/tick` pitch maneuver straight over the $+90^\circ$ zenith at `0.0908 deg` max error (vs `87.5280 deg` rate-limited modular Euler gimbal blowup) and reconstructs a `+250.0 m` single-tick respawn teleport with `0.000000 m` lattice error via automatic `kFlagPosKeyframeEscape` (vs `262.1440 m` narrow `int16_t` modular delta wrap).
3. **Systematic $\mathrm{GF}(2^8)$ (`0x11D`) Cauchy Reed-Solomon & Cross-Tick Diagonally Interleaved Sliding Schedule (`CauchyGf256Codec`, `CrossTickSlidingCauchyInterleaver`)**
   - `MathdotRepair` already implements the single-group systematic $\mathrm{GF}(2^8)$ (`0x11D`) Cauchy block erasure kernel. Certifies all `255/255` non-zero multiplicative inverses (showing naive mod-256 exponent wrapping breaks `254/255` inverses and `32,131/65,025` products) and verifies full rank `8` and byte-exact variable-length recovery across all $\binom{12}{8} = 495$ 4-erasure patterns of $(k=8, m=4)$ (`495/495` vs `5/495` Frobenius-singular $8\times 8$ submatrices in naive systematic `[I_k ; V]` Vandermonde).
   - Demonstrates why applying a block RS codec intra-tick fails on bursty channels and provides a causal zero-source-delay diagonal sliding interleaver ($g = t + (k - 1 - c)\Delta$, staggered parity at $g + (r + 1)\Delta$): recovers `16/16` (`100%`) wiped-out source shards across a 4-consecutive-tick (`24`-packet) total blackout at $(k=4, m=2, \Delta=2)$ where intra-tick block FEC recovers `0/16` (`0%`).
   - Over a 2,000-tick (`8,000`-shard) tick-coherent Gilbert-Elliott bursty Wi-Fi channel (`96.4750%` raw delivery), cross-tick sliding Cauchy FEC achieves `99.6250%` delivery at `1.5099x` wire ratio — reducing residual unrecovered shard loss `8.50x` vs intra-tick block FEC (`96.8125%` at identical `1.5083x` wire ratio) and `7.40x` vs `2x` same-tick duplication (`97.2250%` at `2.0000x` wire ratio), with `5.5238` ticks mean burst-recovery lag (`48.1%` lower than `10.6383`-tick `1-RTT` WAN ARQ, and `0` extra delay on unlost packets).

## References

- Whittle, P. (1988). Restless bandits: activity allocation in a changing world. *Journal of Applied Probability*, 25(A), 287-298. DOI: `10.2307/3214163`
- Dantzig, G. B. (1957). Discrete-variable extremum problems. *Operations Research*, 5(2), 266-277. DOI: `10.1287/opre.5.2.266`
- Kadota, I., Sinha, A., Uysal-Biyikoglu, E., Singh, R., & Modiano, E. (2018). Scheduling policies for minimizing age of information in broadcast wireless networks. *IEEE/ACM Transactions on Networking*, 26(6), 2637-2650. DOI: `10.1109/TNET.2018.2873606`
- Lacan, J., & Fimes, J. (2004). Systematic MDS erasure codes based on Vandermonde matrices. *IEEE Communications Letters*, 8(9), 570-572. DOI: `10.1109/LCOMM.2004.833807`
- Gilbert, E. N. (1960). Capacity of a burst-noise channel. *The Bell System Technical Journal*, 39(5), 1253-1265. DOI: `10.1002/j.1538-7305.1960.tb03959.x`
- Elliott, E. O. (1963). Estimates of error rates for codes on burst-noise channels. *The Bell System Technical Journal*, 42(5), 1977-1997. DOI: `10.1002/j.1538-7305.1963.tb00955.x`

## Reproducible Verification

Compiled and verified across three strict C++17 build configurations with byte-identical `results.json` output (`diff -u` exit `0`, `383/383` assertions, `0` failures, `10/10` live `-DNDEBUG` negative mutation controls caught without `<cassert>`):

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

- `whittle_aoi_kinematic_and_whale_guarded_mtu_knapsack`: **ADOPT_CANDIDATE_UPSTREAM_OF_MATHDOT_STATE_CODER**
- `smallest_three_so3_and_tangent_residual_with_escape`: **ADOPT_CANDIDATE_COMPLEMENTS_SCALAR_MATHDOT_STATE_CODER**
- `cross_tick_diagonal_sliding_interleaver`: **ADOPT_CANDIDATE_INTERLEAVER_OVER_MATHDOT_REPAIR**
- `duplicate_block_gf256_or_scalar_dpcm_classes`: **REFUSE_ALREADY_COVERED_BY_MATHDOT_NETWORK**
- `naive_greedy_pure_aoi_open_loop_euler_vandermonde_intra_fec`: **REFUSE_PROVEN_FAILURE_MODES**
- `kernel_ecn_pacing_and_live_wan_mtu_path_discovery`: **HOLD_CPU_SYNTHETIC_CHANNEL_STUDY_ONLY**
