// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <cmath>

namespace mathdot_reactions {
struct V {
	double x = 0, y = 0, z = 0;
	V operator+(const V &b) const { return { x+b.x, y+b.y, z+b.z }; }
	V operator-(const V &b) const { return { x-b.x, y-b.y, z-b.z }; }
	V operator*(double k) const { return { x*k, y*k, z*k }; }
	double length() const { return std::sqrt(x*x+y*y+z*z); }
};
inline V limited(V v, double cap) {
	const double len = v.length();
	return len > cap && len > 0 ? v * (cap/len) : v;
}
struct State {
	V rotation, velocity, lean;
	void hit(V axis, double gain, double cap, double omega) {
		// For an isolated critical spring, max displacement = velocity/(e*omega).
		velocity = limited(velocity + axis * (gain * cap * omega * 2.718281828459045), cap * omega * 4);
	}
	V step(double dt, double omega, V target, double cap, double remaining) {
		const double e = std::exp(-omega * dt);
		const V b = velocity + rotation * omega;
		rotation = limited((rotation + b * dt) * e, cap);
		velocity = limited((velocity - b * (omega * dt)) * e, cap * omega * 4);
		lean = limited(lean + (target - lean) * (1 - std::exp(-8 * dt)), cap);
		if (rotation.length() < 1e-5 && velocity.length() < 1e-4) {
			rotation = {}; velocity = {};
		}
		if (lean.length() < 1e-5 && target.length() < 1e-5) lean = {};
		return limited(rotation + lean, std::min(cap, std::max(0.0, remaining)));
	}
};
} // namespace mathdot_reactions
