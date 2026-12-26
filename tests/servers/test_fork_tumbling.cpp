/**************************************************************************/
/*  test_fork_tumbling.cpp                                                */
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

TEST_FORCE_LINK(test_fork_tumbling)

#include "core/config/project_settings.h"
#include "modules/modules_enabled.gen.h"

#if !defined(PHYSICS_3D_DISABLED) && defined(MODULE_JOLT_PHYSICS_ENABLED) && defined(MODULE_GODOT_PHYSICS_3D_ENABLED)

#include "tests/servers/fork_jolt_world.h"

namespace TestForkTumbling {

struct State {
	double rotation[4] = { 0, 0, 0, 1 };
	double velocity[3] = {}; // Relative to the body.
};

// Euler's equations, solved in tiny steps.
static State get_change(const State &p_state, const double p_inertia[3]) {
	State change;
	const double *q = p_state.rotation;
	const double *w = p_state.velocity;
	change.rotation[0] = 0.5 * (q[3] * w[0] + q[1] * w[2] - q[2] * w[1]);
	change.rotation[1] = 0.5 * (q[3] * w[1] + q[2] * w[0] - q[0] * w[2]);
	change.rotation[2] = 0.5 * (q[3] * w[2] + q[0] * w[1] - q[1] * w[0]);
	change.rotation[3] = -0.5 * (q[0] * w[0] + q[1] * w[1] + q[2] * w[2]);
	for (int i = 0; i < 3; i++) {
		const int a = (i + 1) % 3;
		const int b = (i + 2) % 3;
		change.velocity[i] = (p_inertia[a] - p_inertia[b]) * w[a] * w[b] / p_inertia[i];
	}
	return change;
}

static State add(const State &p_a, const State &p_b, double p_factor) {
	State sum = p_a;
	for (int i = 0; i < 4; i++) {
		sum.rotation[i] += p_b.rotation[i] * p_factor;
	}
	for (int i = 0; i < 3; i++) {
		sum.velocity[i] += p_b.velocity[i] * p_factor;
	}
	return sum;
}

static Quaternion solve(const Vector3 &p_velocity, const double p_inertia[3], double p_time) {
	State state;
	for (int i = 0; i < 3; i++) {
		state.velocity[i] = p_velocity[i];
	}
	const int steps = 20000;
	const double step = p_time / steps;
	for (int i = 0; i < steps; i++) {
		const State a = get_change(state, p_inertia);
		const State b = get_change(add(state, a, step * 0.5), p_inertia);
		const State c = get_change(add(state, b, step * 0.5), p_inertia);
		const State d = get_change(add(state, c, step), p_inertia);
		state = add(add(add(add(state, a, step / 6.0), b, step / 3.0), c, step / 3.0), d, step / 6.0);
	}
	return Quaternion(state.rotation[0], state.rotation[1], state.rotation[2], state.rotation[3]).normalized();
}

static const Vector3 VELOCITY(0.05, 6.0, 0.05); // Around the axis that is neither the easiest nor the hardest to spin around.
static const Vector3 SIZE(0.4, 1.0, 1.6);

// The rotation after a number of seconds.
static Quaternion throw_box(PhysicsServer3D *p_server, double p_seconds, bool p_flush) {
	RID space = p_server->space_create();
	p_server->space_set_active(space, true);
	RID shape = p_server->box_shape_create();
	p_server->shape_set_data(shape, SIZE * 0.5);
	RID body = p_server->body_create();
	p_server->body_set_mode(body, PS3DE::BODY_MODE_RIGID);
	p_server->body_add_shape(body, shape);
	p_server->body_set_param(body, PS3DE::BODY_PARAM_GRAVITY_SCALE, 0.0);
	p_server->body_set_param(body, PS3DE::BODY_PARAM_ANGULAR_DAMP_MODE, PS3DE::BODY_DAMP_MODE_REPLACE);
	p_server->body_set_param(body, PS3DE::BODY_PARAM_ANGULAR_DAMP, 0.0);
	p_server->body_set_state(body, PS3DE::BODY_STATE_CAN_SLEEP, false);
	p_server->body_set_space(body, space);
	p_server->body_set_state(body, PS3DE::BODY_STATE_ANGULAR_VELOCITY, VELOCITY);
	for (int i = 0; i < p_seconds * 60; i++) {
		p_server->sync();
		p_server->flush_queries();
		p_server->end_sync();
		p_server->step(1.0 / 60.0);
		if (p_flush && i % 8 == 0) {
			OS::get_singleton()->delay_usec(500);
		}
	}
	const Quaternion rotation = ((Transform3D)p_server->body_get_state(body, PS3DE::BODY_STATE_TRANSFORM)).basis.get_rotation_quaternion();
	p_server->free_rid(body);
	p_server->free_rid(shape);
	p_server->free_rid(space);
	return rotation;
}

TEST_CASE("[SceneTree][Fork][PhysicsServer3D] A thrown box tumbles and flips over") {
	const String setting = "physics/3d/realistic_tumbling";
	const Variant previous = ProjectSettings::get_singleton()->get_setting(setting);
	double inertia[3];
	for (int i = 0; i < 3; i++) {
		inertia[i] = (Math::pow((double)SIZE[(i + 1) % 3], 2.0) + Math::pow((double)SIZE[(i + 2) % 3], 2.0)) / 12.0;
	}
	const double seconds = 3.0;
	const Quaternion exact = solve(VELOCITY, inertia, seconds);
	// It has really flipped over by then.
	const Quaternion simple = Quaternion(VELOCITY.normalized(), VELOCITY.length() * seconds);
	CHECK(exact.angle_to(simple) > 0.5);

	ProjectSettings::get_singleton()->set_setting(setting, true);
	{
		PhysicsServer3D *server = PhysicsServer3DManager::get_singleton()->new_server("GodotPhysics3D");
		REQUIRE(server);
		server->init();
		server->set_active(true);
		CHECK(throw_box(server, seconds, false).angle_to(exact) < Math::deg_to_rad(1.0));
		ProjectSettings::get_singleton()->set_setting(setting, false);
		CHECK(throw_box(server, seconds, false).angle_to(simple) < Math::deg_to_rad(1.0));
		ProjectSettings::get_singleton()->set_setting(setting, true);
		server->finish();
		memdelete(server);
	}
	{
		ForkJoltWorld::Server jolt;
		CHECK(throw_box(jolt.server, seconds, true).angle_to(exact) < Math::deg_to_rad(10.0));
	}
	ProjectSettings::get_singleton()->set_setting(setting, previous);
}

} // namespace TestForkTumbling

#endif
