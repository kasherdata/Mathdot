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

TEST_CASE("[MathdotFlesh] Says what is wrong instead of failing") {
	MathdotFleshBody body;
	CHECK(!body.build(LocalVector<MathdotFleshBody::Skin>(), LocalVector<uint32_t>(), 0.0f).is_empty());
	String wrong;
	make_limb(wrong, 1.0f, 0.0005f);
	CHECK(!wrong.is_empty());
}

} // namespace TestMathdotFlesh
