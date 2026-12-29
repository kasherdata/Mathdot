// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <vector>

namespace MathdotPeriodicUVKernel {
constexpr int MAX_VERTICES = 262144;
constexpr int MAX_INDICES = 786432;
constexpr int MAX_CHARTS = 4096;
constexpr double MAX_ABS_UV = 65536.0;
// Conservative lower bound for any present axis in native scaled mode.
constexpr double MIN_SCALED_AXIS = 1e-6;
struct UV {
	double x = 0.0;
	double y = 0.0;
};
struct Bounds {
	double lo_x = std::numeric_limits<double>::infinity();
	double lo_y = std::numeric_limits<double>::infinity();
	double hi_x = -std::numeric_limits<double>::infinity();
	double hi_y = -std::numeric_limits<double>::infinity();
	bool used = false;
	void add(UV p) {
		lo_x = std::min(lo_x, p.x);
		lo_y = std::min(lo_y, p.y);
		hi_x = std::max(hi_x, p.x);
		hi_y = std::max(hi_y, p.y);
		used = true;
	}
	bool in_unit() const {
		return !used || (lo_x >= 0.0 && lo_y >= 0.0 && hi_x <= 1.0 && hi_y <= 1.0);
	}
	bool safe_scaled() const {
		return !used || (std::max(std::abs(lo_x), std::abs(hi_x)) >= MIN_SCALED_AXIS &&
				std::max(std::abs(lo_y), std::abs(hi_y)) >= MIN_SCALED_AXIS);
	}
};
struct Plan {
	bool ok = false;
	bool unit_possible = false;
	std::vector<UV> floor;
	std::vector<UV> centered;
};
inline bool valid_uv(UV p) {
	return std::isfinite(p.x) && std::isfinite(p.y) &&
			std::abs(p.x) <= MAX_ABS_UV && std::abs(p.y) <= MAX_ABS_UV;
}
inline bool safe_native_pack(const std::vector<UV> &uv, const std::vector<UV> &uv2) {
	Bounds a, b;
	for (UV p : uv) {
		if (!valid_uv(p)) {
			return false;
		}
		a.add(p);
	}
	for (UV p : uv2) {
		if (!valid_uv(p)) {
			return false;
		}
		b.add(p);
	}
	if (a.in_unit() && b.in_unit()) {
		return true;
	}
	return a.safe_scaled() && b.safe_scaled();
}
inline Plan make_plan(const std::vector<UV> &uv, const std::vector<UV> &uv2,
		const std::vector<int32_t> &chart, const std::vector<int32_t> &indices, bool repeat_only) {
	Plan result;
	const size_t n = uv.size();
	if (!repeat_only || n == 0 || n > MAX_VERTICES || chart.size() != n ||
			(!uv2.empty() && uv2.size() != n) || indices.empty() ||
			indices.size() > MAX_INDICES || indices.size() % 3 != 0) {
		return result;
	}
	std::vector<Bounds> boxes;
	for (size_t i = 0; i < n; ++i) {
		if (!valid_uv(uv[i]) || (!uv2.empty() && !valid_uv(uv2[i])) ||
				chart[i] < 0 || chart[i] >= MAX_CHARTS) {
			return result;
		}
		if (boxes.size() <= size_t(chart[i])) {
			boxes.resize(size_t(chart[i]) + 1);
		}
		boxes[chart[i]].add(uv[i]);
	}
	for (const Bounds &b : boxes) {
		if (!b.used) {
			return result; // Dense explicit chart IDs, no implicit grouping.
		}
	}
	std::vector<uint8_t> referenced(n, 0);
	for (size_t i = 0; i < indices.size(); i += 3) {
		const int32_t a = indices[i], b = indices[i + 1], c = indices[i + 2];
		if (a < 0 || b < 0 || c < 0 || size_t(a) >= n || size_t(b) >= n || size_t(c) >= n ||
				a == b || b == c || c == a || chart[a] != chart[b] || chart[a] != chart[c]) {
			return result;
		}
		referenced[a] = referenced[b] = referenced[c] = 1;
	}
	for (uint8_t used : referenced) {
		if (!used) {
			return result;
		}
	}
	Bounds second;
	for (UV p : uv2) {
		second.add(p);
	}
	bool unit = second.in_unit();
	for (const Bounds &b : boxes) {
		if (std::ceil(b.hi_x - 1.0) > std::floor(b.lo_x) ||
				std::ceil(b.hi_y - 1.0) > std::floor(b.lo_y)) {
			unit = false;
		}
	}
	result.floor.reserve(boxes.size());
	result.centered.reserve(boxes.size());
	for (const Bounds &b : boxes) {
		result.floor.push_back({ std::floor(b.lo_x), std::floor(b.lo_y) });
		if (unit) {
			result.centered.push_back({
					std::clamp(0.0, std::ceil(b.hi_x - 1.0), std::floor(b.lo_x)),
					std::clamp(0.0, std::ceil(b.hi_y - 1.0), std::floor(b.lo_y)) });
		} else {
			result.centered.push_back({
					std::round((b.lo_x + b.hi_x) * 0.5),
					std::round((b.lo_y + b.hi_y) * 0.5) });
		}
	}
	result.ok = true;
	result.unit_possible = unit;
	return result;
}
} // namespace MathdotPeriodicUVKernel

