/**************************************************************************/
/*  authority_rollback.h                                                  */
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

// Clean-room, header-only C++17 research witness for server-authoritative
// spatial interest management, kinematic/cadence anti-cheat validation, and
// dual-trajectory space-time causal light-cone partial rollback:
//   1. 64-bit 2D/3D Morton Z-order codec + path-compressed hierarchical
//      quadtree AABB-circle range query, dual-threshold Schmitt-trigger AoI
//      hysteresis (radial + view-cone + inner omnidirectional acoustic ring),
//      and exact segment-vs-Minkowski-reachability-disk RTT-horizon fog-of-war
//      pre-replication.
//   2. Discrete Pontryagin K-step damped kinematic reachability ball with
//      authoritative knockback impulse subtraction and exact Euclidean boundary
//      projection clamp, paired with an exact integer-nanosecond server-clocked
//      leaky-bucket token-cadence policer.
//   3. Deterministic fixed-point integer 2D multi-island collision arena
//      (256 bodies across 16 spatial islands) with 256-bit homomorphic LtHash
//      world digest over (Z_{2^64})^4 and dual-trajectory (Old U New) causal
//      light-cone partial rollback.
//
// Designed as an isolated research witness complementing
// `modules/mathdot/mathdot_network.h` (`MathdotStateCoder`, `MathdotStateDiff`,
// `MathdotRepair`) with zero modifications to shared engine headers.

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <limits>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace mathdot_authority {

constexpr double kPi = 3.141592653589793238462643383279502884;

inline double clamp_scalar(double p_v, double p_lo, double p_hi) {
	return (p_v < p_lo) ? p_lo : ((p_v > p_hi) ? p_hi : p_v);
}

inline uint64_t splitmix64(uint64_t p_x) {
	p_x += 0x9e3779b97f4a7c15ULL;
	p_x = (p_x ^ (p_x >> 30U)) * 0xbf58476d1ce4e5b9ULL;
	p_x = (p_x ^ (p_x >> 27U)) * 0x94d049bb133111ebULL;
	return p_x ^ (p_x >> 31U);
}

// Exact deterministic integer floor(sqrt(n)) for all uint64_t n without libm.
inline uint64_t isqrt_u64(uint64_t p_n) {
	uint64_t rem = p_n;
	uint64_t root = 0ULL;
	uint64_t bit = 1ULL << 62U;
	while (bit > rem) {
		bit >>= 2U;
	}
	while (bit != 0ULL) {
		if (rem >= root + bit) {
			rem -= root + bit;
			root = (root >> 1U) + bit;
		} else {
			root >>= 1U;
		}
		bit >>= 2U;
	}
	return root;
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
	constexpr double cross(const Vec2 &p_o) const { return x * p_o.y - y * p_o.x; }
	constexpr double norm_sq() const { return x * x + y * y; }
	double norm() const { return std::sqrt(norm_sq()); }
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

	Vec3 &operator+=(const Vec3 &p_o) {
		x += p_o.x;
		y += p_o.y;
		z += p_o.z;
		return *this;
	}

	constexpr double dot(const Vec3 &p_o) const { return x * p_o.x + y * p_o.y + z * p_o.z; }
	constexpr double norm_sq() const { return x * x + y * y + z * z; }
	double norm() const { return std::sqrt(norm_sq()); }
};

struct Segment2D {
	Vec2 a;
	Vec2 b;

	constexpr Segment2D() = default;
	constexpr Segment2D(const Vec2 &p_a, const Vec2 &p_b) : a(p_a), b(p_b) {}
};

//==============================================================================
// 1. Morton Z-Order Spatial AoI, Dual-Threshold Schmitt Hysteresis &
//    RTT-Horizon Fog-of-War Pre-Replication
//==============================================================================

class MortonCodec {
public:
	static constexpr uint64_t part1by1_u32(uint32_t p_v) {
		uint64_t w = static_cast<uint64_t>(p_v);
		w = (w ^ (w << 16U)) & 0x0000FFFF0000FFFFULL;
		w = (w ^ (w << 8U)) & 0x00FF00FF00FF00FFULL;
		w = (w ^ (w << 4U)) & 0x0F0F0F0F0F0F0F0FULL;
		w = (w ^ (w << 2U)) & 0x3333333333333333ULL;
		w = (w ^ (w << 1U)) & 0x5555555555555555ULL;
		return w;
	}

	static constexpr uint32_t compact1by1_u64(uint64_t p_w) {
		p_w &= 0x5555555555555555ULL;
		p_w = (p_w ^ (p_w >> 1U)) & 0x3333333333333333ULL;
		p_w = (p_w ^ (p_w >> 2U)) & 0x0F0F0F0F0F0F0F0FULL;
		p_w = (p_w ^ (p_w >> 4U)) & 0x00FF00FF00FF00FFULL;
		p_w = (p_w ^ (p_w >> 8U)) & 0x0000FFFF0000FFFFULL;
		p_w = (p_w ^ (p_w >> 16U)) & 0x00000000FFFFFFFFULL;
		return static_cast<uint32_t>(p_w);
	}

	static constexpr uint64_t encode_2d(uint32_t p_x, uint32_t p_y) {
		return part1by1_u32(p_x) | (part1by1_u32(p_y) << 1U);
	}

	static constexpr void decode_2d(uint64_t p_code, uint32_t &r_x, uint32_t &r_y) {
		r_x = compact1by1_u64(p_code);
		r_y = compact1by1_u64(p_code >> 1U);
	}

	static uint64_t encode_2d_ref(uint32_t p_x, uint32_t p_y) {
		uint64_t out = 0ULL;
		for (uint32_t b = 0U; b < 32U; ++b) {
			out |= (static_cast<uint64_t>((p_x >> b) & 1U) << (2U * b));
			out |= (static_cast<uint64_t>((p_y >> b) & 1U) << (2U * b + 1U));
		}
		return out;
	}

	// Negative-mutation trap: dilating in 32-bit width before widening silently
	// discards bits 16..31 of each coordinate, aliasing large world regions.
	static constexpr uint64_t encode_2d_u32_overflow_trap(uint32_t p_x, uint32_t p_y) {
		uint32_t wx = p_x;
		wx = (wx ^ (wx << 8U)) & 0x00FF00FFU;
		wx = (wx ^ (wx << 4U)) & 0x0F0F0F0FU;
		wx = (wx ^ (wx << 2U)) & 0x33333333U;
		wx = (wx ^ (wx << 1U)) & 0x55555555U;
		uint32_t wy = p_y;
		wy = (wy ^ (wy << 8U)) & 0x00FF00FFU;
		wy = (wy ^ (wy << 4U)) & 0x0F0F0F0FU;
		wy = (wy ^ (wy << 2U)) & 0x33333333U;
		wy = (wy ^ (wy << 1U)) & 0x55555555U;
		return static_cast<uint64_t>(wx) | (static_cast<uint64_t>(wy) << 1U);
	}

	// 21 bits per coordinate -> 63-bit 3D Morton code in uint64_t.
	static constexpr uint64_t part1by2_u21(uint32_t p_v) {
		uint64_t w = static_cast<uint64_t>(p_v) & 0x1FFFFFULL;
		w = (w | (w << 32U)) & 0x001F00000000FFFFULL;
		w = (w | (w << 16U)) & 0x001F0000FF0000FFULL;
		w = (w | (w << 8U)) & 0x100F00F00F00F00FULL;
		w = (w | (w << 4U)) & 0x10C30C30C30C30C3ULL;
		w = (w | (w << 2U)) & 0x1249249249249249ULL;
		return w;
	}

	static constexpr uint32_t compact1by2_u63(uint64_t p_w) {
		p_w &= 0x1249249249249249ULL;
		p_w = (p_w ^ (p_w >> 2U)) & 0x10C30C30C30C30C3ULL;
		p_w = (p_w ^ (p_w >> 4U)) & 0x100F00F00F00F00FULL;
		p_w = (p_w ^ (p_w >> 8U)) & 0x001F0000FF0000FFULL;
		p_w = (p_w ^ (p_w >> 16U)) & 0x001F00000000FFFFULL;
		p_w = (p_w ^ (p_w >> 32U)) & 0x00000000001FFFFFULL;
		return static_cast<uint32_t>(p_w);
	}

	static constexpr uint64_t encode_3d(uint32_t p_x, uint32_t p_y, uint32_t p_z) {
		return part1by2_u21(p_x) | (part1by2_u21(p_y) << 1U) | (part1by2_u21(p_z) << 2U);
	}

	static constexpr void decode_3d(uint64_t p_code, uint32_t &r_x, uint32_t &r_y, uint32_t &r_z) {
		r_x = compact1by2_u63(p_code);
		r_y = compact1by2_u63(p_code >> 1U);
		r_z = compact1by2_u63(p_code >> 2U);
	}

	static uint64_t encode_3d_ref(uint32_t p_x, uint32_t p_y, uint32_t p_z) {
		uint64_t out = 0ULL;
		for (uint32_t b = 0U; b < 21U; ++b) {
			out |= (static_cast<uint64_t>((p_x >> b) & 1U) << (3U * b));
			out |= (static_cast<uint64_t>((p_y >> b) & 1U) << (3U * b + 1U));
			out |= (static_cast<uint64_t>((p_z >> b) & 1U) << (3U * b + 2U));
		}
		return out;
	}
};

// Path-compressed Morton Z-order linear quadtree supporting exact 100% recall
// AABB-vs-circle pruning and enclosed-quadrant fast-accept.
class MortonSpatialIndex2D {
public:
	struct EntityPoint {
		uint32_t id = 0U;
		Vec2 pos;
	};

	struct SortedEntry {
		uint64_t morton = 0ULL;
		uint32_t id = 0U;
		Vec2 pos;
	};

	struct QuadNode {
		Vec2 bmin;
		Vec2 bmax;
		uint32_t start = 0U;
		uint32_t count = 0U;
		std::array<int32_t, 4> child = { -1, -1, -1, -1 };
		bool is_leaf = true;
	};

	struct QueryStats {
		int64_t visited_nodes = 0;
		int64_t pruned_nodes = 0;
		int64_t enclosed_fast_accept_nodes = 0;
		int64_t leaf_distance_checks = 0;
	};

private:
	Vec2 domain_min_ = Vec2(0.0, 0.0);
	Vec2 domain_max_ = Vec2(1.0, 1.0);
	std::vector<SortedEntry> entries_;
	std::vector<QuadNode> nodes_;
	uint32_t leaf_capacity_ = 16U;

	uint32_t quantize_axis(double p_v, double p_lo, double p_hi) const {
		const double span = std::max(1e-12, p_hi - p_lo);
		const double u = clamp_scalar((p_v - p_lo) / span, 0.0, 1.0);
		return static_cast<uint32_t>(std::llround(u * 4294967295.0));
	}

	int32_t build_node(uint32_t p_start, uint32_t p_end, int p_level) {
		const int32_t idx = static_cast<int32_t>(nodes_.size());
		nodes_.push_back(QuadNode());

		Vec2 bmin = entries_[p_start].pos;
		Vec2 bmax = entries_[p_start].pos;
		for (uint32_t i = p_start + 1U; i < p_end; ++i) {
			bmin.x = std::min(bmin.x, entries_[i].pos.x);
			bmin.y = std::min(bmin.y, entries_[i].pos.y);
			bmax.x = std::max(bmax.x, entries_[i].pos.x);
			bmax.y = std::max(bmax.y, entries_[i].pos.y);
		}
		nodes_[static_cast<size_t>(idx)].bmin = bmin;
		nodes_[static_cast<size_t>(idx)].bmax = bmax;
		nodes_[static_cast<size_t>(idx)].start = p_start;
		nodes_[static_cast<size_t>(idx)].count = p_end - p_start;

		if (p_end - p_start <= leaf_capacity_ || p_level < 0) {
			nodes_[static_cast<size_t>(idx)].is_leaf = true;
			return idx;
		}

		// Path compression: descend until at least two Z-quadrants are populated.
		int lvl = p_level;
		while (lvl >= 0) {
			const uint32_t shift = static_cast<uint32_t>(2 * lvl);
			const uint64_t q_first = (entries_[p_start].morton >> shift) & 3ULL;
			const uint64_t q_last = (entries_[p_end - 1U].morton >> shift) & 3ULL;
			if (q_first != q_last) {
				break;
			}
			--lvl;
		}

		if (lvl < 0) {
			nodes_[static_cast<size_t>(idx)].is_leaf = true;
			return idx;
		}

		nodes_[static_cast<size_t>(idx)].is_leaf = false;
		const uint32_t shift = static_cast<uint32_t>(2 * lvl);
		uint32_t cur = p_start;
		for (uint64_t q = 0ULL; q < 4ULL && cur < p_end; ++q) {
			uint32_t nxt = cur;
			while (nxt < p_end && ((entries_[nxt].morton >> shift) & 3ULL) == q) {
				++nxt;
			}
			if (nxt > cur) {
				const int32_t child_idx = build_node(cur, nxt, lvl - 1);
				nodes_[static_cast<size_t>(idx)].child[static_cast<size_t>(q)] = child_idx;
				cur = nxt;
			}
		}
		return idx;
	}

	void query_node(
			int32_t p_node_idx,
			const Vec2 &p_center,
			double p_r2,
			std::vector<uint32_t> &r_out,
			QueryStats *r_stats) const {
		if (p_node_idx < 0) {
			return;
		}
		if (r_stats != nullptr) {
			++r_stats->visited_nodes;
		}
		const QuadNode &nd = nodes_[static_cast<size_t>(p_node_idx)];

		// Exact squared Euclidean distance from circle center to tight node AABB.
		const double dx_min = std::max(0.0, std::max(nd.bmin.x - p_center.x, p_center.x - nd.bmax.x));
		const double dy_min = std::max(0.0, std::max(nd.bmin.y - p_center.y, p_center.y - nd.bmax.y));
		if (dx_min * dx_min + dy_min * dy_min > p_r2) {
			if (r_stats != nullptr) {
				++r_stats->pruned_nodes;
			}
			return;
		}

		// Exact farthest AABB corner squared distance: if <= r^2, entire subtree is inside.
		const double dx_max = std::max(std::abs(p_center.x - nd.bmin.x), std::abs(p_center.x - nd.bmax.x));
		const double dy_max = std::max(std::abs(p_center.y - nd.bmin.y), std::abs(p_center.y - nd.bmax.y));
		if (dx_max * dx_max + dy_max * dy_max <= p_r2) {
			if (r_stats != nullptr) {
				++r_stats->enclosed_fast_accept_nodes;
			}
			for (uint32_t i = nd.start; i < nd.start + nd.count; ++i) {
				r_out.push_back(entries_[i].id);
			}
			return;
		}

		if (nd.is_leaf) {
			for (uint32_t i = nd.start; i < nd.start + nd.count; ++i) {
				if (r_stats != nullptr) {
					++r_stats->leaf_distance_checks;
				}
				if ((entries_[i].pos - p_center).norm_sq() <= p_r2) {
					r_out.push_back(entries_[i].id);
				}
			}
			return;
		}

		for (int32_t ch : nd.child) {
			if (ch >= 0) {
				query_node(ch, p_center, p_r2, r_out, r_stats);
			}
		}
	}

public:
	void build(
			const std::vector<EntityPoint> &p_points,
			const Vec2 &p_domain_min,
			const Vec2 &p_domain_max,
			uint32_t p_leaf_capacity = 16U) {
		domain_min_ = p_domain_min;
		domain_max_ = p_domain_max;
		leaf_capacity_ = std::max<uint32_t>(1U, p_leaf_capacity);
		entries_.clear();
		nodes_.clear();
		if (p_points.empty()) {
			return;
		}

		entries_.reserve(p_points.size());
		for (const EntityPoint &pt : p_points) {
			const uint32_t qx = quantize_axis(pt.pos.x, domain_min_.x, domain_max_.x);
			const uint32_t qy = quantize_axis(pt.pos.y, domain_min_.y, domain_max_.y);
			entries_.push_back({ MortonCodec::encode_2d(qx, qy), pt.id, pt.pos });
		}
		std::sort(entries_.begin(), entries_.end(), [](const SortedEntry &a, const SortedEntry &b) {
			if (a.morton != b.morton) {
				return a.morton < b.morton;
			}
			return a.id < b.id;
		});

		nodes_.reserve(entries_.size());
		build_node(0U, static_cast<uint32_t>(entries_.size()), 31);
	}

	void query_circle(
			const Vec2 &p_center,
			double p_radius,
			std::vector<uint32_t> &r_ids,
			QueryStats *r_stats = nullptr) const {
		r_ids.clear();
		if (entries_.empty() || p_radius < 0.0) {
			return;
		}
		query_node(0, p_center, p_radius * p_radius, r_ids, r_stats);
		std::sort(r_ids.begin(), r_ids.end());
	}

	static void query_circle_bruteforce(
			const std::vector<EntityPoint> &p_points,
			const Vec2 &p_center,
			double p_radius,
			std::vector<uint32_t> &r_ids) {
		r_ids.clear();
		if (p_radius < 0.0) {
			return;
		}
		const double r2 = p_radius * p_radius;
		for (const EntityPoint &pt : p_points) {
			if ((pt.pos - p_center).norm_sq() <= r2) {
				r_ids.push_back(pt.id);
			}
		}
		std::sort(r_ids.begin(), r_ids.end());
	}

	// Negative-mutation trap: querying only the single coarse Morton Z-prefix
	// block containing `p_center` drops neighbors across Z-curve quadrant seams.
	void query_circle_single_prefix_seam_trap(
			const Vec2 &p_center,
			double p_radius,
			int p_prefix_levels,
			std::vector<uint32_t> &r_ids) const {
		r_ids.clear();
		if (entries_.empty() || p_radius < 0.0) {
			return;
		}
		const uint32_t qx = quantize_axis(p_center.x, domain_min_.x, domain_max_.x);
		const uint32_t qy = quantize_axis(p_center.y, domain_min_.y, domain_max_.y);
		const uint64_t code = MortonCodec::encode_2d(qx, qy);
		const int drop_bits = std::max(0, std::min(62, 2 * (32 - p_prefix_levels)));
		const uint64_t mask = (~0ULL) << static_cast<uint32_t>(drop_bits);
		const uint64_t lo = code & mask;
		const uint64_t hi = lo | (~mask);
		const double r2 = p_radius * p_radius;

		auto it = std::lower_bound(entries_.begin(), entries_.end(), lo,
				[](const SortedEntry &e, uint64_t v) { return e.morton < v; });
		for (; it != entries_.end() && it->morton <= hi; ++it) {
			if ((it->pos - p_center).norm_sq() <= r2) {
				r_ids.push_back(it->id);
			}
		}
		std::sort(r_ids.begin(), r_ids.end());
	}

	const std::vector<SortedEntry> &sorted_entries() const { return entries_; }
};

// Dual-threshold Schmitt-trigger AoI tracker combining:
//   - Outer radial deadband: r_enter < r_exit
//   - View-cone angular deadband: cos_enter > cos_exit
//   - Inner omnidirectional acoustic proximity deadband: r_acoustic_enter < r_acoustic_exit
struct SchmittAoiConfig {
	double r_enter = 100.0;
	double r_exit = 108.0;
	double cos_enter = 0.573576436351046; // cos(55 deg)
	double cos_exit = 0.422618261740699; // cos(65 deg)
	double r_acoustic_enter = 18.0;
	double r_acoustic_exit = 21.0;
	int64_t spawn_keyframe_bytes = 96;
	int64_t steady_delta_bytes = 8;
};

inline SchmittAoiConfig make_single_threshold_aoi_trap(const SchmittAoiConfig &p_cfg) {
	SchmittAoiConfig out = p_cfg;
	out.r_exit = p_cfg.r_enter;
	out.cos_exit = p_cfg.cos_enter;
	out.r_acoustic_exit = p_cfg.r_acoustic_enter;
	return out;
}

inline SchmittAoiConfig make_missing_acoustic_ring_aoi_trap(const SchmittAoiConfig &p_cfg) {
	SchmittAoiConfig out = p_cfg;
	out.r_acoustic_enter = -1.0;
	out.r_acoustic_exit = -1.0;
	return out;
}

class SchmittAoiTracker2D {
private:
	SchmittAoiConfig cfg_;
	std::vector<uint8_t> subscribed_;
	int64_t enter_events_ = 0;
	int64_t exit_events_ = 0;
	int64_t keyframe_wire_bytes_ = 0;
	int64_t total_wire_bytes_ = 0;

public:
	SchmittAoiTracker2D(size_t p_num_entities, const SchmittAoiConfig &p_cfg) :
			cfg_(p_cfg), subscribed_(p_num_entities, 0U) {}

	bool update_entity(
			size_t p_entity_idx,
			const Vec2 &p_observer_pos,
			const Vec2 &p_observer_forward_unit,
			const Vec2 &p_entity_pos) {
		const Vec2 rel = p_entity_pos - p_observer_pos;
		const double r2 = rel.norm_sq();
		const double r = std::sqrt(r2);
		const double cos_theta = (r > 1e-12) ? (rel.dot(p_observer_forward_unit) / r) : 1.0;

		const bool was_in = (subscribed_[p_entity_idx] != 0U);
		bool now_in = false;
		if (!was_in) {
			const bool in_acoustic = (cfg_.r_acoustic_enter >= 0.0) && (r <= cfg_.r_acoustic_enter);
			const bool in_cone = (r <= cfg_.r_enter) && (cos_theta >= cfg_.cos_enter);
			now_in = in_acoustic || in_cone;
		} else {
			const bool stay_acoustic = (cfg_.r_acoustic_exit >= 0.0) && (r <= cfg_.r_acoustic_exit);
			const bool stay_cone = (r <= cfg_.r_exit) && (cos_theta >= cfg_.cos_exit);
			now_in = stay_acoustic || stay_cone;
		}

		if (!was_in && now_in) {
			subscribed_[p_entity_idx] = 1U;
			++enter_events_;
			keyframe_wire_bytes_ += cfg_.spawn_keyframe_bytes;
			total_wire_bytes_ += cfg_.spawn_keyframe_bytes;
		} else if (was_in && !now_in) {
			subscribed_[p_entity_idx] = 0U;
			++exit_events_;
		} else if (now_in) {
			total_wire_bytes_ += cfg_.steady_delta_bytes;
		}
		return now_in;
	}

	bool is_subscribed(size_t p_idx) const { return subscribed_[p_idx] != 0U; }
	int64_t enter_events() const { return enter_events_; }
	int64_t exit_events() const { return exit_events_; }
	int64_t total_transitions() const { return enter_events_ + exit_events_; }
	int64_t keyframe_wire_bytes() const { return keyframe_wire_bytes_; }
	int64_t total_wire_bytes() const { return total_wire_bytes_; }
};

// Exact 2D segment-vs-Minkowski-reachability-disk visibility gate for
// RTT-horizon fog-of-war anti-wallhack pre-replication.
class FogOfWarPreReplicator2D {
private:
	static double orient_2d(const Vec2 &p_a, const Vec2 &p_b, const Vec2 &p_c) {
		return (p_b - p_a).cross(p_c - p_a);
	}

	static bool on_segment_2d(const Vec2 &p_a, const Vec2 &p_b, const Vec2 &p_p) {
		constexpr double kEps = 1e-11;
		return p_p.x >= std::min(p_a.x, p_b.x) - kEps &&
				p_p.x <= std::max(p_a.x, p_b.x) + kEps &&
				p_p.y >= std::min(p_a.y, p_b.y) - kEps &&
				p_p.y <= std::max(p_a.y, p_b.y) + kEps;
	}

	static bool segments_intersect_2d(
			const Vec2 &p_a,
			const Vec2 &p_b,
			const Vec2 &p_c,
			const Vec2 &p_d) {
		constexpr double kEps = 1e-11;
		const double d1 = orient_2d(p_a, p_b, p_c);
		const double d2 = orient_2d(p_a, p_b, p_d);
		const double d3 = orient_2d(p_c, p_d, p_a);
		const double d4 = orient_2d(p_c, p_d, p_b);

		if (((d1 > kEps && d2 < -kEps) || (d1 < -kEps && d2 > kEps)) &&
				((d3 > kEps && d4 < -kEps) || (d3 < -kEps && d4 > kEps))) {
			return true;
		}
		if (std::abs(d1) <= kEps && on_segment_2d(p_a, p_b, p_c)) {
			return true;
		}
		if (std::abs(d2) <= kEps && on_segment_2d(p_a, p_b, p_d)) {
			return true;
		}
		if (std::abs(d3) <= kEps && on_segment_2d(p_c, p_d, p_a)) {
			return true;
		}
		if (std::abs(d4) <= kEps && on_segment_2d(p_c, p_d, p_b)) {
			return true;
		}
		return false;
	}

public:
	static double reachability_radius(double p_r_body, double p_v_max, double p_tau_horizon) {
		return std::max(0.0, p_r_body) + std::max(0.0, p_v_max) * std::max(0.0, p_tau_horizon);
	}

	// Exact analytic Thales-disk + disk-exterior quadratic interval solver:
	// returns true iff at least one point of closed disk D(p_target_center, p_rho)
	// has an unobstructed line of sight from p_observer against all opaque walls.
	static bool is_disk_visible(
			const Vec2 &p_observer,
			const Vec2 &p_target_center,
			double p_rho,
			const std::vector<Segment2D> &p_walls) {
		const double rho = std::max(0.0, p_rho);
		const Vec2 d = p_target_center - p_observer;
		const double L2 = d.norm_sq();
		const double L = std::sqrt(L2);

		if (L <= rho + 1e-12) {
			return true;
		}
		if (rho <= 1e-12) {
			for (const Segment2D &w : p_walls) {
				if (segments_intersect_2d(p_observer, p_target_center, w.a, w.b)) {
					return false;
				}
			}
			return true;
		}

		const double alpha = std::asin(clamp_scalar(rho / L, 0.0, 1.0));
		const Vec2 e1 = d * (1.0 / L);
		const Vec2 e2(-e1.y, e1.x);

		std::vector<std::pair<double, double>> blocked;
		blocked.reserve(p_walls.size() * 2U);

		for (const Segment2D &w : p_walls) {
			const Vec2 ra = w.a - p_observer;
			const Vec2 rb = w.b - p_observer;
			const Vec2 a_loc(ra.dot(e1), ra.dot(e2));
			const Vec2 b_loc(rb.dot(e1), rb.dot(e2));
			const Vec2 s = b_loc - a_loc;
			const double A = s.norm_sq();
			if (A <= 1e-24) {
				continue;
			}

			// Step 1: clip segment w(u) = a_loc + u*s (u in [0,1]) to the closed
			// Thales disk ||w - (L/2, 0)||^2 <= (L/2)^2 where ray depth t <= L*cos(delta).
			const double half_L = 0.5 * L;
			const Vec2 m(a_loc.x - half_L, a_loc.y);
			const double B_t = 2.0 * m.dot(s);
			const double C_t = m.norm_sq() - half_L * half_L;
			const double disc_t = B_t * B_t - 4.0 * A * C_t;
			if (disc_t < 0.0) {
				continue;
			}
			const double sqrt_t = std::sqrt(std::max(0.0, disc_t));
			const double u_t0 = std::max(0.0, (-B_t - sqrt_t) / (2.0 * A));
			const double u_t1 = std::min(1.0, (-B_t + sqrt_t) / (2.0 * A));
			if (u_t0 > u_t1) {
				continue;
			}

			// Step 2: subtract the open interior of reachability disk ||w - (L,0)||^2 < rho^2
			// so only wall portions at or in front of the front disk boundary block rays.
			const Vec2 n(a_loc.x - L, a_loc.y);
			const double B_d = 2.0 * n.dot(s);
			const double C_d = n.norm_sq() - rho * rho;
			const double disc_d = B_d * B_d - 4.0 * A * C_d;

			std::array<std::pair<double, double>, 2> pieces;
			int piece_count = 0;
			if (disc_d <= 0.0) {
				pieces[0] = { u_t0, u_t1 };
				piece_count = 1;
			} else {
				const double sqrt_d = std::sqrt(disc_d);
				const double r0 = (-B_d - sqrt_d) / (2.0 * A);
				const double r1 = (-B_d + sqrt_d) / (2.0 * A);
				const double hi0 = std::min(u_t1, r0);
				if (u_t0 <= hi0) {
					pieces[static_cast<size_t>(piece_count++)] = { u_t0, hi0 };
				}
				const double lo1 = std::max(u_t0, r1);
				if (lo1 <= u_t1) {
					pieces[static_cast<size_t>(piece_count++)] = { lo1, u_t1 };
				}
			}

			// Step 3: every non-zero point inside the closed Thales disk satisfies
			// x > 0, so polar angle delta = atan2(y, x) in (-pi/2, +pi/2) has no wrap.
			for (int p = 0; p < piece_count; ++p) {
				const Vec2 pa = a_loc + s * pieces[static_cast<size_t>(p)].first;
				const Vec2 pb = a_loc + s * pieces[static_cast<size_t>(p)].second;
				const double na = pa.norm_sq();
				const double nb = pb.norm_sq();
				if (na <= 1e-24 && nb <= 1e-24) {
					continue;
				}
				double ang_a = 0.0;
				double ang_b = 0.0;
				if (na <= 1e-24) {
					ang_a = std::atan2(pb.y, pb.x);
					ang_b = ang_a;
				} else if (nb <= 1e-24) {
					ang_a = std::atan2(pa.y, pa.x);
					ang_b = ang_a;
				} else {
					ang_a = std::atan2(pa.y, pa.x);
					ang_b = std::atan2(pb.y, pb.x);
				}
				const double lo = std::max(-alpha, std::min(ang_a, ang_b));
				const double hi = std::min(alpha, std::max(ang_a, ang_b));
				if (lo <= hi) {
					blocked.push_back({ lo, hi });
				}
			}
		}

		if (blocked.empty()) {
			return true;
		}
		std::sort(blocked.begin(), blocked.end());
		constexpr double kAngEps = 1e-11;
		if (blocked[0].first > -alpha + kAngEps) {
			return true;
		}
		double covered_hi = blocked[0].second;
		for (size_t i = 1U; i < blocked.size(); ++i) {
			if (blocked[i].first > covered_hi + kAngEps) {
				return true;
			}
			covered_hi = std::max(covered_hi, blocked[i].second);
		}
		return !(covered_hi >= alpha - kAngEps);
	}

	// Independent dense angular ray-front oracle for testing `is_disk_visible`.
	static bool is_disk_visible_ray_oracle(
			const Vec2 &p_observer,
			const Vec2 &p_target_center,
			double p_rho,
			const std::vector<Segment2D> &p_walls,
			int p_num_rays = 2049) {
		const double rho = std::max(0.0, p_rho);
		const Vec2 d = p_target_center - p_observer;
		const double L = d.norm();
		if (L <= rho + 1e-12) {
			return true;
		}
		if (rho <= 1e-12) {
			return is_disk_visible(p_observer, p_target_center, 0.0, p_walls);
		}
		const double alpha = std::asin(clamp_scalar(rho / L, 0.0, 1.0));
		const double phi0 = std::atan2(d.y, d.x);
		const int rays = std::max(3, p_num_rays);
		for (int i = 0; i < rays; ++i) {
			const double frac = static_cast<double>(i) / static_cast<double>(rays - 1);
			const double delta = -alpha + (2.0 * alpha) * frac;
			const double sin_d = std::sin(delta);
			const double rad = std::max(0.0, rho * rho - (L * sin_d) * (L * sin_d));
			const double t_disk = L * std::cos(delta) - std::sqrt(rad);
			const double phi = phi0 + delta;
			const Vec2 x_front = p_observer + Vec2(std::cos(phi), std::sin(phi)) * t_disk;
			bool ray_blocked = false;
			for (const Segment2D &w : p_walls) {
				if (segments_intersect_2d(p_observer, x_front, w.a, w.b)) {
					ray_blocked = true;
					break;
				}
			}
			if (!ray_blocked) {
				return true;
			}
		}
		return false;
	}

	static bool should_pre_replicate(
			const Vec2 &p_observer,
			const Vec2 &p_target_center,
			double p_r_body,
			double p_v_max,
			double p_tau_horizon,
			const std::vector<Segment2D> &p_walls) {
		const double rho = reachability_radius(p_r_body, p_v_max, p_tau_horizon);
		return is_disk_visible(p_observer, p_target_center, rho, p_walls);
	}
};

//==============================================================================
// 2. Discrete Pontryagin K-Step Damped Kinematic Reachability &
//    Server-Clocked Leaky-Bucket Token-Cadence Anti-Cheat
//==============================================================================

struct KinematicParams {
	double dt = 1.0 / 60.0;
	double gamma = 0.90; // Per-tick velocity retention in (0, 1]
	double a_max = 36.0; // Max Euclidean self-acceleration (m/s^2)
	double pos_slack = 1e-6;
	double vel_slack = 1e-5;
};

struct ReachabilityEnvelope3D {
	Vec3 x_free;
	Vec3 v_free;
	double r_pos = 0.0;
	double r_vel = 0.0;
	double v_steady_max = 0.0;
};

struct KinematicValidationResult {
	bool accepted = true;
	bool pos_clamped = false;
	bool vel_clamped = false;
	double pos_excess_m = 0.0;
	Vec3 x_authoritative;
	Vec3 v_authoritative;
};

class PontryaginKinematicValidator {
private:
	KinematicParams params_;

public:
	explicit PontryaginKinematicValidator(const KinematicParams &p_params = KinematicParams()) :
			params_(p_params) {}

	const KinematicParams &params() const { return params_; }

	// Step-k position kernel weight c_k(gamma, K) = sum_{j=0}^{K-1-k} gamma^j.
	static double kernel_c_k(double p_gamma, int p_K, int p_k) {
		const int n = p_K - p_k;
		if (n <= 0) {
			return 0.0;
		}
		if (std::abs(1.0 - p_gamma) < 1e-12) {
			return static_cast<double>(n);
		}
		return (1.0 - std::pow(p_gamma, static_cast<double>(n))) / (1.0 - p_gamma);
	}

	// Closed-form sum_{k=0}^{K-1} c_k(gamma, K):
	//   [K*(1 - gamma) - gamma*(1 - gamma^K)] / (1 - gamma)^2  for gamma != 1,
	//   K*(K + 1) / 2                                          for gamma == 1.
	static double sum_c_k_closed_form(double p_gamma, int p_K) {
		if (p_K <= 0) {
			return 0.0;
		}
		if (std::abs(1.0 - p_gamma) < 1e-7) {
			double acc = 0.0;
			for (int k = 0; k < p_K; ++k) {
				acc += kernel_c_k(p_gamma, p_K, k);
			}
			return acc;
		}
		const double one_m_g = 1.0 - p_gamma;
		const double gk = std::pow(p_gamma, static_cast<double>(p_K));
		return (static_cast<double>(p_K) * one_m_g - p_gamma * (1.0 - gk)) / (one_m_g * one_m_g);
	}

	// Direct step-by-step semi-implicit Euler simulation:
	//   v_{k+1} = gamma * v_k + dt * u_k + J_k
	//   x_{k+1} = x_k + dt * v_{k+1}
	void simulate_steps(
			const Vec3 &p_x0,
			const Vec3 &p_v0,
			const std::vector<Vec3> &p_controls,
			const std::vector<Vec3> &p_impulses,
			Vec3 &r_xK,
			Vec3 &r_vK) const {
		Vec3 x = p_x0;
		Vec3 v = p_v0;
		const size_t K = p_controls.size();
		for (size_t k = 0U; k < K; ++k) {
			const Vec3 J = (k < p_impulses.size()) ? p_impulses[k] : Vec3(0.0, 0.0, 0.0);
			v = v * params_.gamma + p_controls[k] * params_.dt + J;
			x = x + v * params_.dt;
		}
		r_xK = x;
		r_vK = v;
	}

	ReachabilityEnvelope3D compute_envelope(
			const Vec3 &p_x0,
			const Vec3 &p_v0,
			int p_K,
			const std::vector<Vec3> &p_impulses) const {
		ReachabilityEnvelope3D env;
		if (p_K <= 0) {
			env.x_free = p_x0;
			env.v_free = p_v0;
			return env;
		}

		const double c0 = kernel_c_k(params_.gamma, p_K, 0);
		const double gk = std::pow(params_.gamma, static_cast<double>(p_K));
		Vec3 imp_pos_sum(0.0, 0.0, 0.0);
		Vec3 imp_vel_sum(0.0, 0.0, 0.0);
		for (int k = 0; k < p_K; ++k) {
			const Vec3 J = (static_cast<size_t>(k) < p_impulses.size())
					? p_impulses[static_cast<size_t>(k)]
					: Vec3(0.0, 0.0, 0.0);
			const double ck = kernel_c_k(params_.gamma, p_K, k);
			const double g_pow = std::pow(params_.gamma, static_cast<double>(p_K - 1 - k));
			imp_pos_sum += J * (params_.dt * ck);
			imp_vel_sum += J * g_pow;
		}

		env.x_free = p_x0 + p_v0 * (params_.dt * params_.gamma * c0) + imp_pos_sum;
		env.v_free = p_v0 * gk + imp_vel_sum;
		env.r_pos = (params_.dt * params_.dt) * params_.a_max * sum_c_k_closed_form(params_.gamma, p_K);
		env.r_vel = params_.dt * params_.a_max * c0;
		env.v_steady_max = (std::abs(1.0 - params_.gamma) > 1e-12)
				? ((params_.dt * params_.a_max) / (1.0 - params_.gamma))
				: env.r_vel;
		return env;
	}

	KinematicValidationResult validate_and_clamp(
			const Vec3 &p_x0,
			const Vec3 &p_v0,
			int p_K,
			const std::vector<Vec3> &p_impulses,
			const Vec3 &p_x_client,
			const Vec3 &p_v_client) const {
		KinematicValidationResult res;
		res.x_authoritative = p_x_client;
		res.v_authoritative = p_v_client;
		const ReachabilityEnvelope3D env = compute_envelope(p_x0, p_v0, p_K, p_impulses);

		const Vec3 dx = p_x_client - env.x_free;
		const double dist_x = dx.norm();
		if (dist_x > env.r_pos + params_.pos_slack) {
			res.accepted = false;
			res.pos_clamped = true;
			res.pos_excess_m = dist_x - env.r_pos;
			const Vec3 dir = (dist_x > 1e-15) ? (dx * (1.0 / dist_x)) : Vec3(1.0, 0.0, 0.0);
			// Exact Hilbert orthogonal projection onto closed reachability ball,
			// paired with the unique Pontryagin co-state extremal terminal velocity.
			res.x_authoritative = env.x_free + dir * env.r_pos;
			res.v_authoritative = env.v_free + dir * env.r_vel;
			res.vel_clamped = true;
			return res;
		}

		const Vec3 dv = p_v_client - env.v_free;
		const double dist_v = dv.norm();
		if (dist_v > env.r_vel + params_.vel_slack) {
			res.accepted = false;
			res.vel_clamped = true;
			const Vec3 dir_v = (dist_v > 1e-15) ? (dv * (1.0 / dist_v)) : Vec3(1.0, 0.0, 0.0);
			res.v_authoritative = env.v_free + dir_v * env.r_vel;
		}
		return res;
	}

	// Negative-mutation trap: naive steady-state max-speed check without initial
	// velocity damping envelope or authoritative knockback impulse subtraction.
	bool validate_naive_speed_cap_trap(
			const Vec3 &p_x0,
			int p_K,
			const Vec3 &p_x_client) const {
		if (p_K <= 0) {
			return (p_x_client - p_x0).norm() <= params_.pos_slack;
		}
		const double v_max = (std::abs(1.0 - params_.gamma) > 1e-12)
				? ((params_.dt * params_.a_max) / (1.0 - params_.gamma))
				: (static_cast<double>(p_K) * params_.dt * params_.a_max);
		const double max_disp = static_cast<double>(p_K) * params_.dt * v_max;
		return (p_x_client - p_x0).norm() <= max_disp + params_.pos_slack;
	}
};

// Exact integer-nanosecond server-clocked GCRA / leaky-bucket token-cadence
// policer tolerating packet-clumping network jitter up to `burst_tolerance_ns`
// (e.g. 150+ ms Wi-Fi stalls) with 0 false positives while deterministically
// rejecting sustained tick-stuffing / time-dilation speedhacks (e.g. +5% rate).
class LeakyBucketCadencePolicer {
private:
	int64_t effective_period_ns_ = 16583747LL; // 60 Hz with +0.5% crystal skew margin
	int64_t burst_tolerance_ns_ = 160000000LL; // 160 ms jitter clump capacity (> 150 ms)
	bool initialized_ = false;
	int64_t tat_ns_ = 0LL; // Theoretical Arrival Time (GCRA / dual leaky bucket)
	int64_t accepted_commands_ = 0LL;
	int64_t rejected_commands_ = 0LL;

public:
	LeakyBucketCadencePolicer() = default;

	LeakyBucketCadencePolicer(
			double p_nominal_hz,
			double p_clock_skew_allowance_frac,
			int64_t p_burst_tolerance_ns) {
		const double max_honest_hz = std::max(1e-3, p_nominal_hz * (1.0 + std::max(0.0, p_clock_skew_allowance_frac)));
		effective_period_ns_ = static_cast<int64_t>(std::floor(1e9 / max_honest_hz));
		burst_tolerance_ns_ = std::max<int64_t>(0LL, p_burst_tolerance_ns);
	}

	void reset() {
		initialized_ = false;
		tat_ns_ = 0LL;
		accepted_commands_ = 0LL;
		rejected_commands_ = 0LL;
	}

	bool ingest_command(int64_t p_server_arrival_ns) {
		if (!initialized_) {
			initialized_ = true;
			tat_ns_ = p_server_arrival_ns + effective_period_ns_;
			++accepted_commands_;
			return true;
		}
		if (p_server_arrival_ns < tat_ns_ - burst_tolerance_ns_) {
			++rejected_commands_;
			return false;
		}
		tat_ns_ = std::max(p_server_arrival_ns, tat_ns_) + effective_period_ns_;
		++accepted_commands_;
		return true;
	}

	int64_t bucket_level_ns(int64_t p_now_ns) const {
		if (!initialized_) {
			return 0LL;
		}
		return std::max<int64_t>(0LL, tat_ns_ - p_now_ns);
	}

	double available_burst_tokens(int64_t p_now_ns) const {
		if (!initialized_) {
			return 1.0 + static_cast<double>(burst_tolerance_ns_) / static_cast<double>(effective_period_ns_);
		}
		const int64_t slack_ns = (burst_tolerance_ns_ + effective_period_ns_) - bucket_level_ns(p_now_ns);
		return std::max(0.0, static_cast<double>(slack_ns) / static_cast<double>(effective_period_ns_));
	}

	int64_t effective_period_ns() const { return effective_period_ns_; }
	int64_t burst_tolerance_ns() const { return burst_tolerance_ns_; }
	int64_t accepted_commands() const { return accepted_commands_; }
	int64_t rejected_commands() const { return rejected_commands_; }
};

//==============================================================================
// 3. 256-Bit Homomorphic LtHash ((Z_{2^64})^4) & Dual-Trajectory (Old U New)
//    Space-Time Causal Light-Cone Partial Rollback
//==============================================================================

struct BodyStateFp2D {
	int64_t x = 0;
	int64_t y = 0;
	int64_t vx = 0;
	int64_t vy = 0;

	bool operator==(const BodyStateFp2D &p_o) const {
		return x == p_o.x && y == p_o.y && vx == p_o.vx && vy == p_o.vy;
	}
	bool operator!=(const BodyStateFp2D &p_o) const { return !(*this == p_o); }
};

struct BodyInputFp2D {
	int64_t ax = 0;
	int64_t ay = 0;

	bool operator==(const BodyInputFp2D &p_o) const { return ax == p_o.ax && ay == p_o.ay; }
	bool operator!=(const BodyInputFp2D &p_o) const { return !(*this == p_o); }
};

// Homomorphic 256-bit world-state lattice digest over (Z_{2^64})^4
// (Bellare & Micciancio 1997), supporting order-independent O(|D|) incremental
// dirty-set updates during partial rollback.
struct LtHash256 {
	std::array<uint64_t, 4> limbs = { 0ULL, 0ULL, 0ULL, 0ULL };

	static std::array<uint64_t, 4> hash_body(uint32_t p_id, const BodyStateFp2D &p_s) {
		const uint64_t ux = static_cast<uint64_t>(p_s.x);
		const uint64_t uy = static_cast<uint64_t>(p_s.y);
		const uint64_t uvx = static_cast<uint64_t>(p_s.vx);
		const uint64_t uvy = static_cast<uint64_t>(p_s.vy);
		uint64_t seed = splitmix64(static_cast<uint64_t>(p_id) ^ 0x243F6A8885A308D3ULL);
		seed = splitmix64(seed ^ ux);
		seed = splitmix64(seed ^ (uy + 0x13198A2E03707344ULL));
		seed = splitmix64(seed ^ (uvx + 0xA4093822299F31D0ULL));
		seed = splitmix64(seed ^ (uvy + 0x082EFA98EC4E6C89ULL));
		return {
			splitmix64(seed ^ 0x452821E638D01377ULL),
			splitmix64(seed ^ 0xBE5466CF34E90C6CULL),
			splitmix64(seed ^ 0xC0AC29B7C97C50DDULL),
			splitmix64(seed ^ 0x3F84D5B5B5470917ULL)
		};
	}

	void add_body(uint32_t p_id, const BodyStateFp2D &p_s) {
		const auto h = hash_body(p_id, p_s);
		for (size_t i = 0U; i < 4U; ++i) {
			limbs[i] += h[i];
		}
	}

	void remove_body(uint32_t p_id, const BodyStateFp2D &p_s) {
		const auto h = hash_body(p_id, p_s);
		for (size_t i = 0U; i < 4U; ++i) {
			limbs[i] -= h[i];
		}
	}

	static LtHash256 compute_full(const std::vector<BodyStateFp2D> &p_states) {
		LtHash256 d;
		for (uint32_t i = 0U; i < static_cast<uint32_t>(p_states.size()); ++i) {
			d.add_body(i, p_states[i]);
		}
		return d;
	}

	// Negative-mutation trap: unindexed bitwise XOR cancels identical body states
	// (x XOR x == 0), allowing symmetric state collisions to evade detection.
	static uint64_t naive_unindexed_xor_trap(const std::vector<BodyStateFp2D> &p_states) {
		uint64_t acc = 0ULL;
		for (const BodyStateFp2D &s : p_states) {
			uint64_t h = splitmix64(static_cast<uint64_t>(s.x) ^ (static_cast<uint64_t>(s.y) << 1U));
			h = splitmix64(h ^ static_cast<uint64_t>(s.vx) ^ (static_cast<uint64_t>(s.vy) << 1U));
			acc ^= h;
		}
		return acc;
	}

	bool operator==(const LtHash256 &p_o) const { return limbs == p_o.limbs; }
	bool operator!=(const LtHash256 &p_o) const { return limbs != p_o.limbs; }

	std::string to_hex() const {
		std::ostringstream oss;
		oss << std::hex << std::setfill('0');
		for (uint64_t v : limbs) {
			oss << std::setw(16) << v;
		}
		return oss.str();
	}
};

// Deterministic fixed-point integer 2D multi-island collision arena
// (256 circular bodies across a 4x4 grid of 16 bounded spatial chambers) with:
//   - Full-world rollback baseline (`rollback_full_world`), and
//   - Space-time causal light-cone partial rollback (`rollback_light_cone`),
//     parameterized by `(include_old_cone, include_new_cone)` so `Old U New`,
//     `Old-Only`, and `New-Only` can be compared directly on identical states.
//
// Importantly, `rollback_light_cone` has ZERO knowledge of island IDs: it
// discovers causally affected bodies strictly through recorded per-tick old
// contact edges `E_t^old` and local 3x3 uniform spatial-hash broadphase cells
// `E_t^new` across the unified 2D coordinate space.
class CausalRollbackArena2D {
public:
	static constexpr int kIslandsX = 4;
	static constexpr int kIslandsY = 4;
	static constexpr int kNumIslands = kIslandsX * kIslandsY; // 16
	static constexpr int kBodiesPerIsland = 16;
	static constexpr int kNumBodies = kNumIslands * kBodiesPerIsland; // 256

	static constexpr int64_t kFpScale = 1024; // 10 fractional bits (1 m = 1024)
	static constexpr int64_t kBodyRadiusFp = 2 * kFpScale; // 2.0 m -> 2048
	static constexpr int64_t kContactDistFp = 2 * kBodyRadiusFp; // 4.0 m -> 4096
	static constexpr int64_t kChamberHalfFp = 24 * kFpScale; // +/- 24 m (48 m x 48 m)
	static constexpr int64_t kIslandPitchFp = 64 * kFpScale; // 64 m center-to-center
	static constexpr int64_t kMaxSpeedFp = 4 * kFpScale; // 4096 units/tick

	// Global uniform broadphase grid with cell width == kContactDistFp (4096)
	// covering [0, 256 m]^2 = [0, 262144]^2 in 64 x 64 cells.
	static constexpr int kGridDim = 64;
	static constexpr int kGridCells = kGridDim * kGridDim;
	static constexpr int64_t kCellSizeFp = kContactDistFp;

	struct ChamberBounds {
		int64_t min_x = 0;
		int64_t max_x = 0;
		int64_t min_y = 0;
		int64_t max_y = 0;
	};

	struct HistoryTick {
		std::vector<BodyStateFp2D> state_start; // S_t^old
		std::vector<BodyInputFp2D> inputs; // u_t^old
		std::vector<BodyStateFp2D> pre_collide; // Stage-A integrated \tilde{S}_t^old
		std::vector<std::vector<uint32_t>> adj_old; // E_t^old adjacency lists
		std::vector<std::vector<uint32_t>> grid_buckets; // Global 64x64 broadphase on \tilde{S}_t^old
		std::vector<BodyStateFp2D> state_end; // S_{t+1}^old
		LtHash256 digest_end;
	};

	struct RollbackOutcome {
		std::vector<BodyStateFp2D> final_states;
		LtHash256 final_digest;
		int64_t simulated_body_steps = 0;
		int max_causal_hop_depth = 0;
		int total_ever_dirty_bodies = 0;
	};

private:
	std::array<ChamberBounds, kNumBodies> body_bounds_;

	static int clamp_cell(int64_t p_coord) {
		const int c = static_cast<int>(p_coord / kCellSizeFp);
		return (c < 0) ? 0 : ((c >= kGridDim) ? (kGridDim - 1) : c);
	}

	static int cell_index(int p_cx, int p_cy) { return p_cy * kGridDim + p_cx; }

	BodyStateFp2D integrate_stage_a(
			uint32_t p_id,
			const BodyStateFp2D &p_s,
			const BodyInputFp2D &p_u) const {
		BodyStateFp2D out = p_s;
		// Mild deterministic integer velocity damping (63/64 per tick) + thrust.
		out.vx = (out.vx * 63) / 64 + p_u.ax;
		out.vy = (out.vy * 63) / 64 + p_u.ay;
		out.vx = std::max(-kMaxSpeedFp, std::min(kMaxSpeedFp, out.vx));
		out.vy = std::max(-kMaxSpeedFp, std::min(kMaxSpeedFp, out.vy));
		out.x += out.vx;
		out.y += out.vy;

		// Deterministic elastic chamber-wall reflection keeping body inside bounds.
		const ChamberBounds &cb = body_bounds_[p_id];
		const int64_t lo_x = cb.min_x + kBodyRadiusFp;
		const int64_t hi_x = cb.max_x - kBodyRadiusFp;
		const int64_t lo_y = cb.min_y + kBodyRadiusFp;
		const int64_t hi_y = cb.max_y - kBodyRadiusFp;

		if (out.x < lo_x) {
			out.x = lo_x + (lo_x - out.x);
			out.vx = -out.vx;
			if (out.x > hi_x) {
				out.x = lo_x;
			}
		} else if (out.x > hi_x) {
			out.x = hi_x - (out.x - hi_x);
			out.vx = -out.vx;
			if (out.x < lo_x) {
				out.x = hi_x;
			}
		}

		if (out.y < lo_y) {
			out.y = lo_y + (lo_y - out.y);
			out.vy = -out.vy;
			if (out.y > hi_y) {
				out.y = lo_y;
			}
		} else if (out.y > hi_y) {
			out.y = hi_y - (out.y - hi_y);
			out.vy = -out.vy;
			if (out.y < lo_y) {
				out.y = hi_y;
			}
		}
		return out;
	}

	static bool bodies_overlap(const BodyStateFp2D &p_a, const BodyStateFp2D &p_b) {
		const int64_t dx = p_b.x - p_a.x;
		const int64_t dy = p_b.y - p_a.y;
		if (std::abs(dx) >= kContactDistFp || std::abs(dy) >= kContactDistFp) {
			return false;
		}
		return (dx * dx + dy * dy) < (kContactDistFp * kContactDistFp);
	}

	// Canonical antisymmetric pairwise collision response for body `p_self_id`
	// against overlapping neighbor `p_other_id` computed strictly on Stage-A
	// pre-collision states so evaluation order cannot create intra-tick races.
	static void accumulate_pair_response(
			uint32_t p_self_id,
			const BodyStateFp2D &p_self_pre,
			uint32_t p_other_id,
			const BodyStateFp2D &p_other_pre,
			int64_t &r_sum_dx,
			int64_t &r_sum_dy,
			int64_t &r_sum_dvx,
			int64_t &r_sum_dvy) {
		const bool self_is_lo = (p_self_id < p_other_id);
		const BodyStateFp2D &lo = self_is_lo ? p_self_pre : p_other_pre;
		const BodyStateFp2D &hi = self_is_lo ? p_other_pre : p_self_pre;

		const int64_t dx = hi.x - lo.x;
		const int64_t dy = hi.y - lo.y;
		const uint64_t d2 = static_cast<uint64_t>(dx * dx + dy * dy);
		const int64_t dist = static_cast<int64_t>(isqrt_u64(d2));

		int64_t nx = kFpScale;
		int64_t ny = 0;
		if (dist > 0) {
			nx = (dx * kFpScale) / dist;
			ny = (dy * kFpScale) / dist;
		}

		const int64_t overlap = std::max<int64_t>(0, kContactDistFp - dist);
		const int64_t half_push = overlap / 2 + 1;
		const int64_t sep_x = (half_push * nx) / kFpScale;
		const int64_t sep_y = (half_push * ny) / kFpScale;

		// Relative velocity of hi w.r.t. lo along normal (lo -> hi).
		const int64_t rvx = hi.vx - lo.vx;
		const int64_t rvy = hi.vy - lo.vy;
		const int64_t vn = (rvx * nx + rvy * ny) / kFpScale;

		int64_t imp_x = 0;
		int64_t imp_y = 0;
		if (vn < 0) {
			// Equal-mass slightly-damped elastic bounce (e = 15/16):
			// impulse j = ((1 + e)/2) * (-vn) = (31 * (-vn)) / 32.
			const int64_t j = (31 * (-vn)) / 32;
			imp_x = (j * nx) / kFpScale;
			imp_y = (j * ny) / kFpScale;
		}

		if (self_is_lo) {
			r_sum_dx -= sep_x;
			r_sum_dy -= sep_y;
			r_sum_dvx -= imp_x;
			r_sum_dvy -= imp_y;
		} else {
			r_sum_dx += sep_x;
			r_sum_dy += sep_y;
			r_sum_dvx += imp_x;
			r_sum_dvy += imp_y;
		}
	}

	BodyStateFp2D finalize_resolved_body(
			uint32_t p_id,
			const BodyStateFp2D &p_pre,
			int64_t p_dx,
			int64_t p_dy,
			int64_t p_dvx,
			int64_t p_dvy) const {
		BodyStateFp2D out = p_pre;
		out.x += p_dx;
		out.y += p_dy;
		out.vx = std::max(-kMaxSpeedFp, std::min(kMaxSpeedFp, out.vx + p_dvx));
		out.vy = std::max(-kMaxSpeedFp, std::min(kMaxSpeedFp, out.vy + p_dvy));

		const ChamberBounds &cb = body_bounds_[p_id];
		const int64_t lo_x = cb.min_x + kBodyRadiusFp;
		const int64_t hi_x = cb.max_x - kBodyRadiusFp;
		const int64_t lo_y = cb.min_y + kBodyRadiusFp;
		const int64_t hi_y = cb.max_y - kBodyRadiusFp;
		out.x = std::max(lo_x, std::min(hi_x, out.x));
		out.y = std::max(lo_y, std::min(hi_y, out.y));
		return out;
	}

public:
	CausalRollbackArena2D() {
		for (int iy = 0; iy < kIslandsY; ++iy) {
			for (int ix = 0; ix < kIslandsX; ++ix) {
				const int isl = iy * kIslandsX + ix;
				const int64_t cx = (static_cast<int64_t>(ix) * kIslandPitchFp) + (kIslandPitchFp / 2);
				const int64_t cy = (static_cast<int64_t>(iy) * kIslandPitchFp) + (kIslandPitchFp / 2);
				const ChamberBounds cb{
					cx - kChamberHalfFp,
					cx + kChamberHalfFp,
					cy - kChamberHalfFp,
					cy + kChamberHalfFp
				};
				for (int b = 0; b < kBodiesPerIsland; ++b) {
					body_bounds_[static_cast<size_t>(isl * kBodiesPerIsland + b)] = cb;
				}
			}
		}
	}

	static Vec2 island_center_fp(int p_island) {
		const int ix = p_island % kIslandsX;
		const int iy = p_island / kIslandsX;
		const double cx = static_cast<double>((static_cast<int64_t>(ix) * kIslandPitchFp) + (kIslandPitchFp / 2));
		const double cy = static_cast<double>((static_cast<int64_t>(iy) * kIslandPitchFp) + (kIslandPitchFp / 2));
		return Vec2(cx, cy);
	}

	const ChamberBounds &chamber_bounds(uint32_t p_body_id) const {
		return body_bounds_[p_body_id];
	}

	// Advances all 256 bodies by one tick and records the complete history frame
	// (Stage-A positions, global 64x64 spatial grid, old contact edges, LtHash256).
	HistoryTick step_and_record(
			const std::vector<BodyStateFp2D> &p_states,
			const std::vector<BodyInputFp2D> &p_inputs) const {
		HistoryTick frame;
		frame.state_start = p_states;
		frame.inputs = p_inputs;
		frame.pre_collide.resize(kNumBodies);
		frame.adj_old.assign(kNumBodies, {});
		frame.grid_buckets.assign(kGridCells, {});
		frame.state_end.resize(kNumBodies);

		for (uint32_t i = 0U; i < kNumBodies; ++i) {
			frame.pre_collide[i] = integrate_stage_a(i, p_states[i], p_inputs[i]);
			const int cx = clamp_cell(frame.pre_collide[i].x);
			const int cy = clamp_cell(frame.pre_collide[i].y);
			frame.grid_buckets[static_cast<size_t>(cell_index(cx, cy))].push_back(i);
		}

		std::vector<uint32_t> neighbors;
		neighbors.reserve(16U);
		for (uint32_t i = 0U; i < kNumBodies; ++i) {
			neighbors.clear();
			const BodyStateFp2D &pre_i = frame.pre_collide[i];
			const int cx = clamp_cell(pre_i.x);
			const int cy = clamp_cell(pre_i.y);
			for (int dy = -1; dy <= 1; ++dy) {
				const int ny = cy + dy;
				if (ny < 0 || ny >= kGridDim) {
					continue;
				}
				for (int dx = -1; dx <= 1; ++dx) {
					const int nx = cx + dx;
					if (nx < 0 || nx >= kGridDim) {
						continue;
					}
					const auto &bkt = frame.grid_buckets[static_cast<size_t>(cell_index(nx, ny))];
					for (uint32_t j : bkt) {
						if (j != i && bodies_overlap(pre_i, frame.pre_collide[j])) {
							neighbors.push_back(j);
						}
					}
				}
			}
			std::sort(neighbors.begin(), neighbors.end());
			frame.adj_old[i] = neighbors;

			int64_t sum_dx = 0, sum_dy = 0, sum_dvx = 0, sum_dvy = 0;
			for (uint32_t j : neighbors) {
				accumulate_pair_response(i, pre_i, j, frame.pre_collide[j], sum_dx, sum_dy, sum_dvx, sum_dvy);
			}
			frame.state_end[i] = finalize_resolved_body(i, pre_i, sum_dx, sum_dy, sum_dvx, sum_dvy);
		}

		frame.digest_end = LtHash256::compute_full(frame.state_end);
		return frame;
	}

	// Ground-truth full-world rollback across `p_history.size()` ticks after
	// replacing `p_patched_body`'s input at tick 0 of the window.
	RollbackOutcome rollback_full_world(
			const std::vector<HistoryTick> &p_history,
			uint32_t p_patched_body,
			const BodyInputFp2D &p_new_input_t0) const {
		RollbackOutcome out;
		if (p_history.empty()) {
			return out;
		}
		std::vector<BodyStateFp2D> cur = p_history[0].state_start;
		for (size_t t = 0U; t < p_history.size(); ++t) {
			std::vector<BodyInputFp2D> in = p_history[t].inputs;
			if (t == 0U) {
				in[p_patched_body] = p_new_input_t0;
			}
			const HistoryTick step = step_and_record(cur, in);
			cur = step.state_end;
			out.simulated_body_steps += kNumBodies;
		}
		out.final_states = cur;
		out.final_digest = LtHash256::compute_full(cur);
		for (uint32_t i = 0U; i < kNumBodies; ++i) {
			if (cur[i] != p_history.back().state_end[i]) {
				++out.total_ever_dirty_bodies;
			}
		}
		return out;
	}

	// Space-time causal light-cone partial rollback:
	//   - `p_include_old_cone = true, p_include_new_cone = true`  -> Exact Old U New
	//   - `p_include_old_cone = false, p_include_new_cone = true` -> New-Only trap
	//   - `p_include_old_cone = true, p_include_new_cone = false` -> Old-Only trap
	RollbackOutcome rollback_light_cone(
			const std::vector<HistoryTick> &p_history,
			uint32_t p_patched_body,
			const BodyInputFp2D &p_new_input_t0,
			bool p_include_old_cone = true,
			bool p_include_new_cone = true) const {
		RollbackOutcome out;
		if (p_history.empty()) {
			return out;
		}

		// Start from recorded terminal snapshot and apply sparse patches only to
		// bodies whose trajectory ever diverges inside the light cone, updating
		// LtHash256 incrementally in O(|ever_dirty|).
		std::array<uint8_t, kNumBodies> is_dirty_now{};
		std::array<uint8_t, kNumBodies> in_active{};
		std::array<uint8_t, kNumBodies> ever_dirty_flag{};
		std::array<int, kNumBodies> hop_depth{};
		hop_depth.fill(-1);

		std::array<BodyStateFp2D, kNumBodies> cur_dirty_state{};
		std::array<BodyStateFp2D, kNumBodies> new_pre_collide{};

		std::vector<uint32_t> dirty_list;
		std::vector<uint32_t> next_dirty_list;
		std::vector<uint32_t> active_list;
		std::vector<uint32_t> ever_dirty_list;
		dirty_list.reserve(32U);
		next_dirty_list.reserve(32U);
		active_list.reserve(32U);
		ever_dirty_list.reserve(32U);

		dirty_list.push_back(p_patched_body);
		is_dirty_now[p_patched_body] = 1U;
		ever_dirty_flag[p_patched_body] = 1U;
		ever_dirty_list.push_back(p_patched_body);
		cur_dirty_state[p_patched_body] = p_history[0].state_start[p_patched_body];
		hop_depth[p_patched_body] = 0;

		std::vector<uint32_t> neighbors;
		neighbors.reserve(16U);

		for (size_t t = 0U; t < p_history.size(); ++t) {
			if (dirty_list.empty()) {
				break;
			}
			const HistoryTick &frame = p_history[t];
			active_list.clear();

			auto mark_active = [&](uint32_t p_id, int p_candidate_hop) {
				if (in_active[p_id] == 0U) {
					in_active[p_id] = 1U;
					active_list.push_back(p_id);
				}
				if (hop_depth[p_id] < 0 || p_candidate_hop < hop_depth[p_id]) {
					hop_depth[p_id] = p_candidate_hop;
				}
			};

			// 1. Stage-A integrate ONLY currently dirty bodies D_t.
			for (uint32_t u : dirty_list) {
				const BodyInputFp2D input_u = (t == 0U && u == p_patched_body)
						? p_new_input_t0
						: frame.inputs[u];
				new_pre_collide[u] = integrate_stage_a(u, cur_dirty_state[u], input_u);
				mark_active(u, hop_depth[u]);
			}

			// 2. Expand active set A_t = D_t U OldCone(D_t) U NewCone(D_t).
			for (uint32_t u : dirty_list) {
				const int next_hop = hop_depth[u] + 1;

				if (p_include_old_cone) {
					for (uint32_t v : frame.adj_old[u]) {
						mark_active(v, next_hop);
					}
				}

				if (p_include_new_cone) {
					const BodyStateFp2D &pre_u = new_pre_collide[u];
					for (uint32_t u2 : dirty_list) {
						if (u2 != u && bodies_overlap(pre_u, new_pre_collide[u2])) {
							mark_active(u2, next_hop);
						}
					}
					const int cx = clamp_cell(pre_u.x);
					const int cy = clamp_cell(pre_u.y);
					for (int dy = -1; dy <= 1; ++dy) {
						const int ny = cy + dy;
						if (ny < 0 || ny >= kGridDim) {
							continue;
						}
						for (int dx = -1; dx <= 1; ++dx) {
							const int nx = cx + dx;
							if (nx < 0 || nx >= kGridDim) {
								continue;
							}
							const auto &bkt = frame.grid_buckets[static_cast<size_t>(cell_index(nx, ny))];
							for (uint32_t v : bkt) {
								if (is_dirty_now[v] == 0U && bodies_overlap(pre_u, frame.pre_collide[v])) {
									mark_active(v, next_hop);
								}
							}
						}
					}
				}
			}

			// 3. Resolve collisions ONLY for bodies w in A_t.
			next_dirty_list.clear();
			std::array<BodyStateFp2D, kNumBodies> next_state_buf{};

			for (uint32_t w : active_list) {
				++out.simulated_body_steps;
				const BodyStateFp2D &pre_w = (is_dirty_now[w] != 0U)
						? new_pre_collide[w]
						: frame.pre_collide[w];

				neighbors.clear();
				// Check dirty bodies against w using new Stage-A positions
				// (unless NewCone is deliberately disabled for a clean victim w not in D_t).
				for (uint32_t u : dirty_list) {
					if (u == w) {
						continue;
					}
					if (!p_include_new_cone && is_dirty_now[w] == 0U) {
						// In Old-Only trap mode, clean body w only reaches here if
						// (u, w) was in OldCone; still evaluate true physics on A_t.
					}
					if (bodies_overlap(pre_w, new_pre_collide[u])) {
						neighbors.push_back(u);
					}
				}

				// Check clean bodies in the local 3x3 broadphase cells around pre_w.
				const int cx = clamp_cell(pre_w.x);
				const int cy = clamp_cell(pre_w.y);
				for (int dy = -1; dy <= 1; ++dy) {
					const int ny = cy + dy;
					if (ny < 0 || ny >= kGridDim) {
						continue;
					}
					for (int dx = -1; dx <= 1; ++dx) {
						const int nx = cx + dx;
						if (nx < 0 || nx >= kGridDim) {
							continue;
						}
						const auto &bkt = frame.grid_buckets[static_cast<size_t>(cell_index(nx, ny))];
						for (uint32_t z : bkt) {
							if (z != w && is_dirty_now[z] == 0U && bodies_overlap(pre_w, frame.pre_collide[z])) {
								neighbors.push_back(z);
							}
						}
					}
				}

				std::sort(neighbors.begin(), neighbors.end());
				int64_t sum_dx = 0, sum_dy = 0, sum_dvx = 0, sum_dvy = 0;
				for (uint32_t nb : neighbors) {
					const BodyStateFp2D &pre_nb = (is_dirty_now[nb] != 0U)
							? new_pre_collide[nb]
							: frame.pre_collide[nb];
					accumulate_pair_response(w, pre_w, nb, pre_nb, sum_dx, sum_dy, sum_dvx, sum_dvy);
				}

				const BodyStateFp2D resolved = finalize_resolved_body(w, pre_w, sum_dx, sum_dy, sum_dvx, sum_dvy);
				next_state_buf[w] = resolved;
				if (resolved != frame.state_end[w]) {
					next_dirty_list.push_back(w);
					if (ever_dirty_flag[w] == 0U) {
						ever_dirty_flag[w] = 1U;
						ever_dirty_list.push_back(w);
					}
					out.max_causal_hop_depth = std::max(out.max_causal_hop_depth, hop_depth[w]);
				}
			}

			// Clear per-tick stamps in O(|D_t| + |A_t|) without O(N) array wipes.
			for (uint32_t u : dirty_list) {
				is_dirty_now[u] = 0U;
			}
			for (uint32_t w : active_list) {
				in_active[w] = 0U;
			}

			dirty_list = next_dirty_list;
			for (uint32_t w : dirty_list) {
				is_dirty_now[w] = 1U;
				cur_dirty_state[w] = next_state_buf[w];
			}
		}

		// Reconstruct final snapshot and compute O(|ever_dirty|) homomorphic LtHash256.
		out.final_states = p_history.back().state_end;
		out.final_digest = p_history.back().digest_end;
		for (uint32_t w : dirty_list) {
			const BodyStateFp2D &old_end = p_history.back().state_end[w];
			const BodyStateFp2D &new_end = cur_dirty_state[w];
			if (new_end != old_end) {
				out.final_digest.remove_body(w, old_end);
				out.final_digest.add_body(w, new_end);
				out.final_states[w] = new_end;
				++out.total_ever_dirty_bodies;
			}
		}
		return out;
	}
};

} // namespace mathdot_authority
