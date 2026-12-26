/**************************************************************************/
/*  test_fork_damping.cpp                                                 */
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

TEST_FORCE_LINK(test_fork_damping)

#include "core/config/project_settings.h"
#include "modules/modules_enabled.gen.h"
#include "servers/physics_damping.h"

#if !defined(PHYSICS_2D_DISABLED) && defined(MODULE_GODOT_PHYSICS_2D_ENABLED)
#include "servers/physics_2d/physics_server_2d.h"
#endif

#if !defined(PHYSICS_3D_DISABLED)
#include "servers/physics_3d/physics_server_3d.h"
#include "servers/physics_3d/physics_server_3d_manager.h"
#ifdef MODULE_JOLT_PHYSICS_ENABLED
#include "tests/servers/fork_jolt_world.h"
#endif
#endif

namespace TestForkDamping {

struct Setting {
	const String name;
	const Variant previous = ProjectSettings::get_singleton()->get_setting(name);

	Setting(const String &p_name) :
			name(p_name) { ProjectSettings::get_singleton()->set_setting(name, true); }
	~Setting() { ProjectSettings::get_singleton()->set_setting(name, previous); }
};

static const double DAMP = 5.0;

#if !defined(PHYSICS_2D_DISABLED) && defined(MODULE_GODOT_PHYSICS_2D_ENABLED)

TEST_CASE("[SceneTree][Fork][PhysicsServer2D] Damping doesn't depend on the tick rate") {
	Setting setting("physics/2d/exact_damping");
	PhysicsServer2D *server = PhysicsServer2D::get_singleton();
	for (int ticks : { 20, 60, 240 }) {
		RID space = server->space_create();
		server->space_set_active(space, true);
		RID body = server->body_create();
		RID shape = server->circle_shape_create();
		server->shape_set_data(shape, 10.0);
		server->body_add_shape(body, shape);
		server->body_set_param(body, PS2DE::BODY_PARAM_GRAVITY_SCALE, 0.0);
		server->body_set_param(body, PS2DE::BODY_PARAM_LINEAR_DAMP_MODE, PS2DE::BODY_DAMP_MODE_REPLACE);
		server->body_set_param(body, PS2DE::BODY_PARAM_ANGULAR_DAMP_MODE, PS2DE::BODY_DAMP_MODE_REPLACE);
		server->body_set_param(body, PS2DE::BODY_PARAM_LINEAR_DAMP, DAMP);
		server->body_set_param(body, PS2DE::BODY_PARAM_ANGULAR_DAMP, DAMP);
		server->body_set_state(body, PS2DE::BODY_STATE_CAN_SLEEP, false);
		server->body_set_space(body, space);
		server->body_set_state(body, PS2DE::BODY_STATE_LINEAR_VELOCITY, Vector2(1000, 0));
		server->body_set_state(body, PS2DE::BODY_STATE_ANGULAR_VELOCITY, 10.0);
		for (int i = 0; i < ticks; i++) {
			server->step(1.0 / ticks);
		}
		CHECK(((Vector2)server->body_get_state(body, PS2DE::BODY_STATE_LINEAR_VELOCITY)).x == doctest::Approx(1000.0 * std::exp(-DAMP)).epsilon(0.0001));
		CHECK((double)server->body_get_state(body, PS2DE::BODY_STATE_ANGULAR_VELOCITY) == doctest::Approx(10.0 * std::exp(-DAMP)).epsilon(0.0001));
		server->free_rid(body);
		server->free_rid(shape);
		server->free_rid(space);
	}
}

#endif

#if !defined(PHYSICS_3D_DISABLED) && defined(MODULE_JOLT_PHYSICS_ENABLED)

TEST_CASE("[SceneTree][Fork][JoltPhysics] Damping doesn't depend on the tick rate") {
	ForkJoltWorld::Server server;
	for (int ticks : { 20, 60, 240 }) {
		ForkJoltWorld::World world(server, "physics/3d/exact_damping", true);
		RID body = world.add_body(Transform3D());
		world.server->body_set_param(body, PS3DE::BODY_PARAM_LINEAR_DAMP, DAMP);
		world.server->body_set_param(body, PS3DE::BODY_PARAM_ANGULAR_DAMP, DAMP);
		world.server->body_set_state(body, PS3DE::BODY_STATE_LINEAR_VELOCITY, Vector3(10, 0, 0));
		world.server->body_set_state(body, PS3DE::BODY_STATE_ANGULAR_VELOCITY, Vector3(0, 10, 0));
		for (int i = 0; i < ticks; i++) {
			world.step(1.0 / ticks);
		}
		CHECK(((Vector3)world.server->body_get_state(body, PS3DE::BODY_STATE_LINEAR_VELOCITY)).x == doctest::Approx(10.0 * std::exp(-DAMP)).epsilon(0.0001));
		CHECK(((Vector3)world.server->body_get_state(body, PS3DE::BODY_STATE_ANGULAR_VELOCITY)).y == doctest::Approx(10.0 * std::exp(-DAMP)).epsilon(0.0001));
	}
}

#endif

TEST_CASE("[Fork] Damping stays as it was without the setting") {
	CHECK(physics_get_damping_factor(5.0, 0.02, false) == doctest::Approx(0.9));
	CHECK(physics_get_damping_factor(100.0, 0.02, false) == 0.0);
	CHECK(physics_get_damping_factor(5.0, 0.02, true) == doctest::Approx(std::exp(-0.1)));
}

} // namespace TestForkDamping
