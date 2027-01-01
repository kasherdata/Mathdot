/**************************************************************************/
/*  mathdot_flesh_muscles.cpp                                             */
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

#include "mathdot_flesh_muscles.h"

#include "core/math/basis.h"

namespace {

// Limbs, counted from the trunk outward.
enum { TRUNK,
	GIRDLE, // Collarbone and shoulder blade.
	ARM,
	FOREARM,
	HAND,
	THIGH,
	CALF,
	FOOT };

// A place on a figure: how far along a limb, at which angle around it, and how deep below the skin.
// The angle is 0 in front, 90 on the outside, 180 at the back and -90 on the inside. On the forearm it turns with the palm.
struct Place {
	int limb; // TRUNK, ARM, FOREARM, THIGH or CALF.
	float along; // 0 at its start, 1 at its end. The trunk runs from the hips to the neck.
	float angle;
	float depth; // 1 at the skin, 0 at the bone. Chosen so that the levers at the joints are about as long as the published ones.
	int holds; // The bone that it is fixed to. -1 for half thigh, half calf: the kneecap.
};

// The names of the muscles, where they run, and what they can do. The paths follow any atlas of anatomy.
// Forces in newtons: shoulder and arm from Seth et al. 2019, forearm from Garner and Pandy 2003 and sums, leg from Rajagopal et al. 2016.
struct Kind {
	const char *name;
	Place places[5];
	int count;
	float from; // Where the soft belly starts and ends on its way. The rest is tendon.
	float to;
	float wide; // Half its width, and its thickness: in the radius of the limb, or in meters on the trunk.
	float thick;
	float force;
	float fiber; // Length of its fibers, compared with the whole way.
};

enum { BICEPS,
	BRACHIALIS,
	TRICEPS_LONG,
	TRICEPS_SIDE,
	BRACHIORADIALIS,
	FOREARM_FLEXORS,
	FOREARM_EXTENSORS,
	DELTOID_FRONT,
	DELTOID_SIDE,
	DELTOID_BACK,
	CHEST_UPPER,
	CHEST_LOWER,
	TRAPEZIUS_UPPER,
	TRAPEZIUS_MIDDLE,
	TRAPEZIUS_LOWER,
	LATISSIMUS,
	INFRASPINATUS,
	ERECTOR,
	ABDOMINALS,
	OBLIQUES,
	GLUTEUS_LARGE,
	GLUTEUS_MIDDLE,
	QUADRICEPS_MIDDLE,
	QUADRICEPS_OUTER,
	QUADRICEPS_INNER,
	ADDUCTORS,
	HAMSTRING_OUTER,
	HAMSTRING_INNER,
	CALF_INNER,
	CALF_OUTER,
	SOLEUS,
	SHIN,
	KINDS };

const Kind KIND[KINDS] = {
	{ "biceps", { { ARM, -0.05f, 15, 0.6f, GIRDLE }, { ARM, 0.3f, 2, 0.9f, ARM }, { ARM, 0.62f, 2, 0.9f, ARM }, { ARM, 0.85f, 5, 0.8f, ARM }, { FOREARM, 0.14f, 0, 0.25f, FOREARM } }, 5, 0.17f, 0.86f, 0.72f, 0.62f, 1179, 0.38f },
	{ "brachialis", { { ARM, 0.45f, 60, 0.7f, ARM }, { ARM, 0.62f, 62, 0.7f, ARM }, { ARM, 0.78f, 52, 0.6f, ARM }, { FOREARM, 0.12f, 0, 0.25f, FOREARM } }, 4, 0.0f, 0.85f, 0.34f, 0.35f, 987, 0.6f },
	{ "triceps_long", { { ARM, -0.06f, -165, 0.35f, GIRDLE }, { ARM, 0.3f, -150, 0.9f, ARM }, { ARM, 0.55f, -155, 0.9f, ARM }, { ARM, 0.85f, 180, 0.9f, ARM }, { FOREARM, -0.06f, 180, 0.6f, FOREARM } }, 5, 0.1f, 0.75f, 0.52f, 0.5f, 1581, 0.35f },
	{ "triceps_side", { { ARM, 0.12f, 140, 0.8f, ARM }, { ARM, 0.35f, 128, 0.9f, ARM }, { ARM, 0.6f, 140, 0.9f, ARM }, { ARM, 0.85f, 175, 0.9f, ARM }, { FOREARM, -0.06f, 180, 0.6f, FOREARM } }, 5, 0.05f, 0.7f, 0.5f, 0.45f, 1889, 0.3f },
	{ "brachioradialis", { { ARM, 0.72f, 85, 0.8f, ARM }, { FOREARM, 0.02f, 70, 1.0f, FOREARM }, { FOREARM, 0.3f, 75, 0.9f, FOREARM }, { FOREARM, 0.95f, 90, 0.9f, FOREARM } }, 4, 0.0f, 0.65f, 0.42f, 0.5f, 262, 0.55f },
	{ "forearm_flexors", { { ARM, 0.96f, -80, 0.3f, ARM }, { FOREARM, 0.22f, -50, 0.9f, FOREARM }, { FOREARM, 0.5f, -25, 0.9f, FOREARM }, { FOREARM, 1.03f, 0, 0.9f, HAND } }, 4, 0.03f, 0.72f, 0.85f, 0.5f, 1500, 0.3f },
	{ "forearm_extensors", { { ARM, 0.96f, 110, 0.3f, ARM }, { FOREARM, 0.22f, 135, 0.9f, FOREARM }, { FOREARM, 0.5f, 160, 0.9f, FOREARM }, { FOREARM, 1.03f, 180, 0.9f, HAND } }, 4, 0.03f, 0.72f, 0.75f, 0.45f, 900, 0.3f },
	{ "deltoid_front", { { ARM, -0.14f, 15, 0.6f, GIRDLE }, { ARM, 0.08f, 35, 0.65f, ARM }, { ARM, 0.3f, 55, 1.0f, ARM }, { ARM, 0.5f, 78, 0.9f, ARM } }, 4, 0.0f, 0.95f, 0.36f, 0.27f, 708, 0.55f },
	{ "deltoid_side", { { ARM, -0.1f, 90, 0.7f, GIRDLE }, { ARM, 0.1f, 90, 0.65f, ARM }, { ARM, 0.3f, 90, 1.0f, ARM }, { ARM, 0.5f, 88, 0.9f, ARM } }, 4, 0.0f, 0.95f, 0.36f, 0.3f, 2598, 0.5f },
	{ "deltoid_back", { { ARM, -0.14f, 165, 0.6f, GIRDLE }, { ARM, 0.08f, 146, 0.65f, ARM }, { ARM, 0.3f, 122, 1.0f, ARM }, { ARM, 0.5f, 98, 0.9f, ARM } }, 4, 0.0f, 0.95f, 0.36f, 0.27f, 1324, 0.55f },
	{ "chest_upper", { { TRUNK, 0.94f, 12, 0.9f, TRUNK }, { TRUNK, 0.91f, 38, 0.95f, TRUNK }, { ARM, 0.02f, -20, 0.95f, GIRDLE }, { ARM, 0.24f, -5, 0.6f, ARM } }, 4, 0.0f, 0.85f, 0.034f, 0.016f, 409, 0.7f },
	{ "chest_lower", { { TRUNK, 0.76f, 12, 0.9f, TRUNK }, { TRUNK, 0.80f, 40, 0.95f, TRUNK }, { ARM, 0.06f, -45, 0.95f, GIRDLE }, { ARM, 0.24f, -5, 0.6f, ARM } }, 4, 0.0f, 0.82f, 0.05f, 0.020f, 1254, 0.7f },
	{ "trapezius_upper", { { TRUNK, 1.10f, 165, 0.9f, TRUNK }, { TRUNK, 0.99f, 128, 0.95f, TRUNK }, { ARM, -0.1f, 120, 1.0f, GIRDLE } }, 3, 0.0f, 0.95f, 0.030f, 0.016f, 1245, 0.7f },
	{ "trapezius_middle", { { TRUNK, 0.90f, 176, 0.9f, TRUNK }, { TRUNK, 0.91f, 155, 0.95f, TRUNK }, { ARM, -0.12f, 150, 1.0f, GIRDLE } }, 3, 0.0f, 0.9f, 0.035f, 0.011f, 470, 0.7f },
	{ "trapezius_lower", { { TRUNK, 0.60f, 177, 0.9f, TRUNK }, { TRUNK, 0.75f, 166, 0.95f, TRUNK }, { TRUNK, 0.88f, 145, 1.0f, GIRDLE } }, 3, 0.0f, 0.9f, 0.028f, 0.009f, 414, 0.7f },
	{ "latissimus", { { TRUNK, 0.38f, 160, 0.9f, TRUNK }, { TRUNK, 0.55f, 132, 0.95f, TRUNK }, { TRUNK, 0.72f, 112, 0.95f, TRUNK }, { ARM, 0.16f, -125, 0.5f, ARM } }, 4, 0.15f, 0.95f, 0.05f, 0.020f, 1638, 0.75f },
	{ "infraspinatus", { { TRUNK, 0.78f, 154, 0.9f, GIRDLE }, { TRUNK, 0.83f, 136, 0.95f, GIRDLE }, { ARM, 0.03f, 160, 0.8f, ARM } }, 3, 0.0f, 0.85f, 0.034f, 0.014f, 2005, 0.6f },
	{ "erector_spinae", { { TRUNK, 0.05f, 170, 0.9f, TRUNK }, { TRUNK, 0.3f, 169, 0.9f, TRUNK }, { TRUNK, 0.72f, 170, 0.9f, TRUNK } }, 3, 0.05f, 1.0f, 0.027f, 0.024f, 2500, 0.6f },
	{ "abdominals", { { TRUNK, -0.02f, 8, 0.9f, TRUNK }, { TRUNK, 0.35f, 13, 0.9f, TRUNK }, { TRUNK, 0.66f, 14, 0.9f, TRUNK } }, 3, 0.05f, 1.0f, 0.032f, 0.012f, 1000, 0.8f },
	{ "obliques", { { TRUNK, 0.14f, 62, 0.9f, TRUNK }, { TRUNK, 0.36f, 72, 0.9f, TRUNK }, { TRUNK, 0.6f, 88, 0.9f, TRUNK } }, 3, 0.0f, 1.0f, 0.045f, 0.011f, 1200, 0.7f },
	{ "gluteus_large", { { TRUNK, 0.12f, 158, 0.9f, TRUNK }, { THIGH, 0.0f, 168, 0.55f, TRUNK }, { THIGH, 0.24f, 118, 0.5f, THIGH } }, 3, 0.0f, 0.95f, 0.065f, 0.036f, 3338, 0.65f },
	{ "gluteus_middle", { { TRUNK, 0.17f, 100, 0.9f, TRUNK }, { TRUNK, 0.06f, 95, 1.0f, TRUNK }, { THIGH, 0.06f, 92, 1.0f, THIGH } }, 3, 0.0f, 0.9f, 0.042f, 0.018f, 2729, 0.5f },
	{ "quadriceps_middle", { { THIGH, -0.12f, 20, 0.4f, TRUNK }, { THIGH, 0.35f, 8, 0.8f, THIGH }, { THIGH, 0.7f, 6, 0.95f, THIGH }, { THIGH, 1.0f, 0, 1.0f, -1 }, { CALF, 0.12f, 0, 1.0f, CALF } }, 5, 0.1f, 0.74f, 0.38f, 0.32f, 2192, 0.2f },
	{ "quadriceps_outer", { { THIGH, 0.12f, 85, 0.9f, THIGH }, { THIGH, 0.45f, 62, 0.95f, THIGH }, { THIGH, 0.78f, 42, 0.95f, THIGH }, { THIGH, 1.0f, 5, 1.0f, -1 }, { CALF, 0.12f, 0, 1.0f, CALF } }, 5, 0.02f, 0.78f, 0.5f, 0.32f, 6846, 0.3f },
	{ "quadriceps_inner", { { THIGH, 0.35f, -35, 0.9f, THIGH }, { THIGH, 0.65f, -38, 0.95f, THIGH }, { THIGH, 0.88f, -35, 1.0f, THIGH }, { THIGH, 1.0f, -8, 1.0f, -1 }, { CALF, 0.12f, 0, 1.0f, CALF } }, 5, 0.05f, 0.76f, 0.42f, 0.36f, 2748, 0.35f },
	{ "adductors", { { THIGH, -0.04f, -75, 0.6f, TRUNK }, { THIGH, 0.25f, -85, 0.95f, THIGH }, { THIGH, 0.65f, -85, 0.7f, THIGH } }, 3, 0.05f, 0.95f, 0.5f, 0.3f, 3900, 0.5f },
	{ "hamstring_outer", { { THIGH, 0.02f, 178, 0.5f, TRUNK }, { THIGH, 0.45f, 158, 0.95f, THIGH }, { THIGH, 0.85f, 138, 0.65f, THIGH }, { CALF, 0.06f, 115, 0.6f, CALF } }, 4, 0.1f, 0.85f, 0.42f, 0.36f, 1870, 0.28f },
	{ "hamstring_inner", { { THIGH, 0.02f, -175, 0.5f, TRUNK }, { THIGH, 0.45f, -158, 0.95f, THIGH }, { THIGH, 0.85f, -138, 0.65f, THIGH }, { CALF, 0.1f, -100, 0.6f, CALF } }, 4, 0.1f, 0.85f, 0.42f, 0.36f, 2792, 0.28f },
	{ "calf_inner", { { THIGH, 0.96f, -160, 0.4f, THIGH }, { CALF, 0.12f, -150, 0.45f, CALF }, { CALF, 0.28f, -148, 1.0f, CALF }, { CALF, 0.52f, -168, 0.95f, CALF }, { CALF, 1.0f, 180, 1.1f, FOOT } }, 5, 0.06f, 0.55f, 0.55f, 0.45f, 3116, 0.14f },
	{ "calf_outer", { { THIGH, 0.96f, 160, 0.4f, THIGH }, { CALF, 0.12f, 150, 0.45f, CALF }, { CALF, 0.25f, 148, 1.0f, CALF }, { CALF, 0.48f, 166, 0.95f, CALF }, { CALF, 1.0f, 180, 1.1f, FOOT } }, 5, 0.06f, 0.5f, 0.5f, 0.38f, 1575, 0.16f },
	{ "soleus", { { CALF, 0.15f, 175, 0.8f, CALF }, { CALF, 0.5f, 120, 0.95f, CALF }, { CALF, 0.72f, 165, 0.95f, CALF }, { CALF, 1.0f, 180, 1.1f, FOOT } }, 4, 0.1f, 0.75f, 0.4f, 0.28f, 6195, 0.16f },
	{ "shin", { { CALF, 0.07f, 35, 0.9f, CALF }, { CALF, 0.35f, 32, 0.95f, CALF }, { CALF, 0.68f, 18, 0.95f, CALF }, { CALF, 1.02f, 5, 1.1f, FOOT } }, 4, 0.03f, 0.7f, 0.38f, 0.28f, 1227, 0.22f },
};

// A tensed muscle gets this much thicker without getting shorter (measured: 17 to 20 percent for the inner quadriceps).
constexpr float SWELL = 0.18f;
// Its thickness grows with the inverse of its length to this power. 0.5 would be the same in depth and width, but muscles thicken more than they widen.
constexpr float THICKEN = 0.6f;
constexpr float STRETCHED = 0.5f; // Chosen by eye.
constexpr float RISE = 0.04f; // Seconds until tension is there, and until it is gone.
constexpr float FALL = 0.09f;
constexpr float SMOOTH = 0.05f; // Seconds over which movement is judged.
constexpr float GRAVITY = 9.81f;

// Muscles are strongest near their length at rest. A short one has to tense much harder for the same pull, as at the top of a curl.
float get_reach(float p_length) {
	return MAX(Math::exp(-Math::pow((p_length - 1.05f) / 0.45f, 2.0f)), p_length > 1.0f ? 0.5f : 0.15f);
}

Vector3 off_axis(const Vector3 &p_way, const Vector3 &p_axis) {
	const Vector3 left = p_way - p_axis * p_way.dot(p_axis);
	return left.length_squared() > 1e-12f ? left.normalized() : p_axis.get_any_perpendicular();
}

} // namespace

Vector3 MathdotFleshMuscles::_get_place(const LocalVector<Transform3D> &p_moves, const Anchor &p_anchor) {
	const Vector3 at = p_moves[p_anchor.bone].xform(p_anchor.at);
	return p_anchor.bone == p_anchor.bone_to ? at : (at + p_moves[p_anchor.bone_to].xform(p_anchor.at)) * 0.5f;
}

int MathdotFleshMuscles::_find_kind(int p_kind, int p_side) const {
	for (uint32_t i = 0; i < muscles.size(); i++) {
		if (muscles[i].kind == p_kind && muscles[i].side == p_side) {
			return i;
		}
	}
	return -1;
}

String MathdotFleshMuscles::build(const MathdotFleshBody &p_body, const LocalVector<MathdotFleshBody::Skin> &p_skin, float p_scale, const float *p_fat) {
	using Body = MathdotFleshBody;
	muscles.clear();
	strands.clear();
	masses.clear();
	joints.clear();
	known_frames = 0;
	unit = p_body.height / 1.6f;
	scale = p_scale;
	const LocalVector<Body::Bone> &bones = p_body.bones;
	// A part of the skin is enough to find out how thick a limb is.
	LocalVector<Body::Skin> thin;
	const uint32_t every = p_skin.size() / 30000 + 1;
	for (uint32_t i = 0; i < p_skin.size(); i += every) {
		thin.push_back(p_skin[i]);
	}
	const auto find = [&](Body::Part p_part, int p_side) {
		for (uint32_t i = 0; i < bones.size(); i++) {
			if (bones[i].part == p_part && bones[i].side == p_side) {
				return int(i);
			}
		}
		return -1;
	};
	const auto find_end = [&](Body::Part p_part, int p_side) {
		for (uint32_t i = 0; i < bones.size(); i++) {
			if (bones[i].part == Body::PART_FIRM && bones[i].side == p_side && bones[i].parent >= 0 && bones[bones[i].parent].part == p_part) {
				return int(i);
			}
		}
		return -1;
	};
	const int hips = find(Body::PART_HIPS, 0);
	int neck = find(Body::PART_NECK, 0);
	neck = neck >= 0 ? neck : find(Body::PART_HEAD, 0);
	if (hips < 0 || neck < 0) {
		return "The muscles need a bone for the hips and one for the neck or head.";
	}
	int chest = find(Body::PART_CHEST, 0);
	chest = chest >= 0 ? chest : find(Body::PART_RIBS, 0);
	chest = chest >= 0 ? chest : hips;

	struct Limb {
		Vector3 from;
		Vector3 to;
		Vector3 front; // At the start.
		Vector3 aside;
		Vector3 front_end;
		Vector3 aside_end;
		int bone = -1;
	};
	for (int s = 0; s < 2; s++) {
		const int side = s == 0 ? 1 : -1;
		const int arm = find(Body::PART_UPPER_ARM, side);
		const int forearm = find(Body::PART_FOREARM, side);
		const int thigh = find(Body::PART_THIGH, side);
		const int calf = find(Body::PART_CALF, side);
		int girdle = find(Body::PART_SHOULDER, side);
		girdle = girdle >= 0 ? girdle : chest;
		const int hand = find_end(Body::PART_FOREARM, side);
		const int foot = find_end(Body::PART_CALF, side);
		if (arm < 0 || forearm < 0 || thigh < 0 || calf < 0 || hand < 0 || foot < 0) {
			return "The muscles need bones for both arms and legs, hands and feet.";
		}
		hands[s] = hand;
		feet[s] = foot;
		Limb limbs[FOOT + 1];
		const auto set_limb = [&](int p_limb, const Vector3 &p_from, const Vector3 &p_to, int p_bone) {
			Limb &limb = limbs[p_limb];
			limb.from = p_from;
			limb.to = p_to;
			limb.bone = p_bone;
			const Vector3 axis = (p_to - p_from).normalized();
			limb.front = off_axis(Vector3(0, 0, 1), axis);
			limb.aside = axis.cross(limb.front);
			// Outward. For an arm that is held out, upward.
			if (limb.aside.dot(Vector3(side, p_limb == ARM || p_limb == FOREARM ? 1.0f : 0.0f, 0)) < 0.0f) {
				limb.aside = -limb.aside;
			}
			limb.front_end = limb.front;
			limb.aside_end = limb.aside;
		};
		set_limb(TRUNK, bones[hips].rest, bones[neck].rest, chest);
		set_limb(ARM, bones[arm].rest, bones[forearm].rest, arm);
		set_limb(FOREARM, bones[forearm].rest, bones[hand].rest, forearm);
		set_limb(THIGH, bones[thigh].rest, bones[calf].rest, thigh);
		set_limb(CALF, bones[calf].rest, bones[foot].rest, calf);
		// The palm, and the fingers.
		fingers[s].clear();
		Vector3 middle;
		int thumb = -1;
		for (uint32_t i = hand + 1; i < bones.size(); i++) {
			bool on_hand = false;
			for (int up = bones[i].parent; up >= 0 && !on_hand; up = bones[up].parent) {
				on_hand = up == hand;
			}
			if (!on_hand) {
				continue;
			}
			if (bones[i].name.to_lower().contains("thumb")) {
				thumb = thumb < 0 ? int(i) : thumb;
				continue;
			}
			bool last = true;
			for (uint32_t j = i + 1; j < bones.size(); j++) {
				last = last && bones[j].parent != int(i);
			}
			if (last) {
				fingers[s].push_back(i);
				middle += bones[i].rest;
			}
		}
		{
			Limb &limb = limbs[FOREARM];
			const Vector3 axis = (limb.to - limb.from).normalized();
			const Vector3 to_thumb = thumb >= 0 && !fingers[s].is_empty() ? bones[thumb].rest - bones[hand].rest : Vector3(0, 0, 1);
			limb.aside_end = off_axis(to_thumb, axis);
			limb.front_end = axis.cross(limb.aside_end) * float(side);
		}
		const auto direction = [&](const Limb &p_limb, float p_along, float p_angle) {
			const Vector3 axis = (p_limb.to - p_limb.from).normalized();
			const float end = Math::smoothstep(0.0f, 1.0f, CLAMP(p_along, 0.0f, 1.0f));
			const Vector3 front = off_axis(p_limb.front.lerp(p_limb.front_end, end), axis);
			Vector3 aside = axis.cross(front);
			aside = aside.dot(p_limb.aside.lerp(p_limb.aside_end, end)) < 0.0f ? -aside : aside;
			const float angle = Math::deg_to_rad(p_angle);
			return front * Math::cos(angle) + aside * Math::sin(angle);
		};
		// How far the skin is from the middle of a limb.
		const auto skin_radius = [&](int p_limb, float p_along, const Vector3 &p_out) {
			const Limb &limb = limbs[p_limb];
			const Vector3 axis = (limb.to - limb.from).normalized();
			const Vector3 start = limb.from + (limb.to - limb.from) * p_along;
			for (float wide = 0.02f; wide < 0.2f; wide *= 1.5f) {
				float sum = 0.0f;
				float count = 0.0f;
				for (const Body::Skin &skin : thin) {
					const Vector3 away = skin.at - start;
					if (Math::abs(away.dot(axis)) > wide * unit) {
						continue;
					}
					const Vector3 across = away - axis * away.dot(axis);
					const float distance = across.length();
					if (across.dot(p_out) < distance * Math::cos(wide * 12.0f) || distance < 1e-5f * unit || distance > 0.3f * unit) {
						continue;
					}
					float weight = 0.0f;
					for (int i = 0; i < 8; i++) {
						const Body::Bone &bone = bones[skin.bones[i]];
						const bool on_arm = bone.part == Body::PART_UPPER_ARM || bone.part == Body::PART_FOREARM || (bone.part == Body::PART_FIRM && bone.parent >= 0 && bones[bone.parent].part == Body::PART_FOREARM);
						const bool on_leg = bone.part == Body::PART_THIGH || bone.part == Body::PART_CALF;
						bool belongs = bone.side == side || bone.side == 0;
						if (p_limb == TRUNK) {
							belongs = !on_arm && !on_leg;
						} else if (p_limb == ARM || p_limb == FOREARM) {
							belongs = belongs && !on_leg && (on_arm || p_along < 0.15f);
						} else {
							belongs = belongs && !on_arm;
						}
						weight += belongs ? skin.weights[i] : 0.0f;
					}
					if (weight > 0.5f) {
						sum += distance;
						count += 1.0f;
					}
				}
				if (count >= 2.0f) {
					return sum / count;
				}
			}
			return 0.05f * unit;
		};
		// Half the thickness of a limb. Its bone doesn't always run through the middle.
		const auto round_radius = [&](const Place &p_place) {
			float sum = 0.0f;
			for (int i = 0; i < 8; i++) {
				sum += skin_radius(p_place.limb, p_place.along, direction(limbs[p_place.limb], p_place.along, i * 45.0f));
			}
			return sum / 8.0f;
		};
		const auto bone_of = [&](int p_limb, float p_height) {
			switch (p_limb) {
				case GIRDLE:
					return girdle;
				case ARM:
					return arm;
				case FOREARM:
					return forearm;
				case HAND:
					return hand;
				case THIGH:
					return thigh;
				case CALF:
					return calf;
				case FOOT:
					return foot;
				default: {
					// The highest bone of the spine below this place.
					int best = hips;
					for (uint32_t i = 0; i < bones.size(); i++) {
						if (bones[i].side == 0 && bones[i].part >= Body::PART_NECK && bones[i].part <= Body::PART_HIPS && bones[i].rest.y < p_height && bones[i].rest.y > bones[best].rest.y) {
							best = i;
						}
					}
					return best;
				}
			}
		};

		for (int k = 0; k < KINDS; k++) {
			const Kind &kind = KIND[k];
			Strand strand;
			Vector3 at[5];
			Vector3 out[5];
			float radius[5];
			for (int i = 0; i < kind.count; i++) {
				const Place &place = kind.places[i];
				const Limb &limb = limbs[place.limb];
				out[i] = direction(limb, place.along, place.angle);
				radius[i] = skin_radius(place.limb, place.along, out[i]);
				const Vector3 middle_of_limb = limb.from + (limb.to - limb.from) * place.along;
				at[i] = middle_of_limb + out[i] * radius[i];
				Anchor anchor;
				anchor.at = middle_of_limb + out[i] * radius[i] * place.depth;
				anchor.limb = place.holds < 0 ? int(THIGH) : place.holds;
				anchor.bone = place.holds < 0 ? thigh : bone_of(place.holds, anchor.at.y);
				anchor.bone_to = place.holds < 0 ? calf : anchor.bone;
				strand.anchors.push_back(anchor);
				strand.rest_length += i > 0 ? float(anchor.at.distance_to(strand.anchors[i - 1].at)) : 0.0f;
			}
			// A smooth curve along the skin, and of it the part where the belly lies.
			constexpr int STEPS = 64;
			Vector3 curve[STEPS + 1];
			Vector3 curve_out[STEPS + 1];
			float curve_along[STEPS + 1] = {};
			for (int i = 0; i <= STEPS; i++) {
				const float t = float(i) / STEPS * (kind.count - 1);
				const int a = MIN(int(t), kind.count - 2);
				const int before = MAX(a - 1, 0);
				const int after = MIN(a + 2, kind.count - 1);
				curve[i] = at[a].cubic_interpolate(at[a + 1], at[before], at[after], t - a);
				curve_out[i] = out[a].lerp(out[a + 1], t - a).normalized();
				curve_along[i] = i > 0 ? curve_along[i - 1] + float(curve[i].distance_to(curve[i - 1])) : 0.0f;
			}
			for (int i = 0; i < SAMPLES; i++) {
				const float share = Math::lerp(kind.from, kind.to, float(i) / (SAMPLES - 1)) * curve_along[STEPS];
				int a = 0;
				while (a < STEPS - 1 && curve_along[a + 1] < share) {
					a++;
				}
				const float f = (share - curve_along[a]) / MAX(curve_along[a + 1] - curve_along[a], 1e-9f);
				strand.samples[i].at = curve[a].lerp(curve[a + 1], f);
				strand.samples[i].out = curve_out[a].lerp(curve_out[a + 1], f).normalized();
				strand.samples[i].along = float(i) / (SAMPLES - 1);
			}
			const bool on_trunk = kind.wide < 0.1f;
			const float size = on_trunk ? unit : (round_radius(kind.places[1]) + round_radius(kind.places[MIN(2, kind.count - 1)])) * 0.5f;
			strand.round = on_trunk ? 0.06f * unit : size;
			strand.middle = strand.samples[SAMPLES / 2].at;
			strand.reach = 0.0f;
			for (const Sample &sample : strand.samples) {
				strand.reach = MAX(strand.reach, float(sample.at.distance_to(strand.middle)));
			}
			strand.wide = kind.wide * size;
			strand.thick = kind.thick * size;
			if (p_fat) {
				// Under fat, little of it shows.
				const int limb = kind.places[1].limb;
				const int part = limb == ARM ? Body::PART_UPPER_ARM : (limb == FOREARM ? Body::PART_FOREARM : (limb == THIGH ? Body::PART_THIGH : (limb == CALF ? Body::PART_CALF : Body::PART_BELLY)));
				strand.thick *= 1.0f - 0.7f * p_fat[part];
			}
			strand.force = kind.force;
			strand.fiber = kind.fiber;
			strands.push_back(strand);
			Muscle muscle;
			muscle.name = String(kind.name) + (side > 0 ? "_left" : "_right");
			muscle.kind = k;
			muscle.side = side;
			muscles.push_back(muscle);
		}

		// Shares of the body's mass, after Winter, "Biomechanics and Motor Control of Human Movement".
		const auto add_mass = [&](int p_bone, const Vector3 &p_at, float p_share, int p_limb) {
			Mass mass;
			mass.bone = p_bone;
			mass.at = p_at;
			mass.kilograms = p_share;
			mass.limb = p_limb;
			mass.side = side;
			masses.push_back(mass);
		};
		const auto between = [&](int p_limb, float p_along) { return limbs[p_limb].from.lerp(limbs[p_limb].to, p_along); };
		add_mass(arm, between(ARM, 0.44f), 0.028f, ARM);
		add_mass(forearm, between(FOREARM, 0.43f), 0.016f, FOREARM);
		add_mass(hand, between(FOREARM, 1.0f) + (limbs[FOREARM].to - limbs[FOREARM].from).normalized() * 0.07f * unit, 0.006f, HAND);
		add_mass(thigh, between(THIGH, 0.43f), 0.1f, THIGH);
		add_mass(calf, between(CALF, 0.43f), 0.0465f, CALF);
		foot_soles[s] = bones[foot].rest + Vector3(0, 0, 0.06f * unit);
		foot_soles[s].y = MIN(foot_soles[s].y, 0.0f);
		add_mass(foot, bones[foot].rest + Vector3(0, -0.03f, 0.05f) * unit, 0.0145f, FOOT);
		joints.push_back({ arm, ARM, side, -1, bones[arm].rest });
		joints.push_back({ forearm, FOREARM, side, BICEPS, bones[forearm].rest });
		joints.push_back({ thigh, THIGH, side, -1, bones[thigh].rest });
		joints.push_back({ calf, CALF, side, QUADRICEPS_MIDDLE, bones[calf].rest });
		joints.push_back({ foot, FOOT, side, SOLEUS, bones[foot].rest });
	}
	Mass trunk;
	trunk.bone = hips;
	trunk.at = bones[hips].rest;
	trunk.kilograms = 0.142f;
	trunk.limb = -1; // Below the joint of the spine.
	masses.push_back(trunk);
	trunk.bone = chest;
	trunk.at = bones[hips].rest.lerp(bones[neck].rest, 0.72f);
	trunk.kilograms = 0.355f;
	trunk.limb = TRUNK;
	masses.push_back(trunk);
	trunk.bone = neck;
	trunk.at = bones[neck].rest + Vector3(0, 0.1f * unit, 0);
	trunk.kilograms = 0.081f;
	masses.push_back(trunk);
	int spine = find(Body::PART_BELLY, 0);
	spine = spine >= 0 ? spine : chest;
	joints.push_back({ spine, TRUNK, 0, -1, bones[spine].rest });
	weight = 0.0f;
	for (const Body::Point &point : p_body.points) {
		weight += point.mass;
	}
	weight = CLAMP(weight * scale * scale * scale, 20.0f, 400.0f);
	return String();
}

bool MathdotFleshMuscles::is_known(const String &p_name) {
	for (const Kind &kind : KIND) {
		if (p_name == kind.name) {
			return true;
		}
	}
	return false;
}

LocalVector<Vector3> MathdotFleshMuscles::get_way(uint32_t p_muscle) const {
	LocalVector<Vector3> way;
	for (const Sample &sample : strands[p_muscle].samples) {
		way.push_back(sample.at);
	}
	return way;
}

bool MathdotFleshMuscles::_nearest(const Strand &p_strand, const Vector3 &p_at, Sample &r_sample) const {
	float best = Math::pow(p_strand.wide * 1.2f + 0.05f * unit, 2.0f);
	if (p_at.distance_squared_to(p_strand.middle) > Math::pow(p_strand.reach + Math::sqrt(best), 2.0f)) {
		return false;
	}
	bool found = false;
	for (int i = 0; i + 1 < SAMPLES; i++) {
		const Sample &a = p_strand.samples[i];
		const Sample &b = p_strand.samples[i + 1];
		const Vector3 way = b.at - a.at;
		const float t = CLAMP(float((p_at - a.at).dot(way) / MAX(way.length_squared(), 1e-12)), 0.0f, 1.0f);
		const Vector3 at = a.at + way * t;
		const float apart = at.distance_squared_to(p_at);
		if (apart < best) {
			best = apart;
			found = true;
			r_sample.at = at;
			r_sample.out = a.out.lerp(b.out, t).normalized();
			r_sample.along = Math::lerp(a.along, b.along, t);
		}
	}
	return found;
}

// How much the skin rises here for each whole that the muscle thickens by.
float MathdotFleshMuscles::_get_height(const Strand &p_strand, const Vector3 &p_at, const Vector3 &p_normal, Vector3 *r_move, float *r_share) const {
	Sample close;
	if (!_nearest(p_strand, p_at, close)) {
		return 0.0f;
	}
	// The move itself doesn't depend on the normal, so that skin and clothes above it move as one.
	const Vector3 up = close.out;
	const Vector3 away = p_at - close.at;
	const float deep = away.dot(up);
	if (deep > 0.05f * unit) {
		return 0.0f;
	}
	float facing = 1.0f - Math::smoothstep(0.6f * p_strand.round, 1.1f * p_strand.round, -deep); // Not the other side of the limb.
	if (p_normal != Vector3()) {
		const float along_up = p_normal.dot(up);
		// The back of cloth looks inward, and so does the skin of the arm beside the chest. Cloth lies closer.
		facing *= along_up >= 0.0f ? 1.0f : 1.0f - Math::smoothstep(0.008f * unit, 0.02f * unit, deep);
	}
	if (facing <= 0.0f) {
		return 0.0f;
	}
	const float aside = (away - up * deep).length();
	const float s = close.along;
	const float taper = Math::pow(MAX(Math::sin(s * float(Math::PI)), 0.0f), 0.55f);
	const float q = aside / MAX(p_strand.wide * Math::lerp(0.45f, 1.0f, taper), 1e-9f);
	if (q >= 1.0f || taper <= 0.0f) {
		return 0.0f;
	}
	const float profile = Math::pow(1.0f - q * q, 0.9f) * taper * facing;
	// What the middle gains, the ends lose. The belly gathers a little closer to the trunk than half the way (measured at the shin).
	const float gather = 1.35f * Math::exp(-Math::pow((s - 0.45f) / 0.3f, 2.0f)) - 0.35f;
	const float height = p_strand.thick * profile * gather;
	if (r_move) {
		const int i = CLAMP(int(s * (SAMPLES - 1)), 0, SAMPLES - 2);
		const Vector3 along = (p_strand.samples[i + 1].at - p_strand.samples[i].at).normalized();
		const float length = p_strand.samples[0].at.distance_to(p_strand.samples[SAMPLES - 1].at);
		// It also slides toward its middle below the skin, which goes along by a part.
		const float slide = -0.12f * length * profile * Math::sin((s - 0.45f) * float(Math::TAU)) * (s > 0.45f ? 1.0f : 0.6f);
		*r_move = up * height + off_axis(along, up) * slide;
	}
	if (r_share) {
		*r_share = profile;
	}
	return height;
}

void MathdotFleshMuscles::give(const Vector3 &p_at, const Vector3 &p_normal, LocalVector<Influence> &r_influences) const {
	r_influences.clear();
	for (uint32_t m = 0; m < strands.size(); m++) {
		Influence one;
		one.muscle = m;
		one.height = _get_height(strands[m], p_at, p_normal, &one.move, &one.share);
		if (one.share <= 0.01f) {
			continue;
		}
		if (p_normal != Vector3()) {
			const float step = 0.002f * unit;
			const Vector3 x = p_normal.get_any_perpendicular().normalized();
			const Vector3 y = p_normal.cross(x);
			for (const Vector3 &way : { x, y }) {
				one.slope += way * ((_get_height(strands[m], p_at + way * step, p_normal, nullptr, nullptr) - _get_height(strands[m], p_at - way * step, p_normal, nullptr, nullptr)) / (2.0f * step));
			}
		}
		r_influences.push_back(one);
	}
	struct Stronger {
		bool operator()(const Influence &p_a, const Influence &p_b) const { return p_a.move.length_squared() > p_b.move.length_squared(); }
	};
	r_influences.sort_custom<Stronger>();
	if (r_influences.size() > MAX_INFLUENCES) {
		r_influences.resize(MAX_INFLUENCES);
	}
}

// The tension that each muscle needs, so that all of them together carry and move the body like this.
// First the turning force at each joint (inverse dynamics), then the smallest sum of squared tensions that gives it.
void MathdotFleshMuscles::_find_effort(const LocalVector<Transform3D> &p_moves, float p_time, const Settings &p_settings, float *r_tension) {
	const Vector3 up(0, GRAVITY, 0);
	struct Force {
		Vector3 at;
		Vector3 push; // What moves it: mass times acceleration, without gravity.
		int limb;
		int side;
	};
	LocalVector<Force> forces;
	const float blend = 1.0f - Math::exp(-p_time / SMOOTH);
	Vector3 whole;
	Vector3 center;
	float sum = 0.0f;
	for (Mass &mass : masses) {
		const Vector3 at = p_moves[mass.bone].xform(mass.at);
		const Vector3 speed = known_frames > 0 ? (at - mass.last) / p_time : Vector3();
		const Vector3 change = known_frames > 1 ? (speed - mass.last_speed) / p_time : Vector3();
		mass.change += (change.limit_length(150.0f) - mass.change) * blend;
		mass.last = at;
		mass.last_speed = speed;
		float kilograms = mass.kilograms * weight;
		if (mass.limb == HAND) {
			kilograms += p_settings.load[mass.side > 0 ? 0 : 1];
		}
		const Vector3 push = (mass.change + up) * kilograms;
		forces.push_back({ at, push, mass.limb, mass.side });
		whole += push;
		center += at * kilograms;
		sum += kilograms;
	}
	known_frames++;
	center /= MAX(sum, 1e-6f);
	// The ground pushes at the feet. The lower one stands, or both, and the one closer to the middle of the body carries more.
	Vector3 soles[2];
	for (int s = 0; s < 2; s++) {
		soles[s] = p_moves[feet[s]].xform(foot_soles[s]);
	}
	const float lowest = MIN(soles[0].y, soles[1].y);
	Vector3 apart = soles[1] - soles[0];
	apart.y = 0.0f;
	const float second = apart.length_squared() > 1e-4f ? CLAMP(float((center - soles[0]).dot(apart) / apart.length_squared()), 0.0f, 1.0f) : 0.5f;
	float stands[2] = { 1.0f - second, second };
	for (int s = 0; s < 2; s++) {
		stands[s] = (stands[s] + 0.02f) * Math::exp(-(soles[s].y - lowest) / 0.02f);
	}
	const float both = MAX(stands[0] + stands[1], 1e-6f);

	const auto hangs_on = [](int p_limb, int p_side, const Joint &p_joint) {
		if (p_joint.limb == TRUNK) {
			return p_limb == TRUNK || (p_limb >= ARM && p_limb <= HAND);
		}
		const int last = p_joint.limb <= HAND ? int(HAND) : int(FOOT);
		return p_side == p_joint.side && p_limb >= p_joint.limb && p_limb <= last;
	};
	// All joints of a limb at once, because many muscles cross two of them.
	constexpr int MAX_ROWS = 5; // Three for a hip or shoulder, one for each hinge.
	uint32_t first = 0;
	while (first < joints.size()) {
		float pulls[MAX_MUSCLES][MAX_ROWS] = {}; // How each muscle turns each joint at full tension.
		float turns[MAX_ROWS] = {}; // What is needed.
		float slack[MAX_ROWS] = {}; // What no muscle can do is left to the bones.
		int rows = 0;
		uint32_t next = first;
		while (next < joints.size() && joints[next].side == joints[first].side && (joints[next].limb <= HAND) == (joints[first].limb <= HAND)) {
			const Joint &joint = joints[next++];
			const Vector3 at = p_moves[joint.bone].xform(joint.at);
			Vector3 turn;
			for (const Force &force : forces) {
				if (hangs_on(force.limb, force.side, joint)) {
					turn += (force.at - at).cross(force.push);
				}
			}
			if (joint.limb >= THIGH) {
				const int s = joint.side > 0 ? 0 : 1;
				turn -= (soles[s] - at).cross(whole * (stands[s] / both));
			}
			Vector3 pull_turns[MAX_MUSCLES];
			Vector3 hinge;
			for (uint32_t m = 0; m < strands.size(); m++) {
				if (joint.side != 0 && muscles[m].side != joint.side) {
					continue;
				}
				const Strand &strand = strands[m];
				for (uint32_t i = 0; i + 1 < strand.anchors.size(); i++) {
					const Anchor &a = strand.anchors[i];
					const Anchor &b = strand.anchors[i + 1];
					bool crosses;
					if (joint.limb == TRUNK) {
						const int kind = muscles[m].kind;
						crosses = i == 0 && (kind == ERECTOR || kind == ABDOMINALS || kind == OBLIQUES);
					} else {
						crosses = !hangs_on(a.limb, joint.side, joint) && hangs_on(b.limb, joint.side, joint);
					}
					if (!crosses) {
						continue;
					}
					const Vector3 from = _get_place(p_moves, a);
					const Vector3 to = _get_place(p_moves, b);
					const Vector3 pull = (from - to).normalized() * strand.force * p_settings.strength * get_reach(muscles[m].length);
					pull_turns[m] = (to - at).cross(pull);
					if (muscles[m].kind == joint.hinge) {
						hinge = pull_turns[m].normalized();
					}
					break;
				}
			}
			// The bones of a hinge carry everything that would bend it sideways.
			const int count = joint.hinge >= 0 ? 1 : 3;
			if (rows + count > MAX_ROWS) {
				break;
			}
			float size = 0.0f;
			for (int row = 0; row < count; row++) {
				Vector3 axis = hinge;
				if (count == 3) {
					axis = Vector3();
					axis[row] = 1.0f;
				}
				turns[rows + row] = turn.dot(axis);
				for (uint32_t m = 0; m < strands.size(); m++) {
					pulls[m][rows + row] = pull_turns[m].dot(axis);
					size += pulls[m][rows + row] * pulls[m][rows + row];
				}
			}
			for (int row = 0; row < count; row++) {
				slack[rows + row] = size * 0.03f + 1e-6f;
			}
			rows += count;
		}
		first = MAX(next, first + 1);

		// Each tension is what the muscle does for the turns, weighted alike for all muscles, but never below zero: muscles can't push.
		bool works[MAX_MUSCLES];
		float tension[MAX_MUSCLES] = {};
		for (bool &one : works) {
			one = true;
		}
		for (int round = 0; round < 12; round++) {
			float table[MAX_ROWS][MAX_ROWS + 1] = {};
			for (int a = 0; a < rows; a++) {
				for (int b = 0; b < rows; b++) {
					for (uint32_t m = 0; m < strands.size(); m++) {
						table[a][b] += works[m] ? pulls[m][a] * pulls[m][b] : 0.0f;
					}
				}
				table[a][a] += slack[a];
				table[a][rows] = turns[a];
			}
			float way[MAX_ROWS] = {};
			for (int a = 0; a < rows; a++) { // Symmetric and positive, so no swapping of rows.
				for (int b = a + 1; b < rows; b++) {
					const float share = table[b][a] / table[a][a];
					for (int c = a; c <= rows; c++) {
						table[b][c] -= table[a][c] * share;
					}
				}
			}
			for (int a = rows - 1; a >= 0; a--) {
				way[a] = table[a][rows];
				for (int b = a + 1; b < rows; b++) {
					way[a] -= table[a][b] * way[b];
				}
				way[a] /= table[a][a];
			}
			bool same = true;
			for (uint32_t m = 0; m < strands.size(); m++) {
				float sum_of = 0.0f;
				for (int a = 0; a < rows; a++) {
					sum_of += pulls[m][a] * way[a];
				}
				same = same && works[m] == (sum_of >= 0.0f);
				works[m] = sum_of >= 0.0f;
				tension[m] = CLAMP(sum_of, 0.0f, 1.0f);
			}
			if (same) {
				break;
			}
		}
		for (uint32_t m = 0; m < strands.size(); m++) {
			r_tension[m] = MAX(r_tension[m], tension[m]);
		}
	}

	// Those that hold the shoulder blade, and those of the fingers.
	for (int s = 0; s < 2; s++) {
		const int side = s == 0 ? 1 : -1;
		const auto of = [&](int p_kind) -> float & { return r_tension[_find_kind(p_kind, side)]; };
		// Heads of one muscle, and muscles that do the same, tense together.
		const auto together = [&](std::initializer_list<int> p_kinds) {
			float most = 0.0f;
			for (const int kind : p_kinds) {
				most = MAX(most, of(kind));
			}
			for (const int kind : p_kinds) {
				of(kind) = MAX(of(kind), most * 0.75f);
			}
		};
		together({ BICEPS, BRACHIALIS });
		together({ TRICEPS_LONG, TRICEPS_SIDE });
		together({ QUADRICEPS_OUTER, QUADRICEPS_INNER });
		together({ HAMSTRING_OUTER, HAMSTRING_INNER });
		together({ CALF_INNER, CALF_OUTER });
		of(QUADRICEPS_MIDDLE) = MAX(of(QUADRICEPS_MIDDLE), of(QUADRICEPS_OUTER) * 0.6f);
		of(BRACHIORADIALIS) = MAX(of(BRACHIORADIALIS), of(BRACHIALIS) * 0.6f);
		float hanging = 0.0f;
		for (const Force &force : forces) {
			hanging += force.side == side && force.limb >= ARM && force.limb <= HAND ? MAX(float(force.push.y), 0.0f) : 0.0f;
		}
		of(TRAPEZIUS_UPPER) = MIN(MAX(of(DELTOID_SIDE) * 0.6f, (hanging - 40.0f) / (KIND[TRAPEZIUS_UPPER].force * p_settings.strength)), 1.0f);
		of(TRAPEZIUS_MIDDLE) = MAX(of(DELTOID_BACK), of(INFRASPINATUS)) * 0.8f;
		of(TRAPEZIUS_LOWER) = MAX(of(DELTOID_SIDE) * 0.5f, of(LATISSIMUS) * 0.6f);
		float curl = 0.0f;
		for (const int finger : fingers[s]) {
			curl += p_moves[hands[s]].basis.get_rotation_quaternion().angle_to(p_moves[finger].basis.get_rotation_quaternion());
		}
		curl = fingers[s].is_empty() ? 0.0f : CLAMP(curl / fingers[s].size() / 2.6f - 0.15f, 0.0f, 1.0f);
		const float grip = MIN(curl * 0.3f + p_settings.load[s] / (40.0f * p_settings.strength), 1.0f);
		of(FOREARM_FLEXORS) = MAX(of(FOREARM_FLEXORS), grip);
		of(FOREARM_EXTENSORS) = MAX(of(FOREARM_EXTENSORS), grip * 0.6f);
	}
}

void MathdotFleshMuscles::update(const LocalVector<Transform3D> &p_moves, float p_time, const Settings &p_settings, bool p_restart) {
	if (p_restart) {
		known_frames = 0;
		for (Mass &mass : masses) {
			mass.change = Vector3();
		}
	}
	time += p_time;
	float needed[MAX_MUSCLES] = {};
	if (p_settings.automatic > 0.0f) {
		_find_effort(p_moves, MAX(p_time, 1e-4f), p_settings, needed);
	}
	for (uint32_t m = 0; m < muscles.size(); m++) {
		Muscle &muscle = muscles[m];
		const Strand &strand = strands[m];
		float length = 0.0f;
		for (uint32_t i = 1; i < strand.anchors.size(); i++) {
			length += _get_place(p_moves, strand.anchors[i]).distance_to(_get_place(p_moves, strand.anchors[i - 1]));
		}
		// Tendons hardly stretch, so the fibers do all of it.
		muscle.length = CLAMP(1.0f + (length / MAX(strand.rest_length * scale, 1e-6f) - 1.0f) / strand.fiber, 0.5f, 1.6f);
		const float goal = CLAMP(muscle.own >= 0.0f ? muscle.own : MAX(needed[m] * p_settings.automatic, p_settings.effort), 0.0f, 1.0f);
		muscle.tension = p_restart ? goal : Math::lerp(goal, muscle.tension, Math::exp(-p_time / (goal > muscle.tension ? RISE : FALL)));
		// A muscle near its limit trembles, 8 to 12 times a second.
		const float strain = MAX(muscle.tension - 0.7f, 0.0f) / 0.3f;
		const float tremble = strain * 0.025f * (Math::sin(float(Math::fmod(time * 8.7 + m * 0.37, 1.0)) * float(Math::TAU)) + Math::sin(float(Math::fmod(time * 11.3 + m * 0.61, 1.0)) * float(Math::TAU)));
		float shape = (Math::pow(muscle.length, -THICKEN) - 1.0f) * Math::lerp(0.6f, 1.0f, muscle.tension);
		// Stretched muscles get thinner, but those around them fill a part of the gap. An exaggerated bulge shouldn't also hollow them out.
		shape *= shape < 0.0f ? STRETCHED * MIN(p_settings.amount, 1.0f) : p_settings.amount;
		muscle.thicker = shape + muscle.tension * SWELL * (1.0f + tremble * 4.0f) * p_settings.amount;
	}
	// Nobody swings an arm with one muscle alone. The others of a limb tense along, so that it doesn't flap.
	const auto group_of = [](const Muscle &p_muscle) {
		const int limb = p_muscle.kind <= DELTOID_BACK ? 0 : (p_muscle.kind < GLUTEUS_LARGE ? 1 : 2);
		return limb * 2 + (p_muscle.side > 0 ? 1 : 0);
	};
	float most[6] = {};
	for (const Muscle &muscle : muscles) {
		most[group_of(muscle)] = MAX(most[group_of(muscle)], muscle.tension);
	}
	for (Muscle &muscle : muscles) {
		muscle.firm = MAX(muscle.tension, most[group_of(muscle)] * 0.5f);
	}
}
