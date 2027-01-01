/**************************************************************************/
/*  test_mathdot_flesh.h                                                  */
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

#include "../mathdot_flesh_3d.h"
#include "../mathdot_flesh_body.h"
#include "../mathdot_flesh_muscles.h"

#include "tests/test_macros.h"

namespace TestMathdotFlesh {

// A round limb of 60 cm along Y with two bones, open at both ends like a sleeve.
static MathdotFleshBody make_limb(String &r_wrong, float p_scale = 1.0f, float p_cell = 0.02f) {
	MathdotFleshBody body;
	const char *names[3] = { "LeftUpperLeg", "LeftLowerLeg", "LeftFoot" };
	for (int i = 0; i < 3; i++) {
		MathdotFleshBody::Bone bone;
		bone.name = names[i];
		bone.parent = i - 1;
		bone.rest = Vector3(0, 0.6f - 0.3f * i, 0) * p_scale;
		body.bones.push_back(bone);
	}
	body.name_parts(Dictionary());
	LocalVector<MathdotFleshBody::Skin> skin;
	LocalVector<uint32_t> triangles;
	for (int row = 0; row <= 20; row++) {
		for (int i = 0; i < 24; i++) {
			MathdotFleshBody::Skin one;
			const float angle = Math::TAU * i / 24;
			one.at = Vector3(Math::cos(angle) * 0.07f, row * 0.03f, Math::sin(angle) * 0.07f) * p_scale;
			one.bones[0] = row < 10 ? 1 : 0;
			one.weights[0] = 1.0f;
			skin.push_back(one);
			if (row < 20) {
				const uint32_t a = row * 24 + i;
				const uint32_t b = row * 24 + (i + 1) % 24;
				for (const uint32_t v : { a, a + 24, b, b, a + 24, b + 24 }) {
					triangles.push_back(v);
				}
			}
		}
	}
	// Lids.
	for (int end = 0; end < 2; end++) {
		for (int i = 1; i < 23; i++) {
			for (const uint32_t v : { 0, i, i + 1 }) {
				triangles.push_back(end * 20 * 24 + v);
			}
		}
	}
	r_wrong = body.build(skin, triangles, p_cell * p_scale);
	return body;
}

TEST_CASE("[MathdotFlesh] Knows the bones of the usual skeletons") {
	const struct {
		const char *name;
		MathdotFleshBody::Part part;
		int side;
	} known[] = {
		{ "LeftUpperArm", MathdotFleshBody::PART_UPPER_ARM, 1 },
		{ "upperarm_r", MathdotFleshBody::PART_UPPER_ARM, -1 },
		{ "mixamorig:LeftArm", MathdotFleshBody::PART_UPPER_ARM, 1 },
		{ "mixamorig:LeftForeArm", MathdotFleshBody::PART_FOREARM, 1 },
		{ "lowerarm_twist_01_l", MathdotFleshBody::PART_FOREARM, 1 },
		{ "forearm.R", MathdotFleshBody::PART_FOREARM, -1 },
		{ "mixamorig:RightUpLeg", MathdotFleshBody::PART_THIGH, -1 },
		{ "mixamorig:RightLeg", MathdotFleshBody::PART_CALF, -1 },
		{ "LeftLowerLeg", MathdotFleshBody::PART_CALF, 1 },
		{ "thigh_l", MathdotFleshBody::PART_THIGH, 1 },
		{ "Hips", MathdotFleshBody::PART_HIPS, 0 },
		{ "pelvis", MathdotFleshBody::PART_HIPS, 0 },
		{ "Spine", MathdotFleshBody::PART_BELLY, 0 },
		{ "UpperChest", MathdotFleshBody::PART_CHEST, 0 },
		{ "Chest", MathdotFleshBody::PART_RIBS, 0 },
		{ "LeftShoulder", MathdotFleshBody::PART_SHOULDER, 1 },
		{ "clavicle_l", MathdotFleshBody::PART_SHOULDER, 1 },
		{ "Head", MathdotFleshBody::PART_HEAD, 0 },
		{ "neck_01", MathdotFleshBody::PART_NECK, 0 },
		{ "LeftHand", MathdotFleshBody::PART_FIRM, 1 },
		{ "index_01_r", MathdotFleshBody::PART_FIRM, -1 },
		{ "RightLittleDistal", MathdotFleshBody::PART_FIRM, -1 },
		{ "ball_l", MathdotFleshBody::PART_FIRM, 1 },
		{ "LeftToes", MathdotFleshBody::PART_FIRM, 1 },
	};
	for (const auto &one : known) {
		int side = 0;
		CHECK_MESSAGE(MathdotFleshBody::part_of(one.name, side) == one.part, one.name);
		CHECK_MESSAGE(side == one.side, one.name);
	}
}

TEST_CASE("[MathdotFlesh] A limb is filled, and weighs what it should") {
	String wrong;
	const MathdotFleshBody body = make_limb(wrong);
	REQUIRE(wrong.is_empty());
	double mass = 0.0;
	double hold = 0.0;
	int held = 0;
	for (const MathdotFleshBody::Point &point : body.points) {
		mass += point.mass;
		hold += point.hold;
		held += point.hold > 0.0f;
		CHECK(point.mass > 0.0f);
		CHECK(point.weights.weights[0] + point.weights.weights[1] + point.weights.weights[2] + point.weights.weights[3] == doctest::Approx(1.0));
	}
	// 9.2 liters.
	CHECK(mass == doctest::Approx(1000.0 * Math::PI * 0.07 * 0.07 * 0.6).epsilon(0.12));
	CHECK(hold > 0.0);
	CHECK(held < int(body.points.size()));
	for (const MathdotFleshBody::Cell &cell : body.cells) {
		CHECK(body.points[cell.points[7]].at.is_equal_approx(body.points[cell.points[0]].at + Vector3(0.02, 0.02, 0.02)));
	}
}

TEST_CASE("[MathdotFlesh] A chest is softer where it stands out over the ribs, and tied to the breastbone") {
	// An oval trunk as tall as a person, with and without two round bulges in front.
	MathdotFleshBody bodies[2];
	for (int which = 0; which < 2; which++) {
		MathdotFleshBody &body = bodies[which];
		const char *names[4] = { "Hips", "Spine", "Chest", "UpperChest" };
		const float heights[4] = { 0.9f, 1.0f, 1.1f, 1.2f };
		for (int i = 0; i < 4; i++) {
			MathdotFleshBody::Bone bone;
			bone.name = names[i];
			bone.parent = i - 1;
			bone.rest = Vector3(0, heights[i], 0);
			body.bones.push_back(bone);
		}
		body.name_parts(Dictionary());
		LocalVector<MathdotFleshBody::Skin> skin;
		LocalVector<uint32_t> triangles;
		for (int row = 0; row <= 85; row++) {
			for (int i = 0; i < 72; i++) {
				MathdotFleshBody::Skin one;
				const float angle = Math::TAU * i / 72;
				const float y = row * 0.02f;
				one.at = Vector3(Math::cos(angle) * 0.15f, y, Math::sin(angle) * 0.09f);
				if (which == 1 && one.at.z > 0.0f) {
					const float away = Vector2(Math::abs(one.at.x) - 0.075f, y - 1.28f).length();
					one.at.z += 0.07f * Math::smoothstep(0.08f, 0.02f, away);
				}
				one.bones[0] = y < 0.95f ? 0 : y < 1.05f ? 1
						: y < 1.15f						 ? 2
														 : 3;
				one.weights[0] = 1.0f;
				skin.push_back(one);
				if (row < 85) {
					const uint32_t a = row * 72 + i;
					const uint32_t b = row * 72 + (i + 1) % 72;
					for (const uint32_t v : { a, a + 72, b, b, a + 72, b + 72 }) {
						triangles.push_back(v);
					}
				}
			}
		}
		for (int end = 0; end < 2; end++) {
			for (int i = 1; i < 71; i++) {
				for (const uint32_t v : { 0, i, i + 1 }) {
					triangles.push_back(end * 85 * 72 + v);
				}
			}
		}
		REQUIRE(body.build(skin, triangles, 0.02f).is_empty());
	}
	// The least stiffness in front of the ribs, for each full cell, and how firmly the breastbone holds the front.
	float least[2] = { 1e10f, 1e10f };
	float middle = 0.0f;
	float aside = 0.0f;
	for (int which = 0; which < 2; which++) {
		const MathdotFleshBody &body = bodies[which];
		for (const MathdotFleshBody::Cell &cell : body.cells) {
			const float stiffness = cell.stiffness[MathdotFleshBody::PART_CHEST];
			if (cell.full > 0.4f && stiffness > 0.0f && Math::abs(body.points[cell.points[0]].at.y - 1.27f) < 0.02f && body.points[cell.points[0]].at.z > 0.06f) {
				least[which] = MIN(least[which], stiffness / cell.full);
			}
		}
	}
	for (const MathdotFleshBody::Point &point : bodies[1].points) {
		if (Math::abs(point.at.y - 1.28f) < 0.03f && point.at.z > 0.05f) {
			float &most = Math::abs(point.at.x) < 0.02f ? middle : aside;
			if (Math::abs(point.at.x) < 0.02f || Math::abs(Math::abs(point.at.x) - 0.075f) < 0.02f) {
				most = MAX(most, point.at.z > 0.1f || Math::abs(point.at.x) < 0.02f ? point.hold : 0.0f);
			}
		}
	}
	CHECK(least[1] < least[0] * 0.5f);
	CHECK(middle > 0.0f);
	CHECK(aside < middle * 0.1f);
}

TEST_CASE("[MathdotFlesh] The skin follows the cage without edges") {
	String wrong;
	const MathdotFleshBody body = make_limb(wrong);
	REQUIRE(wrong.is_empty());
	LocalVector<MathdotFleshBody::Follow> follow;
	for (int i = 0; i < 50; i++) {
		const Vector3 at = Vector3(Math::cos(i * 0.7f) * 0.07f, 0.05f + i * 0.01f, Math::sin(i * 0.7f) * 0.07f);
		body.follow(at, follow);
		REQUIRE(follow.size() > 0);
		float sum = 0.0f;
		Vector3 slope;
		for (const MathdotFleshBody::Follow &one : follow) {
			CHECK(one.share >= 0.0f);
			sum += one.share;
			slope += one.slope;
		}
		// If all points of the cage move alike, so does the skin, and it doesn't tilt.
		CHECK(sum == doctest::Approx(1.0));
		CHECK(slope.length() < 1e-2f);
	}
	// Far from the body, nothing moves.
	body.follow(Vector3(0.5, 0.3, 0.5), follow);
	CHECK(follow.is_empty());
}

TEST_CASE("[MathdotFlesh] Sorting changes the order and nothing else") {
	String wrong;
	const MathdotFleshBody before = make_limb(wrong);
	MathdotFleshBody after = make_limb(wrong);
	REQUIRE(wrong.is_empty());
	after.sort(2e4f); // Low enough for some points to count as still.
	REQUIRE(after.points.size() == before.points.size());
	REQUIRE(after.cells.size() == before.cells.size());
	CHECK(after.moving_points > 0);
	CHECK(after.moving_points < after.points.size());
	CHECK(after.moving_cells <= after.cells.size());
	for (uint32_t c = 0; c < after.cells.size(); c++) {
		const MathdotFleshBody::Cell &cell = after.cells[c];
		CHECK(after.points[cell.points[7]].at.is_equal_approx(after.points[cell.points[0]].at + Vector3(0.02, 0.02, 0.02)));
		bool moves = false;
		for (const uint32_t point : cell.points) {
			moves = moves || point < after.moving_points;
		}
		CHECK(moves == (c < after.moving_cells));
	}
	LocalVector<MathdotFleshBody::Follow> a;
	LocalVector<MathdotFleshBody::Follow> b;
	for (int i = 0; i < 20; i++) {
		const Vector3 at = Vector3(Math::cos(i * 0.7f) * 0.07f, 0.05f + i * 0.025f, Math::sin(i * 0.7f) * 0.07f);
		before.follow(at, a);
		after.follow(at, b);
		REQUIRE(a.size() == b.size());
		for (uint32_t k = 0; k < a.size(); k++) {
			CHECK(before.points[a[k].point].at.is_equal_approx(after.points[b[k].point].at));
			CHECK(a[k].share == doctest::Approx(b[k].share));
		}
	}
}

TEST_CASE("[MathdotFlesh] A model in centimeters gets the same cage") {
	String wrong;
	const MathdotFleshBody little = make_limb(wrong);
	REQUIRE(wrong.is_empty());
	const MathdotFleshBody big = make_limb(wrong, 100.0f);
	REQUIRE(wrong.is_empty());
	CHECK(Math::abs(int(little.cells.size()) - int(big.cells.size())) < int(little.cells.size()) / 20);
}

TEST_CASE("[SceneTree][MathdotFlesh] Finer skin has no gaps and the same shape") {
	// A strip whose first half can move.
	PackedVector3Array at;
	PackedInt32Array bones;
	PackedFloat32Array weights;
	PackedInt32Array index;
	LocalVector<LocalVector<bool>> moves;
	moves.resize(1);
	for (int i = 0; i < 9; i++) {
		for (int side = 0; side < 2; side++) {
			at.push_back(Vector3(i * 0.013f + side * 0.004f, side * 0.017f, 0));
			bones.append_array({ i, i + 1, 0, 0 });
			weights.append_array({ 0.75f, 0.25f, 0, 0 });
			moves[0].push_back(i < 5);
		}
		if (i > 0) {
			index.append_array({ i * 2 - 2, i * 2, i * 2 - 1, i * 2, i * 2 + 1, i * 2 - 1 });
		}
	}
	Array arrays;
	arrays.resize(Mesh::ARRAY_MAX);
	arrays[Mesh::ARRAY_VERTEX] = at;
	arrays[Mesh::ARRAY_BONES] = bones;
	arrays[Mesh::ARRAY_WEIGHTS] = weights;
	arrays[Mesh::ARRAY_INDEX] = index;
	Ref<ArrayMesh> mesh;
	mesh.instantiate();
	mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays);
	CHECK(MathdotFlesh3D::refine_mesh(mesh, moves, 0.1f).is_null());
	const Ref<ArrayMesh> fine = MathdotFlesh3D::refine_mesh(mesh, moves, 0.005f);
	REQUIRE(fine.is_valid());
	arrays = fine->surface_get_arrays(0);
	at = arrays[Mesh::ARRAY_VERTEX];
	index = arrays[Mesh::ARRAY_INDEX];
	weights = arrays[Mesh::ARRAY_WEIGHTS];
	CHECK(index.size() > 16 * 3 * 4);
	float area = 0.0f;
	HashMap<Vector2i, int> edges; // How many triangles share each one.
	for (int i = 0; i < index.size(); i += 3) {
		const Vector3 cross = (at[index[i + 1]] - at[index[i]]).cross(at[index[i + 2]] - at[index[i]]);
		CHECK(cross.z > 0.0f); // None is turned around.
		area += cross.z * 0.5f;
		for (int k = 0; k < 3; k++) {
			const int a = index[i + k];
			const int b = index[i + (k + 1) % 3];
			edges[Vector2i(MIN(a, b), MAX(a, b))]++;
			if (at[a].x < 0.045f && at[b].x < 0.045f) {
				CHECK(at[a].distance_to(at[b]) <= 0.00501f);
			}
		}
	}
	CHECK(area == doctest::Approx(8 * 0.013 * 0.017));
	for (const KeyValue<Vector2i, int> &edge : edges) {
		// Only the border has a triangle on one side alone.
		const Vector3 middle = (at[edge.key.x] + at[edge.key.y]) * 0.5f;
		const float along = middle.x - middle.y * (0.004f / 0.017f);
		const bool border = middle.y < 1e-5f || middle.y > 0.017f - 1e-5f || along < 1e-5f || along > 0.104f - 1e-5f;
		CHECK(edge.value == (border ? 1 : 2));
	}
	for (int i = 0; i < weights.size(); i += 4) {
		CHECK(weights[i] + weights[i + 1] + weights[i + 2] + weights[i + 3] == doctest::Approx(1.0).epsilon(0.001));
	}
}

// A whole figure with arms hanging down, tubes for limbs, 1.7 m high. p_turn turns all of it.
static MathdotFleshBody make_figure(LocalVector<MathdotFleshBody::Skin> &r_skin, float p_scale = 1.0f, const Basis &p_turn = Basis()) {
	MathdotFleshBody body;
	const struct {
		const char *name;
		int parent;
		Vector3 at;
		float radius; // Of the tube from here to its first child, or 0.
	} bones[] = {
		{ "Hips", -1, Vector3(0, 0.95, 0), 0.13 }, // 0
		{ "Spine", 0, Vector3(0, 1.05, 0), 0.12 },
		{ "Chest", 1, Vector3(0, 1.17, 0), 0.13 },
		{ "UpperChest", 2, Vector3(0, 1.28, 0), 0.13 },
		{ "Neck", 3, Vector3(0, 1.45, 0), 0.055 },
		{ "Head", 4, Vector3(0, 1.55, 0), 0 }, // 5
		{ "LeftShoulder", 3, Vector3(0.04, 1.40, 0), 0 },
		{ "LeftUpperArm", 6, Vector3(0.18, 1.40, 0), 0.05 },
		{ "LeftLowerArm", 7, Vector3(0.18, 1.12, 0), 0.04 },
		{ "LeftHand", 8, Vector3(0.18, 0.87, 0), 0 },
		{ "RightShoulder", 3, Vector3(-0.04, 1.40, 0), 0 }, // 10
		{ "RightUpperArm", 10, Vector3(-0.18, 1.40, 0), 0.05 },
		{ "RightLowerArm", 11, Vector3(-0.18, 1.12, 0), 0.04 },
		{ "RightHand", 12, Vector3(-0.18, 0.87, 0), 0 },
		{ "LeftUpperLeg", 0, Vector3(0.09, 0.90, 0), 0.085 }, // 14
		{ "LeftLowerLeg", 14, Vector3(0.09, 0.49, 0), 0.055 },
		{ "LeftFoot", 15, Vector3(0.09, 0.08, 0), 0 },
		{ "LeftToes", 16, Vector3(0.09, 0.02, 0.13), 0 },
		{ "RightUpperLeg", 0, Vector3(-0.09, 0.90, 0), 0.085 }, // 18
		{ "RightLowerLeg", 18, Vector3(-0.09, 0.49, 0), 0.055 },
		{ "RightFoot", 19, Vector3(-0.09, 0.08, 0), 0 },
		{ "RightToes", 20, Vector3(-0.09, 0.02, 0.13), 0 },
	};
	LocalVector<uint32_t> triangles;
	for (uint32_t b = 0; b < std_size(bones); b++) {
		MathdotFleshBody::Bone bone;
		bone.name = bones[b].name;
		bone.parent = bones[b].parent;
		bone.rest = p_turn.xform(bones[b].at) * p_scale;
		body.bones.push_back(bone);
		if (bones[b].radius == 0.0f) {
			continue;
		}
		const Vector3 from = bones[b].at;
		const Vector3 to = bones[b + 1].at;
		const uint32_t first = r_skin.size();
		for (int row = 0; row <= 12; row++) {
			for (int i = 0; i < 24; i++) {
				const float angle = Math::TAU * i / 24;
				MathdotFleshBody::Skin one;
				one.at = p_turn.xform(from.lerp(to, row / 12.0f) + Vector3(Math::cos(angle), 0, Math::sin(angle)) * bones[b].radius) * p_scale;
				one.bones[0] = b;
				one.weights[0] = 1.0f;
				r_skin.push_back(one);
				if (row < 12) {
					const uint32_t a = first + row * 24 + i;
					const uint32_t c = first + row * 24 + (i + 1) % 24;
					for (const uint32_t v : { a, a + 24, c, c, a + 24, c + 24 }) {
						triangles.push_back(v);
					}
				}
			}
		}
		for (int end = 0; end < 2; end++) {
			for (uint32_t i = 1; i < 23; i++) {
				for (const uint32_t v : { 0u, i, i + 1 }) {
					triangles.push_back(first + end * 12 * 24 + v);
				}
			}
		}
	}
	body.name_parts(Dictionary());
	const Basis front = body.find_front();
	for (MathdotFleshBody::Bone &bone : body.bones) {
		bone.rest = front.xform(bone.rest);
	}
	for (MathdotFleshBody::Skin &one : r_skin) {
		one.at = front.xform(one.at);
	}
	CHECK(body.build(r_skin, triangles, 0.05f * p_scale).is_empty());
	return body;
}

// Both elbows bent forward by an angle, in meters.
static LocalVector<Transform3D> bend_elbows(const MathdotFleshBody &p_body, float p_angle, float p_scale = 1.0f) {
	LocalVector<Transform3D> moves;
	for (uint32_t i = 0; i < p_body.bones.size(); i++) {
		Transform3D move;
		const int low = i == 8 || i == 9 ? 8 : (i == 12 || i == 13 ? 12 : -1);
		if (low >= 0) {
			const Vector3 at = p_body.bones[low].rest;
			move = Transform3D(Basis(), at) * Transform3D(Basis(Vector3(1, 0, 0), -p_angle), Vector3()) * Transform3D(Basis(), -at);
		}
		moves.push_back(Transform3D(Basis::from_scale(Vector3(1, 1, 1) * p_scale), Vector3()) * move);
	}
	return moves;
}

static MathdotFleshMuscles::Muscle get_muscle(const MathdotFleshMuscles &p_muscles, const String &p_name) {
	for (const MathdotFleshMuscles::Muscle &muscle : p_muscles.muscles) {
		if (muscle.name == p_name) {
			return muscle;
		}
	}
	FAIL("This muscle is missing.");
	return MathdotFleshMuscles::Muscle();
}

TEST_CASE("[MathdotFlesh] Muscles tense by what the body holds, and get thicker") {
	for (const float scale : { 1.0f, 100.0f }) {
		LocalVector<MathdotFleshBody::Skin> skin;
		const MathdotFleshBody body = make_figure(skin, scale);
		MathdotFleshMuscles muscles;
		CHECK(muscles.build(body, skin, 1.0f / scale).is_empty());
		CHECK(muscles.muscles.size() == 64);
		const auto hold = [&](float p_angle, const MathdotFleshMuscles::Settings &p_settings) {
			for (int i = 0; i < 60; i++) {
				muscles.update(bend_elbows(body, p_angle, 1.0f / scale), 1.0f / 60.0f, p_settings, i == 0);
			}
		};
		MathdotFleshMuscles::Settings settings;
		hold(0.0f, settings);
		CHECK(get_muscle(muscles, "biceps_left").tension < 0.1f);
		CHECK(Math::abs(get_muscle(muscles, "biceps_left").thicker) < 0.03f);
		settings.load[0] = 10.0f;
		hold(Math::PI * 0.5f, settings);
		const MathdotFleshMuscles::Muscle loaded = get_muscle(muscles, "biceps_left");
		const MathdotFleshMuscles::Muscle empty = get_muscle(muscles, "biceps_right");
		// 10 kg at 25 to 32 cm is about half of what an average man can hold.
		CHECK(loaded.tension > 0.35f);
		CHECK(loaded.tension < 0.95f);
		CHECK(empty.tension < 0.25f);
		CHECK(get_muscle(muscles, "triceps_side_left").tension < 0.05f);
		CHECK(loaded.length < 0.8f);
		CHECK(loaded.thicker > 0.25f);
		CHECK(loaded.thicker > empty.thicker + 0.05f);
		CHECK(get_muscle(muscles, "triceps_side_left").thicker < 0.0f);
		// A stronger person needs less.
		settings.strength = 2.0f;
		hold(Math::PI * 0.5f, settings);
		CHECK(get_muscle(muscles, "biceps_left").tension < loaded.tension * 0.7f);
		// What the game sets counts more.
		for (MathdotFleshMuscles::Muscle &muscle : muscles.muscles) {
			muscle.own = muscle.name == "triceps_side_left" ? 1.0f : -1.0f;
		}
		hold(0.0f, MathdotFleshMuscles::Settings());
		CHECK(get_muscle(muscles, "triceps_side_left").tension > 0.99f);
		CHECK(get_muscle(muscles, "triceps_side_right").tension < 0.1f);
	}
	CHECK(MathdotFleshMuscles::is_known("biceps"));
	CHECK_FALSE(MathdotFleshMuscles::is_known("biceps_left"));
}

TEST_CASE("[MathdotFlesh] A tense biceps lifts the skin in front of it, and nothing behind") {
	LocalVector<MathdotFleshBody::Skin> skin;
	const MathdotFleshBody body = make_figure(skin);
	MathdotFleshMuscles muscles;
	CHECK(muscles.build(body, skin, 1.0f).is_empty());
	const auto lift = [&](const Vector3 &p_at, const Vector3 &p_normal) {
		LocalVector<MathdotFleshMuscles::Influence> influences;
		muscles.give(p_at, p_normal, influences);
		Vector3 move;
		for (const MathdotFleshMuscles::Influence &one : influences) {
			if (muscles.muscles[one.muscle].name == "biceps_left") {
				move += one.move;
			}
		}
		return move;
	};
	const Vector3 middle = lift(Vector3(0.18, 1.265, 0.05), Vector3(0, 0, 1));
	CHECK(middle.z > 0.015f);
	CHECK(middle.z < 0.045f);
	CHECK(lift(Vector3(0.18, 1.265, -0.05), Vector3(0, 0, -1)).length() < 1e-4f);
	CHECK(lift(Vector3(-0.18, 1.265, 0.05), Vector3(0, 0, 1)).length() < 1e-4f); // The other arm.
	// What the middle gains, the lower end loses.
	CHECK(lift(Vector3(0.18, 1.17, 0.05), Vector3(0, 0, 1)).z < 0.001f);
	// The back of a shirt goes along with the skin below it.
	CHECK(lift(Vector3(0.18, 1.265, 0.051), Vector3(0, 0, -1)).distance_to(middle) < 0.001f);
}

// Two arms and two legs out of finely drawn tubes. Ridges are a share of the radius.
static float guess_build(float p_ridges, float p_thicker) {
	const char *names[] = { "Hips", "LeftUpperArm", "LeftLowerArm", "LeftHand", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperArm", "RightLowerArm", "RightHand", "RightUpperLeg", "RightLowerLeg", "RightFoot" };
	const Vector3 places[] = { Vector3(0, 0.95f, 0), Vector3(0.17f, 1.4f, 0), Vector3(0.42f, 1.4f, 0), Vector3(0.66f, 1.4f, 0), Vector3(0.1f, 0.9f, 0), Vector3(0.1f, 0.48f, 0), Vector3(0.1f, 0.08f, 0) };
	const float radii[] = { 0, 0.045f, 0.036f, 0, 0.08f, 0.05f, 0 };
	MathdotFleshBody body;
	for (int i = 0; i < 13; i++) {
		MathdotFleshBody::Bone bone;
		bone.name = names[i];
		bone.parent = i == 0 ? -1 : ((i - 1) % 3 == 0 ? 0 : i - 1);
		bone.rest = places[i > 6 ? i - 6 : i] * (i > 6 ? Vector3(-1, 1, 1) : Vector3(1, 1, 1));
		body.bones.push_back(bone);
	}
	body.name_parts(Dictionary());
	LocalVector<MathdotFleshBody::Skin> skin;
	for (const float y : { 0.0f, 1.7f }) { // Sole and crown.
		MathdotFleshBody::Skin one;
		one.at = Vector3(0, y, 0);
		one.weights[0] = 1.0f;
		skin.push_back(one);
	}
	for (int i = 1; i < 13; i++) {
		const float radius = radii[i > 6 ? i - 6 : i] * p_thicker;
		if (radius == 0.0f) {
			continue;
		}
		const Vector3 from = body.bones[i].rest;
		const Vector3 way = body.bones[i + 1].rest - from;
		const Vector3 aside = way.normalized().cross(Vector3(0, 0, 1));
		for (int row = 0; row <= 30; row++) {
			for (int k = 0; k < 48; k++) {
				const float angle = Math::TAU * k / 48;
				const float far_out = radius * (1.0f + p_ridges * Math::sin(angle * 5.0f));
				MathdotFleshBody::Skin one;
				one.at = from + way * (row / 30.0f) + aside * (Math::cos(angle) * far_out) + Vector3(0, 0, Math::sin(angle) * far_out);
				one.bones[0] = i;
				one.weights[0] = 1.0f;
				skin.push_back(one);
			}
		}
	}
	return body.guess_fat(skin);
}

TEST_CASE("[MathdotFlesh] Guesses the build from the shape of the limbs") {
	CHECK(guess_build(0.05f, 1.0f) == doctest::Approx(0.5f)); // 3.5 percent of relief.
	CHECK(guess_build(0.10f, 1.0f) < 0.01f);
	CHECK(guess_build(0.05f, 1.35f) > 0.99f);
	CHECK(guess_build(0.10f, 1.35f) < 0.01f); // Strong, not fat.
	// Without arms and legs, nothing is known.
	String wrong;
	CHECK(make_limb(wrong).guess_fat(LocalVector<MathdotFleshBody::Skin>()) == 0.5f);
}

TEST_CASE("[MathdotFlesh] The build can be set for the whole body and for each part") {
	MathdotFlesh3D *flesh = memnew(MathdotFlesh3D);
	CHECK(flesh->get_body_fat() == -1.0f);
	CHECK(flesh->get("body_fat_upper_arms") == Variant(-1.0f));
	flesh->set_body_fat(0.0f);
	flesh->set("body_fat_upper_arms", 1.0f);
	CHECK(flesh->get_body_fat() == 0.0f);
	CHECK(flesh->get_part_body_fat(MathdotFleshBody::PART_UPPER_ARM) == 1.0f);
	CHECK(flesh->get_part_body_fat(MathdotFleshBody::PART_THIGH) == -1.0f);
	flesh->set_body_fat(-0.3f); // Anything below 0 means: guess.
	CHECK(flesh->get_body_fat() == -1.0f);
	flesh->set_body_fat(7.0f);
	CHECK(flesh->get_body_fat() == 1.0f);
	memdelete(flesh);
}

TEST_CASE("[MathdotFlesh] Finds out which way a figure looks") {
	for (int quarter = 0; quarter < 4; quarter++) {
		LocalVector<MathdotFleshBody::Skin> skin;
		const MathdotFleshBody body = make_figure(skin, 1.0f, Basis(Vector3(0, 1, 0), quarter * Math::PI * 0.5f));
		CHECK((body.bones[17].rest - body.bones[16].rest).z > 0.12f);
		CHECK(body.bones[7].rest.x > 0.17f); // Its left is on the left.
	}
}

TEST_CASE("[MathdotFlesh] Says what is wrong instead of failing") {
	MathdotFleshBody body;
	CHECK(!body.build(LocalVector<MathdotFleshBody::Skin>(), LocalVector<uint32_t>(), 0.0f).is_empty());
	String wrong;
	make_limb(wrong, 1.0f, 0.0005f);
	CHECK(!wrong.is_empty());
}

} // namespace TestMathdotFlesh
