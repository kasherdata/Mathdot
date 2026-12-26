/**************************************************************************/
/*  test_fork_smooth_normals.cpp                                          */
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

#include "tests/test_macros.h"

TEST_FORCE_LINK(test_fork_smooth_normals)

#include "core/math/random_pcg.h"
#include "scene/resources/surface_tool.h"

namespace TestForkSmoothNormals {

TEST_CASE("[Fork][SurfaceTool] The normals of a sphere are exact, however uneven its triangles are") {
	RandomPCG random(1);
	const int rings = 12;
	const int sides = 20;
	LocalVector<Vector3> points;
	points.push_back(Vector3(0, 1, 0));
	for (int i = 1; i < rings; i++) {
		for (int j = 0; j < sides; j++) {
			const double down = Math::PI * (i + 0.6 * random.randf() - 0.3) / rings;
			const double around = Math::TAU * (j + 0.6 * random.randf() - 0.3) / sides;
			points.push_back(Vector3(Math::sin(down) * Math::cos(around), Math::cos(down), Math::sin(down) * Math::sin(around)));
		}
	}
	points.push_back(Vector3(0, -1, 0));
	Ref<SurfaceTool> tool;
	tool.instantiate();
	tool->begin(Mesh::PRIMITIVE_TRIANGLES);
	const auto add = [&](int p_a, int p_b, int p_c) {
		for (int point : { p_a, p_b, p_c }) {
			tool->add_vertex(points[point]);
		}
	};
	for (int j = 0; j < sides; j++) {
		const int next = (j + 1) % sides;
		add(0, 1 + j, 1 + next);
		for (int i = 0; i < rings - 2; i++) {
			const int a = 1 + i * sides + j;
			const int b = 1 + i * sides + next;
			add(a, a + sides, b);
			add(b, a + sides, b + sides);
		}
		const int last = 1 + (rings - 2) * sides;
		add(last + j, points.size() - 1, last + next);
	}
	tool->generate_normals();
	const Array arrays = tool->commit_to_arrays();
	const PackedVector3Array vertices = arrays[Mesh::ARRAY_VERTEX];
	const PackedVector3Array normals = arrays[Mesh::ARRAY_NORMAL];
	const real_t side = SIGN(normals[0].dot(vertices[0]));
	double worst = 0.0;
	for (int i = 0; i < vertices.size(); i++) {
		worst = MAX(worst, (double)(normals[i] * side).angle_to(vertices[i]));
	}
	CHECK(worst < Math::deg_to_rad(0.05));
}

TEST_CASE("[Fork][SurfaceTool] The normals of a cube point to its corners, however its sides are split") {
	for (const double size : { 0.001, 1.0, 1000.0 }) {
		Ref<SurfaceTool> tool;
		tool.instantiate();
		tool->begin(Mesh::PRIMITIVE_TRIANGLES);
		for (int axis = 0; axis < 3; axis++) {
			for (int side = -1; side <= 1; side += 2) {
				Vector3 corners[4];
				for (int i = 0; i < 4; i++) {
					corners[i][axis] = side;
					corners[i][(axis + 1) % 3] = (i == 1 || i == 2) ? side : -side;
					corners[i][(axis + 2) % 3] = i >= 2 ? 1 : -1;
				}
				// One of the sides is split the other way.
				const int split = axis == 0 && side == 1 ? 1 : 0;
				for (int i : { 0, 1, 2, 0, 2, 3 }) {
					tool->add_vertex(corners[(i + split) % 4] * size * 0.5);
				}
			}
		}
		// A triangle without an area.
		for (int i = 0; i < 3; i++) {
			tool->add_vertex(Vector3(size, size, i == 0 ? size : -size) * 0.5);
		}
		tool->generate_normals();
		const Array arrays = tool->commit_to_arrays();
		const PackedVector3Array vertices = arrays[Mesh::ARRAY_VERTEX];
		const PackedVector3Array normals = arrays[Mesh::ARRAY_NORMAL];
		for (int i = 0; i < vertices.size(); i++) {
			CHECK(Math::abs(normals[i].dot(vertices[i].normalized())) == doctest::Approx(1.0).epsilon(0.0001));
		}
	}
}

TEST_CASE("[Fork][SurfaceTool] Surfaces with eight bones per vertex can be made") {
	Ref<SurfaceTool> tool;
	tool.instantiate();
	tool->set_skin_weight_count(SurfaceTool::SKIN_8_WEIGHTS);
	tool->begin(Mesh::PRIMITIVE_TRIANGLES);
	CHECK(tool->get_skin_weight_count() == SurfaceTool::SKIN_8_WEIGHTS);
	for (int i = 0; i < 3; i++) {
		tool->set_bones(Vector<int>({ 0, 1, 2, 3, 4, 5, 6, 7 }));
		tool->set_weights(Vector<float>({ 0.3, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1 }));
		tool->add_vertex(Vector3(i == 1, i == 2, 0));
	}
	const Array arrays = tool->commit_to_arrays();
	CHECK(PackedInt32Array(arrays[Mesh::ARRAY_BONES]).size() == 24);
	CHECK(PackedFloat32Array(arrays[Mesh::ARRAY_WEIGHTS]).size() == 24);

	tool->clear();
	CHECK(tool->get_skin_weight_count() == SurfaceTool::SKIN_4_WEIGHTS);
}

} // namespace TestForkSmoothNormals
