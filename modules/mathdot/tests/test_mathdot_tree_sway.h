/**************************************************************************/
/*  test_mathdot_tree_sway.h                                              */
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

#include "../mathdot_tree_sway.h"

#include "tests/test_macros.h"

namespace TestMathdotTreeSway {

struct Tree {
	PackedInt32Array parents = { -1, 0, 1, 1, 3, 2 };
	PackedVector3Array starts = { Vector3(), Vector3(0, 2, 0), Vector3(0.1, 4, 0), Vector3(0.05, 3, 0), Vector3(1, 3.6, 0.2), Vector3(0.1, 5, 0.3) };
	PackedVector3Array ends = { Vector3(0, 2, 0), Vector3(0.1, 4, 0), Vector3(0.1, 5, 0.3), Vector3(1, 3.6, 0.2), Vector3(1.6, 4.4, 0.1), Vector3(-0.5, 5.6, 0.4) };
	PackedFloat32Array radii = { 0.15, 0.12, 0.08, 0.05, 0.03, 0.03 };
	PackedFloat32Array leaves = { 0, 0, 0.2, 0.05, 0.3, 0.3 };

	Ref<MathdotTreeSway> make(int p_modes = 12) const {
		Ref<MathdotTreeSway> sway;
		sway.instantiate();
		sway->set_modes(p_modes);
		CHECK(sway->build(parents, starts, ends, radii, leaves) == OK);
		return sway;
	}
};

TEST_CASE("[Mathdot][TreeSway] Without wind the tree stands still, and it comes to rest again") {
	const Tree tree;
	Ref<MathdotTreeSway> sway = tree.make();
	sway->advance({ Vector3() }, 1.0);
	for (const Variant &moved : sway->get_branch_transforms()) {
		CHECK(Transform3D(moved).is_equal_approx(Transform3D()));
	}
	sway->advance({ Vector3(10, 0, 3) }, 0.7);
	CHECK_FALSE(Transform3D(sway->get_branch_transforms()[5]).is_equal_approx(Transform3D()));
	for (int i = 0; i < 6000; i++) {
		sway->advance({ Vector3() }, 0.02);
	}
	for (const Variant &moved : sway->get_branch_transforms()) {
		CHECK(Transform3D(moved).is_equal_approx(Transform3D()));
	}
}

TEST_CASE("[Mathdot][TreeSway] Branches keep their length and stay together in a storm") {
	const Tree tree;
	Ref<MathdotTreeSway> sway = tree.make();
	for (int i = 0; i < 200; i++) {
		sway->advance({ Vector3(40 * Math::sin(i * 0.1), 5, 30 * Math::cos(i * 0.23)) }, 1.0 / 60.0);
		const TypedArray<Transform3D> moved = sway->get_branch_transforms();
		for (int j = 0; j < tree.parents.size(); j++) {
			const Transform3D own = moved[j];
			CHECK(own.xform(tree.starts[j]).distance_to(own.xform(tree.ends[j])) == doctest::Approx(tree.starts[j].distance_to(tree.ends[j])).epsilon(1e-4));
			// Those that grow from the end of another one.
			const int parent = tree.parents[j];
			if (parent >= 0 && tree.starts[j] == tree.ends[parent]) {
				CHECK(own.xform(tree.starts[j]).distance_to(Transform3D(moved[parent]).xform(tree.starts[j])) < 1e-4);
			}
		}
	}
}

TEST_CASE("[Mathdot][TreeSway] A steady wind gives the same motion at any frame rate") {
	const Tree tree;
	Ref<MathdotTreeSway> slow = tree.make(4);
	Ref<MathdotTreeSway> fast = tree.make(4);
	slow->advance({ Vector3(8, 0, -4) }, 0.8);
	for (int i = 0; i < 400; i++) {
		fast->advance({ Vector3(8, 0, -4) }, 0.002);
	}
	const TypedArray<Transform3D> a = slow->get_branch_transforms();
	const TypedArray<Transform3D> b = fast->get_branch_transforms();
	for (int j = 0; j < a.size(); j++) {
		CHECK(Transform3D(a[j]).xform(tree.ends[j]).distance_to(Transform3D(b[j]).xform(tree.ends[j])) < 1e-4);
	}
}

TEST_CASE("[Mathdot][TreeSway] Follows the frequency and the bend it is given") {
	const Tree tree;
	// With few and with all vibrations: the rest makes up for those left out.
	for (const int modes : { 1, 3, 100 }) {
		Ref<MathdotTreeSway> sway = tree.make(modes);
		const PackedFloat32Array frequencies = sway->get_frequencies();
		CHECK(frequencies.size() == MIN(modes, 12));
		CHECK(frequencies[0] == doctest::Approx(0.4));
		for (int i = 1; i < frequencies.size(); i++) {
			CHECK(frequencies[i] >= frequencies[i - 1]);
		}

		// The softest branch turns by 0.005 for each unit of wind, for the worst direction.
		real_t largest = 0;
		for (int i = 0; i < 2000; i++) {
			const real_t up = 1 - (i + 0.5) / 1000;
			const real_t around = i * 2.399963;
			const Vector3 wind = Vector3(Math::cos(around) * Math::sqrt(1 - up * up), up, Math::sin(around) * Math::sqrt(1 - up * up)) * 4;
			sway->reset();
			sway->advance({ wind }, 1000);
			const TypedArray<Transform3D> moved = sway->get_branch_transforms();
			for (int j = 0; j < 3; j++) { // The trunk: each grows from the end of the one before.
				const Quaternion before = j == 0 ? Quaternion() : Transform3D(moved[j - 1]).basis.get_quaternion();
				largest = MAX(largest, before.angle_to(Transform3D(moved[j]).basis.get_quaternion()));
			}
			const Quaternion before = Transform3D(moved[3]).basis.get_quaternion();
			largest = MAX(largest, before.angle_to(Transform3D(moved[4]).basis.get_quaternion()));
			const Quaternion twig = Transform3D(moved[2]).basis.get_quaternion();
			largest = MAX(largest, twig.angle_to(Transform3D(moved[5]).basis.get_quaternion()));
		}
		CHECK(largest == doctest::Approx(0.02).epsilon(0.01));
	}
}

TEST_CASE("[Mathdot][TreeSway] A steady wind bends the tree fully, however few vibrations are followed") {
	const Tree tree;
	Ref<MathdotTreeSway> few = tree.make(1);
	Ref<MathdotTreeSway> all = tree.make(100);
	for (const Vector3 &wind : { Vector3(9, 0, 0), Vector3(2, 3, -8) }) {
		few->advance({ wind }, 1000);
		all->advance({ wind }, 1000);
		const TypedArray<Transform3D> a = few->get_branch_transforms();
		const TypedArray<Transform3D> b = all->get_branch_transforms();
		for (int j = 0; j < a.size(); j++) {
			const Vector3 end = Transform3D(b[j]).xform(tree.ends[j]);
			CHECK(end.distance_to(tree.ends[j]) > 0.001); // The thick foot of the trunk moves the least.
			CHECK(Transform3D(a[j]).xform(tree.ends[j]).distance_to(end) < 1e-4);
		}
	}
}

TEST_CASE("[Mathdot][TreeSway] Many trees move on their own, and the texture holds all of them") {
	const Tree tree;
	Ref<MathdotTreeSway> many = tree.make();
	many->set_tree_count(3);
	const PackedVector3Array winds = { Vector3(5, 0, 0), Vector3(), Vector3(0, 1, 9) };
	many->advance(winds, 0.4);
	for (int i = 0; i < 3; i++) {
		Ref<MathdotTreeSway> one = tree.make();
		one->advance({ winds[i] }, 0.4);
		CHECK(many->get_branch_transforms(i) == one->get_branch_transforms());
	}

	const PackedFloat32Array data = many->make_vertex_data({ Vector3(0.15, 1, 0), Vector3(1.6, 4.4, 0.1), Vector3(-0.2, 5.3, 0.35) });
	CHECK(data[0] == 0);
	CHECK(data[1] == doctest::Approx(0.5));
	CHECK(data[2] == 4);
	CHECK(data[3] == doctest::Approx(1));
	CHECK(data[4] == 5);
}

TEST_CASE("[Mathdot][TreeSway] Refuses trees that make no sense") {
	const Tree tree;
	Ref<MathdotTreeSway> sway = tree.make();
	ERR_PRINT_OFF;
	CHECK(sway->build({ 0 }, { Vector3() }, { Vector3(0, 1, 0) }, { 0.1 }, {}) == ERR_INVALID_PARAMETER);
	CHECK(sway->build({ -1 }, { Vector3() }, { Vector3() }, { 0.1 }, {}) == ERR_INVALID_PARAMETER);
	CHECK(sway->build({ -1 }, { Vector3() }, { Vector3(0, 1, 0) }, { 0.0 }, {}) == ERR_INVALID_PARAMETER);
	CHECK(sway->build({ -1 }, { Vector3() }, { Vector3(0, 1, 0) }, { 0.1 }, { -1 }) == ERR_INVALID_PARAMETER);
	CHECK(sway->build({}, {}, {}, {}, {}) == ERR_INVALID_PARAMETER);
	sway->advance({ Vector3(1, 0, 0) }, -1);
	sway->advance({ Vector3(NAN, 0, 0) }, 0.1);
	sway->advance({ Vector3(), Vector3() }, 0.1);
	ERR_PRINT_ON;
	CHECK(sway->get_branch_count() == 6); // The last good tree is still there.
	CHECK(Transform3D(sway->get_branch_transforms()[5]).is_equal_approx(Transform3D()));

	// One branch, straight up, with wind from above: nothing to push.
	CHECK(sway->build({ -1 }, { Vector3() }, { Vector3(0, 1, 0) }, { 0.1 }, {}) == OK);
	sway->advance({ Vector3(0, -30, 0) }, 0.1);
	CHECK(Transform3D(sway->get_branch_transforms()[0]).is_equal_approx(Transform3D()));
}

} // namespace TestMathdotTreeSway
