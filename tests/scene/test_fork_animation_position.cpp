/**************************************************************************/
/*  test_fork_animation_position.cpp                                      */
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

TEST_FORCE_LINK(test_fork_animation_position)

#include "scene/resources/animation.h"

namespace TestForkAnimationPosition {

TEST_CASE("[Fork][Animation] Optimize keeps corners at constant speed") {
	SUBCASE("Position track") {
		Ref<Animation> animation;
		animation.instantiate();
		animation->set_length(2);
		animation->add_track(Animation::TYPE_POSITION_3D);
		animation->position_track_insert_key(0, 0, Vector3(0, 0, 0));
		animation->position_track_insert_key(0, 1, Vector3(1, 0, 0));
		animation->position_track_insert_key(0, 2, Vector3(1, 1, 0));
		animation->optimize();
		CHECK(animation->track_get_key_count(0) == 3);
		CHECK(animation->position_track_interpolate(0, 1.0).is_equal_approx(Vector3(1, 0, 0)));
	}
	SUBCASE("Vector2 value track") {
		Ref<Animation> animation;
		animation.instantiate();
		animation->set_length(2);
		animation->add_track(Animation::TYPE_VALUE);
		animation->track_insert_key(0, 0, Vector2(0, 0));
		animation->track_insert_key(0, 1, Vector2(1, 0));
		animation->track_insert_key(0, 2, Vector2(1, 1));
		animation->optimize();
		CHECK(animation->track_get_key_count(0) == 3);
	}
	SUBCASE("Redundant key on a straight line is still removed") {
		Ref<Animation> animation;
		animation.instantiate();
		animation->set_length(2);
		animation->add_track(Animation::TYPE_POSITION_3D);
		animation->position_track_insert_key(0, 0, Vector3(0, 0, 0));
		animation->position_track_insert_key(0, 1, Vector3(1, 2, 0));
		animation->position_track_insert_key(0, 2, Vector3(2, 4, 0));
		animation->optimize();
		CHECK(animation->track_get_key_count(0) == 2);
	}
}

} // namespace TestForkAnimationPosition
