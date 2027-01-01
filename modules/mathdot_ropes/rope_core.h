// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

namespace mathdot_ropes {
struct V {
	double x = 0, y = 0, z = 0;
	V operator+(V b) const { return { x + b.x, y + b.y, z + b.z }; }
	V operator-(V b) const { return { x - b.x, y - b.y, z - b.z }; }
	V operator*(double s) const { return { x * s, y * s, z * s }; }
	V operator/(double s) const { return *this * (1 / s); }
	double dot(V b) const { return x * b.x + y * b.y + z * b.z; }
	double norm() const { return std::sqrt(dot(*this)); }
	bool finite() const { return std::isfinite(x) && std::isfinite(y) && std::isfinite(z); }
	V unit(V fallback = { 0, -1, 0 }) const {
		double n = norm();
		return n > 1e-12 ? *this / n : fallback;
	}
};
inline V mix(V a, V b, double t) { return a + (b - a) * t; }

// Somebody the rope must go around: a capsule, moved from one tick to the next.
struct Obstacle {
	V from_a, from_b, to_a, to_b;
	double radius = 0;
};

class Rope {
public:
	static constexpr int MAX_SEG = 32;
	static constexpr int MAX_OBSTACLES = 4;
	static constexpr double STEP = 1.0 / 120.0;
	// Slower than this (m/s) for SLEEP_TIME seconds counts as at rest.
	static constexpr double SLEEP_SPEED = 0.008;
	static constexpr double SLEEP_TIME = 0.75;
	std::array<V, MAX_SEG + 1> x{}, old{};
	std::array<Obstacle, MAX_OBSTACLES> obstacles{};
	int obstacle_count = 0;
	int n = 16;
	double length = 3, accumulator = 0, quiet = 0, clock = 0;
	double damping = 0.5; // share of the speed lost to air in a second
	double tip_weight = 0; // weight at the free end, as a multiple of the rope's own
	double tip_radius = 0; // size of what hangs there, for obstacles
	double thickness = 0.02;
	double gust = 0;
	V a{}, b{}, target_a{}, target_b{}, wind{};
	bool both = false, asleep = false, configured = false, overstretched = false;
	uint64_t ticks = 0;

	double total() const {
		double r = 0;
		for (int i = 1; i <= n; i++) {
			r += (x[i] - x[i - 1]).norm();
		}
		return r;
	}
	void wake() {
		asleep = false;
		quiet = 0;
	}
	double inverse_mass(int i) const {
		if (i == 0 || (both && i == n)) {
			return 0;
		}
		return i == n ? 1.0 / (0.5 + tip_weight * n) : 1.0;
	}

	bool reset(V A, V B, bool pinned, double L, int count) {
		if (!A.finite() || !B.finite() || !std::isfinite(L) || L < 0.05 || L > 100 || count < 4 || count > MAX_SEG) {
			return false;
		}
		n = count + (count % 2);
		length = L;
		both = pinned;
		a = target_a = A;
		b = target_b = B;
		accumulator = 0;
		quiet = 0;
		configured = true;
		asleep = false;
		overstretched = both && (B - A).norm() > L;
		if (!both) {
			for (int i = 0; i <= n; i++) {
				x[i] = A + V{ 0, -L * i / n, 0 };
			}
		} else if (overstretched) {
			for (int i = 0; i <= n; i++) {
				x[i] = mix(A, B, double(i) / n);
			}
		} else {
			hang(A, B);
		}
		old = x;
		if (both && !overstretched) {
			// The chain of straight pieces hangs a little differently from the curve.
			const double keep = damping;
			damping = 8;
			for (int i = 0; i < (std::hypot(B.x - A.x, B.z - A.z) < L * 0.03 ? 240 : 60); i++) {
				substep(A, B);
			}
			damping = keep;
			old = x;
			quiet = 0;
			asleep = false;
		}
		return true;
	}

	// The catenary through both ends with the rope's own length.
	void hang(V A, V B) {
		const double dx = B.x - A.x, dz = B.z - A.z, rise = B.y - A.y;
		const double span = std::max(std::sqrt(dx * dx + dz * dz), length * 0.002);
		const bool narrow = span < length * 0.03;
		// sqrt(L^2 - rise^2) / span = sinh(u) / u
		const double ratio = std::sqrt(std::max(length * length - rise * rise, 0.0)) / span;
		double low = 1e-6, high = 20;
		for (int i = 0; i < 60; i++) {
			const double u = (low + high) * 0.5;
			(std::sinh(u) / u < ratio ? low : high) = u;
		}
		const double u = (low + high) * 0.5;
		const double c = span / (2 * u);
		const double middle = std::atanh(std::clamp(rise / length, -0.999999999, 0.999999999));
		const double start = middle - u;
		for (int i = 0; i <= n; i++) {
			// Equal steps along the curve, not along the ground.
			const double t = std::asinh(std::sinh(start) + length * i / n / c);
			const double across = (t - start) * c / span;
			// Ends right above each other leave room for the bend at the bottom.
			const double bow = narrow ? 0.03 * length * std::sin(across * 3.14159265358979) : 0;
			x[i] = { A.x + dx * across + bow, A.y + c * (std::cosh(t) - std::cosh(start)), A.z + dz * across };
		}
	}

	bool anchors(V A, V B) {
		if (!configured || !A.finite() || !B.finite()) {
			return false;
		}
		const V move = A - target_a;
		const double dist = std::max(move.norm(), both ? (B - target_b).norm() : 0.0);
		if (dist < 1e-8) {
			return true;
		}
		// A teleport must not turn into speed or strain.
		if (dist > std::max(.25, length * .35)) {
			if (!both || (B - target_b - move).norm() < length * 0.01) {
				for (int i = 0; i <= n; i++) {
					x[i] = x[i] + move;
					old[i] = old[i] + move;
				}
				a = target_a = A;
				b = target_b = B;
				wake();
				return true;
			}
			return reset(A, B, both, length, n);
		}
		target_a = A;
		target_b = B;
		wake();
		return true;
	}
	bool set_wind(V v) {
		if (!v.finite() || v.norm() > 100) {
			return false;
		}
		if ((wind - v).norm() > 1e-8) {
			wind = v;
			wake();
		}
		return true;
	}
	bool impulse(V point, V velocity) {
		if (!configured || !point.finite() || !velocity.finite() || velocity.norm() > 100) {
			return false;
		}
		int idx = 1;
		double best = (point - x[1]).norm();
		for (int i = 2; i <= n - (both ? 1 : 0); i++) {
			double d = (point - x[i]).norm();
			if (d < best) {
				idx = i;
				best = d;
			}
		}
		// A hand or a blade is wider than one point.
		for (int i = std::max(1, idx - 2); i <= std::min(idx + 2, n - (both ? 1 : 0)); i++) {
			old[i] = old[i] - velocity * (STEP * (1.0 - std::abs(i - idx) * 0.3));
		}
		wake();
		return true;
	}

	// All pieces at once: the pulls along a chain form a tridiagonal system.
	// Returns the largest relative error that is left.
	double keep_length(int rounds) {
		const double piece = length / n;
		std::array<V, MAX_SEG> dir;
		std::array<double, MAX_SEG> c, upper, pull;
		double before = 1e300;
		for (int round = 0; round <= rounds; round++) {
			double worst = 0;
			for (int i = 0; i < n; i++) {
				const V delta = x[i + 1] - x[i];
				const double d = delta.norm();
				dir[i] = delta.unit();
				c[i] = d - piece;
				worst = std::max(worst, std::abs(c[i]) / piece);
			}
			// Folded back on itself the system is singular: leave it to sweep().
			if (worst < 0.0005 || round == rounds || worst > before * 4 + 0.5) {
				return worst;
			}
			before = worst;
			for (int i = 0; i < n; i++) {
				const double w0 = inverse_mass(i), w1 = inverse_mass(i + 1);
				const double below = i ? -w0 * dir[i].dot(dir[i - 1]) : 0;
				const double diagonal = (w0 + w1) * (1 + 1e-5) + 1e-9 - (i ? below * upper[i - 1] : 0);
				upper[i] = i + 1 < n ? -w1 * dir[i].dot(dir[i + 1]) / diagonal : 0;
				pull[i] = (c[i] - (i ? below * pull[i - 1] : 0)) / diagonal;
			}
			for (int i = n - 2; i >= 0; i--) {
				pull[i] -= upper[i] * pull[i + 1];
			}
			for (int i = 0; i < n; i++) {
				// Far from the solution one step must not fold the rope.
				const V move = dir[i] * std::clamp(pull[i], -piece * 2 / std::max(inverse_mass(i + 1), 1e-3), piece * 2 / std::max(inverse_mass(i + 1), 1e-3));
				x[i] = x[i] + move * inverse_mass(i);
				x[i + 1] = x[i + 1] - move * inverse_mass(i + 1);
			}
		}
		return 0;
	}
	void sweep() {
		for (int k = 0; k < 2 * n; k++) {
			const int i = k < n ? k : 2 * n - 1 - k;
			const V delta = x[i + 1] - x[i];
			const double wa = inverse_mass(i), wb = inverse_mass(i + 1);
			const V corr = delta.unit() * ((delta.norm() - length / n) / (wa + wb));
			x[i] = x[i] + corr * wa;
			x[i + 1] = x[i + 1] - corr * wb;
		}
	}
	void hold() {
		const auto before = x;
		const double error = keep_length(0);
		const double left = keep_length(12);
		if (left < 0.004 || (!both && left < error * 0.5)) {
			return;
		}
		x = before;
		// Nearly taut between two ends: small steps from both sides are safer.
		for (int k = 0; k < 40; k++) {
			sweep();
			if (k % 4 == 3) {
				const auto swept = x;
				if (keep_length(3) < 0.004) {
					return;
				}
				x = swept;
			}
		}
	}

	static V away(V p, const Obstacle &o, double t, double size) {
		const V A = mix(o.from_a, o.to_a, t), B = mix(o.from_b, o.to_b, t);
		const V axis = B - A;
		const double l2 = axis.dot(axis);
		const V q = A + axis * (l2 > 1e-12 ? std::clamp((p - A).dot(axis) / l2, 0.0, 1.0) : 0.0);
		const V d = p - q;
		const double depth = o.radius + size - d.norm();
		return depth > 0 ? d.unit({ 1, 0, 0 }) * depth : V{};
	}
	V tip_center() const { return x[n] + (x[n] - x[n - 1]).unit() * tip_radius; }
	bool touched() const {
		for (int k = 0; k < obstacle_count; k++) {
			for (int i = 1; i <= n - (both ? 1 : 0); i++) {
				if (away(x[i], obstacles[k], 1, thickness).norm() > 0) {
					return true;
				}
			}
			if (!both && tip_radius > 0 && away(tip_center(), obstacles[k], 1, tip_radius).norm() > 0) {
				return true;
			}
		}
		return false;
	}
	bool push_away(double t) {
		bool any = false;
		for (int k = 0; k < obstacle_count; k++) {
			for (int i = 1; i <= n - (both ? 1 : 0); i++) {
				const V d = away(x[i], obstacles[k], t, thickness);
				if (d.norm() > 0) {
					x[i] = x[i] + d;
					any = true;
				}
			}
			if (!both && tip_radius > 0) {
				const V d = away(tip_center(), obstacles[k], t, tip_radius);
				if (d.norm() > 0) {
					x[n] = x[n] + d;
					any = true;
				}
			}
		}
		return any;
	}

	void substep(V A, V B, double t = 1) {
		ticks++;
		clock += STEP;
		a = A;
		b = B;
		overstretched = both && (B - A).norm() > length;
		const auto before = x;
		const bool still = (target_a - A).norm() < 1e-7 && (!both || (target_b - B).norm() < 1e-7);
		if (overstretched) {
			for (int i = 0; i <= n; i++) {
				x[i] = old[i] = mix(A, B, double(i) / n);
			}
		} else {
			const double keep = std::exp(-damping * STEP);
			std::array<V, MAX_SEG + 1> speed;
			for (int i = 0; i <= n; i++) {
				speed[i] = inverse_mass(i) > 0 ? (x[i] - old[i]) * keep : V{};
			}
			x[0] = A;
			old[0] = A;
			if (both) {
				x[n] = old[n] = B;
			}
			for (int i = 1; i <= n - (both ? 1 : 0); i++) {
				// Friction between the strands: calms wriggling, leaves swinging alone.
				V v = speed[i];
				if (i < n) {
					v = v + ((speed[i - 1] + speed[i + 1]) * 0.5 - v) * 0.06;
				}
				double blow = 1;
				if (gust > 0) {
					const double place = (x[0].x + x[0].z) * 0.37 + i * 0.12;
					blow += gust * (0.6 * std::sin(clock * 1.7 + place) + 0.4 * std::sin(clock * 4.3 + place * 2.3));
				}
				// A heavy end catches less wind for its weight.
				const double catches = i == n ? 1.0 / (1.0 + tip_weight) : 1.0;
				old[i] = x[i];
				x[i] = x[i] + v + (V{ 0, -9.81, 0 } + wind * (blow * catches)) * (STEP * STEP);
			}
			hold();
			if (obstacle_count && push_away(t)) {
				hold();
			}
		}
		double movement = 0;
		for (int i = 0; i <= n; i++) {
			movement = std::max(movement, (x[i] - before[i]).norm());
		}
		const bool blown = gust > 0 && wind.norm() > 1e-6;
		quiet = movement < STEP * SLEEP_SPEED && still && !blown ? quiet + STEP : 0;
		if (quiet > SLEEP_TIME) {
			asleep = true;
			old = x;
		}
	}
	int advance(double delta) {
		if (!configured || asleep || !std::isfinite(delta) || delta <= 0) {
			return 0;
		}
		// A long pause drops time instead of catching up all at once.
		accumulator += std::min(delta, 0.1);
		const int steps = std::min(12, int(std::floor((accumulator + 1e-10) / STEP)));
		if (!steps) {
			return 0;
		}
		accumulator = std::max(0.0, accumulator - steps * STEP);
		const V start_a = a, start_b = b;
		int done = 0;
		for (int k = 1; k <= steps; k++) {
			const double t = double(k) / steps;
			substep(mix(start_a, target_a, t), mix(start_b, target_b, t), t);
			done++;
			if (asleep) {
				accumulator = 0;
				break;
			}
		}
		return done;
	}

	// The smooth curve through the points; s runs from 0 to n.
	V curve(double s) const {
		const int i = std::clamp(int(s), 0, n - 1);
		const double t = s - i;
		const V p1 = x[i], p2 = x[i + 1];
		const V p0 = i > 0 ? x[i - 1] : p1 * 2 - p2;
		const V p3 = i + 2 <= n ? x[i + 2] : p2 * 2 - p1;
		return (p1 * 2 + (p2 - p0) * t + (p0 * 2 - p1 * 5 + p2 * 4 - p3) * (t * t) + (p1 * 3 - p0 - p2 * 3 + p3) * (t * t * t)) * 0.5;
	}
};
} // namespace mathdot_ropes
