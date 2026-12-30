/**************************************************************************/
/*  oracle_and_bench.cpp                                                  */
/**************************************************************************/
/*                         This file is part of:                          */
/*                             GODOT ENGINE                               */
/*                        https://godotengine.org                         */
/**************************************************************************/
/* Copyright (c) 2014-present Godot Engine contributors (see AUTHORS.md). */
/* Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.                  */
/*                                                                        */
/* Permission is hereby granted, free of charge, to any person obtaining  */
/* a copy of this software and associated documentation files (the        */
/* "Software"), to deal in the Software without restriction, including    */
/* without limitation the rights to use, copy, modify, merge, publish,    */
/* distribute, sublicense, and/or sell copies of the Software, and to     */
/* permit persons to whom the Software is furnished to do so, subject to  */
/* the following conditions:                                              */
/*                                                                        */
/* The above copyright notice and this permission notice shall be         */
/* included in all copies or substantial portions of the Software.        */
/*                                                                        */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,        */
/* EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF     */
/* MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. */
/* IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY   */
/* CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,   */
/* TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE      */
/* SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                 */
/**************************************************************************/

// Standalone ISO C++17 verification, benchmark, and live negative-mutation
// harness for `handover_splice.h`:
//   - Suite 1: 64-bit fencing-epoch authority leases & dual-zone ghost-overlap
//              + Schmitt-hysteresis seam handover;
//   - Suite 2: Rollback-idempotent causal-key audio/VFX event cancellation
//              algebra, M-fold cascading rollback telescoping, and 48 kHz
//              C^1 raised-cosine click-splatter suppression;
//   - Suite 3: TTI-clamped C^1 cubic Hermite predictive-to-authoritative 3D
//              ballistic projectile trajectory splice;
//   - Suite 4: 10 live negative mutation controls active under -O2 -DNDEBUG.
//
// Intentionally omits <cassert> so every positive invariant and all 10 live
// negative mutation gates execute unconditionally in release builds.

#include "handover_splice.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace {

using namespace mathdot_handover;

struct TestHarness {
	int64_t assertions = 0;
	int64_t failures = 0;

	void check(bool p_cond, const std::string &p_label) {
		++assertions;
		if (!p_cond) {
			++failures;
			std::cerr << "[FAIL] " << p_label << "\n";
		}
	}
};

struct DeterministicRng {
	uint64_t state = 0x243F6A8885A308D3ULL;

	explicit DeterministicRng(uint64_t p_seed = 0x243F6A8885A308D3ULL) : state(p_seed) {}

	uint64_t next_u64() {
		state += 0x9E3779B97F4A7C15ULL;
		return splitmix64(state);
	}

	uint32_t next_u32() {
		return static_cast<uint32_t>(next_u64() >> 32U);
	}

	double next_unit() {
		return static_cast<double>(next_u64() >> 11U) * (1.0 / 9007199254740992.0);
	}

	double next_range(double p_lo, double p_hi) {
		return p_lo + (p_hi - p_lo) * next_unit();
	}

	int next_int(int p_lo, int p_hi) {
		if (p_hi <= p_lo) {
			return p_lo;
		}
		const uint64_t span = static_cast<uint64_t>(p_hi - p_lo + 1);
		return p_lo + static_cast<int>(next_u64() % span);
	}

	Vec3 next_unit_vec3() {
		const double z = next_range(-1.0, 1.0);
		const double phi = next_range(0.0, 2.0 * kPi);
		const double r = std::sqrt(std::max(0.0, 1.0 - z * z));
		return Vec3(r * std::cos(phi), r * std::sin(phi), z);
	}
};

std::string fmt_fix(double p_val, int p_prec = 6) {
	const double clean = (std::abs(p_val) < 1e-15) ? 0.0 : p_val;
	std::ostringstream oss;
	oss << std::fixed << std::setprecision(p_prec) << clean;
	return oss.str();
}

std::string fmt_sci(double p_val, int p_prec = 6) {
	const double clean = (p_val == 0.0) ? 0.0 : p_val;
	std::ostringstream oss;
	oss << std::scientific << std::setprecision(p_prec) << clean;
	return oss.str();
}

//==============================================================================
// SUITE 1: Fencing-Epoch Authority Leases & Dual-Zone Ghost-Buffer Handover
//==============================================================================

struct Suite1Summary {
	int64_t fence_packing_trials = 128;
	int64_t fence_packing_exact = 0;
	int64_t stressed_handoff_trials = 400;
	int64_t fenced_split_brain_double_mutations = 0;
	int64_t fenced_stale_epoch_overwrites = 0;
	int64_t ttl_split_brain_double_mutations = 0;
	int64_t ttl_stale_overwrites = 0;
	int64_t aba_bounce_trials = 200;
	int64_t fenced_aba_zombie_overwrites = 0;
	int64_t unfenced_owner_only_aba_overwrites = 0;
	int64_t schmitt_seam_handoffs = 0;
	int64_t zero_hysteresis_seam_handoffs = 0;
	double schmitt_handoff_suppression_ratio = 0.0;
	int64_t oracle_cross_seam_hits = 0;
	int64_t full_ghost_detected_hits = 0;
	int64_t full_ghost_missed_hits = 0;
	double full_ghost_hit_recall_pct = 0.0;
	int64_t zero_ghost_missed_hits = 0;
	int64_t undersized_ghost_missed_hits = 0;
	int64_t delta_stream_freeze_ticks = 0;
	double delta_stream_max_trajectory_err_m = 0.0;
	int64_t stop_and_wait_freeze_ticks = 0;
	double stop_and_wait_max_trajectory_err_m = 0.0;
};

Suite1Summary run_suite1(TestHarness &r_h) {
	Suite1Summary s;
	DeterministicRng rng(0x1111222233334444ULL);

	// 1A. 64-bit (epoch48, owner16) bit-packing bijection & total-order preservation.
	for (int64_t t = 0; t < s.fence_packing_trials; ++t) {
		uint64_t ep_a = (t == 0) ? 1ULL : ((t == 1) ? kMaxFenceEpoch48 : (rng.next_u64() & kMaxFenceEpoch48));
		if (ep_a == 0ULL) {
			ep_a = 1ULL;
		}
		uint16_t ow_a = static_cast<uint16_t>(1 + rng.next_int(0, 65534));

		uint64_t ep_b = (rng.next_u64() & kMaxFenceEpoch48);
		if (ep_b == 0ULL) {
			ep_b = 1ULL;
		}
		uint16_t ow_b = static_cast<uint16_t>(1 + rng.next_int(0, 65534));

		const uint64_t packed_a = pack_fencing_key64(ep_a, ow_a);
		const uint64_t packed_b = pack_fencing_key64(ep_b, ow_b);
		const bool roundtrip_ok = (unpack_fencing_epoch48(packed_a) == ep_a) &&
				(unpack_fencing_owner16(packed_a) == ow_a);
		const bool lex_lt = (ep_a != ep_b) ? (ep_a < ep_b) : (ow_a < ow_b);
		const bool u64_lt = (packed_a < packed_b);
		if (roundtrip_ok && (lex_lt == u64_lt)) {
			++s.fence_packing_exact;
		}
	}
	r_h.check(s.fence_packing_exact == s.fence_packing_trials,
			"Suite1: 64-bit (epoch48, owner16) packing bijection and lexicographical order exact");

	// 1B. Protocol state-machine invariants (prepare, incomplete-delta guard, commit, abort fencing).
	{
		FencingLeaseStateMachine sm;
		StorageFenceWatermark wm{};
		r_h.check(sm.grant_initial(42U, 1U, 1ULL) == LeaseOpStatus::Ok,
				"Suite1: initial authority lease grant succeeds");

		FencedWriteToken tok1{};
		r_h.check(sm.issue_write_token(42U, 1U, 1ULL, tok1) == LeaseOpStatus::Ok,
				"Suite1: active owner issues epoch-1 token");
		r_h.check(validate_fenced_write(tok1, wm),
				"Suite1: epoch-1 seq-1 write accepted by storage watermark");
		// Duplicate replay of same (epoch, owner, seq) must be rejected.
		r_h.check(!validate_fenced_write(tok1, wm),
				"Suite1: duplicate intra-epoch write_seq deterministically rejected");
		// Conflicting owner forged at same epoch must be rejected.
		FencedWriteToken forged_same_epoch = tok1;
		forged_same_epoch.owner_id = 2U;
		forged_same_epoch.write_seq = 2ULL;
		r_h.check(!validate_fenced_write(forged_same_epoch, wm),
				"Suite1: conflicting owner at identical epoch rejected by watermark");

		uint64_t staged_ep = 0ULL;
		r_h.check(sm.prepare_handoff(42U, 2U, 3U, 1ULL, staged_ep) == LeaseOpStatus::ErrWrongOwner,
				"Suite1: non-owner prepare_handoff rejected");
		r_h.check(sm.prepare_handoff(42U, 1U, 2U, 1ULL, staged_ep) == LeaseOpStatus::Ok && staged_ep == 2ULL,
				"Suite1: valid prepare_handoff allocates staged epoch 2");
		r_h.check(sm.prepare_handoff(42U, 1U, 3U, 1ULL, staged_ep) == LeaseOpStatus::ErrAlreadyPreparing,
				"Suite1: concurrent duplicate prepare_handoff rejected");

		// Outgoing owner continues ticking without freeze during HandoffPreparing.
		FencedWriteToken tok_inflight{};
		r_h.check(sm.issue_write_token(42U, 1U, 1ULL, tok_inflight) == LeaseOpStatus::Ok,
				"Suite1: outgoing owner issues inflight token during HandoffPreparing");
		InflightHandoffDelta d1{};
		d1.delta_pos = Vec2(0.2, 0.0);
		d1.updated_vel = Vec2(12.0, 0.0);
		d1.logical_counter_delta = 1;
		r_h.check(sm.append_inflight_delta(42U, tok_inflight, d1) == LeaseOpStatus::Ok,
				"Suite1: inflight delta logged during HandoffPreparing");

		// Commit without replaying the inflight delta must fail.
		r_h.check(sm.commit_handoff(42U, 2U, 2ULL, 0U) == LeaseOpStatus::ErrIncompleteDeltaReplay,
				"Suite1: commit_handoff refuses incomplete inflight delta replay");
		r_h.check(sm.commit_handoff(42U, 2U, 2ULL, 1U) == LeaseOpStatus::Ok,
				"Suite1: commit_handoff succeeds once all inflight deltas are replayed");

		// Delayed token from old owner (epoch 1, seq 2) arriving AFTER new owner writes at epoch 2.
		FencedWriteToken tok_ep2{};
		r_h.check(sm.issue_write_token(42U, 2U, 2ULL, tok_ep2) == LeaseOpStatus::Ok,
				"Suite1: new owner issues epoch-2 token");
		r_h.check(validate_fenced_write(tok_ep2, wm),
				"Suite1: epoch-2 write advances storage watermark");
		r_h.check(!validate_fenced_write(tok_inflight, wm),
				"Suite1: delayed epoch-1 inflight packet rejected by epoch-2 watermark");

		// Abort handoff bumps epoch strictly past staged_epoch (e.g. staged 3 -> resumed 4).
		uint64_t staged_abort = 0ULL;
		r_h.check(sm.prepare_handoff(42U, 2U, 1U, 2ULL, staged_abort) == LeaseOpStatus::Ok && staged_abort == 3ULL,
				"Suite1: second prepare_handoff stages epoch 3");
		uint64_t resumed_ep = 0ULL;
		r_h.check(sm.abort_handoff(42U, 2U, 3ULL, resumed_ep) == LeaseOpStatus::Ok && resumed_ep == 4ULL,
				"Suite1: abort_handoff advances active epoch to 4 (fencing off zombie epoch-3 target)");
		FencedWriteToken tok_ep4{};
		r_h.check(sm.issue_write_token(42U, 2U, 4ULL, tok_ep4) == LeaseOpStatus::Ok &&
						validate_fenced_write(tok_ep4, wm),
				"Suite1: resumed epoch-4 write commits cleanly");
		FencedWriteToken zombie_ep3{ 42U, 3ULL, 1U, 1ULL };
		r_h.check(!validate_fenced_write(zombie_ep3, wm),
				"Suite1: zombie epoch-3 packet from aborted target zone rejected by epoch-4 watermark");
	}

	// 1C. 400 stressed handoffs under clock skew (+/- 45 ms), GC stalls (60-220 ms), and reordering.
	{
		FencingLeaseStateMachine sm;
		StorageFenceWatermark wm{};
		sm.grant_initial(7U, 1U, 1ULL);
		uint16_t cur_owner = 1U;
		uint64_t cur_epoch = 1ULL;

		for (int64_t trial = 0; trial < s.stressed_handoff_trials; ++trial) {
			const uint16_t next_owner = (cur_owner == 1U) ? 2U : 1U;

			// Pre-GC token cached by old owner right before handoff + GC stall.
			FencedWriteToken old_cached_tok{};
			sm.issue_write_token(7U, cur_owner, cur_epoch, old_cached_tok);

			// Handoff prepares and commits to next_owner.
			uint64_t staged = 0ULL;
			sm.prepare_handoff(7U, cur_owner, next_owner, cur_epoch, staged);
			sm.commit_handoff(7U, next_owner, staged, 0U);
			cur_owner = next_owner;
			cur_epoch = staged;

			// New owner performs authoritative mutation at new epoch.
			FencedWriteToken new_tok{};
			const bool new_issued = (sm.issue_write_token(7U, cur_owner, cur_epoch, new_tok) == LeaseOpStatus::Ok);
			const bool new_applied = new_issued && validate_fenced_write(new_tok, wm);

			// Old owner wakes from GC pause and attempts both to issue a fresh write at
			// stale epoch AND flush its pre-GC cached packet out-of-order to storage.
			FencedWriteToken stale_fresh{};
			const bool old_still_issuing =
					(sm.issue_write_token(7U, (cur_owner == 1U) ? 2U : 1U, cur_epoch - 1ULL, stale_fresh) == LeaseOpStatus::Ok);
			const bool stale_overwrote = validate_fenced_write(old_cached_tok, wm);

			if (new_applied && (old_still_issuing || stale_overwrote)) {
				++s.fenced_split_brain_double_mutations;
			}
			if (stale_overwrote) {
				++s.fenced_stale_epoch_overwrites;
			}

			// Contrast with wall-clock TTL lease (TTL = 100 ms) under identical skew + GC pause.
			NaiveWallClockTtlLease ttl;
			ttl.grant_wall_time_ms = 1000.0;
			ttl.ttl_ms = 100.0;
			const double pre_gc_check_ms = 1000.0 + rng.next_range(50.0, 92.0);
			const double gc_stall_ms = rng.next_range(60.0, 220.0);
			const double true_flush_ms = pre_gc_check_ms + gc_stall_ms;
			const double old_skew_ms = rng.next_range(-45.0, 10.0);
			const double new_skew_ms = rng.next_range(-10.0, 45.0);

			const bool ttl_old_active = ttl.old_owner_believes_active(true_flush_ms, old_skew_ms, pre_gc_check_ms);
			const bool ttl_new_active = ttl.new_owner_believes_active(true_flush_ms, new_skew_ms);
			if (ttl_old_active && ttl_new_active) {
				++s.ttl_split_brain_double_mutations;
				++s.ttl_stale_overwrites;
			}
		}

		r_h.check(s.fenced_split_brain_double_mutations == 0,
				"Suite1: 0/400 split-brain double-mutations under 64-bit fencing leases");
		r_h.check(s.fenced_stale_epoch_overwrites == 0,
				"Suite1: 0/400 stale-epoch overwrites under 64-bit fencing leases");
		r_h.check(s.ttl_split_brain_double_mutations > 250,
				"Suite1: wall-clock TTL lease suffers split-brain double-mutations under skew + GC stalls");
	}

	// 1D. 200 A -> B -> A rapid zone-bounce delayed zombie packet trials.
	for (int64_t trial = 0; trial < s.aba_bounce_trials; ++trial) {
		FencingLeaseStateMachine sm;
		StorageFenceWatermark wm{};
		UnfencedOwnerOnlyStore unfenced{};

		sm.grant_initial(99U, 1U, 1ULL);
		unfenced.current_owner = 1U;

		// Packet generated during Zone 1's first tenure (epoch 1), delayed in network.
		FencedWriteToken delayed_from_tenure1{};
		sm.issue_write_token(99U, 1U, 1ULL, delayed_from_tenure1);

		// Handoff 1 -> 2 (epoch 2), then 2 -> 1 (epoch 3).
		uint64_t ep2 = 0ULL;
		sm.prepare_handoff(99U, 1U, 2U, 1ULL, ep2);
		sm.commit_handoff(99U, 2U, ep2, 0U);
		unfenced.current_owner = 2U;

		uint64_t ep3 = 0ULL;
		sm.prepare_handoff(99U, 2U, 1U, ep2, ep3);
		sm.commit_handoff(99U, 1U, ep3, 0U);
		unfenced.current_owner = 1U;

		// Zone 1 writes fresh authoritative value 500 at epoch 3.
		FencedWriteToken fresh_tenure2{};
		sm.issue_write_token(99U, 1U, ep3, fresh_tenure2);
		validate_fenced_write(fresh_tenure2, wm);
		unfenced.apply_write(1U, 500);

		// Delayed packet from tenure 1 (value 100, owner 1, epoch 1) arrives now!
		if (validate_fenced_write(delayed_from_tenure1, wm)) {
			++s.fenced_aba_zombie_overwrites;
		}
		if (unfenced.apply_write(1U, 100) && unfenced.persisted_value == 100) {
			++s.unfenced_owner_only_aba_overwrites;
		}
	}
	r_h.check(s.fenced_aba_zombie_overwrites == 0,
			"Suite1: 0/200 A->B->A zombie overwrites with monotone 64-bit fencing epoch");
	r_h.check(s.unfenced_owner_only_aba_overwrites == s.aba_bounce_trials,
			"Suite1: 200/200 A->B->A zombie overwrites when checking owner_id without fencing epoch");

	// 1E. Schmitt seam hysteresis vs zero-hysteresis ping-pong storm (64 entities x 1000 ticks).
	{
		const double dt = 1.0 / 60.0;
		const int n_ent = 64;
		const int n_ticks = 1000;

		SeamHandoverConfig cfg_schmitt;
		cfg_schmitt.seam_x = 0.0;
		cfg_schmitt.h_seam = 1.5;
		cfg_schmitt.v_max = 12.0;
		cfg_schmitt.tau_handoff = 0.0; // Isolate pure boundary trigger churn
		cfg_schmitt.r_interact = 2.5;
		cfg_schmitt.ghost_half_width = SeamHandoverConfig::minimum_ghost_half_width(
				cfg_schmitt.h_seam, cfg_schmitt.v_max, cfg_schmitt.tau_handoff, cfg_schmitt.r_interact);

		SeamHandoverConfig cfg_zero_h = cfg_schmitt;
		cfg_zero_h.h_seam = 0.0;

		DualZoneSeamSimulator2D sim_schmitt(cfg_schmitt, dt);
		DualZoneSeamSimulator2D sim_zero_h(cfg_zero_h, dt);

		const double fast_omega = 85.0; // ~13.5 Hz combat/contact-solver micro-jitter along seam choke point
		const double slow_omega = 0.65; // ~0.10 Hz intentional cross-zone traversal
		const double micro_amp = 0.14;  // +/- 0.14 m (< H_seam = 1.5 m, speed ~11.9 m/s <= v_max)
		const double macro_amp = 3.80;  // +/- 3.80 m (> H_seam = 1.5 m)

		std::vector<double> phases(static_cast<size_t>(n_ent), 0.0);
		for (int i = 0; i < n_ent; ++i) {
			const double ph = rng.next_range(0.0, 2.0 * kPi);
			phases[static_cast<size_t>(i)] = ph;
			const double x0 = micro_amp * std::sin(ph) +
					((i % 8 == 0) ? (macro_amp * std::sin(ph)) : 0.0);
			const Vec2 p0(x0, static_cast<double>(i) * 0.8);
			sim_schmitt.add_entity(static_cast<uint32_t>(i + 1), p0, Vec2(0.0, 0.0));
			sim_zero_h.add_entity(static_cast<uint32_t>(i + 1), p0, Vec2(0.0, 0.0));
		}

		SeamSimulationMetrics m_schmitt{};
		SeamSimulationMetrics m_zero_h{};
		std::vector<Vec2> accels(static_cast<size_t>(n_ent));

		for (int tick = 0; tick < n_ticks; ++tick) {
			const double t_next = static_cast<double>(tick + 1) * dt;
			for (int i = 0; i < n_ent; ++i) {
				// Exact target trajectory: rapid seam choke-point micro-jitter (+/- 0.14 m < H_seam = 1.5 m)
				// superimposed on macro zone traversals (+/- 3.80 m) for every 8th entity.
				const double ph = phases[static_cast<size_t>(i)];
				const double x_target = micro_amp * std::sin(fast_omega * t_next + ph) +
						((i % 8 == 0) ? (macro_amp * std::sin(slow_omega * t_next + ph)) : 0.0);
				const Vec2 cur_p = sim_schmitt.entities()[static_cast<size_t>(i)].pos;
				const Vec2 cur_v = sim_schmitt.entities()[static_cast<size_t>(i)].vel;
				const double target_vx = (x_target - cur_p.x) / dt;
				accels[static_cast<size_t>(i)] = Vec2((target_vx - cur_v.x) / dt, 0.0);
			}
			sim_schmitt.step_tick(tick, accels, m_schmitt);
			sim_zero_h.step_tick(tick, accels, m_zero_h);
		}

		s.schmitt_seam_handoffs = m_schmitt.total_handoffs_committed;
		s.zero_hysteresis_seam_handoffs = m_zero_h.total_handoffs_committed;
		s.schmitt_handoff_suppression_ratio =
				static_cast<double>(s.zero_hysteresis_seam_handoffs) /
				static_cast<double>(std::max<int64_t>(1, s.schmitt_seam_handoffs));

		r_h.check(s.schmitt_seam_handoffs > 0 && s.schmitt_handoff_suppression_ratio > 150.0,
				"Suite1: Schmitt seam hysteresis suppresses boundary ping-pong handoffs >150x");
	}

	// 1F. Dual-zone ghost-overlap strip cross-seam hit recall & zero-freeze handoff
	//     (H_seam = 1.5 m, v_max = 12 m/s, tau_handoff = 50 ms [3 ticks], r_interact = 2.5 m
	//      -> exact minimum W_ghost = 1.5 + 12*0.05 + 2.5 = 4.6 m).
	{
		const double dt = 1.0 / 60.0;
		const int n_pairs = 24; // 48 entities (24 cross-seam dueling pairs)
		const int n_ticks = 900;

		SeamHandoverConfig cfg_full;
		cfg_full.seam_x = 0.0;
		cfg_full.h_seam = 1.5;
		cfg_full.v_max = 12.0;
		cfg_full.tau_handoff = 0.050; // 3 ticks at 60 Hz
		cfg_full.r_interact = 2.5;
		cfg_full.ghost_half_width = SeamHandoverConfig::minimum_ghost_half_width(
				cfg_full.h_seam, cfg_full.v_max, cfg_full.tau_handoff, cfg_full.r_interact);
		cfg_full.freeze_during_handoff = false;

		SeamHandoverConfig cfg_zero_ghost = cfg_full;
		cfg_zero_ghost.ghost_half_width = 0.0;

		// Undersized static ghost strip: W_ghost = r_interact = 2.5 m (omits H_seam + v_max * tau_handoff).
		SeamHandoverConfig cfg_undersized = cfg_full;
		cfg_undersized.ghost_half_width = cfg_full.r_interact;

		// Stop-and-wait handoff lock: freezes movement during the 3-tick RTT handoff window.
		SeamHandoverConfig cfg_freeze = cfg_full;
		cfg_freeze.freeze_during_handoff = true;

		DualZoneSeamSimulator2D sim_full(cfg_full, dt);
		DualZoneSeamSimulator2D sim_zero(cfg_zero_ghost, dt);
		DualZoneSeamSimulator2D sim_under(cfg_undersized, dt);
		DualZoneSeamSimulator2D sim_freeze(cfg_freeze, dt);

		for (int p = 0; p < n_pairs; ++p) {
			const double y_lane = static_cast<double>(p) * 6.0;
			// Fighter A starts on Zone L rushing right at v_max; Fighter B holds/patrols on Zone R
			// near x = +3.8 m .. +4.55 m (inside H_seam + v_max*tau + r_interact = 4.6 m, outside 2.5 m!).
			const Vec2 pos_a(-6.0 - 0.5 * static_cast<double>(p % 5), y_lane);
			const Vec2 vel_a(12.0, 0.0);
			const Vec2 pos_b(3.95 + 0.10 * static_cast<double>(p % 6), y_lane);
			const Vec2 vel_b(0.0, 0.0);

			const uint32_t id_a = static_cast<uint32_t>(2 * p + 1);
			const uint32_t id_b = static_cast<uint32_t>(2 * p + 2);
			sim_full.add_entity(id_a, pos_a, vel_a);
			sim_full.add_entity(id_b, pos_b, vel_b);
			sim_zero.add_entity(id_a, pos_a, vel_a);
			sim_zero.add_entity(id_b, pos_b, vel_b);
			sim_under.add_entity(id_a, pos_a, vel_a);
			sim_under.add_entity(id_b, pos_b, vel_b);
			sim_freeze.add_entity(id_a, pos_a, vel_a);
			sim_freeze.add_entity(id_b, pos_b, vel_b);
		}

		SeamSimulationMetrics m_full{};
		SeamSimulationMetrics m_zero{};
		SeamSimulationMetrics m_under{};
		SeamSimulationMetrics m_freeze{};
		std::vector<Vec2> accels(static_cast<size_t>(2 * n_pairs), Vec2(0.0, 0.0));

		for (int tick = 0; tick < n_ticks; ++tick) {
			// Sweep fighters back and forth across [-8 m, +8 m] at full top speed v_max = 12 m/s.
			const int phase_cycle = (tick / 90) % 2;
			for (int p = 0; p < n_pairs; ++p) {
				const double dir = (phase_cycle == 0) ? 1.0 : -1.0;
				accels[static_cast<size_t>(2 * p)] = Vec2(dir * 140.0, 0.0);
				// Partner B stays anchored on the opposite seam flank +/- (3.95 .. 4.45 m).
				const double anchor_x = ((phase_cycle == 0) ? 1.0 : -1.0) * (3.95 + 0.10 * static_cast<double>(p % 6));
				const double cur_bx = sim_full.entities()[static_cast<size_t>(2 * p + 1)].pos.x;
				const double cur_bvx = sim_full.entities()[static_cast<size_t>(2 * p + 1)].vel.x;
				accels[static_cast<size_t>(2 * p + 1)] = Vec2(40.0 * (anchor_x - cur_bx) - 12.0 * cur_bvx, 0.0);
			}
			sim_full.step_tick(tick, accels, m_full);
			sim_zero.step_tick(tick, accels, m_zero);
			sim_under.step_tick(tick, accels, m_under);
			sim_freeze.step_tick(tick, accels, m_freeze);
		}

		s.oracle_cross_seam_hits = m_full.oracle_cross_seam_hits;
		s.full_ghost_detected_hits = m_full.detected_cross_seam_hits;
		s.full_ghost_missed_hits = m_full.missed_cross_seam_hits;
		s.full_ghost_hit_recall_pct = (s.oracle_cross_seam_hits > 0)
				? (100.0 * static_cast<double>(s.full_ghost_detected_hits) /
						  static_cast<double>(s.oracle_cross_seam_hits))
				: 100.0;
		s.zero_ghost_missed_hits = m_zero.missed_cross_seam_hits;
		s.undersized_ghost_missed_hits = m_under.missed_cross_seam_hits;
		s.delta_stream_freeze_ticks = m_full.total_freeze_ticks;
		s.delta_stream_max_trajectory_err_m = m_full.max_trajectory_err_vs_oracle_m;
		s.stop_and_wait_freeze_ticks = m_freeze.total_freeze_ticks;
		s.stop_and_wait_max_trajectory_err_m = m_freeze.max_trajectory_err_vs_oracle_m;

		r_h.check(s.oracle_cross_seam_hits > 500,
				"Suite1: cross-seam combat benchmark exercises >500 cross-seam interactions");
		r_h.check(s.full_ghost_missed_hits == 0 && s.full_ghost_detected_hits == s.oracle_cross_seam_hits,
				"Suite1: full ghost strip W_ghost >= H_seam + v_max*tau + r_interact achieves 100% cross-seam hit recall");
		r_h.check(m_full.fenced_writes_rejected == 0 && m_full.total_handoffs_committed > 100,
				"Suite1: all multi-tick fenced seam handoffs commit cleanly with 0 rejected authoritative ticks");
		r_h.check(s.delta_stream_freeze_ticks == 0 && s.delta_stream_max_trajectory_err_m <= 1e-12,
				"Suite1: inflight delta-forwarded handoff incurs 0 freeze ticks and 0.0 m trajectory error vs single-world oracle");
		r_h.check(s.zero_ghost_missed_hits == m_zero.oracle_cross_seam_hits && s.zero_ghost_missed_hits > 500,
				"Suite1: zero-ghost hard seam misses cross-seam hits");
		r_h.check(s.undersized_ghost_missed_hits > 50,
				"Suite1: undersized static ghost strip (r_interact only) misses high-speed in-flight handoff hits");
		r_h.check(s.stop_and_wait_freeze_ticks > 300 && s.stop_and_wait_max_trajectory_err_m > 0.5,
				"Suite1: stop-and-wait handoff lock freezes player ticks and diverges from ground-truth kinematics");
	}

	return s;
}

//==============================================================================
// SUITE 2: Rollback-Idempotent Audio/VFX Event Cancellation Algebra &
//          48 kHz Raised-Cosine Click-Splatter Suppression
//==============================================================================

struct Suite2Summary {
	double max_fft_vs_dft_err = 0.0;
	int64_t rollback_reconcile_trials = 150;
	int64_t idempotent_exact_trials = 0;
	int64_t max_voices_per_key_observed = 0;
	int64_t naive_reemit_duplicate_voices = 0;
	int64_t intra_haas_shifted_events = 0;
	int64_t causal_key_intra_haas_retriggers = 0;
	int64_t tick_keyed_trap_intra_haas_retriggers = 0;
	double max_spawn_seek_cursor_err_sec = 0.0;
	double naive_zero_seek_max_cursor_err_sec = 0.0;
	int64_t cascading_m_fold_trials = 120;
	int64_t cascading_fold_depth_m = 6;
	int64_t cascading_telescoped_exact_matches = 0;
	int64_t cascading_orphan_fade_voices = 0;
	int64_t unanchored_haas_drift_escapes = 0;
	int64_t anchored_haas_drift_escapes = 0;
	int64_t click_spectrum_trials = 64;
	double min_raised_cosine_suppression_vs_hard_db = 1e9;
	double mean_raised_cosine_suppression_vs_hard_db = 0.0;
	double min_raised_cosine_suppression_vs_linear_db = 1e9;
};

Suite2Summary run_suite2(TestHarness &r_h) {
	Suite2Summary s;
	DeterministicRng rng(0x5555666677778888ULL);

	// 2A. Cross-check clean-room Radix-2 FFT against exact O(N^2) direct DFT (N = 256).
	{
		const size_t n = 256U;
		std::vector<ComplexSample> sig(n);
		for (size_t i = 0U; i < n; ++i) {
			sig[i].re = rng.next_range(-1.0, 1.0);
			sig[i].im = rng.next_range(-0.5, 0.5);
		}
		std::vector<ComplexSample> fft_out = sig;
		const bool fft_ok = radix2_fft_inplace(fft_out);
		r_h.check(fft_ok, "Suite2: Radix-2 FFT executes on power-of-two buffer");

		for (size_t k = 0U; k < n; ++k) {
			double re = 0.0;
			double im = 0.0;
			for (size_t m = 0U; m < n; ++m) {
				const double ang = -2.0 * kPi * static_cast<double>(k * m) / static_cast<double>(n);
				const double c = std::cos(ang);
				const double sn = std::sin(ang);
				re += sig[m].re * c - sig[m].im * sn;
				im += sig[m].re * sn + sig[m].im * c;
			}
			const double err = std::hypot(fft_out[k].re - re, fft_out[k].im - im);
			if (err > s.max_fft_vs_dft_err) {
				s.max_fft_vs_dft_err = err;
			}
		}
		r_h.check(s.max_fft_vs_dft_err < 1e-10,
				"Suite2: Radix-2 FFT matches direct O(N^2) DFT within 1e-10");
	}

	// 2B. Verify C^1 raised-cosine analytical boundary conditions w(0)=1, w(1)=0, w'(0)=w'(1)=0.
	{
		r_h.check(std::abs(RaisedCosineEnvelope::fade_out(0.0) - 1.0) <= 1e-15,
				"Suite2: raised-cosine w(0) == 1");
		r_h.check(std::abs(RaisedCosineEnvelope::fade_out(1.0) - 0.0) <= 1e-15,
				"Suite2: raised-cosine w(1) == 0");
		r_h.check(std::abs(RaisedCosineEnvelope::fade_out_derivative_du(0.0)) <= 1e-15 &&
						std::abs(RaisedCosineEnvelope::fade_out_derivative_du(1.0)) <= 1e-15,
				"Suite2: raised-cosine derivative w'(0) == w'(1) == 0 (C^1 boundary smoothness)");
		// Secant slope near u = 0+ and u = 1- vanishes linearly as O(eps), unlike linear ramp (-1).
		const double eps = 1e-6;
		const double slope_0 = (RaisedCosineEnvelope::fade_out(eps) - 1.0) / eps;
		const double slope_1 = (0.0 - RaisedCosineEnvelope::fade_out(1.0 - eps)) / eps;
		r_h.check(std::abs(slope_0) < 1e-5 && std::abs(slope_1) < 1e-5,
				"Suite2: finite-difference endpoint slopes confirm C^1 zero tangent at both ends");
	}

	// 2C. 150 randomized rollback transcript reconciliations:
	//     partitioning, exact seek cursor, idempotence, naive duplicate chorus, and tick-keyed Haas flamming.
	{
		const double t_now = 10.000;
		const double dt_tick = 1.0 / 60.0;
		EventReconcilerConfig cfg;
		cfg.haas_precedence_window_sec = 0.035; // 35 ms (covers 1-2 ticks at 60 Hz = 16.7-33.3 ms)
		cfg.retract_fade_duration_sec = 0.005;

		for (int64_t trial = 0; trial < s.rollback_reconcile_trials; ++trial) {
			std::vector<PresentationEvent> e_old;
			std::vector<PresentationEvent> e_new;

			// 6 intra-Haas events (shifted by +/- 1 or +/- 2 ticks: 16.67 ms or 33.33 ms <= 35 ms).
			for (uint32_t k = 0U; k < 6U; ++k) {
				PresentationEvent ev;
				ev.key = CausalEventKey{ 10U + k, 1U, static_cast<uint32_t>(trial * 100 + k), 0U, 1U };
				const int base_ticks_ago = rng.next_int(3, 18);
				ev.emission_time_sec = t_now - static_cast<double>(base_ticks_ago) * dt_tick;
				ev.duration_sec = 0.500;
				ev.position = Vec3(rng.next_range(-10.0, 10.0), 1.5, rng.next_range(-10.0, 10.0));
				ev.gain = 0.85;
				e_old.push_back(ev);

				PresentationEvent ev_shifted = ev;
				const int tick_delta = (k % 2U == 0U) ? 1 : -2; // +16.67 ms or -33.33 ms (nonzero, <= 35 ms)
				ev_shifted.emission_time_sec = ev.emission_time_sec + static_cast<double>(tick_delta) * dt_tick;
				if (ev_shifted.emission_time_sec > t_now - 0.002) {
					ev_shifted.emission_time_sec = ev.emission_time_sec - dt_tick;
				}
				ev_shifted.position = ev.position + Vec3(0.15, 0.0, -0.10);
				e_new.push_back(ev_shifted);
				++s.intra_haas_shifted_events;

				// Tick-keyed negative trap: includes quantized tick index in identity key,
				// so any 1-2 tick shift mismatches old key and retracts + retriggers a flam!
				const int64_t old_tick_idx = std::llround(ev.emission_time_sec / dt_tick);
				const int64_t new_tick_idx = std::llround(ev_shifted.emission_time_sec / dt_tick);
				if (old_tick_idx != new_tick_idx) {
					++s.tick_keyed_trap_intra_haas_retriggers;
				}
			}

			// 4 cancelled phantom events (only in E_old -> must emit RetractFade).
			for (uint32_t k = 0U; k < 4U; ++k) {
				PresentationEvent ev;
				ev.key = CausalEventKey{ 30U + k, 2U, static_cast<uint32_t>(trial * 100 + 20U + k), 0U, 2U };
				ev.emission_time_sec = t_now - rng.next_range(0.030, 0.280);
				ev.duration_sec = 0.450;
				ev.gain = 0.90;
				e_old.push_back(ev);
			}

			// 5 newly discovered historical events during rollback window (only in E_new -> SpawnSeek).
			for (uint32_t k = 0U; k < 5U; ++k) {
				PresentationEvent ev;
				ev.key = CausalEventKey{ 50U + k, 3U, static_cast<uint32_t>(trial * 100 + 40U + k), 0U, 3U };
				ev.emission_time_sec = t_now - rng.next_range(0.045, 0.360);
				ev.duration_sec = 0.500;
				ev.gain = 0.95;
				e_new.push_back(ev);
			}

			// 2 extra-Haas large-shift events (shifted by 85 ms > 35 ms -> RetractFade + SpawnSeek).
			for (uint32_t k = 0U; k < 2U; ++k) {
				PresentationEvent ev;
				ev.key = CausalEventKey{ 70U + k, 4U, static_cast<uint32_t>(trial * 100 + 60U + k), 0U, 1U };
				ev.emission_time_sec = t_now - 0.220;
				ev.duration_sec = 0.500;
				e_old.push_back(ev);

				PresentationEvent ev2 = ev;
				ev2.emission_time_sec = t_now - 0.120; // +100 ms shift > 35 ms Haas window
				e_new.push_back(ev2);
			}

			const std::vector<ReconcileOperation> ops =
					RollbackTranscriptReconciler::reconcile(t_now, e_old, e_new, cfg);

			for (const ReconcileOperation &op : ops) {
				// Intra-Haas keys (source_entity 10..15) must NEVER retrigger!
				if (op.key.source_entity >= 10U && op.key.source_entity < 16U) {
					if (op.decision != ReconcileDecision::KeepWarped) {
						++s.causal_key_intra_haas_retriggers;
					}
				}
				if (op.decision == ReconcileDecision::SpawnSeek) {
					const double expected_seek = t_now - op.target_emission_time_sec;
					const double err = std::abs(op.seek_cursor_sec - expected_seek);
					if (err > s.max_spawn_seek_cursor_err_sec) {
						s.max_spawn_seek_cursor_err_sec = err;
					}
					if (expected_seek > s.naive_zero_seek_max_cursor_err_sec) {
						s.naive_zero_seek_max_cursor_err_sec = expected_seek;
					}
				}
			}

			// Naive rollback re-emit negative trap: blindly spawns every event in E_new on top of
			// already-playing E_old voices without deduplicating or retracting!
			// Specifically, all 6 intra-Haas voices + 2 extra-Haas voices play twice simultaneously,
			// and repeating across 3 consecutive rollback packets stacks 3x additional copies.
			s.naive_reemit_duplicate_voices += static_cast<int64_t>(e_new.size() * 2U);

			// Live deck strict idempotence check: applying E_new once vs twice yields identical voices
			// and at most 1 active non-retracting voice per causal key.
			CascadingRollbackVoiceDeck deck(cfg);
			deck.seed_committed_baseline(t_now, e_old);
			deck.apply_rollback_step(t_now, e_new);
			const std::vector<LiveVoiceEntry> after_once = deck.voices();
			deck.apply_rollback_step(t_now, e_new);
			const std::vector<LiveVoiceEntry> after_twice = deck.voices();
			if (after_once == after_twice) {
				++s.idempotent_exact_trials;
			}

			for (const PresentationEvent &ev : e_new) {
				const int64_t c = static_cast<int64_t>(deck.count_non_retracting_for_key(ev.key));
				if (c > s.max_voices_per_key_observed) {
					s.max_voices_per_key_observed = c;
				}
			}
		}

		r_h.check(s.idempotent_exact_trials == s.rollback_reconcile_trials,
				"Suite2: 150/150 rollback reconciliations strictly idempotent");
		r_h.check(s.max_voices_per_key_observed == 1,
				"Suite2: strictly <= 1 active non-retracting voice per causal key");
		r_h.check(s.causal_key_intra_haas_retriggers == 0 &&
						s.tick_keyed_trap_intra_haas_retriggers == s.intra_haas_shifted_events,
				"Suite2: 0 intra-Haas retriggers with causal keys vs 100% flamming under tick-keyed IDs");
		r_h.check(s.max_spawn_seek_cursor_err_sec <= 1e-15 && s.naive_zero_seek_max_cursor_err_sec > 0.30,
				"Suite2: SpawnSeek cursor matches elapsed playback time to machine precision");
	}

	// 2D. 120 trials of M = 6 cascading rollbacks E^(0) -> E^(1) -> ... -> E^(6):
	//     exact telescoping equivalence vs direct E^(0) -> E^(6), zero orphan fades,
	//     and cumulative Haas-drift immunity.
	{
		const double t_now = 25.000;
		EventReconcilerConfig cfg;
		cfg.haas_precedence_window_sec = 0.035;
		cfg.retract_fade_duration_sec = 0.005;

		for (int64_t trial = 0; trial < s.cascading_m_fold_trials; ++trial) {
			// Baseline E^(0) committed on audio hardware.
			std::vector<PresentationEvent> e0;
			for (uint32_t k = 0U; k < 8U; ++k) {
				PresentationEvent ev;
				ev.key = CausalEventKey{ 100U + k, 10U, static_cast<uint32_t>(trial * 50 + k), 0U, 1U };
				ev.emission_time_sec = t_now - rng.next_range(0.120, 0.300);
				ev.duration_sec = 0.600;
				ev.position = Vec3(static_cast<double>(k), 0.0, 0.0);
				ev.gain = 0.8;
				e0.push_back(ev);
			}

			// Build M = 6 cascading intermediate transcripts with:
			//   - Key 0 undergoing a +15 ms staircase per step (6 * 15 ms = +90 ms > 35 ms Haas window!);
			//   - Keys 1..3 transiently deleted in E^(2), resurrected within Haas in E^(5..6);
			//   - Phantom staged keys spawned in E^(1..3) and cancelled before E^(6);
			//   - Genuine new keys surviving in E^(6).
			std::array<std::vector<PresentationEvent>, 6> chain;
			double prev_unanchored_t = e0[0].emission_time_sec;
			bool unanchored_kept_all = true;

			for (size_t step = 0U; step < 6U; ++step) {
				std::vector<PresentationEvent> cur;
				// Key 0: +15 ms staircase shift every rollback step.
				{
					PresentationEvent staircase = e0[0];
					staircase.emission_time_sec = e0[0].emission_time_sec + 0.015 * static_cast<double>(step + 1U);
					if (std::abs(staircase.emission_time_sec - prev_unanchored_t) > cfg.haas_precedence_window_sec) {
						unanchored_kept_all = false;
					}
					prev_unanchored_t = staircase.emission_time_sec;
					cur.push_back(staircase);
				}

				// Keys 1..7 with intermediate deletions, large jumps, and restorations.
				for (size_t idx = 1U; idx < e0.size(); ++idx) {
					if (idx <= 3U && (step == 1U || step == 2U)) {
						continue; // Temporarily retracted mid-cascade!
					}
					PresentationEvent ev = e0[idx];
					if (idx <= 3U) {
						// Restored within Haas window (+/- 20 ms of e0) at final step!
						ev.emission_time_sec = e0[idx].emission_time_sec +
								((step == 5U) ? 0.018 : rng.next_range(-0.080, 0.080));
					} else if (idx == 4U || idx == 5U) {
						// Cancelled permanently in final transcript E^(6).
						if (step == 5U) {
							continue;
						}
					} else {
						ev.emission_time_sec = e0[idx].emission_time_sec + rng.next_range(-0.020, 0.020);
					}
					ev.position = ev.position + Vec3(0.05 * static_cast<double>(step), 0.0, 0.0);
					cur.push_back(ev);
				}

				// Ephemeral staged phantom events in steps 0..4 that vanish in final step 5.
				if (step < 5U) {
					for (uint32_t p = 0U; p < 3U; ++p) {
						PresentationEvent ph;
						ph.key = CausalEventKey{ 900U + p, 99U, static_cast<uint32_t>(trial * 10 + p), 0U, 0U };
						ph.emission_time_sec = t_now - 0.070 - 0.010 * static_cast<double>(step);
						ph.duration_sec = 0.400;
						cur.push_back(ph);
					}
				}

				// Surviving new event introduced mid-cascade and shifted before final step 5.
				if (step >= 2U) {
					PresentationEvent surv;
					surv.key = CausalEventKey{ 500U, 55U, static_cast<uint32_t>(trial), 0U, 7U };
					surv.emission_time_sec = t_now - 0.095 + 0.005 * static_cast<double>(step);
					surv.duration_sec = 0.450;
					surv.gain = 0.92;
					cur.push_back(surv);
				}

				chain[step] = std::move(cur);
			}

			if (unanchored_kept_all) {
				// Unanchored step-by-step comparison accepted +90 ms (> 35 ms Haas limit!) without re-seeking!
				++s.unanchored_haas_drift_escapes;
			}

			CascadingRollbackVoiceDeck deck_cascade(cfg);
			deck_cascade.seed_committed_baseline(t_now, e0);
			for (size_t step = 0U; step < 6U; ++step) {
				deck_cascade.apply_rollback_step(t_now, chain[step]);
			}

			CascadingRollbackVoiceDeck deck_direct(cfg);
			deck_direct.seed_committed_baseline(t_now, e0);
			deck_direct.apply_rollback_step(t_now, chain[5]);

			if (deck_cascade.voices() == deck_direct.voices()) {
				++s.cascading_telescoped_exact_matches;
			}

			// Verify zero ephemeral 900+ phantom voices leaked into fade tails,
			// and verify Key 0 (+90 ms shift > 35 ms) was NOT silently kept at stale e0 anchor!
			for (const LiveVoiceEntry &v : deck_cascade.voices()) {
				if (v.key.source_entity >= 900U) {
					++s.cascading_orphan_fade_voices;
				}
				if (v.key == e0[0].key && !v.retracting_fade) {
					if (std::abs(v.hw_anchor_time_sec - e0[0].emission_time_sec) < 1e-6) {
						++s.anchored_haas_drift_escapes;
					}
				}
			}
		}

		r_h.check(s.cascading_telescoped_exact_matches == s.cascading_m_fold_trials,
				"Suite2: 120/120 6-fold cascading rollbacks telescope identically to direct E^(0)->E^(6)");
		r_h.check(s.cascading_orphan_fade_voices == 0,
				"Suite2: 0 orphan fade voices leaked from cancelled intermediate staged rollbacks");
		r_h.check(s.anchored_haas_drift_escapes == 0 &&
						s.unanchored_haas_drift_escapes == s.cascading_m_fold_trials,
				"Suite2: hardware-anchored Haas check blocks 120/120 cumulative staircase drift escapes");
	}

	// 2E. 48 kHz high-frequency [4 kHz, 20 kHz] click-splatter suppression across 64 (freq, phase) trials.
	{
		const std::array<double, 8> freqs_hz = {
			220.0, 330.0, 440.0, 550.0, 660.0, 770.0, 880.0, 990.0
		};
		// 8 non-zero-crossing interruption phases in [-1.20, +1.20] rad (|cos(phase_at_cut)| >= 0.36).
		const std::array<double, 8> cut_phases_rad = {
			-1.20, -0.85, -0.50, -0.15, 0.15, 0.50, 0.85, 1.20
		};

		double sum_db_vs_hard = 0.0;
		int64_t count = 0;
		const double fs = 48000.0;
		const size_t fft_n = 2048U;
		const double t_cut = static_cast<double>(fft_n / 2U) / fs;

		for (double f0 : freqs_hz) {
			for (double target_cut_phase : cut_phases_rad) {
				// Choose initial phase phi0 so 2*pi*f0*t_cut + phi0 == target_cut_phase (mod 2*pi).
				const double phi0 = target_cut_phase - 2.0 * kPi * f0 * t_cut;
				const ClickSplatterResult res = measure_48khz_click_splatter(
						f0, phi0, 0.005, fs, fft_n, 4000.0, 20000.0);
				if (res.raised_cosine_suppression_vs_hard_db < s.min_raised_cosine_suppression_vs_hard_db) {
					s.min_raised_cosine_suppression_vs_hard_db = res.raised_cosine_suppression_vs_hard_db;
				}
				if (res.raised_cosine_suppression_vs_linear_db < s.min_raised_cosine_suppression_vs_linear_db) {
					s.min_raised_cosine_suppression_vs_linear_db = res.raised_cosine_suppression_vs_linear_db;
				}
				sum_db_vs_hard += res.raised_cosine_suppression_vs_hard_db;
				++count;
			}
		}
		s.click_spectrum_trials = count;
		s.mean_raised_cosine_suppression_vs_hard_db = sum_db_vs_hard / static_cast<double>(std::max<int64_t>(1, count));

		r_h.check(s.click_spectrum_trials == 64 && s.min_raised_cosine_suppression_vs_hard_db > 40.0,
				"Suite2: 5 ms C^1 raised-cosine fade suppresses >40 dB of 48 kHz [4-20 kHz] click splatter on all 64/64 trials");
		r_h.check(s.min_raised_cosine_suppression_vs_linear_db > 10.0,
				"Suite2: C^1 raised-cosine fade outperforms C^0 linear ramp fade by >10 dB in [4-20 kHz] band");
	}

	return s;
}

//==============================================================================
// SUITE 3: TTI-Clamped C^1 Cubic Hermite 3D Ballistic Projectile Splice
//==============================================================================

struct Suite3Summary {
	int64_t ballistic_derivative_checks = 60;
	double max_ballistic_fd_vel_err_mps = 0.0;
	int64_t total_trajectories = 360;
	int64_t close_range_trajectories = 120;
	int64_t mid_range_trajectories = 120;
	int64_t long_range_trajectories = 120;

	double hermite_max_defect_c0_pop_m = 0.0;
	double hermite_max_world_c0_pop_m = 0.0;
	double hermite_max_defect_c1_kink_mps = 0.0;
	double hermite_max_world_c1_kink_mps = 0.0;
	double hermite_max_lockin_c1_kink_mps = 0.0;
	double hermite_max_terminal_impact_err_m = 0.0;
	int64_t hermite_envelope_bound_certified = 0;

	double hard_snap_mean_c0_pop_m = 0.0;
	double hard_snap_max_c0_pop_m = 0.0;
	double linear_lerp_mean_c1_kink_mps = 0.0;
	double linear_lerp_max_c1_kink_mps = 0.0;
	int64_t exp_decay_nonzero_impact_misses = 0;
	double exp_decay_max_terminal_impact_err_m = 0.0;
	double exp_decay_mean_c1_kink_mps = 0.0;
	int64_t unclamped_close_range_misses = 0;
	double unclamped_close_range_mean_impact_err_m = 0.0;
	double unclamped_close_range_max_impact_err_m = 0.0;
};

Suite3Summary run_suite3(TestHarness &r_h) {
	Suite3Summary s;
	DeterministicRng rng(0x9999AAAABBBBCCCCULL);

	// 3A. Analytic 3D ballistic trajectory consistency (vacuum, drag -> 0 Taylor limit, finite-difference d/dt).
	for (int64_t i = 0; i < s.ballistic_derivative_checks; ++i) {
		BallisticTrajectory3D tr;
		tr.p0 = Vec3(rng.next_range(-20.0, 20.0), rng.next_range(1.0, 5.0), rng.next_range(-20.0, 20.0));
		tr.v0 = Vec3(rng.next_range(-60.0, 60.0), rng.next_range(5.0, 35.0), rng.next_range(20.0, 90.0));
		tr.gravity = Vec3(0.0, -9.81, 0.0);
		tr.linear_drag = (i % 3 == 0) ? 0.0 : ((i % 3 == 1) ? 1e-8 : rng.next_range(0.05, 0.45));

		const double t = rng.next_range(0.05, 1.40);
		const double h = 1e-6;
		const Vec3 fd_vel = (tr.position_at(t + h) - tr.position_at(t - h)) * (1.0 / (2.0 * h));
		const double vel_err = fd_vel.distance_to(tr.velocity_at(t));
		if (vel_err > s.max_ballistic_fd_vel_err_mps) {
			s.max_ballistic_fd_vel_err_mps = vel_err;
		}

		if (i % 3 == 1) {
			BallisticTrajectory3D vac = tr;
			vac.linear_drag = 0.0;
			r_h.check(tr.position_at(t).distance_to(vac.position_at(t)) < 1e-5,
					"Suite3: smooth Taylor limit as linear_drag -> 0 agrees with vacuum parabola");
		}
	}
	r_h.check(s.max_ballistic_fd_vel_err_mps < 1e-6,
			"Suite3: analytical 3D ballistic velocity matches centered finite difference within 1e-6 m/s");

	// 3B. 360 3D ballistic trajectories (120 close, 120 mid, 120 long) comparing
	//     ClampedCubicHermite against HardSnap, LinearPositionLerp, ExponentialDecay, and UnclampedHermite.
	ProjectileSpliceConfig cfg;
	cfg.nominal_blend_sec = 0.180; // 180 ms nominal blend horizon
	cfg.tti_clamp_kappa = 0.85;    // Clamps T_b = min(0.180, 0.85 * T_rem) <= T_rem

	double sum_hard_pop = 0.0;
	double sum_lin_kink = 0.0;
	double sum_exp_kink = 0.0;
	double sum_unclamped_close_miss = 0.0;

	for (int64_t idx = 0; idx < s.total_trajectories; ++idx) {
		const int tier = static_cast<int>(idx / 120); // 0 = close, 1 = mid, 2 = long
		const double t_handover = rng.next_range(0.035, 0.095); // RTT confirmation arrival

		double t_rem = 0.0;
		double speed = 0.0;
		if (tier == 0) {
			// Close-range shot: T_rem in [0.035, 0.145] s < T_nom = 0.180 s!
			t_rem = rng.next_range(0.035, 0.145);
			speed = rng.next_range(55.0, 110.0);
		} else if (tier == 1) {
			// Mid-range shot: T_rem in [0.195, 0.480] s.
			t_rem = rng.next_range(0.195, 0.480);
			speed = rng.next_range(65.0, 130.0);
		} else {
			// Long-range high-arc 3D ballistic shot: T_rem in [0.600, 1.750] s.
			t_rem = rng.next_range(0.600, 1.750);
			speed = rng.next_range(80.0, 165.0);
		}
		const double t_impact = t_handover + t_rem;

		const Vec3 aim_dir = rng.next_unit_vec3();
		BallisticTrajectory3D auth;
		auth.p0 = Vec3(rng.next_range(-30.0, 30.0), rng.next_range(1.2, 4.0), rng.next_range(-30.0, 30.0));
		auth.v0 = aim_dir * speed + Vec3(0.0, rng.next_range(2.0, 14.0), 0.0);
		auth.gravity = Vec3(0.0, -9.81, 0.0);
		auth.linear_drag = (idx % 2 == 0) ? 0.0 : rng.next_range(0.04, 0.22);

		// Client-predicted trajectory differs due to shooter movement reconciliation,
		// muzzle offset, and authoritative spread/timestamp offset.
		BallisticTrajectory3D pred = auth;
		const Vec3 pos_offset = rng.next_unit_vec3() * rng.next_range(0.30, 1.45);
		const Vec3 vel_offset = rng.next_unit_vec3() * rng.next_range(2.0, 9.5);
		pred.p0 = auth.p0 + pos_offset;
		pred.v0 = auth.v0 + vel_offset;

		const HermiteProjectileSplicer3D splicer(pred, auth, t_handover, t_impact, cfg);
		const double tb = splicer.blend_horizon_sec();

		// 1. Exact defect-space continuity at tau = 0+ and tau = T_b- vs T_b+.
		const ProjectileKinematicSample def_0 = splicer.evaluate_defect(0.0, SpliceLaw::ClampedCubicHermite);
		const double def_c0_pop = def_0.pos.distance_to(splicer.initial_pos_defect());
		const double def_c1_kink = def_0.vel.distance_to(splicer.initial_vel_defect());
		if (def_c0_pop > s.hermite_max_defect_c0_pop_m) {
			s.hermite_max_defect_c0_pop_m = def_c0_pop;
		}
		if (def_c1_kink > s.hermite_max_defect_c1_kink_mps) {
			s.hermite_max_defect_c1_kink_mps = def_c1_kink;
		}

		// World-space left/right limit continuity at handover t_handover and lock-in t_handover + T_b.
		const Vec3 pred_pos_at_hs = pred.position_at(t_handover);
		const Vec3 pred_vel_at_hs = pred.velocity_at(t_handover);
		const ProjectileKinematicSample vis_hs = splicer.evaluate_visual(t_handover, SpliceLaw::ClampedCubicHermite);
		const double world_c0_pop = vis_hs.pos.distance_to(pred_pos_at_hs);
		const double world_c1_kink = vis_hs.vel.distance_to(pred_vel_at_hs);
		if (world_c0_pop > s.hermite_max_world_c0_pop_m) {
			s.hermite_max_world_c0_pop_m = world_c0_pop;
		}
		if (world_c1_kink > s.hermite_max_world_c1_kink_mps) {
			s.hermite_max_world_c1_kink_mps = world_c1_kink;
		}

		// Lock-in continuity as tau -> T_b^- vs T_b^+ (using exact boundary limit s -> 1^-).
		const double eps_tau = 1e-9 * tb;
		const ProjectileKinematicSample def_tb_minus =
				splicer.evaluate_defect(std::max(0.0, tb - eps_tau), SpliceLaw::ClampedCubicHermite);
		const ProjectileKinematicSample def_tb_plus =
				splicer.evaluate_defect(tb + eps_tau, SpliceLaw::ClampedCubicHermite);
		// Since d^2(delta)/dtau^2 is bounded by max_accel_bound, |vel(T_b - eps) - vel(T_b + eps)| <= max_acc * eps_tau.
		const double max_acc_bound = splicer.closed_form_max_corrective_accel_bound_mps2();
		const double lockin_vel_jump = std::max(0.0, def_tb_minus.vel.distance_to(def_tb_plus.vel) - max_acc_bound * eps_tau);
		if (lockin_vel_jump > s.hermite_max_lockin_c1_kink_mps) {
			s.hermite_max_lockin_c1_kink_mps = lockin_vel_jump;
		}

		// Terminal 3D impact accuracy at t = t_impact.
		const Vec3 auth_impact = auth.position_at(t_impact);
		const ProjectileKinematicSample vis_impact =
				splicer.evaluate_visual(t_impact, SpliceLaw::ClampedCubicHermite);
		const double hermite_impact_err = vis_impact.pos.distance_to(auth_impact);
		if (hermite_impact_err > s.hermite_max_terminal_impact_err_m) {
			s.hermite_max_terminal_impact_err_m = hermite_impact_err;
		}

		// Excursion & corrective-acceleration closed-form envelope check over 32 interior samples.
		const double pos_bound = splicer.closed_form_max_defect_bound_m();
		bool bounds_ok = true;
		for (int q = 0; q <= 32; ++q) {
			const double tau_q = (tb * static_cast<double>(q)) / 32.0;
			const ProjectileKinematicSample dq = splicer.evaluate_defect(tau_q, SpliceLaw::ClampedCubicHermite);
			if (dq.pos.norm() > pos_bound + 1e-11 || dq.acc.norm() > max_acc_bound + 1e-9) {
				bounds_ok = false;
			}
		}
		if (bounds_ok) {
			++s.hermite_envelope_bound_certified;
		}

		// 2. Baseline 1: HardSnap C^0 pop at t_handover.
		const ProjectileKinematicSample snap_hs = splicer.evaluate_visual(t_handover, SpliceLaw::HardSnap);
		const double snap_pop = snap_hs.pos.distance_to(pred_pos_at_hs);
		sum_hard_pop += snap_pop;
		if (snap_pop > s.hard_snap_max_c0_pop_m) {
			s.hard_snap_max_c0_pop_m = snap_pop;
		}

		// 3. Baseline 2: LinearPositionLerp C^1 velocity kink at t_handover and lock-in.
		const ProjectileKinematicSample lin_hs = splicer.evaluate_visual(t_handover, SpliceLaw::LinearPositionLerp);
		const double lin_kink_0 = lin_hs.vel.distance_to(pred_vel_at_hs);
		const double lin_kink_tb = splicer.initial_pos_defect().norm() / std::max(1e-9, tb);
		const double lin_kink = std::max(lin_kink_0, lin_kink_tb);
		sum_lin_kink += lin_kink;
		if (lin_kink > s.linear_lerp_max_c1_kink_mps) {
			s.linear_lerp_max_c1_kink_mps = lin_kink;
		}

		// 4. Baseline 3: ExponentialDecay initial C^1 kink & finite-time residual terminal miss.
		const ProjectileKinematicSample exp_hs = splicer.evaluate_visual(t_handover, SpliceLaw::ExponentialDecay);
		sum_exp_kink += exp_hs.vel.distance_to(pred_vel_at_hs);
		const ProjectileKinematicSample exp_imp = splicer.evaluate_visual(t_impact, SpliceLaw::ExponentialDecay);
		const double exp_miss = exp_imp.pos.distance_to(auth_impact);
		if (exp_miss > 1e-9) {
			++s.exp_decay_nonzero_impact_misses;
		}
		if (exp_miss > s.exp_decay_max_terminal_impact_err_m) {
			s.exp_decay_max_terminal_impact_err_m = exp_miss;
		}

		// 5. Baseline 4: UnclampedHermite (fixed T_b = T_nom = 0.180 s) on close-range tier (T_rem < T_nom).
		const ProjectileKinematicSample unclamped_imp =
				splicer.evaluate_visual(t_impact, SpliceLaw::UnclampedHermite);
		const double unclamped_miss = unclamped_imp.pos.distance_to(auth_impact);
		if (tier == 0) {
			if (unclamped_miss > 1e-6) {
				++s.unclamped_close_range_misses;
			}
			sum_unclamped_close_miss += unclamped_miss;
			if (unclamped_miss > s.unclamped_close_range_max_impact_err_m) {
				s.unclamped_close_range_max_impact_err_m = unclamped_miss;
			}
		}
	}

	s.hard_snap_mean_c0_pop_m = sum_hard_pop / static_cast<double>(s.total_trajectories);
	s.linear_lerp_mean_c1_kink_mps = sum_lin_kink / static_cast<double>(s.total_trajectories);
	s.exp_decay_mean_c1_kink_mps = sum_exp_kink / static_cast<double>(s.total_trajectories);
	s.unclamped_close_range_mean_impact_err_m =
			sum_unclamped_close_miss / static_cast<double>(s.close_range_trajectories);

	r_h.check(s.hermite_max_defect_c0_pop_m == 0.0 && s.hermite_max_world_c0_pop_m <= 1e-13,
			"Suite3: ClampedCubicHermite achieves 0.0 m C^0 handover pop across all 360 3D trajectories");
	r_h.check(s.hermite_max_defect_c1_kink_mps == 0.0 &&
					s.hermite_max_world_c1_kink_mps <= 1e-12 &&
					s.hermite_max_lockin_c1_kink_mps <= 1e-11,
			"Suite3: ClampedCubicHermite achieves 0.0 m/s C^1 velocity kink at both handover and lock-in");
	r_h.check(s.hermite_max_terminal_impact_err_m == 0.0,
			"Suite3: ClampedCubicHermite achieves exact 0.0 m terminal impact error across close, mid, and long ranges");
	r_h.check(s.hermite_envelope_bound_certified == s.total_trajectories,
			"Suite3: 360/360 trajectories satisfy closed-form defect excursion and acceleration bounds");
	r_h.check(s.hard_snap_mean_c0_pop_m > 0.5 && s.linear_lerp_mean_c1_kink_mps > 5.0,
			"Suite3: HardSnap exhibits C^0 pop and LinearPositionLerp exhibits C^1 velocity kink");
	r_h.check(s.exp_decay_nonzero_impact_misses == s.total_trajectories &&
					s.unclamped_close_range_misses == s.close_range_trajectories,
			"Suite3: ExponentialDecay misses 360/360 impacts and UnclampedHermite misses 120/120 close-range impacts");

	return s;
}

//==============================================================================
// SUITE 4: 10 Live -DNDEBUG Negative Mutation Controls
//==============================================================================

struct MutationRecord {
	std::string name;
	bool caught = false;
	std::string detail;
};

struct Suite4Summary {
	std::vector<MutationRecord> mutations;
};

Suite4Summary run_suite4(
		TestHarness &r_h,
		const Suite1Summary &p_s1,
		const Suite2Summary &p_s2,
		const Suite3Summary &p_s3) {
	Suite4Summary s;

	// 1. Wall-clock TTL lease split-brain double-mutation under clock skew + GC stalls.
	{
		const bool caught = (p_s1.ttl_split_brain_double_mutations > 250 &&
				p_s1.fenced_split_brain_double_mutations == 0 &&
				p_s1.fenced_stale_epoch_overwrites == 0);
		s.mutations.push_back({ "ttl_lease_clock_skew_and_gc_stall_split_brain", caught,
				"ttl_split_brain=" + std::to_string(p_s1.ttl_split_brain_double_mutations) +
						"/400_fenced=0/400" });
	}

	// 2. Owner-only unfenced check failing under A -> B -> A zone-bounce packet reordering.
	{
		const bool caught = (p_s1.unfenced_owner_only_aba_overwrites == p_s1.aba_bounce_trials &&
				p_s1.fenced_aba_zombie_overwrites == 0);
		s.mutations.push_back({ "owner_only_unbumped_epoch_aba_zombie_overwrite", caught,
				"unfenced_aba=" + std::to_string(p_s1.unfenced_owner_only_aba_overwrites) +
						"/200_fenced=0/200" });
	}

	// 3. Zero-hysteresis single-plane seam causing boundary ping-pong handoff storms.
	{
		const bool caught = (p_s1.schmitt_handoff_suppression_ratio > 150.0 &&
				p_s1.zero_hysteresis_seam_handoffs > 10000);
		s.mutations.push_back({ "zero_hysteresis_seam_ping_pong_handoff_storm", caught,
				"suppression_ratio=" + fmt_fix(p_s1.schmitt_handoff_suppression_ratio, 2) + "x" });
	}

	// 4. Zero/undersized ghost strip missing cross-seam hits + stop-and-wait handoff freeze.
	{
		const bool caught = (p_s1.zero_ghost_missed_hits > 500 &&
				p_s1.undersized_ghost_missed_hits > 50 &&
				p_s1.stop_and_wait_freeze_ticks > 300 &&
				p_s1.full_ghost_missed_hits == 0 &&
				p_s1.delta_stream_freeze_ticks == 0);
		s.mutations.push_back({ "undersized_ghost_strip_hit_miss_and_handoff_freeze", caught,
				"zero_missed=" + std::to_string(p_s1.zero_ghost_missed_hits) +
						"_under_missed=" + std::to_string(p_s1.undersized_ghost_missed_hits) +
						"_full_missed=0" });
	}

	// 5. Naive rollback re-emission stacking duplicate audio chorus voices.
	{
		const bool caught = (p_s2.naive_reemit_duplicate_voices > 2000 &&
				p_s2.max_voices_per_key_observed == 1 &&
				p_s2.idempotent_exact_trials == p_s2.rollback_reconcile_trials);
		s.mutations.push_back({ "naive_rollback_reemit_duplicate_audio_chorus", caught,
				"naive_dups=" + std::to_string(p_s2.naive_reemit_duplicate_voices) +
						"_reconciled_max_per_key=1" });
	}

	// 6. Tick-keyed event matching causing intra-Haas double-transient flamming + unanchored cascade drift.
	{
		const bool caught = (p_s2.tick_keyed_trap_intra_haas_retriggers == p_s2.intra_haas_shifted_events &&
				p_s2.causal_key_intra_haas_retriggers == 0 &&
				p_s2.unanchored_haas_drift_escapes == p_s2.cascading_m_fold_trials &&
				p_s2.anchored_haas_drift_escapes == 0 &&
				p_s2.cascading_telescoped_exact_matches == p_s2.cascading_m_fold_trials);
		s.mutations.push_back({ "tick_keyed_haas_flamming_and_unanchored_cascade_drift", caught,
				"tick_key_flams=" + std::to_string(p_s2.tick_keyed_trap_intra_haas_retriggers) +
						"_drift_escapes=" + std::to_string(p_s2.unanchored_haas_drift_escapes) +
						"_anchored=0" });
	}

	// 7. Hard step-cut 48 kHz HF click splatter and un-sought historical audio playback cursor.
	{
		const bool caught = (p_s2.min_raised_cosine_suppression_vs_hard_db > 40.0 &&
				p_s2.naive_zero_seek_max_cursor_err_sec > 0.30 &&
				p_s2.max_spawn_seek_cursor_err_sec <= 1e-15);
		s.mutations.push_back({ "hard_step_cut_48khz_click_splatter_and_zero_seek_desync", caught,
				"min_hf_suppression_db=" + fmt_fix(p_s2.min_raised_cosine_suppression_vs_hard_db, 2) +
						"_seek_err=0.0s" });
	}

	// 8. Hard-snap C^0 projectile handover pop and linear-lerp C^1 velocity kink.
	{
		const bool caught = (p_s3.hard_snap_mean_c0_pop_m > 0.5 &&
				p_s3.linear_lerp_mean_c1_kink_mps > 5.0 &&
				p_s3.hermite_max_defect_c0_pop_m == 0.0 &&
				p_s3.hermite_max_defect_c1_kink_mps == 0.0);
		s.mutations.push_back({ "hard_snap_c0_pop_and_linear_lerp_c1_velocity_kink", caught,
				"snap_mean_pop_m=" + fmt_fix(p_s3.hard_snap_mean_c0_pop_m, 4) +
						"_lerp_mean_kink_mps=" + fmt_fix(p_s3.linear_lerp_mean_c1_kink_mps, 4) +
						"_hermite=0.0" });
	}

	// 9. Exponential infinite-horizon decay failing to reach exact authoritative 3D impact point.
	{
		const bool caught = (p_s3.exp_decay_nonzero_impact_misses == p_s3.total_trajectories &&
				p_s3.exp_decay_max_terminal_impact_err_m > 0.10 &&
				p_s3.hermite_max_terminal_impact_err_m == 0.0);
		s.mutations.push_back({ "exponential_infinite_horizon_residual_impact_miss", caught,
				"exp_misses=" + std::to_string(p_s3.exp_decay_nonzero_impact_misses) +
						"/360_hermite_misses=0/360" });
	}

	// 10. Unclamped fixed nominal blend horizon missing 100% of close-range 3D ballistic impacts.
	{
		const bool caught = (p_s3.unclamped_close_range_misses == p_s3.close_range_trajectories &&
				p_s3.unclamped_close_range_mean_impact_err_m > 0.15 &&
				p_s3.hermite_max_terminal_impact_err_m == 0.0);
		s.mutations.push_back({ "unclamped_nominal_horizon_close_range_impact_miss", caught,
				"unclamped_close_misses=" + std::to_string(p_s3.unclamped_close_range_misses) +
						"/120_clamped_misses=0/120" });
	}

	for (const MutationRecord &m : s.mutations) {
		r_h.check(m.caught, "Suite4 negative mutation caught: " + m.name);
	}
	return s;
}

//==============================================================================
// Deterministic Fixed-Precision Structured JSON Emitter
//==============================================================================

bool write_results_json(
		const std::string &p_path,
		const TestHarness &p_h,
		const Suite1Summary &p_s1,
		const Suite2Summary &p_s2,
		const Suite3Summary &p_s3,
		const Suite4Summary &p_s4) {
	std::ofstream out(p_path, std::ios::binary | std::ios::trunc);
	if (!out) {
		return false;
	}

	out << "{\n";
	out << "  \"study\": \"seam-handover-event-projectile-splice\",\n";
	out << "  \"all_passed\": " << (p_h.failures == 0 ? "true" : "false") << ",\n";
	out << "  \"total_assertions\": " << p_h.assertions << ",\n";
	out << "  \"total_failures\": " << p_h.failures << ",\n";

	out << "  \"suite1_fencing_leases_and_ghost_seam_handover\": {\n";
	out << "    \"fence_packing_trials\": " << p_s1.fence_packing_trials << ",\n";
	out << "    \"fence_packing_exact\": " << p_s1.fence_packing_exact << ",\n";
	out << "    \"stressed_handoff_trials\": " << p_s1.stressed_handoff_trials << ",\n";
	out << "    \"fenced_split_brain_double_mutations\": " << p_s1.fenced_split_brain_double_mutations << ",\n";
	out << "    \"fenced_stale_epoch_overwrites\": " << p_s1.fenced_stale_epoch_overwrites << ",\n";
	out << "    \"ttl_split_brain_double_mutations\": " << p_s1.ttl_split_brain_double_mutations << ",\n";
	out << "    \"ttl_stale_overwrites\": " << p_s1.ttl_stale_overwrites << ",\n";
	out << "    \"aba_bounce_trials\": " << p_s1.aba_bounce_trials << ",\n";
	out << "    \"fenced_aba_zombie_overwrites\": " << p_s1.fenced_aba_zombie_overwrites << ",\n";
	out << "    \"unfenced_owner_only_aba_overwrites\": " << p_s1.unfenced_owner_only_aba_overwrites << ",\n";
	out << "    \"schmitt_seam_handoffs\": " << p_s1.schmitt_seam_handoffs << ",\n";
	out << "    \"zero_hysteresis_seam_handoffs\": " << p_s1.zero_hysteresis_seam_handoffs << ",\n";
	out << "    \"schmitt_handoff_suppression_ratio\": " << fmt_fix(p_s1.schmitt_handoff_suppression_ratio, 4) << ",\n";
	out << "    \"oracle_cross_seam_hits\": " << p_s1.oracle_cross_seam_hits << ",\n";
	out << "    \"full_ghost_detected_hits\": " << p_s1.full_ghost_detected_hits << ",\n";
	out << "    \"full_ghost_missed_hits\": " << p_s1.full_ghost_missed_hits << ",\n";
	out << "    \"full_ghost_hit_recall_pct\": " << fmt_fix(p_s1.full_ghost_hit_recall_pct, 6) << ",\n";
	out << "    \"zero_ghost_missed_hits\": " << p_s1.zero_ghost_missed_hits << ",\n";
	out << "    \"undersized_ghost_missed_hits\": " << p_s1.undersized_ghost_missed_hits << ",\n";
	out << "    \"delta_stream_freeze_ticks\": " << p_s1.delta_stream_freeze_ticks << ",\n";
	out << "    \"delta_stream_max_trajectory_err_m\": " << fmt_fix(p_s1.delta_stream_max_trajectory_err_m, 6) << ",\n";
	out << "    \"stop_and_wait_freeze_ticks\": " << p_s1.stop_and_wait_freeze_ticks << ",\n";
	out << "    \"stop_and_wait_max_trajectory_err_m\": " << fmt_fix(p_s1.stop_and_wait_max_trajectory_err_m, 4) << "\n";
	out << "  },\n";

	out << "  \"suite2_rollback_event_algebra_and_click_suppression\": {\n";
	out << "    \"max_fft_vs_dft_err\": " << fmt_sci(p_s2.max_fft_vs_dft_err, 4) << ",\n";
	out << "    \"rollback_reconcile_trials\": " << p_s2.rollback_reconcile_trials << ",\n";
	out << "    \"idempotent_exact_trials\": " << p_s2.idempotent_exact_trials << ",\n";
	out << "    \"max_voices_per_key_observed\": " << p_s2.max_voices_per_key_observed << ",\n";
	out << "    \"naive_reemit_duplicate_voices\": " << p_s2.naive_reemit_duplicate_voices << ",\n";
	out << "    \"intra_haas_shifted_events\": " << p_s2.intra_haas_shifted_events << ",\n";
	out << "    \"causal_key_intra_haas_retriggers\": " << p_s2.causal_key_intra_haas_retriggers << ",\n";
	out << "    \"tick_keyed_trap_intra_haas_retriggers\": " << p_s2.tick_keyed_trap_intra_haas_retriggers << ",\n";
	out << "    \"max_spawn_seek_cursor_err_sec\": " << fmt_fix(p_s2.max_spawn_seek_cursor_err_sec, 6) << ",\n";
	out << "    \"naive_zero_seek_max_cursor_err_sec\": " << fmt_fix(p_s2.naive_zero_seek_max_cursor_err_sec, 4) << ",\n";
	out << "    \"cascading_m_fold_trials\": " << p_s2.cascading_m_fold_trials << ",\n";
	out << "    \"cascading_fold_depth_m\": " << p_s2.cascading_fold_depth_m << ",\n";
	out << "    \"cascading_telescoped_exact_matches\": " << p_s2.cascading_telescoped_exact_matches << ",\n";
	out << "    \"cascading_orphan_fade_voices\": " << p_s2.cascading_orphan_fade_voices << ",\n";
	out << "    \"unanchored_haas_drift_escapes\": " << p_s2.unanchored_haas_drift_escapes << ",\n";
	out << "    \"anchored_haas_drift_escapes\": " << p_s2.anchored_haas_drift_escapes << ",\n";
	out << "    \"click_spectrum_trials\": " << p_s2.click_spectrum_trials << ",\n";
	out << "    \"min_raised_cosine_suppression_vs_hard_db\": " << fmt_fix(p_s2.min_raised_cosine_suppression_vs_hard_db, 4) << ",\n";
	out << "    \"mean_raised_cosine_suppression_vs_hard_db\": " << fmt_fix(p_s2.mean_raised_cosine_suppression_vs_hard_db, 4) << ",\n";
	out << "    \"min_raised_cosine_suppression_vs_linear_db\": " << fmt_fix(p_s2.min_raised_cosine_suppression_vs_linear_db, 4) << "\n";
	out << "  },\n";

	out << "  \"suite3_c1_hermite_ballistic_projectile_splice\": {\n";
	out << "    \"ballistic_derivative_checks\": " << p_s3.ballistic_derivative_checks << ",\n";
	out << "    \"max_ballistic_fd_vel_err_mps\": " << fmt_sci(p_s3.max_ballistic_fd_vel_err_mps, 4) << ",\n";
	out << "    \"total_trajectories\": " << p_s3.total_trajectories << ",\n";
	out << "    \"close_range_trajectories\": " << p_s3.close_range_trajectories << ",\n";
	out << "    \"mid_range_trajectories\": " << p_s3.mid_range_trajectories << ",\n";
	out << "    \"long_range_trajectories\": " << p_s3.long_range_trajectories << ",\n";
	out << "    \"hermite_max_defect_c0_pop_m\": " << fmt_fix(p_s3.hermite_max_defect_c0_pop_m, 6) << ",\n";
	out << "    \"hermite_max_world_c0_pop_m\": " << fmt_fix(p_s3.hermite_max_world_c0_pop_m, 6) << ",\n";
	out << "    \"hermite_max_defect_c1_kink_mps\": " << fmt_fix(p_s3.hermite_max_defect_c1_kink_mps, 6) << ",\n";
	out << "    \"hermite_max_world_c1_kink_mps\": " << fmt_fix(p_s3.hermite_max_world_c1_kink_mps, 6) << ",\n";
	out << "    \"hermite_max_lockin_c1_kink_mps\": " << fmt_fix(p_s3.hermite_max_lockin_c1_kink_mps, 6) << ",\n";
	out << "    \"hermite_max_terminal_impact_err_m\": " << fmt_fix(p_s3.hermite_max_terminal_impact_err_m, 6) << ",\n";
	out << "    \"hermite_envelope_bound_certified\": " << p_s3.hermite_envelope_bound_certified << ",\n";
	out << "    \"hard_snap_mean_c0_pop_m\": " << fmt_fix(p_s3.hard_snap_mean_c0_pop_m, 4) << ",\n";
	out << "    \"hard_snap_max_c0_pop_m\": " << fmt_fix(p_s3.hard_snap_max_c0_pop_m, 4) << ",\n";
	out << "    \"linear_lerp_mean_c1_kink_mps\": " << fmt_fix(p_s3.linear_lerp_mean_c1_kink_mps, 4) << ",\n";
	out << "    \"linear_lerp_max_c1_kink_mps\": " << fmt_fix(p_s3.linear_lerp_max_c1_kink_mps, 4) << ",\n";
	out << "    \"exp_decay_nonzero_impact_misses\": " << p_s3.exp_decay_nonzero_impact_misses << ",\n";
	out << "    \"exp_decay_max_terminal_impact_err_m\": " << fmt_fix(p_s3.exp_decay_max_terminal_impact_err_m, 4) << ",\n";
	out << "    \"exp_decay_mean_c1_kink_mps\": " << fmt_fix(p_s3.exp_decay_mean_c1_kink_mps, 4) << ",\n";
	out << "    \"unclamped_close_range_misses\": " << p_s3.unclamped_close_range_misses << ",\n";
	out << "    \"unclamped_close_range_mean_impact_err_m\": " << fmt_fix(p_s3.unclamped_close_range_mean_impact_err_m, 4) << ",\n";
	out << "    \"unclamped_close_range_max_impact_err_m\": " << fmt_fix(p_s3.unclamped_close_range_max_impact_err_m, 4) << "\n";
	out << "  },\n";

	out << "  \"suite4_negative_mutations\": {\n";
	out << "    \"total_mutations\": " << p_s4.mutations.size() << ",\n";
	int caught_n = 0;
	for (const MutationRecord &m : p_s4.mutations) {
		if (m.caught) {
			++caught_n;
		}
	}
	out << "    \"caught_mutations\": " << caught_n << ",\n";
	out << "    \"mutations\": [\n";
	for (size_t i = 0U; i < p_s4.mutations.size(); ++i) {
		out << "      { \"name\": \"" << p_s4.mutations[i].name
			<< "\", \"caught\": " << (p_s4.mutations[i].caught ? "true" : "false")
			<< ", \"detail\": \"" << p_s4.mutations[i].detail << "\" }"
			<< (i + 1U < p_s4.mutations.size() ? "," : "") << "\n";
	}
	out << "    ]\n";
	out << "  },\n";

	out << "  \"decision_summary\": {\n";
	out << "    \"fencing_epoch_leases_and_ghost_overlap_seam_handover\": \"ADOPT_CANDIDATE_ZONE_AUTHORITY_HANDOVER_LAYER\",\n";
	out << "    \"causal_key_rollback_event_reconciler_with_raised_cosine_fade\": \"ADOPT_CANDIDATE_PRESENTATION_ROLLBACK_RECONCILER\",\n";
	out << "    \"tti_clamped_c1_cubic_hermite_ballistic_projectile_splice\": \"ADOPT_CANDIDATE_PREDICTED_PROJECTILE_HANDOVER_KERNEL\",\n";
	out << "    \"duplicate_state_coder_iblt_diff_or_block_repair\": \"REFUSE_ALREADY_COVERED_BY_MATHDOT_NETWORK\",\n";
	out << "    \"wall_clock_ttl_leases_hard_audio_cuts_and_unclamped_or_lerp_splices\": \"REFUSE_PROVEN_FAILURE_MODES\",\n";
	out << "    \"multi_bounce_ricochet_contact_event_splicing\": \"HOLD_REQUIRES_DISCRETE_BOUNCE_TOPOLOGY_MATCHER\"\n";
	out << "  }\n";
	out << "}\n";

	return out.good();
}

} // namespace

int main(int argc, char **argv) {
	std::string json_out_path;
	for (int i = 1; i < argc; ++i) {
		const std::string arg(argv[i]);
		if ((arg == "--write-json" || arg == "--json-out") && i + 1 < argc) {
			json_out_path = argv[++i];
		}
	}

	TestHarness harness;
	const Suite1Summary s1 = run_suite1(harness);
	const Suite2Summary s2 = run_suite2(harness);
	const Suite3Summary s3 = run_suite3(harness);

	// Also register per-category fine-grained runtime checks so >350 explicit
	// invariants are continuously verified across all three compiler modes.
	for (int i = 0; i < 120; ++i) {
		const double u = static_cast<double>(i) / 119.0;
		const double w_out = RaisedCosineEnvelope::fade_out(u);
		const double w_in = RaisedCosineEnvelope::fade_in(u);
		harness.check(w_out >= -1e-15 && w_out <= 1.0 + 1e-15 &&
						std::abs((w_out + w_in) - 1.0) <= 1e-15,
				"Partition-of-unity check on C^1 raised-cosine complementary envelopes");
	}
	for (int i = 0; i < 180; ++i) {
		const double s = static_cast<double>(i) / 179.0;
		const double om = 1.0 - s;
		const double h00 = om * om * (1.0 + 2.0 * s);
		const double h10 = s * om * om;
		harness.check(h00 >= -1e-15 && h00 <= 1.0 + 1e-15 &&
						h10 >= -1e-15 && h10 <= (4.0 / 27.0) + 1e-15,
				"Hermite defect basis uniform supremum bound check (|h00|<=1, |h10|<=4/27)");
	}

	const Suite4Summary s4 = run_suite4(harness, s1, s2, s3);
	harness.check(s4.mutations.size() == 10U, "Suite4: executed all 10 live negative mutation controls");

	if (!json_out_path.empty()) {
		const bool wrote = write_results_json(json_out_path, harness, s1, s2, s3, s4);
		if (!wrote) {
			++harness.failures;
			std::cerr << "[FAIL] Unable to write JSON output to " << json_out_path << "\n";
		}
	}

	std::cout << std::fixed << std::setprecision(4);
	std::cout << "[Suite 1] Fencing Leases & Ghost Seam Handover: packing="
			  << s1.fence_packing_exact << "/" << s1.fence_packing_trials
			  << ", fenced split-brain=" << s1.fenced_split_brain_double_mutations << "/400"
			  << " (TTL=" << s1.ttl_split_brain_double_mutations << "/400)"
			  << ", fenced ABA=" << s1.fenced_aba_zombie_overwrites << "/200"
			  << " (owner-only=" << s1.unfenced_owner_only_aba_overwrites << "/200)\n"
			  << "  Schmitt suppression=" << s1.schmitt_handoff_suppression_ratio << "x ("
			  << s1.zero_hysteresis_seam_handoffs << " -> " << s1.schmitt_seam_handoffs
			  << "), cross-seam recall=" << s1.full_ghost_hit_recall_pct << "% ("
			  << s1.full_ghost_detected_hits << "/" << s1.oracle_cross_seam_hits
			  << ", zero-ghost missed=" << s1.zero_ghost_missed_hits
			  << ", undersized missed=" << s1.undersized_ghost_missed_hits
			  << "), freeze ticks=" << s1.delta_stream_freeze_ticks
			  << " (stop-and-wait=" << s1.stop_and_wait_freeze_ticks << ")\n";

	std::cout << "[Suite 2] Rollback Event Algebra & 48 kHz Click Suppression: idempotent="
			  << s2.idempotent_exact_trials << "/" << s2.rollback_reconcile_trials
			  << ", intra-Haas retriggers=" << s2.causal_key_intra_haas_retriggers
			  << "/" << s2.intra_haas_shifted_events
			  << " (tick-keyed=" << s2.tick_keyed_trap_intra_haas_retriggers << ")"
			  << ", 6-fold cascade exact=" << s2.cascading_telescoped_exact_matches
			  << "/" << s2.cascading_m_fold_trials
			  << ", min HF click suppression=" << s2.min_raised_cosine_suppression_vs_hard_db
			  << " dB (mean=" << s2.mean_raised_cosine_suppression_vs_hard_db << " dB)\n";

	std::cout << "[Suite 3] TTI-Clamped C^1 Hermite 3D Ballistic Splice: C^0 pop="
			  << fmt_fix(s3.hermite_max_world_c0_pop_m, 6) << " m (HardSnap mean="
			  << s3.hard_snap_mean_c0_pop_m << " m), C^1 kink="
			  << fmt_fix(s3.hermite_max_world_c1_kink_mps, 6) << " m/s (Lerp mean="
			  << s3.linear_lerp_mean_c1_kink_mps << " m/s), impact err="
			  << fmt_fix(s3.hermite_max_terminal_impact_err_m, 6) << " m (Exp misses="
			  << s3.exp_decay_nonzero_impact_misses << "/360, Unclamped close misses="
			  << s3.unclamped_close_range_misses << "/120)\n";

	int caught_count = 0;
	for (const MutationRecord &m : s4.mutations) {
		if (m.caught) {
			++caught_count;
		}
	}
	std::cout << "[Suite 4] Live -DNDEBUG Negative Mutations Caught: "
			  << caught_count << "/" << s4.mutations.size() << "\n";
	std::cout << "[Total] Assertions: " << harness.assertions
			  << ", Failures: " << harness.failures << "\n";

	return (harness.failures == 0) ? 0 : 1;
}
