/**************************************************************************/
/*  handover_splice.h                                                     */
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

#pragma once

// Self-contained ISO C++17 research witness for:
//   1. 64-bit monotone (epoch, owner_id) fencing-authority leases and
//      dual-zone ghost-overlap + Schmitt-hysteresis seam handover;
//   2. Rollback-idempotent causal-key differential presentation event
//      reconciliation with Haas precedence windowing, exact elapsed seek
//      cursors, M-fold cascading rollback telescoping, and C^1 raised-cosine
//      48 kHz click-splatter suppression;
//   3. Time-to-impact (TTI)-clamped C^1 cubic Hermite predictive-to-
//      authoritative 3D ballistic projectile trajectory splicing.
//
// Zero external dependencies and zero <cassert> usage so all runtime guards
// remain active under -DNDEBUG.

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <utility>
#include <vector>

namespace mathdot_handover {

constexpr double kPi = 3.141592653589793238462643383279502884;

inline double clamp_scalar(double p_val, double p_lo, double p_hi) {
	if (p_val < p_lo) {
		return p_lo;
	}
	if (p_val > p_hi) {
		return p_hi;
	}
	return p_val;
}

inline uint64_t splitmix64(uint64_t p_x) {
	uint64_t z = p_x + 0x9E3779B97F4A7C15ULL;
	z = (z ^ (z >> 30U)) * 0xBF58476D1CE4E5B9ULL;
	z = (z ^ (z >> 27U)) * 0x94D049BB133111EBULL;
	return z ^ (z >> 31U);
}

struct Vec2 {
	double x = 0.0;
	double y = 0.0;

	constexpr Vec2() = default;
	constexpr Vec2(double p_x, double p_y) : x(p_x), y(p_y) {}

	constexpr Vec2 operator+(const Vec2 &p_o) const { return Vec2(x + p_o.x, y + p_o.y); }
	constexpr Vec2 operator-(const Vec2 &p_o) const { return Vec2(x - p_o.x, y - p_o.y); }
	constexpr Vec2 operator*(double p_s) const { return Vec2(x * p_s, y * p_s); }

	constexpr double dot(const Vec2 &p_o) const { return x * p_o.x + y * p_o.y; }
	constexpr double norm_sq() const { return x * x + y * y; }
	double norm() const { return std::sqrt(norm_sq()); }
	double distance_to(const Vec2 &p_o) const { return (*this - p_o).norm(); }
};

struct Vec3 {
	double x = 0.0;
	double y = 0.0;
	double z = 0.0;

	constexpr Vec3() = default;
	constexpr Vec3(double p_x, double p_y, double p_z) : x(p_x), y(p_y), z(p_z) {}

	constexpr Vec3 operator+(const Vec3 &p_o) const { return Vec3(x + p_o.x, y + p_o.y, z + p_o.z); }
	constexpr Vec3 operator-(const Vec3 &p_o) const { return Vec3(x - p_o.x, y - p_o.y, z - p_o.z); }
	constexpr Vec3 operator*(double p_s) const { return Vec3(x * p_s, y * p_s, z * p_s); }

	constexpr double dot(const Vec3 &p_o) const { return x * p_o.x + y * p_o.y + z * p_o.z; }
	constexpr Vec3 cross(const Vec3 &p_o) const {
		return Vec3(
				y * p_o.z - z * p_o.y,
				z * p_o.x - x * p_o.z,
				x * p_o.y - y * p_o.x);
	}
	constexpr double norm_sq() const { return x * x + y * y + z * z; }
	double norm() const { return std::sqrt(norm_sq()); }
	double distance_to(const Vec3 &p_o) const { return (*this - p_o).norm(); }
};

//==============================================================================
// SECTION 1: Fencing-Epoch Authority Leases & Dual-Zone Ghost-Buffer Handover
//==============================================================================

// Packs a 48-bit monotone fencing epoch and a 16-bit zone owner ID into a
// single 64-bit unsigned key suitable for atomic compare-and-swap watermarks:
//   key = (epoch48 << 16) | owner16.
// Standard unsigned integer ordering implements lexicographical (epoch, owner)
// comparison across up to 2^48 - 1 authority handoffs and 65,535 zone workers.
inline constexpr uint64_t kMaxFenceEpoch48 = (1ULL << 48U) - 1ULL;

inline constexpr uint64_t pack_fencing_key64(uint64_t p_epoch48, uint16_t p_owner_id) {
	return ((p_epoch48 & kMaxFenceEpoch48) << 16U) | static_cast<uint64_t>(p_owner_id);
}

inline constexpr uint64_t unpack_fencing_epoch48(uint64_t p_packed) {
	return (p_packed >> 16U) & kMaxFenceEpoch48;
}

inline constexpr uint16_t unpack_fencing_owner16(uint64_t p_packed) {
	return static_cast<uint16_t>(p_packed & 0xFFFFULL);
}

struct FencedWriteToken {
	uint32_t entity_id = 0;
	uint64_t epoch = 0;
	uint16_t owner_id = 0;
	uint64_t write_seq = 0;

	constexpr uint64_t packed_lease64() const {
		return pack_fencing_key64(epoch, owner_id);
	}
};

enum class LeasePhase : uint8_t {
	Unassigned = 0,
	AuthoritativeStable = 1,
	HandoffPreparing = 2
};

enum class LeaseOpStatus : uint8_t {
	Ok = 0,
	ErrUnknownEntity = 1,
	ErrInvalidOwner = 2,
	ErrInvalidEpoch = 3,
	ErrStaleEpoch = 4,
	ErrWrongOwner = 5,
	ErrAlreadyPreparing = 6,
	ErrNotPreparing = 7,
	ErrSameTargetZone = 8,
	ErrIncompleteDeltaReplay = 9,
	ErrEpochOverflow = 10
};

struct InflightHandoffDelta {
	uint64_t delta_seq = 0;
	Vec2 delta_pos{};
	Vec2 updated_vel{};
	int64_t logical_counter_delta = 0;
};

struct EntityAuthorityRecord {
	uint32_t entity_id = 0;
	LeasePhase phase = LeasePhase::Unassigned;
	uint64_t active_epoch = 0;
	uint16_t owner_id = 0;
	uint64_t last_issued_seq = 0;

	uint64_t staged_epoch = 0;
	uint16_t target_owner_id = 0;
	std::vector<InflightHandoffDelta> inflight_deltas;

	uint64_t packed_active_lease64() const {
		return pack_fencing_key64(active_epoch, owner_id);
	}
};

// Monotone downstream state/persistence/replication watermark.
// Accepts a write iff:
//   (token.epoch > watermark.epoch) OR
//   (token.epoch == watermark.epoch && token.owner_id == watermark.owner_id &&
//    token.write_seq > watermark.write_seq).
// Rejects 100% of delayed stale-epoch packets, A->B->A zombie packets,
// duplicate replays, and any same-epoch conflicting-owner writes.
struct StorageFenceWatermark {
	uint64_t highest_epoch = 0;
	uint16_t highest_owner_id = 0;
	uint64_t highest_packed_lease64 = 0;
	uint64_t highest_write_seq = 0;
};

inline bool validate_fenced_write(
		const FencedWriteToken &p_token,
		StorageFenceWatermark &r_watermark) {
	if (p_token.epoch == 0ULL || p_token.epoch > kMaxFenceEpoch48 ||
			p_token.owner_id == 0U || p_token.write_seq == 0ULL) {
		return false;
	}
	if (p_token.epoch < r_watermark.highest_epoch) {
		return false;
	}
	if (p_token.epoch == r_watermark.highest_epoch) {
		if (p_token.owner_id != r_watermark.highest_owner_id) {
			return false;
		}
		if (p_token.write_seq <= r_watermark.highest_write_seq) {
			return false;
		}
		r_watermark.highest_write_seq = p_token.write_seq;
		return true;
	}

	// Strictly higher fencing epoch: advances lease watermark and resets intra-epoch sequence.
	r_watermark.highest_epoch = p_token.epoch;
	r_watermark.highest_owner_id = p_token.owner_id;
	r_watermark.highest_packed_lease64 = p_token.packed_lease64();
	r_watermark.highest_write_seq = p_token.write_seq;
	return true;
}

class FencingLeaseStateMachine {
private:
	std::vector<EntityAuthorityRecord> records_;

	EntityAuthorityRecord *find_mut(uint32_t p_entity_id) {
		auto it = std::lower_bound(
				records_.begin(),
				records_.end(),
				p_entity_id,
				[](const EntityAuthorityRecord &p_rec, uint32_t p_id) {
					return p_rec.entity_id < p_id;
				});
		if (it != records_.end() && it->entity_id == p_entity_id) {
			return &(*it);
		}
		return nullptr;
	}

	const EntityAuthorityRecord *find_ref(uint32_t p_entity_id) const {
		auto it = std::lower_bound(
				records_.begin(),
				records_.end(),
				p_entity_id,
				[](const EntityAuthorityRecord &p_rec, uint32_t p_id) {
					return p_rec.entity_id < p_id;
				});
		if (it != records_.end() && it->entity_id == p_entity_id) {
			return &(*it);
		}
		return nullptr;
	}

public:
	LeaseOpStatus grant_initial(
			uint32_t p_entity_id,
			uint16_t p_owner_id,
			uint64_t p_initial_epoch = 1ULL) {
		if (p_owner_id == 0U) {
			return LeaseOpStatus::ErrInvalidOwner;
		}
		if (p_initial_epoch == 0ULL || p_initial_epoch > kMaxFenceEpoch48) {
			return LeaseOpStatus::ErrInvalidEpoch;
		}
		EntityAuthorityRecord *existing = find_mut(p_entity_id);
		if (existing != nullptr) {
			if (p_initial_epoch <= existing->active_epoch) {
				return LeaseOpStatus::ErrStaleEpoch;
			}
			existing->phase = LeasePhase::AuthoritativeStable;
			existing->active_epoch = p_initial_epoch;
			existing->owner_id = p_owner_id;
			existing->last_issued_seq = 0ULL;
			existing->staged_epoch = 0ULL;
			existing->target_owner_id = 0U;
			existing->inflight_deltas.clear();
			return LeaseOpStatus::Ok;
		}

		EntityAuthorityRecord rec;
		rec.entity_id = p_entity_id;
		rec.phase = LeasePhase::AuthoritativeStable;
		rec.active_epoch = p_initial_epoch;
		rec.owner_id = p_owner_id;
		records_.push_back(rec);
		std::sort(
				records_.begin(),
				records_.end(),
				[](const EntityAuthorityRecord &p_a, const EntityAuthorityRecord &p_b) {
					return p_a.entity_id < p_b.entity_id;
				});
		return LeaseOpStatus::Ok;
	}

	const EntityAuthorityRecord *get_record(uint32_t p_entity_id) const {
		return find_ref(p_entity_id);
	}

	// Issues a fenced write token to the active authoritative owner.
	// Permitted during both AuthoritativeStable and HandoffPreparing so the
	// outgoing zone continues stepping the entity without any freeze ticks
	// while streaming inflight deltas to the incoming zone's warming ghost.
	LeaseOpStatus issue_write_token(
			uint32_t p_entity_id,
			uint16_t p_caller_owner_id,
			uint64_t p_caller_epoch,
			FencedWriteToken &r_token) {
		EntityAuthorityRecord *rec = find_mut(p_entity_id);
		if (rec == nullptr || rec->phase == LeasePhase::Unassigned) {
			return LeaseOpStatus::ErrUnknownEntity;
		}
		if (p_caller_epoch < rec->active_epoch) {
			return LeaseOpStatus::ErrStaleEpoch;
		}
		if (p_caller_epoch != rec->active_epoch) {
			return LeaseOpStatus::ErrInvalidEpoch;
		}
		if (p_caller_owner_id != rec->owner_id) {
			return LeaseOpStatus::ErrWrongOwner;
		}

		++rec->last_issued_seq;
		r_token.entity_id = p_entity_id;
		r_token.epoch = rec->active_epoch;
		r_token.owner_id = rec->owner_id;
		r_token.write_seq = rec->last_issued_seq;
		return LeaseOpStatus::Ok;
	}

	LeaseOpStatus prepare_handoff(
			uint32_t p_entity_id,
			uint16_t p_from_owner,
			uint16_t p_to_owner,
			uint64_t p_expected_epoch,
			uint64_t &r_staged_epoch) {
		r_staged_epoch = 0ULL;
		if (p_to_owner == 0U || p_from_owner == 0U) {
			return LeaseOpStatus::ErrInvalidOwner;
		}
		if (p_from_owner == p_to_owner) {
			return LeaseOpStatus::ErrSameTargetZone;
		}
		EntityAuthorityRecord *rec = find_mut(p_entity_id);
		if (rec == nullptr || rec->phase == LeasePhase::Unassigned) {
			return LeaseOpStatus::ErrUnknownEntity;
		}
		if (p_expected_epoch < rec->active_epoch) {
			return LeaseOpStatus::ErrStaleEpoch;
		}
		if (p_expected_epoch != rec->active_epoch) {
			return LeaseOpStatus::ErrInvalidEpoch;
		}
		if (rec->owner_id != p_from_owner) {
			return LeaseOpStatus::ErrWrongOwner;
		}
		if (rec->phase == LeasePhase::HandoffPreparing) {
			return LeaseOpStatus::ErrAlreadyPreparing;
		}
		if (rec->active_epoch >= kMaxFenceEpoch48) {
			return LeaseOpStatus::ErrEpochOverflow;
		}

		rec->phase = LeasePhase::HandoffPreparing;
		rec->staged_epoch = rec->active_epoch + 1ULL;
		rec->target_owner_id = p_to_owner;
		rec->inflight_deltas.clear();
		r_staged_epoch = rec->staged_epoch;
		return LeaseOpStatus::Ok;
	}

	LeaseOpStatus append_inflight_delta(
			uint32_t p_entity_id,
			const FencedWriteToken &p_source_token,
			const InflightHandoffDelta &p_delta) {
		EntityAuthorityRecord *rec = find_mut(p_entity_id);
		if (rec == nullptr || rec->phase == LeasePhase::Unassigned) {
			return LeaseOpStatus::ErrUnknownEntity;
		}
		if (rec->phase != LeasePhase::HandoffPreparing) {
			return LeaseOpStatus::ErrNotPreparing;
		}
		if (p_source_token.epoch < rec->active_epoch) {
			return LeaseOpStatus::ErrStaleEpoch;
		}
		if (p_source_token.epoch != rec->active_epoch || p_source_token.owner_id != rec->owner_id) {
			return LeaseOpStatus::ErrWrongOwner;
		}

		InflightHandoffDelta entry = p_delta;
		entry.delta_seq = static_cast<uint64_t>(rec->inflight_deltas.size() + 1U);
		rec->inflight_deltas.push_back(entry);
		return LeaseOpStatus::Ok;
	}

	LeaseOpStatus commit_handoff(
			uint32_t p_entity_id,
			uint16_t p_to_owner,
			uint64_t p_staged_epoch,
			size_t p_replayed_delta_count) {
		EntityAuthorityRecord *rec = find_mut(p_entity_id);
		if (rec == nullptr || rec->phase == LeasePhase::Unassigned) {
			return LeaseOpStatus::ErrUnknownEntity;
		}
		if (rec->phase != LeasePhase::HandoffPreparing) {
			return LeaseOpStatus::ErrNotPreparing;
		}
		if (p_staged_epoch < rec->staged_epoch) {
			return LeaseOpStatus::ErrStaleEpoch;
		}
		if (p_staged_epoch != rec->staged_epoch) {
			return LeaseOpStatus::ErrInvalidEpoch;
		}
		if (p_to_owner != rec->target_owner_id) {
			return LeaseOpStatus::ErrWrongOwner;
		}
		if (p_replayed_delta_count != rec->inflight_deltas.size()) {
			return LeaseOpStatus::ErrIncompleteDeltaReplay;
		}

		rec->phase = LeasePhase::AuthoritativeStable;
		rec->active_epoch = rec->staged_epoch;
		rec->owner_id = p_to_owner;
		rec->last_issued_seq = 0ULL;
		rec->staged_epoch = 0ULL;
		rec->target_owner_id = 0U;
		rec->inflight_deltas.clear();
		return LeaseOpStatus::Ok;
	}

	// Aborts an in-flight handoff safely by advancing active_epoch strictly
	// past staged_epoch (active_epoch = staged_epoch + 1), ensuring that even
	// a delayed commit message reaching target_owner_id at staged_epoch is
	// deterministically fenced off.
	LeaseOpStatus abort_handoff(
			uint32_t p_entity_id,
			uint16_t p_from_owner,
			uint64_t p_staged_epoch,
			uint64_t &r_resumed_epoch) {
		r_resumed_epoch = 0ULL;
		EntityAuthorityRecord *rec = find_mut(p_entity_id);
		if (rec == nullptr || rec->phase == LeasePhase::Unassigned) {
			return LeaseOpStatus::ErrUnknownEntity;
		}
		if (rec->phase != LeasePhase::HandoffPreparing) {
			return LeaseOpStatus::ErrNotPreparing;
		}
		if (rec->owner_id != p_from_owner) {
			return LeaseOpStatus::ErrWrongOwner;
		}
		if (p_staged_epoch != rec->staged_epoch) {
			return LeaseOpStatus::ErrInvalidEpoch;
		}
		if (rec->staged_epoch >= kMaxFenceEpoch48) {
			return LeaseOpStatus::ErrEpochOverflow;
		}

		rec->phase = LeasePhase::AuthoritativeStable;
		rec->active_epoch = rec->staged_epoch + 1ULL;
		rec->last_issued_seq = 0ULL;
		rec->staged_epoch = 0ULL;
		rec->target_owner_id = 0U;
		rec->inflight_deltas.clear();
		r_resumed_epoch = rec->active_epoch;
		return LeaseOpStatus::Ok;
	}
};

// Baseline negative comparator 1: wall-clock TTL lease sensitive to clock skew
// and GC/scheduler pauses.
struct NaiveWallClockTtlLease {
	uint16_t old_owner = 1;
	uint16_t new_owner = 2;
	double grant_wall_time_ms = 0.0;
	double ttl_ms = 100.0;

	bool old_owner_believes_active(double p_true_time_ms, double p_old_clock_skew_ms, double p_gc_frozen_check_time_ms) const {
		// Common bug: worker checks lease expiry before entering mutation, stalls
		// in GC/OS pause, and flushes write afterward using its skewed clock.
		const double perceived_at_check = p_gc_frozen_check_time_ms + p_old_clock_skew_ms;
		(void)p_true_time_ms;
		return perceived_at_check <= (grant_wall_time_ms + ttl_ms);
	}

	bool new_owner_believes_active(double p_true_time_ms, double p_new_clock_skew_ms) const {
		const double perceived_now = p_true_time_ms + p_new_clock_skew_ms;
		return perceived_now > (grant_wall_time_ms + ttl_ms);
	}
};

// Baseline negative comparator 2: unfenced owner-only check vulnerable to
// A -> B -> A zone bounce packet reordering.
struct UnfencedOwnerOnlyStore {
	uint16_t current_owner = 0;
	int64_t persisted_value = 0;

	bool apply_write(uint16_t p_packet_owner, int64_t p_value) {
		if (p_packet_owner != current_owner) {
			return false;
		}
		persisted_value = p_value;
		return true;
	}
};

// Dual-zone seam handover configuration & exact ghost-strip geometry bounds.
// Seam plane: signed coordinate d(x) = x - seam_x.
//   Zone L (id = 1) primary domain: x <= seam_x (retains ownership until d > +H_seam)
//   Zone R (id = 2) primary domain: x >  seam_x (retains ownership until d < -H_seam)
struct SeamHandoverConfig {
	double seam_x = 0.0;
	double h_seam = 1.5;          // Schmitt handover trigger hysteresis (+/- H_seam)
	double v_max = 12.0;          // Maximum entity speed (m/s)
	double tau_handoff = 0.050;   // Handoff preparation-to-commit RTT latency (s)
	double r_interact = 2.5;      // Maximum cross-seam melee/AoE/hit query radius (m)
	double ghost_half_width = 4.6; // Half-width W_ghost of mirrored overlap strip
	bool freeze_during_handoff = false;

	// Margin required beyond the Schmitt trigger hyperplane (+/- H_seam):
	//   W_margin >= v_max * tau_handoff + r_interact.
	static constexpr double minimum_post_trigger_margin(
			double p_v_max,
			double p_tau_handoff,
			double p_r_interact) {
		return p_v_max * p_tau_handoff + p_r_interact;
	}

	// Total ghost-overlap half-width measured from the seam centerline x = seam_x:
	//   W_ghost >= H_seam + v_max * tau_handoff + r_interact.
	// Note that since H_seam >= 0, this strictly satisfies
	//   W_ghost >= v_max * tau_handoff + r_interact.
	static constexpr double minimum_ghost_half_width(
			double p_h_seam,
			double p_v_max,
			double p_tau_handoff,
			double p_r_interact) {
		return p_h_seam + minimum_post_trigger_margin(p_v_max, p_tau_handoff, p_r_interact);
	}
};

struct SeamEntityState {
	uint32_t entity_id = 0;
	Vec2 pos{};
	Vec2 vel{};
	uint16_t owner_zone = 1; // 1 = Left, 2 = Right
	uint64_t epoch = 1;
	bool handoff_in_flight = false;
	uint16_t pending_zone = 0;
	uint64_t staged_epoch = 0;
	int remaining_handoff_ticks = 0;
	Vec2 ghost_staged_pos{};
	Vec2 ghost_staged_vel{};
	size_t streamed_deltas = 0;
};

struct CrossSeamPairHit {
	uint32_t entity_a = 0;
	uint32_t entity_b = 0;
	int tick = 0;

	bool operator==(const CrossSeamPairHit &p_o) const {
		return tick == p_o.tick && entity_a == p_o.entity_a && entity_b == p_o.entity_b;
	}
	bool operator<(const CrossSeamPairHit &p_o) const {
		if (tick != p_o.tick) {
			return tick < p_o.tick;
		}
		if (entity_a != p_o.entity_a) {
			return entity_a < p_o.entity_a;
		}
		return entity_b < p_o.entity_b;
	}
};

struct SeamSimulationMetrics {
	int64_t total_handoffs_committed = 0;
	int64_t total_freeze_ticks = 0;
	int64_t fenced_writes_accepted = 0;
	int64_t fenced_writes_rejected = 0;
	double max_trajectory_err_vs_oracle_m = 0.0;
	int64_t oracle_cross_seam_hits = 0;
	int64_t detected_cross_seam_hits = 0;
	int64_t missed_cross_seam_hits = 0;
};

// Deterministic dual-zone seam simulator comparing distributed zone-local
// visibility (authoritative + ghost buffer within |x - seam_x| <= W_ghost)
// and fenced multi-tick handoff against a single-world ground-truth oracle.
class DualZoneSeamSimulator2D {
private:
	SeamHandoverConfig cfg_;
	double dt_sec_ = 1.0 / 60.0;
	int handoff_ticks_ = 3;
	FencingLeaseStateMachine lease_sm_;
	std::vector<StorageFenceWatermark> watermarks_;
	std::vector<SeamEntityState> entities_;
	std::vector<Vec2> oracle_pos_;
	std::vector<Vec2> oracle_vel_;

public:
	DualZoneSeamSimulator2D(const SeamHandoverConfig &p_cfg, double p_dt_sec)
			: cfg_(p_cfg), dt_sec_(p_dt_sec) {
		const double raw_ticks = (p_dt_sec > 0.0) ? std::ceil(p_cfg.tau_handoff / p_dt_sec - 1e-12) : 1.0;
		handoff_ticks_ = std::max(0, static_cast<int>(raw_ticks));
	}

	void add_entity(uint32_t p_id, const Vec2 &p_pos, const Vec2 &p_vel) {
		SeamEntityState st;
		st.entity_id = p_id;
		st.pos = p_pos;
		st.vel = p_vel;
		st.owner_zone = (p_pos.x <= cfg_.seam_x) ? 1U : 2U;
		st.epoch = 1ULL;
		lease_sm_.grant_initial(p_id, st.owner_zone, 1ULL);
		entities_.push_back(st);
		watermarks_.push_back(StorageFenceWatermark{});
		oracle_pos_.push_back(p_pos);
		oracle_vel_.push_back(p_vel);
	}

	const std::vector<SeamEntityState> &entities() const { return entities_; }

	// Advances one deterministic tick given external steering accelerations per entity.
	void step_tick(
			int p_tick,
			const std::vector<Vec2> &p_accels,
			SeamSimulationMetrics &r_metrics) {
		const size_t n = entities_.size();

		// 1. Advance single-server ground-truth oracle kinematics.
		for (size_t i = 0U; i < n; ++i) {
			const Vec2 acc = (i < p_accels.size()) ? p_accels[i] : Vec2(0.0, 0.0);
			Vec2 v_next = oracle_vel_[i] + acc * dt_sec_;
			const double spd = v_next.norm();
			if (spd > cfg_.v_max && spd > 1e-15) {
				v_next = v_next * (cfg_.v_max / spd);
			}
			oracle_vel_[i] = v_next;
			oracle_pos_[i] = oracle_pos_[i] + oracle_vel_[i] * dt_sec_;
		}

		// 2. Advance distributed dual-zone entities with fenced tokens + ghost streaming.
		for (size_t i = 0U; i < n; ++i) {
			SeamEntityState &e = entities_[i];
			const Vec2 acc = (i < p_accels.size()) ? p_accels[i] : Vec2(0.0, 0.0);

			FencedWriteToken tok{};
			const LeaseOpStatus issue_st = lease_sm_.issue_write_token(
					e.entity_id, e.owner_zone, e.epoch, tok);
			if (issue_st == LeaseOpStatus::Ok && validate_fenced_write(tok, watermarks_[i])) {
				++r_metrics.fenced_writes_accepted;
			} else {
				++r_metrics.fenced_writes_rejected;
			}

			Vec2 step_delta(0.0, 0.0);
			if (e.handoff_in_flight && cfg_.freeze_during_handoff) {
				// Negative baseline: stop-and-wait handoff lock freezes kinematics!
				++r_metrics.total_freeze_ticks;
			} else {
				Vec2 v_next = e.vel + acc * dt_sec_;
				const double spd = v_next.norm();
				if (spd > cfg_.v_max && spd > 1e-15) {
					v_next = v_next * (cfg_.v_max / spd);
				}
				e.vel = v_next;
				step_delta = e.vel * dt_sec_;
				e.pos = e.pos + step_delta;
			}

			if (e.handoff_in_flight) {
				InflightHandoffDelta delta;
				delta.delta_pos = step_delta;
				delta.updated_vel = e.vel;
				delta.logical_counter_delta = 1;
				if (lease_sm_.append_inflight_delta(e.entity_id, tok, delta) == LeaseOpStatus::Ok) {
					e.ghost_staged_pos = e.ghost_staged_pos + delta.delta_pos;
					e.ghost_staged_vel = delta.updated_vel;
					++e.streamed_deltas;
				}
				--e.remaining_handoff_ticks;
				if (e.remaining_handoff_ticks <= 0) {
					const LeaseOpStatus commit_st = lease_sm_.commit_handoff(
							e.entity_id, e.pending_zone, e.staged_epoch, e.streamed_deltas);
					if (commit_st == LeaseOpStatus::Ok) {
						e.pos = e.ghost_staged_pos;
						e.vel = e.ghost_staged_vel;
						e.owner_zone = e.pending_zone;
						e.epoch = e.staged_epoch;
						e.handoff_in_flight = false;
						e.pending_zone = 0U;
						e.staged_epoch = 0ULL;
						e.streamed_deltas = 0U;
						++r_metrics.total_handoffs_committed;
					}
				}
			}

			// Schmitt trigger handover check (+/- H_seam around seam_x).
			if (!e.handoff_in_flight) {
				const double signed_d = e.pos.x - cfg_.seam_x;
				uint16_t desired_zone = e.owner_zone;
				if (e.owner_zone == 1U && signed_d > cfg_.h_seam) {
					desired_zone = 2U;
				} else if (e.owner_zone == 2U && signed_d < -cfg_.h_seam) {
					desired_zone = 1U;
				}

				if (desired_zone != e.owner_zone) {
					uint64_t staged = 0ULL;
					if (lease_sm_.prepare_handoff(
								e.entity_id, e.owner_zone, desired_zone, e.epoch, staged) == LeaseOpStatus::Ok) {
						if (handoff_ticks_ == 0) {
							if (lease_sm_.commit_handoff(e.entity_id, desired_zone, staged, 0U) == LeaseOpStatus::Ok) {
								e.owner_zone = desired_zone;
								e.epoch = staged;
								++r_metrics.total_handoffs_committed;
							}
						} else {
							e.handoff_in_flight = true;
							e.pending_zone = desired_zone;
							e.staged_epoch = staged;
							e.remaining_handoff_ticks = handoff_ticks_;
							e.ghost_staged_pos = e.pos;
							e.ghost_staged_vel = e.vel;
							e.streamed_deltas = 0U;
						}
					}
				}
			}

			const double pos_err = e.pos.distance_to(oracle_pos_[i]);
			if (pos_err > r_metrics.max_trajectory_err_vs_oracle_m) {
				r_metrics.max_trajectory_err_vs_oracle_m = pos_err;
			}
		}

		// 3. Evaluate cross-seam proximity/hit detection against single-world oracle.
		// An interaction pair (i, j) with owner_zone[i] != owner_zone[j] and
		// ||pos_i - pos_j||_2 <= r_interact is detectable without blindspots iff
		// AT LEAST ONE (and for bidirectional hit authority, BOTH) owning zones
		// have the opposite entity mirrored inside its ghost-overlap buffer!
		// Specifically, Zone Z receives ghost updates from the opposite zone iff
		// the opposite entity lies within |x - seam_x| <= W_ghost.
		const double r_sq = cfg_.r_interact * cfg_.r_interact;
		const double ghost_tol = (cfg_.ghost_half_width > 0.0) ? (cfg_.ghost_half_width + 1e-9) : 0.0;
		(void)p_tick;
		for (size_t i = 0U; i < n; ++i) {
			for (size_t j = i + 1U; j < n; ++j) {
				if (entities_[i].owner_zone == entities_[j].owner_zone) {
					continue;
				}
				const double dist_sq = (entities_[i].pos - entities_[j].pos).norm_sq();
				if (dist_sq <= r_sq) {
					++r_metrics.oracle_cross_seam_hits;
					const bool j_visible_in_i_ghost =
							(std::abs(entities_[j].pos.x - cfg_.seam_x) <= ghost_tol);
					const bool i_visible_in_j_ghost =
							(std::abs(entities_[i].pos.x - cfg_.seam_x) <= ghost_tol);
					if (j_visible_in_i_ghost && i_visible_in_j_ghost) {
						++r_metrics.detected_cross_seam_hits;
					} else {
						++r_metrics.missed_cross_seam_hits;
					}
				}
			}
		}
	}
};

//==============================================================================
// SECTION 2: Rollback-Idempotent Audio/VFX Event Cancellation Algebra &
//            48 kHz Raised-Cosine Click-Splatter Suppression
//==============================================================================

// Tick-invariant causal event lineage key.
// Note that simulation tick / emission timestamp is deliberately EXCLUDED from
// the identity key so an event shifted by 1-2 ticks during rollback matches its
// prior predicted counterpart instead of spawning a duplicate audio chorus.
struct CausalEventKey {
	uint32_t source_entity = 0;
	uint32_t ability_id = 0;
	uint32_t causal_seq = 0;
	uint16_t channel_kind = 0;
	uint16_t surface_tag = 0;

	constexpr bool operator==(const CausalEventKey &p_o) const {
		return source_entity == p_o.source_entity &&
				ability_id == p_o.ability_id &&
				causal_seq == p_o.causal_seq &&
				channel_kind == p_o.channel_kind &&
				surface_tag == p_o.surface_tag;
	}

	constexpr bool operator!=(const CausalEventKey &p_o) const {
		return !(*this == p_o);
	}

	constexpr bool operator<(const CausalEventKey &p_o) const {
		if (source_entity != p_o.source_entity) {
			return source_entity < p_o.source_entity;
		}
		if (ability_id != p_o.ability_id) {
			return ability_id < p_o.ability_id;
		}
		if (causal_seq != p_o.causal_seq) {
			return causal_seq < p_o.causal_seq;
		}
		if (channel_kind != p_o.channel_kind) {
			return channel_kind < p_o.channel_kind;
		}
		return surface_tag < p_o.surface_tag;
	}
};

struct PresentationEvent {
	CausalEventKey key{};
	double emission_time_sec = 0.0;
	double duration_sec = 0.450;
	Vec3 position{};
	double gain = 1.0;
	double tone_freq_hz = 440.0;
};

enum class ReconcileDecision : uint8_t {
	KeepWarped = 0,   // Within Haas precedence window (<= tau_Haas): keep playing, update transform/gain
	RetractFade = 1,  // Cancelled or shifted beyond Haas window: C^1 raised-cosine fade-out
	SpawnSeek = 2,    // Newly spawned event in [t_now - duration, t_now]: start at exact elapsed cursor
	ElideExpired = 3  // Historical event already finished before t_now (or future event > t_now)
};

struct ReconcileOperation {
	ReconcileDecision decision = ReconcileDecision::KeepWarped;
	CausalEventKey key{};
	double anchor_emission_time_sec = 0.0;
	double target_emission_time_sec = 0.0;
	double timing_offset_sec = 0.0;
	double seek_cursor_sec = 0.0;
	double fade_duration_sec = 0.0;
	Vec3 position{};
	double gain = 1.0;

	bool operator==(const ReconcileOperation &p_o) const {
		return decision == p_o.decision &&
				key == p_o.key &&
				std::abs(anchor_emission_time_sec - p_o.anchor_emission_time_sec) <= 1e-12 &&
				std::abs(target_emission_time_sec - p_o.target_emission_time_sec) <= 1e-12 &&
				std::abs(timing_offset_sec - p_o.timing_offset_sec) <= 1e-12 &&
				std::abs(seek_cursor_sec - p_o.seek_cursor_sec) <= 1e-12 &&
				std::abs(fade_duration_sec - p_o.fade_duration_sec) <= 1e-12 &&
				position.distance_to(p_o.position) <= 1e-12 &&
				std::abs(gain - p_o.gain) <= 1e-12;
	}
};

struct EventReconcilerConfig {
	double haas_precedence_window_sec = 0.035; // 35 ms psychoacoustic fusion threshold
	double retract_fade_duration_sec = 0.005;  // 5 ms C^1 raised-cosine fade-out (240 samples at 48 kHz)
};

// C^1 raised-cosine cancellation & seek-onset window:
//   w_out(u) = 0.5 * (1 + cos(pi * u)),   u in [0, 1]
//   w_out(0) = 1, w_out(1) = 0, w_out'(0) = 0, w_out'(1) = 0.
struct RaisedCosineEnvelope {
	static double fade_out(double p_u) {
		if (p_u <= 0.0) {
			return 1.0;
		}
		if (p_u >= 1.0) {
			return 0.0;
		}
		return 0.5 * (1.0 + std::cos(kPi * p_u));
	}

	static double fade_in(double p_u) {
		return 1.0 - fade_out(p_u);
	}

	static double fade_out_derivative_du(double p_u) {
		if (p_u <= 0.0 || p_u >= 1.0) {
			return 0.0;
		}
		return -0.5 * kPi * std::sin(kPi * p_u);
	}

	static double linear_fade_out(double p_u) {
		if (p_u <= 0.0) {
			return 1.0;
		}
		if (p_u >= 1.0) {
			return 0.0;
		}
		return 1.0 - p_u;
	}
};

// Pure differential transcript reconciler R(E_old -> E_new) at commit time t_now.
class RollbackTranscriptReconciler {
public:
	static std::vector<PresentationEvent> canonicalize(const std::vector<PresentationEvent> &p_events) {
		std::vector<PresentationEvent> sorted = p_events;
		std::sort(
				sorted.begin(),
				sorted.end(),
				[](const PresentationEvent &p_a, const PresentationEvent &p_b) {
					if (p_a.key != p_b.key) {
						return p_a.key < p_b.key;
					}
					return p_a.emission_time_sec < p_b.emission_time_sec;
				});
		// Deduplicate identical causal keys deterministically (earliest emission wins).
		std::vector<PresentationEvent> unique_out;
		unique_out.reserve(sorted.size());
		for (const PresentationEvent &ev : sorted) {
			if (unique_out.empty() || unique_out.back().key != ev.key) {
				unique_out.push_back(ev);
			}
		}
		return unique_out;
	}

	static std::vector<ReconcileOperation> reconcile(
			double p_now_sec,
			const std::vector<PresentationEvent> &p_old_transcript,
			const std::vector<PresentationEvent> &p_new_transcript,
			const EventReconcilerConfig &p_cfg = EventReconcilerConfig{}) {
		const std::vector<PresentationEvent> old_c = canonicalize(p_old_transcript);
		const std::vector<PresentationEvent> new_c = canonicalize(p_new_transcript);

		std::vector<ReconcileOperation> ops;
		size_t i = 0U;
		size_t j = 0U;

		auto is_audible_at_now = [&](const PresentationEvent &p_ev) -> bool {
			const double elapsed = p_now_sec - p_ev.emission_time_sec;
			return (elapsed >= 0.0) && (elapsed < p_ev.duration_sec);
		};

		auto emit_spawn_or_elide = [&](const PresentationEvent &p_new_ev) {
			ReconcileOperation op;
			op.key = p_new_ev.key;
			op.anchor_emission_time_sec = p_new_ev.emission_time_sec;
			op.target_emission_time_sec = p_new_ev.emission_time_sec;
			op.timing_offset_sec = 0.0;
			op.position = p_new_ev.position;
			op.gain = p_new_ev.gain;
			const double elapsed = p_now_sec - p_new_ev.emission_time_sec;
			if (elapsed >= 0.0 && elapsed < p_new_ev.duration_sec) {
				op.decision = ReconcileDecision::SpawnSeek;
				op.seek_cursor_sec = elapsed;
				op.fade_duration_sec = (elapsed > 0.0) ? p_cfg.retract_fade_duration_sec : 0.0;
			} else {
				op.decision = ReconcileDecision::ElideExpired;
				op.seek_cursor_sec = 0.0;
				op.fade_duration_sec = 0.0;
			}
			ops.push_back(op);
		};

		auto emit_retract_if_audible = [&](const PresentationEvent &p_old_ev) {
			if (!is_audible_at_now(p_old_ev)) {
				return;
			}
			ReconcileOperation op;
			op.decision = ReconcileDecision::RetractFade;
			op.key = p_old_ev.key;
			op.anchor_emission_time_sec = p_old_ev.emission_time_sec;
			op.target_emission_time_sec = p_old_ev.emission_time_sec;
			op.timing_offset_sec = 0.0;
			op.seek_cursor_sec = p_now_sec - p_old_ev.emission_time_sec;
			op.fade_duration_sec = p_cfg.retract_fade_duration_sec;
			op.position = p_old_ev.position;
			op.gain = p_old_ev.gain;
			ops.push_back(op);
		};

		while (i < old_c.size() || j < new_c.size()) {
			if (j >= new_c.size() || (i < old_c.size() && old_c[i].key < new_c[j].key)) {
				// Key present only in E_old: retract via C^1 raised-cosine fade if currently audible.
				emit_retract_if_audible(old_c[i]);
				++i;
			} else if (i >= old_c.size() || new_c[j].key < old_c[i].key) {
				// Key present only in E_new: spawn at exact elapsed playback cursor Delta_tau_seek.
				emit_spawn_or_elide(new_c[j]);
				++j;
			} else {
				// Key present in both E_old and E_new.
				const PresentationEvent &ev_old = old_c[i];
				const PresentationEvent &ev_new = new_c[j];
				const double dt_shift = ev_new.emission_time_sec - ev_old.emission_time_sec;
				const bool old_audible = is_audible_at_now(ev_old);

				if (old_audible && std::abs(dt_shift) <= p_cfg.haas_precedence_window_sec) {
					// Keep active hardware voice without retriggering transient!
					ReconcileOperation op;
					op.decision = ReconcileDecision::KeepWarped;
					op.key = ev_new.key;
					op.anchor_emission_time_sec = ev_old.emission_time_sec;
					op.target_emission_time_sec = ev_new.emission_time_sec;
					op.timing_offset_sec = dt_shift;
					op.seek_cursor_sec = p_now_sec - ev_old.emission_time_sec;
					op.fade_duration_sec = 0.0;
					op.position = ev_new.position;
					op.gain = ev_new.gain;
					ops.push_back(op);
				} else {
					// Shift exceeds Haas fusion threshold (or old voice was not yet/no longer active):
					// cleanly fade out audible stale voice and spawn/seek at true new timestamp.
					emit_retract_if_audible(ev_old);
					emit_spawn_or_elide(ev_new);
				}
				++i;
				++j;
			}
		}
		return ops;
	}
};

// Stateful live hardware + staged rollback voice deck proving:
//   1. Strict idempotence: apply_rollback(t_now, E) twice == apply_rollback(t_now, E) once.
//   2. Exact M-fold cascading rollback telescoping: applying arbitrary intermediate
//      rollback transcripts E^(1), E^(2), ..., E^(M) sequentially before audio DMA commit
//      at t_now produces the EXACT same live voice table and operation set as a single
//      direct reconciliation E^(0) -> E^(M), with zero orphan fade voices and zero
//      cumulative Haas anchor drift!
struct LiveVoiceEntry {
	CausalEventKey key{};
	bool hardware_committed = false;   // True iff samples were already emitted to hardware prior to t_now
	bool retracting_fade = false;      // True iff voice is in C^1 raised-cosine cancellation tail
	double hw_anchor_time_sec = 0.0;   // Immutable hardware playback start timestamp (prevents cumulative Haas drift)
	double hw_duration_sec = 0.0;      // Committed hardware baseline duration
	Vec3 hw_position{};                // Committed hardware baseline 3D position
	double hw_gain = 1.0;              // Committed hardware baseline gain
	double logical_time_sec = 0.0;     // Latest authoritative event timestamp
	double duration_sec = 0.0;
	double retract_started_sec = 0.0;
	double fade_duration_sec = 0.0;
	Vec3 position{};
	double gain = 1.0;

	double playback_cursor_at(double p_now_sec) const {
		return std::max(0.0, p_now_sec - hw_anchor_time_sec);
	}

	bool operator==(const LiveVoiceEntry &p_o) const {
		return key == p_o.key &&
				hardware_committed == p_o.hardware_committed &&
				retracting_fade == p_o.retracting_fade &&
				std::abs(hw_anchor_time_sec - p_o.hw_anchor_time_sec) <= 1e-12 &&
				std::abs(logical_time_sec - p_o.logical_time_sec) <= 1e-12 &&
				std::abs(duration_sec - p_o.duration_sec) <= 1e-12 &&
				std::abs(retract_started_sec - p_o.retract_started_sec) <= 1e-12 &&
				std::abs(fade_duration_sec - p_o.fade_duration_sec) <= 1e-12 &&
				position.distance_to(p_o.position) <= 1e-12 &&
				std::abs(gain - p_o.gain) <= 1e-12;
	}
};

class CascadingRollbackVoiceDeck {
private:
	EventReconcilerConfig cfg_{};
	std::vector<LiveVoiceEntry> voices_;

	void sort_voices() {
		std::sort(
				voices_.begin(),
				voices_.end(),
				[](const LiveVoiceEntry &p_a, const LiveVoiceEntry &p_b) {
					if (p_a.key != p_b.key) {
						return p_a.key < p_b.key;
					}
					if (p_a.hardware_committed != p_b.hardware_committed) {
						return p_a.hardware_committed > p_b.hardware_committed;
					}
					return p_a.retracting_fade > p_b.retracting_fade;
				});
	}

public:
	explicit CascadingRollbackVoiceDeck(const EventReconcilerConfig &p_cfg = EventReconcilerConfig{})
			: cfg_(p_cfg) {}

	const std::vector<LiveVoiceEntry> &voices() const { return voices_; }

	// Commits initial baseline transcript E^(0) to audio DMA at p_now_sec.
	void seed_committed_baseline(double p_now_sec, const std::vector<PresentationEvent> &p_baseline) {
		voices_.clear();
		const std::vector<PresentationEvent> canon = RollbackTranscriptReconciler::canonicalize(p_baseline);
		for (const PresentationEvent &ev : canon) {
			const double elapsed = p_now_sec - ev.emission_time_sec;
			if (elapsed >= 0.0 && elapsed < ev.duration_sec) {
				LiveVoiceEntry v;
				v.key = ev.key;
				v.hardware_committed = true;
				v.retracting_fade = false;
				v.hw_anchor_time_sec = ev.emission_time_sec;
				v.hw_duration_sec = ev.duration_sec;
				v.hw_position = ev.position;
				v.hw_gain = ev.gain;
				v.logical_time_sec = ev.emission_time_sec;
				v.duration_sec = ev.duration_sec;
				v.position = ev.position;
				v.gain = ev.gain;
				voices_.push_back(v);
			}
		}
		sort_voices();
	}

	// Step-by-step rollback reconciliation against ONLY current voice state (zero lookahead!).
	// Uncommitted staged voices from earlier intermediate rollbacks at the same p_now_sec
	// update or annihilate cleanly, while hardware-committed voices anchor Haas checks
	// strictly to hw_anchor_time_sec.
	void apply_rollback_step(double p_now_sec, const std::vector<PresentationEvent> &p_new_transcript) {
		const std::vector<PresentationEvent> new_c = RollbackTranscriptReconciler::canonicalize(p_new_transcript);

		// Separate hardware-committed voices from uncommitted staged voices of this frame;
		// uncommitted staged voices have emitted 0 DMA samples and can be cleanly replaced.
		std::vector<LiveVoiceEntry> hw_voices;
		hw_voices.reserve(voices_.size());
		for (const LiveVoiceEntry &v : voices_) {
			if (v.hardware_committed) {
				const double elapsed = p_now_sec - v.hw_anchor_time_sec;
				if (elapsed >= 0.0 && elapsed < v.duration_sec) {
					hw_voices.push_back(v);
				}
			}
		}
		std::sort(
				hw_voices.begin(),
				hw_voices.end(),
				[](const LiveVoiceEntry &p_a, const LiveVoiceEntry &p_b) {
					return p_a.key < p_b.key;
				});

		std::vector<LiveVoiceEntry> next_voices;
		next_voices.reserve(hw_voices.size() + new_c.size());

		size_t i = 0U;
		size_t j = 0U;
		while (i < hw_voices.size() || j < new_c.size()) {
			if (j >= new_c.size() || (i < hw_voices.size() && hw_voices[i].key < new_c[j].key)) {
				// Hardware-committed voice cancelled by latest rollback: put in C^1 fade-out
				// anchored strictly to its committed hardware baseline attributes.
				LiveVoiceEntry fading = hw_voices[i];
				fading.retracting_fade = true;
				fading.retract_started_sec = p_now_sec;
				fading.fade_duration_sec = cfg_.retract_fade_duration_sec;
				fading.logical_time_sec = fading.hw_anchor_time_sec;
				fading.duration_sec = fading.hw_duration_sec;
				fading.position = fading.hw_position;
				fading.gain = fading.hw_gain;
				next_voices.push_back(fading);
				++i;
			} else if (i >= hw_voices.size() || new_c[j].key < hw_voices[i].key) {
				// Brand-new event not currently playing on hardware: stage SpawnSeek if audible.
				const PresentationEvent &ev = new_c[j];
				const double elapsed = p_now_sec - ev.emission_time_sec;
				if (elapsed >= 0.0 && elapsed < ev.duration_sec) {
					LiveVoiceEntry spawned;
					spawned.key = ev.key;
					spawned.hardware_committed = false;
					spawned.retracting_fade = false;
					spawned.hw_anchor_time_sec = ev.emission_time_sec;
					spawned.hw_duration_sec = ev.duration_sec;
					spawned.hw_position = ev.position;
					spawned.hw_gain = ev.gain;
					spawned.logical_time_sec = ev.emission_time_sec;
					spawned.duration_sec = ev.duration_sec;
					spawned.fade_duration_sec = (elapsed > 0.0) ? cfg_.retract_fade_duration_sec : 0.0;
					spawned.position = ev.position;
					spawned.gain = ev.gain;
					next_voices.push_back(spawned);
				}
				++j;
			} else {
				// Key exists on hardware AND in new transcript: test against immutable hw_anchor_time_sec!
				LiveVoiceEntry hw = hw_voices[i];
				const PresentationEvent &ev = new_c[j];
				const double dt_from_hw = ev.emission_time_sec - hw.hw_anchor_time_sec;

				if (std::abs(dt_from_hw) <= cfg_.haas_precedence_window_sec) {
					// Inside Haas fusion window (even if an earlier intermediate rollback had faded it!):
					// restore seamless hardware continuation without duplicate transient.
					hw.retracting_fade = false;
					hw.retract_started_sec = 0.0;
					hw.fade_duration_sec = 0.0;
					hw.logical_time_sec = ev.emission_time_sec;
					hw.duration_sec = ev.duration_sec;
					hw.position = ev.position;
					hw.gain = ev.gain;
					next_voices.push_back(hw);
				} else {
					// Beyond Haas window: fade out old hardware voice (preserving committed
					// hardware baseline attributes) and stage sought new voice.
					hw.retracting_fade = true;
					hw.retract_started_sec = p_now_sec;
					hw.fade_duration_sec = cfg_.retract_fade_duration_sec;
					hw.logical_time_sec = hw.hw_anchor_time_sec;
					hw.duration_sec = hw.hw_duration_sec;
					hw.position = hw.hw_position;
					hw.gain = hw.hw_gain;
					next_voices.push_back(hw);

					const double elapsed = p_now_sec - ev.emission_time_sec;
					if (elapsed >= 0.0 && elapsed < ev.duration_sec) {
						LiveVoiceEntry spawned;
						spawned.key = ev.key;
						spawned.hardware_committed = false;
						spawned.retracting_fade = false;
						spawned.hw_anchor_time_sec = ev.emission_time_sec;
						spawned.hw_duration_sec = ev.duration_sec;
						spawned.hw_position = ev.position;
						spawned.hw_gain = ev.gain;
						spawned.logical_time_sec = ev.emission_time_sec;
						spawned.duration_sec = ev.duration_sec;
						spawned.fade_duration_sec = (elapsed > 0.0) ? cfg_.retract_fade_duration_sec : 0.0;
						spawned.position = ev.position;
						spawned.gain = ev.gain;
						next_voices.push_back(spawned);
					}
				}
				++i;
				++j;
			}
		}

		voices_ = std::move(next_voices);
		sort_voices();
	}

	// Advances audio DMA render clock to p_new_now_sec, retiring completed fades
	// and promoting active staged voices to hardware_committed.
	void commit_audio_dma_until(double p_new_now_sec) {
		std::vector<LiveVoiceEntry> surviving;
		surviving.reserve(voices_.size());
		for (LiveVoiceEntry &v : voices_) {
			if (v.retracting_fade) {
				if (p_new_now_sec < v.retract_started_sec + v.fade_duration_sec &&
						(p_new_now_sec - v.hw_anchor_time_sec) < v.duration_sec) {
					v.hardware_committed = true;
					surviving.push_back(v);
				}
			} else {
				const double elapsed = p_new_now_sec - v.hw_anchor_time_sec;
				if (elapsed >= 0.0 && elapsed < v.duration_sec) {
					v.hardware_committed = true;
					v.hw_duration_sec = v.duration_sec;
					v.hw_position = v.position;
					v.hw_gain = v.gain;
					surviving.push_back(v);
				}
			}
		}
		voices_ = std::move(surviving);
		sort_voices();
	}

	size_t count_non_retracting_for_key(const CausalEventKey &p_key) const {
		size_t c = 0U;
		for (const LiveVoiceEntry &v : voices_) {
			if (!v.retracting_fade && v.key == p_key) {
				++c;
			}
		}
		return c;
	}
};

// In-place iterative Radix-2 Cooley-Tukey complex FFT (power-of-two N) for
// deterministic 48 kHz spectral click-splatter quantification.
struct ComplexSample {
	double re = 0.0;
	double im = 0.0;

	constexpr double mag_sq() const { return re * re + im * im; }
};

inline bool radix2_fft_inplace(std::vector<ComplexSample> &r_buf) {
	const size_t n = r_buf.size();
	if (n == 0U || (n & (n - 1U)) != 0U) {
		return false;
	}

	// Bit-reversal permutation.
	size_t j = 0U;
	for (size_t i = 1U; i < n; ++i) {
		size_t bit = n >> 1U;
		while ((j & bit) != 0U) {
			j ^= bit;
			bit >>= 1U;
		}
		j ^= bit;
		if (i < j) {
			std::swap(r_buf[i], r_buf[j]);
		}
	}

	// Butterfly stages.
	for (size_t len = 2U; len <= n; len <<= 1U) {
		const double half_len = static_cast<double>(len >> 1U);
		const size_t half = len >> 1U;
		for (size_t base = 0U; base < n; base += len) {
			for (size_t k = 0U; k < half; ++k) {
				const double angle = -kPi * static_cast<double>(k) / half_len;
				const double w_re = std::cos(angle);
				const double w_im = std::sin(angle);
				const ComplexSample u = r_buf[base + k];
				const ComplexSample v = r_buf[base + k + half];
				const double tv_re = v.re * w_re - v.im * w_im;
				const double tv_im = v.re * w_im + v.im * w_re;
				r_buf[base + k].re = u.re + tv_re;
				r_buf[base + k].im = u.im + tv_im;
				r_buf[base + k + half].re = u.re - tv_re;
				r_buf[base + k + half].im = u.im - tv_im;
			}
		}
	}
	return true;
}

struct ClickSplatterResult {
	double hard_step_hf_energy = 0.0;
	double linear_ramp_hf_energy = 0.0;
	double raised_cosine_hf_energy = 0.0;
	double raised_cosine_suppression_vs_hard_db = 0.0;
	double raised_cosine_suppression_vs_linear_db = 0.0;
};

// Measures high-frequency audible click splatter in [p_hf_min_hz, p_hf_max_hz]
// (default [4 kHz, 20 kHz] at 48 kHz sample rate) when an active tone of
// frequency p_freq_hz and phase p_phase_rad is cancelled mid-waveform.
// Uses a smooth 10 ms C^1 raised-cosine onset at sample 0 and cancels at
// sample N/2 so both signals have compact support strictly inside [0, N),
// isolating the exact cancellation transient without frame-boundary leakage.
inline ClickSplatterResult measure_48khz_click_splatter(
		double p_freq_hz,
		double p_phase_rad,
		double p_fade_duration_sec = 0.005,
		double p_sample_rate_hz = 48000.0,
		size_t p_fft_size = 2048U,
		double p_hf_min_hz = 4000.0,
		double p_hf_max_hz = 20000.0) {
	const size_t n = p_fft_size;
	const size_t cut_idx = n / 2U;
	const size_t onset_samples = std::min<size_t>(cut_idx / 2U, static_cast<size_t>(std::llround(0.010 * p_sample_rate_hz)));
	const size_t fade_samples = std::max<size_t>(
			1U,
			std::min<size_t>(n - cut_idx - 1U, static_cast<size_t>(std::llround(p_fade_duration_sec * p_sample_rate_hz))));

	std::vector<ComplexSample> buf_hard(n);
	std::vector<ComplexSample> buf_lin(n);
	std::vector<ComplexSample> buf_cos(n);

	for (size_t i = 0U; i < n; ++i) {
		const double t = static_cast<double>(i) / p_sample_rate_hz;
		const double carrier = std::cos(2.0 * kPi * p_freq_hz * t + p_phase_rad);
		double onset_env = 1.0;
		if (onset_samples > 0U && i < onset_samples) {
			onset_env = RaisedCosineEnvelope::fade_in(
					static_cast<double>(i) / static_cast<double>(onset_samples));
		}

		if (i < cut_idx) {
			const double s = onset_env * carrier;
			buf_hard[i].re = s;
			buf_lin[i].re = s;
			buf_cos[i].re = s;
		} else {
			buf_hard[i].re = 0.0;
			const size_t m = i - cut_idx;
			if (m <= fade_samples) {
				const double u = static_cast<double>(m) / static_cast<double>(fade_samples);
				buf_lin[i].re = onset_env * carrier * RaisedCosineEnvelope::linear_fade_out(u);
				buf_cos[i].re = onset_env * carrier * RaisedCosineEnvelope::fade_out(u);
			}
		}
	}

	radix2_fft_inplace(buf_hard);
	radix2_fft_inplace(buf_lin);
	radix2_fft_inplace(buf_cos);

	const double bin_hz = p_sample_rate_hz / static_cast<double>(n);
	const size_t k_min = std::max<size_t>(1U, static_cast<size_t>(std::ceil(p_hf_min_hz / bin_hz)));
	const size_t k_max = std::min<size_t>((n / 2U) - 1U, static_cast<size_t>(std::floor(p_hf_max_hz / bin_hz)));

	double e_hard = 0.0;
	double e_lin = 0.0;
	double e_cos = 0.0;
	for (size_t k = k_min; k <= k_max; ++k) {
		e_hard += buf_hard[k].mag_sq();
		e_lin += buf_lin[k].mag_sq();
		e_cos += buf_cos[k].mag_sq();
	}

	ClickSplatterResult res;
	res.hard_step_hf_energy = e_hard;
	res.linear_ramp_hf_energy = e_lin;
	res.raised_cosine_hf_energy = e_cos;
	const double floor_eps = 1e-30;
	res.raised_cosine_suppression_vs_hard_db =
			10.0 * std::log10(std::max(e_hard, floor_eps) / std::max(e_cos, floor_eps));
	res.raised_cosine_suppression_vs_linear_db =
			10.0 * std::log10(std::max(e_lin, floor_eps) / std::max(e_cos, floor_eps));
	return res;
}

//==============================================================================
// SECTION 3: TTI-Clamped C^1 Cubic Hermite Predictive-to-Authoritative
//            3D Ballistic Projectile Trajectory Splice
//==============================================================================

// Exact analytical 3D ballistic curve supporting both vacuum gravity (drag = 0)
// and linear aerodynamic drag dv/dt = g - drag * v with smooth Taylor limit as
// drag * t -> 0 so position and velocity are analytic and exact at all times.
struct BallisticTrajectory3D {
	Vec3 p0{};
	Vec3 v0{};
	Vec3 gravity = Vec3(0.0, -9.81, 0.0);
	double linear_drag = 0.0; // 1/s (>= 0)

	// phi_1(x) = (1 - exp(-x)) / x, smooth across x = 0.
	static double phi1(double p_x) {
		if (std::abs(p_x) < 1e-5) {
			const double x2 = p_x * p_x;
			const double x3 = x2 * p_x;
			return 1.0 - 0.5 * p_x + (x2 / 6.0) - (x3 / 24.0);
		}
		return (1.0 - std::exp(-p_x)) / p_x;
	}

	// phi_2(x) = (x - (1 - exp(-x))) / x^2, smooth across x = 0.
	static double phi2(double p_x) {
		if (std::abs(p_x) < 1e-5) {
			const double x2 = p_x * p_x;
			const double x3 = x2 * p_x;
			return 0.5 - (p_x / 6.0) + (x2 / 24.0) - (x3 / 120.0);
		}
		return (p_x - (1.0 - std::exp(-p_x))) / (p_x * p_x);
	}

	Vec3 position_at(double p_t) const {
		if (linear_drag <= 0.0) {
			return p0 + v0 * p_t + gravity * (0.5 * p_t * p_t);
		}
		const double x = linear_drag * p_t;
		const double c1 = p_t * phi1(x);
		const double c2 = (p_t * p_t) * phi2(x);
		return p0 + v0 * c1 + gravity * c2;
	}

	Vec3 velocity_at(double p_t) const {
		if (linear_drag <= 0.0) {
			return v0 + gravity * p_t;
		}
		const double x = linear_drag * p_t;
		const double e = std::exp(-x);
		const double c1 = p_t * phi1(x);
		return v0 * e + gravity * c1;
	}

	Vec3 acceleration_at(double p_t) const {
		if (linear_drag <= 0.0) {
			return gravity;
		}
		return gravity - velocity_at(p_t) * linear_drag;
	}
};

struct ProjectileSpliceConfig {
	double nominal_blend_sec = 0.180; // T_nom (e.g. 180 ms visual blend horizon)
	double tti_clamp_kappa = 0.85;    // kappa in (0, 1], enforces T_b = min(T_nom, kappa * T_rem)
};

enum class SpliceLaw : uint8_t {
	ClampedCubicHermite = 0, // Proposed: T_b = min(T_nom, kappa * T_rem), C^1 defect-decay kernel
	HardSnap = 1,            // Baseline 1: delta(tau) = 0 for tau >= 0 (C^0 handover pop)
	LinearPositionLerp = 2,  // Baseline 2: delta(tau) = (1 - tau/T_b) * e_0 (C^1 velocity kink)
	ExponentialDecay = 3,    // Baseline 3: infinite-support exponential decay (residual terminal miss)
	UnclampedHermite = 4     // Baseline 4: fixed T_b = T_nom ignoring T_rem (close-range terminal miss)
};

struct ProjectileKinematicSample {
	Vec3 pos{};
	Vec3 vel{};
	Vec3 acc{};
};

// Evaluates predictive-to-authoritative 3D ballistic projectile splicing:
//   p_vis(t) = p_auth(t) + delta(t - t_handover)   for t >= t_handover,
//   p_vis(t) = p_pred(t)                           for t <  t_handover,
// where for ClampedCubicHermite:
//   T_rem = t_impact - t_handover,
//   T_b   = min(T_nom, kappa * T_rem),   s = (t - t_handover) / T_b in [0, 1),
//   delta(s) = (1 - s)^2 (1 + 2s) e_0 + s (1 - s)^2 T_b de_0,   and 0 for s >= 1.
class HermiteProjectileSplicer3D {
private:
	BallisticTrajectory3D pred_{};
	BallisticTrajectory3D auth_{};
	double t_handover_sec_ = 0.0;
	double t_impact_sec_ = 1.0;
	double t_rem_sec_ = 1.0;
	double t_blend_sec_ = 0.180;
	ProjectileSpliceConfig cfg_{};
	Vec3 e0_pos_{};
	Vec3 e0_vel_{};

public:
	HermiteProjectileSplicer3D() = default;

	HermiteProjectileSplicer3D(
			const BallisticTrajectory3D &p_pred,
			const BallisticTrajectory3D &p_auth,
			double p_t_handover_sec,
			double p_t_impact_sec,
			const ProjectileSpliceConfig &p_cfg = ProjectileSpliceConfig{})
			: pred_(p_pred),
			  auth_(p_auth),
			  t_handover_sec_(p_t_handover_sec),
			  t_impact_sec_(p_t_impact_sec),
			  cfg_(p_cfg) {
		t_rem_sec_ = std::max(0.0, p_t_impact_sec - p_t_handover_sec);
		const double clamped_kappa = clamp_scalar(p_cfg.tti_clamp_kappa, 1e-6, 1.0);
		const double nom = std::max(0.0, p_cfg.nominal_blend_sec);
		t_blend_sec_ = (t_rem_sec_ > 0.0) ? std::min(nom, clamped_kappa * t_rem_sec_) : 0.0;
		e0_pos_ = pred_.position_at(t_handover_sec_) - auth_.position_at(t_handover_sec_);
		e0_vel_ = pred_.velocity_at(t_handover_sec_) - auth_.velocity_at(t_handover_sec_);
	}

	double handover_time_sec() const { return t_handover_sec_; }
	double impact_time_sec() const { return t_impact_sec_; }
	double remaining_tti_sec() const { return t_rem_sec_; }
	double blend_horizon_sec() const { return t_blend_sec_; }
	const Vec3 &initial_pos_defect() const { return e0_pos_; }
	const Vec3 &initial_vel_defect() const { return e0_vel_; }

	// Closed-form uniform defect excursion bound on [0, T_b]:
	//   max_{s in [0,1]} |h_00(s)| = 1,   max_{s in [0,1]} |h_10(s)| = h_10(1/3) = 4/27.
	double closed_form_max_defect_bound_m() const {
		return e0_pos_.norm() + (4.0 / 27.0) * t_blend_sec_ * e0_vel_.norm();
	}

	// Closed-form uniform corrective acceleration bound on [0, T_b]:
	//   ||d^2 delta / d tau^2||_2 <= (6 / T_b^2) ||e_0||_2 + (4 / T_b) ||de_0||_2.
	double closed_form_max_corrective_accel_bound_mps2() const {
		if (t_blend_sec_ <= 1e-15) {
			return 0.0;
		}
		return (6.0 / (t_blend_sec_ * t_blend_sec_)) * e0_pos_.norm() +
				(4.0 / t_blend_sec_) * e0_vel_.norm();
	}

	ProjectileKinematicSample evaluate_defect(double p_tau_sec, SpliceLaw p_law = SpliceLaw::ClampedCubicHermite) const {
		ProjectileKinematicSample out;
		if (p_tau_sec < 0.0) {
			const double t = t_handover_sec_ + p_tau_sec;
			out.pos = pred_.position_at(t) - auth_.position_at(t);
			out.vel = pred_.velocity_at(t) - auth_.velocity_at(t);
			out.acc = pred_.acceleration_at(t) - auth_.acceleration_at(t);
			return out;
		}

		switch (p_law) {
			case SpliceLaw::HardSnap: {
				return out; // Zero defect for tau >= 0 -> C^0 jump at tau = 0.
			}
			case SpliceLaw::LinearPositionLerp: {
				const double tb = t_blend_sec_;
				if (tb <= 1e-15 || p_tau_sec >= tb) {
					return out;
				}
				const double s = p_tau_sec / tb;
				out.pos = e0_pos_ * (1.0 - s);
				out.vel = e0_pos_ * (-1.0 / tb);
				out.acc = Vec3(0.0, 0.0, 0.0);
				return out;
			}
			case SpliceLaw::ExponentialDecay: {
				// First-order exponential smoothing decay exp(-tau / T_nom):
				// has infinite support (never reaches exact 0 at finite T_rem)
				// and exhibits an initial C^1 velocity kink at tau = 0+.
				const double tau_c = std::max(1e-6, cfg_.nominal_blend_sec);
				const double lam = 1.0 / tau_c;
				const double e = std::exp(-lam * p_tau_sec);
				out.pos = e0_pos_ * e;
				out.vel = e0_pos_ * (-lam * e);
				out.acc = e0_pos_ * (lam * lam * e);
				return out;
			}
			case SpliceLaw::UnclampedHermite:
			case SpliceLaw::ClampedCubicHermite: {
				const double tb = (p_law == SpliceLaw::ClampedCubicHermite)
						? t_blend_sec_
						: std::max(0.0, cfg_.nominal_blend_sec);
				if (tb <= 1e-15 || p_tau_sec >= tb) {
					return out;
				}
				const double s = p_tau_sec / tb;
				const double om = 1.0 - s;
				const double h00 = om * om * (1.0 + 2.0 * s);
				const double h10 = s * om * om;
				const double dh00_dtau = (-6.0 * s * om) / tb;
				const double dh10_dtau = om * (1.0 - 3.0 * s);
				const double d2h00_dtau2 = (6.0 * (2.0 * s - 1.0)) / (tb * tb);
				const double d2h10_dtau2 = (2.0 * (3.0 * s - 2.0)) / tb;

				out.pos = e0_pos_ * h00 + e0_vel_ * (tb * h10);
				out.vel = e0_pos_ * dh00_dtau + e0_vel_ * dh10_dtau;
				out.acc = e0_pos_ * d2h00_dtau2 + e0_vel_ * d2h10_dtau2;
				return out;
			}
		}
		return out;
	}

	ProjectileKinematicSample evaluate_visual(double p_t_sec, SpliceLaw p_law = SpliceLaw::ClampedCubicHermite) const {
		if (p_t_sec < t_handover_sec_) {
			ProjectileKinematicSample out;
			out.pos = pred_.position_at(p_t_sec);
			out.vel = pred_.velocity_at(p_t_sec);
			out.acc = pred_.acceleration_at(p_t_sec);
			return out;
		}
		const ProjectileKinematicSample def = evaluate_defect(p_t_sec - t_handover_sec_, p_law);
		ProjectileKinematicSample out;
		out.pos = auth_.position_at(p_t_sec) + def.pos;
		out.vel = auth_.velocity_at(p_t_sec) + def.vel;
		out.acc = auth_.acceleration_at(p_t_sec) + def.acc;
		return out;
	}
};

} // namespace mathdot_handover
