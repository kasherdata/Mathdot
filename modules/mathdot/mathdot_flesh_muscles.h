/**************************************************************************/
/*  mathdot_flesh_muscles.h                                               */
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

#include "mathdot_flesh_body.h"

// The muscles of a figure: where they lie below the skin, how hard each one pulls in the pose and movement of the moment,
// and how much thicker that makes it. Needs no graphics card.
class MathdotFleshMuscles {
public:
	enum { MAX_MUSCLES = 64,
		MAX_INFLUENCES = 4 };

	// What one muscle does to one place of the skin.
	struct Influence {
		uint32_t muscle = 0;
		Vector3 move; // For each whole that the muscle thickens by.
		Vector3 slope; // How the height of the skin changes along it, for the normals.
		float share = 0.0f; // 1 in the middle of the muscle, 0 at its edge.
		float height = 0.0f; // The part of move that leads outward.
	};

	struct Muscle {
		String name; // Such as "biceps_left".
		int kind = 0;
		int side = 0;
		float tension = 0.0f; // 0 to 1, what it does now.
		float own = -1.0f; // Set from outside, or negative.
		float thicker = 0.0f; // How much thicker it is than at rest. 0.5 is half as thick again.
		float length = 1.0f; // Of its fibers, compared with rest.
		float firm = 0.0f; // Like tension, but with the others of its limb, which brace along.
	};

	struct Settings {
		float amount = 1.0f;
		float effort = 0.0f; // The least tension of all muscles.
		float load[2] = {}; // Kilograms in the left and the right hand.
		float strength = 1.0f; // 1 is an average grown man.
		float automatic = 1.0f;
	};

	LocalVector<Muscle> muscles;

	// An empty text, or what is missing.
	String build(const MathdotFleshBody &p_body, const LocalVector<MathdotFleshBody::Skin> &p_skin, float p_scale, const float *p_fat = nullptr); // How thick the fat is over each part: 0 to 1, where 0 is average.
	// The strongest influences on a place of the skin, and how the skin lies there. Without a normal, a place below the skin.
	void give(const Vector3 &p_at, const Vector3 &p_normal, LocalVector<Influence> &r_influences) const;
	// p_moves brings each bone from rest to where it is now, in meters, with Y up.
	void update(const LocalVector<Transform3D> &p_moves, float p_time, const Settings &p_settings, bool p_restart);

	static bool is_known(const String &p_name); // Without the side.
	// The way of a muscle's belly along the skin, at rest.
	LocalVector<Vector3> get_way(uint32_t p_muscle) const;

private:
	enum { SAMPLES = 24 };
	struct Sample {
		Vector3 at; // On the skin.
		Vector3 out;
		float along = 0.0f;
	};
	struct Anchor {
		Vector3 at; // At rest, in units of the skeleton.
		int bone = 0;
		int bone_to = 0; // Half of it follows this one. Usually the same.
		int limb = 0; // Counted from the trunk outward, for the joints in between.
	};
	struct Strand {
		Sample samples[SAMPLES];
		LocalVector<Anchor> anchors;
		Vector3 middle; // Of a ball with all samples in it.
		float reach = 0.0f;
		float round = 0.0f; // Radius of the limb.
		float wide = 0.0f;
		float thick = 0.0f;
		float rest_length = 0.0f;
		float force = 0.0f;
		float fiber = 0.0f; // Share of its length that can shorten.
	};
	LocalVector<Strand> strands; // One for each muscle.

	struct Mass {
		int bone = 0;
		Vector3 at; // At rest.
		float kilograms = 0.0f;
		int limb = 0;
		int side = 0;
		Vector3 last;
		Vector3 last_speed;
		Vector3 change; // Acceleration, smoothed.
	};
	LocalVector<Mass> masses;
	float unit = 1.0f; // In units of the skeleton, 1 for a person of 1.6 m.
	float scale = 1.0f;
	float weight = 0.0f; // Kilograms.
	Vector3 foot_soles[2];
	int feet[2] = { -1, -1 };
	int hands[2] = { -1, -1 };
	LocalVector<int> fingers[2]; // The last bones of them.
	struct Joint {
		int bone = -1;
		int limb = 0; // What hangs on it.
		int side = 0;
		int hinge = -1; // The kind of muscle that tells its axis, or -1 if it turns every way.
		Vector3 at; // At rest.
	};
	LocalVector<Joint> joints;
	int known_frames = 0;
	double time = 0.0;

	static Vector3 _get_place(const LocalVector<Transform3D> &p_moves, const Anchor &p_anchor);
	int _find_kind(int p_kind, int p_side) const;
	bool _nearest(const Strand &p_strand, const Vector3 &p_at, Sample &r_sample) const;
	float _get_height(const Strand &p_strand, const Vector3 &p_at, const Vector3 &p_normal, Vector3 *r_move, float *r_share) const;
	void _find_effort(const LocalVector<Transform3D> &p_moves, float p_time, const Settings &p_settings, float *r_tension);
};
