// SPDX-License-Identifier: MIT
#pragma once

#include "core/math/basis.h"
#include "core/math/quaternion.h"
#include "core/math/vector3.h"

#include <algorithm>
#include <array>
#include <cmath>

// A body above the hips as a tree of springs. Every joint holds a small turn,
// as a vector in the skeleton's space: its direction is the axis, its length
// the angle. A joint lags behind when the ones below it speed up, so that a
// blow to the chest runs on into the head and the arms.
namespace mathdot_reactions {

enum Part {
	SPINE,
	NECK,
	HEAD,
	SHOULDER,
	UPPER_ARM,
	FOREARM,
	PARTS,
};

struct Nature {
	double speed; // radians per second of the free swing
	double damping; // 1 doesn't swing back at all
	double lag; // share of the motion below that the joint doesn't follow
	double cap; // largest turn
	double total; // largest turn away from the rest pose
};

inline const Nature &nature(Part p_part) {
	static const Nature natures[PARTS] = {
		{ 11.5, 0.50, 0.0, 0.50, 1.0 },
		{ 11.5, 0.48, 0.45, 0.45, 1.1 },
		{ 10.5, 0.45, 0.75, 0.60, 1.2 },
		{ 11.0, 0.55, 0.20, 0.30, 0.9 },
		{ 8.5, 0.42, 0.75, 0.90, 2.4 },
		{ 8.0, 0.42, 0.60, 0.90, 3.0 },
	};
	return natures[p_part];
}

struct Joint {
	int bone = -1;
	int below = -1; // the joint it sits on
	int next_bone = -1; // elbow or hand, for arms
	Part part = SPINE;
	double share = 1;

	Vector3 turn;
	Vector3 velocity;
	Vector3 push; // velocity still to be given
	Vector3 change; // of velocity in this step, with everything below
};

// Starting speed that makes a spring peak at the turn.
inline double kick(const Nature &p_n) {
	const double c = std::sqrt(1 - p_n.damping * p_n.damping);
	return p_n.speed * std::exp(p_n.damping / c * std::acos(p_n.damping));
}

// Close to the cap a turn grows ever more slowly, so that many blows add up
// without folding the body.
inline Vector3 soft(const Vector3 &p_turn, double p_cap) {
	const double length = p_turn.length();
	return length < 1e-9 ? p_turn : p_turn * real_t(p_cap * std::tanh(length / p_cap) / length);
}

inline void step(Joint *p_joints, int p_count, double p_seconds) {
	const int steps = std::max(1, int(std::ceil(p_seconds * 240 - 1e-6)));
	const double h = p_seconds / steps;
	const double given = 1 - std::exp(-h / 0.012); // a blow is a short push, not a jump
	for (int s = 0; s < steps; s++) {
		for (int i = 0; i < p_count; i++) {
			Joint &j = p_joints[i];
			const Nature &n = nature(j.part);
			const Vector3 pushed = j.push * real_t(given);
			j.push -= pushed;
			const Vector3 below = j.below >= 0 ? p_joints[j.below].change : Vector3();
			const Vector3 change = pushed - below * real_t(n.lag) - (j.turn * real_t(n.speed * n.speed) + j.velocity * real_t(2 * n.damping * n.speed)) * real_t(h);
			j.velocity = (j.velocity + change).limit_length(n.cap * n.speed * 2.5);
			j.turn = (j.turn + j.velocity * real_t(h)).limit_length(n.cap * 2);
			j.change = below + change;
		}
	}
}

inline bool still(const Joint *p_joints, int p_count) {
	for (int i = 0; i < p_count; i++) {
		if (p_joints[i].turn.length_squared() > 1e-8 || p_joints[i].velocity.length_squared() > 1e-6 || p_joints[i].push.length_squared() > 1e-6) {
			return false;
		}
	}
	return true;
}

// Follows a place smoothly and tells how it speeds up. Steady where the
// character moves in physics ticks and the picture is drawn in between.
struct Follower {
	Vector3 place, velocity, acceleration;
	Vector3 facing, facing_velocity;
	bool known = false;

	void jump(const Vector3 &p_place, const Vector3 &p_facing) {
		*this = Follower();
		place = p_place;
		facing = p_facing;
		known = true;
	}
	void step(const Vector3 &p_place, const Vector3 &p_facing, double p_seconds) {
		const double w = 12;
		const int steps = std::max(1, int(std::ceil(p_seconds * 120 - 1e-6)));
		const real_t h = p_seconds / steps;
		for (int i = 0; i < steps; i++) {
			acceleration = (p_place - place) * real_t(w * w) - velocity * real_t(2 * w);
			velocity += acceleration * h;
			place += velocity * h;
			facing_velocity += ((p_facing - facing) * real_t(w * w) - facing_velocity * real_t(2 * w)) * h;
			facing += facing_velocity * h;
		}
	}
};

} // namespace mathdot_reactions
