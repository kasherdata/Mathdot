/**************************************************************************/
/*  test_mathdot_animation_binding.h                                           */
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

#include "../mathdot_animation_binding.h"

#include "core/variant/array.h"
#include "scene/3d/node_3d.h"
#include "scene/resources/animation.h"
#include "tests/test_macros.h"

namespace TestMathdotAnimationBinding {

TEST_CASE("[MathdotAnimationBinding] Native vector NodePath components are never reinterpreted") {
	Node3D *outer = memnew(Node3D);
	Node3D *root = memnew(Node3D);
	Node3D *child = memnew(Node3D);
	Node3D *outside = memnew(Node3D);
	root->set_name("Root");
	child->set_name("Child");
	outside->set_name("Outside");
	outer->add_child(root);
	root->add_child(child);
	outer->add_child(outside);

	Ref<Animation> animation;
	animation.instantiate();
	const int index = animation->add_track(Animation::TYPE_POSITION_3D);
	animation->position_track_insert_key(index, 0.0, Vector3());
	Vector<StringName> raw;
	raw.push_back(StringName("Child/../../Outside"));
	animation->track_set_path(index, NodePath(raw, false));
	Dictionary result = MathdotAnimationBinding::inspect(animation.ptr(), root);
	CHECK(bool(result["ok"]));
	const Array records = result["records"];
	CHECK(records.size() == 1);
	if (records.size() == 1) {
		const Dictionary record = records[0];
		CHECK(String(record["detail"]) == "noncanonical_path");
		CHECK(bool(record["path_omitted"]));
		CHECK(String(record["path"]).is_empty());
	}

	// Same native exact component constructor, valid one-child control.
	raw.clear();
	raw.push_back(StringName("Child"));
	animation->track_set_path(index, NodePath(raw, false));
	result = MathdotAnimationBinding::inspect(animation.ptr(), root);
	CHECK(bool(result["ok"]));
	const Array valid_records = result["records"];
	CHECK(valid_records.size() == 1);
	if (valid_records.size() == 1) {
		const Dictionary record = valid_records[0];
		CHECK(String(record["detail"]) == "node_transform");
		CHECK_FALSE(bool(record["path_omitted"]));
	}
	memdelete(outer);
}

} // namespace TestMathdotAnimationBinding
