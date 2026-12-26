/**************************************************************************/
/*  test_fork_springs_3d.cpp                                              */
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

TEST_FORCE_LINK(test_fork_springs_3d)

#include "core/config/project_settings.h"
#include "core/os/os.h"
#include "modules/modules_enabled.gen.h"

#if !defined(PHYSICS_3D_DISABLED) && defined(MODULE_JOLT_PHYSICS_ENABLED)

#include "modules/jolt_physics/jolt_project_settings.h"
#include "servers/physics_3d/physics_server_3d.h"
#include "servers/physics_3d/physics_server_3d_manager.h"

namespace TestForkSprings3D {

// Jolt's servers share a list of finished jobs, so all tests use a single one.
struct Server {
	PhysicsServer3D *server = nullptr;

	Server() {
		server = PhysicsServer3DManager::get_singleton()->new_server(PhysicsServer3DManager::JOLT_PHYSICS_NAME);
		server->init();
	}

	~Server() {
		// Finished jobs are only cleaned up after the step of an active space. An empty one starts no new jobs.
		RID empty_space = server->space_create();
		server->space_set_active(empty_space, true);
		OS::get_singleton()->delay_usec(20000);
		server->step(0.01);
		server->free_rid(empty_space);
		server->finish();
		memdelete(server);
	}
};

// A space of its own. Every body is a ball of 2 kg with a radius of 0.5 m.
struct World {
	const String setting = "physics/jolt_physics_3d/joints/springs_keep_energy";
	const Variant previous = ProjectSettings::get_singleton()->get_setting(setting);
	PhysicsServer3D *server = nullptr;
	RID space;
	RID shape;
	LocalVector<RID> rids;
	int step_count = 0;
	static constexpr double MASS = 2.0;
	static constexpr double STEP = 1.0 / 60.0;

	World(const Server &p_server, bool p_keep_energy, real_t p_gravity = 0.0) {
		server = p_server.server;
		ProjectSettings::get_singleton()->set_setting(setting, p_keep_energy);
		JoltProjectSettings::read_settings();
		space = server->space_create();
		server->space_set_active(space, true);
		server->area_set_param(space, PS3DE::AREA_PARAM_GRAVITY, p_gravity);
		server->area_set_param(space, PS3DE::AREA_PARAM_GRAVITY_VECTOR, Vector3(0, -1, 0));
		shape = server->sphere_shape_create();
		server->shape_set_data(shape, 0.5);
	}

	RID add_body(const Transform3D &p_transform) {
		RID body = server->body_create();
		server->body_set_mode(body, PS3DE::BODY_MODE_RIGID);
		server->body_add_shape(body, shape);
		server->body_set_collision_layer(body, 0);
		server->body_set_collision_mask(body, 0);
		server->body_set_param(body, PS3DE::BODY_PARAM_MASS, MASS);
		server->body_set_param(body, PS3DE::BODY_PARAM_LINEAR_DAMP_MODE, PS3DE::BODY_DAMP_MODE_REPLACE);
		server->body_set_param(body, PS3DE::BODY_PARAM_ANGULAR_DAMP_MODE, PS3DE::BODY_DAMP_MODE_REPLACE);
		server->body_set_param(body, PS3DE::BODY_PARAM_LINEAR_DAMP, 0.0);
		server->body_set_param(body, PS3DE::BODY_PARAM_ANGULAR_DAMP, 0.0);
		server->body_set_state(body, PS3DE::BODY_STATE_TRANSFORM, p_transform);
		server->body_set_state(body, PS3DE::BODY_STATE_CAN_SLEEP, false);
		server->body_set_space(body, space);
		rids.push_back(body);
		return body;
	}

	// A spring along or around the Y axis. All other movement is locked. Without a first body, the spring is attached to the world.
	void add_spring(RID p_a, RID p_b, double p_stiffness, double p_damping, bool p_angular = false) {
		RID joint = server->joint_create();
		if (p_a.is_valid()) {
			server->joint_make_generic_6dof(joint, p_a, Transform3D(), p_b, Transform3D());
		} else {
			server->joint_make_generic_6dof(joint, p_b, Transform3D(), RID(), Transform3D());
		}
		for (Vector3::Axis axis : { Vector3::AXIS_X, Vector3::AXIS_Y, Vector3::AXIS_Z }) {
			const bool is_y = axis == Vector3::AXIS_Y;
			server->generic_6dof_joint_set_param(joint, axis, PS3DE::G6DOF_JOINT_LINEAR_LOWER_LIMIT, 0.0);
			server->generic_6dof_joint_set_param(joint, axis, PS3DE::G6DOF_JOINT_LINEAR_UPPER_LIMIT, 0.0);
			server->generic_6dof_joint_set_param(joint, axis, PS3DE::G6DOF_JOINT_ANGULAR_LOWER_LIMIT, 0.0);
			server->generic_6dof_joint_set_param(joint, axis, PS3DE::G6DOF_JOINT_ANGULAR_UPPER_LIMIT, 0.0);
			server->generic_6dof_joint_set_flag(joint, axis, PS3DE::G6DOF_JOINT_FLAG_ENABLE_LINEAR_LIMIT, !is_y || p_angular);
			server->generic_6dof_joint_set_flag(joint, axis, PS3DE::G6DOF_JOINT_FLAG_ENABLE_ANGULAR_LIMIT, !is_y || !p_angular);
		}
		server->generic_6dof_joint_set_param(joint, Vector3::AXIS_Y, p_angular ? PS3DE::G6DOF_JOINT_ANGULAR_SPRING_STIFFNESS : PS3DE::G6DOF_JOINT_LINEAR_SPRING_STIFFNESS, p_stiffness);
		server->generic_6dof_joint_set_param(joint, Vector3::AXIS_Y, p_angular ? PS3DE::G6DOF_JOINT_ANGULAR_SPRING_DAMPING : PS3DE::G6DOF_JOINT_LINEAR_SPRING_DAMPING, p_damping);
		server->generic_6dof_joint_set_flag(joint, Vector3::AXIS_Y, p_angular ? PS3DE::G6DOF_JOINT_FLAG_ENABLE_ANGULAR_SPRING : PS3DE::G6DOF_JOINT_FLAG_ENABLE_LINEAR_SPRING, true);
		rids.push_back(joint);
	}

	Transform3D get_transform(RID p_body) const { return server->body_get_state(p_body, PS3DE::BODY_STATE_TRANSFORM); }
	double get_y(RID p_body) const { return get_transform(p_body).origin.y; }
	double get_angle(RID p_body) const { return get_transform(p_body).basis.get_euler().y; }

	void step() {
		server->sync();
		server->flush_queries();
		server->end_sync();
		server->step(STEP);
		// Without the pauses of a game, Jolt's unfinished tasks pile up until its job system runs out of room.
		if (++step_count % 8 == 0) {
			OS::get_singleton()->delay_usec(500);
		}
	}

	~World() {
		for (int i = (int)rids.size() - 1; i >= 0; i--) {
			server->free_rid(rids[i]);
		}
		server->free_rid(shape);
		server->free_rid(space);
		ProjectSettings::get_singleton()->set_setting(setting, previous);
		JoltProjectSettings::read_settings();
	}
};

struct Swing {
	double amplitude = 0.0; // Largest distance during the last second.
	double largest = 0.0; // Largest distance at any time.
	int crossings = 0;
};

Swing swing(World &p_world, RID p_body, double p_seconds, bool p_angular = false) {
	Swing result;
	const int steps = Math::round(p_seconds / World::STEP);
	double last = 0.0;
	for (int i = 0; i < steps; i++) {
		p_world.step();
		const double y = p_angular ? p_world.get_angle(p_body) : p_world.get_y(p_body);
		result.largest = MAX(result.largest, Math::abs(y));
		if (i >= steps - 60) {
			result.amplitude = MAX(result.amplitude, Math::abs(y));
		}
		if (y * last < 0.0) {
			result.crossings++;
		}
		last = y;
	}
	return result;
}

// A spring without damping keeps swinging.
void test_keeps_swinging(const Server &server) {
	for (const double omega : { 5.0, 10.0, 25.0 }) {
		World world(server, true);
		RID body = world.add_body(Transform3D(Basis(), Vector3(0, 0.5, 0)));
		world.add_spring(RID(), body, World::MASS * omega * omega, 0.0);
		const Swing result = swing(world, body, 60.0);
		CHECK_MESSAGE(result.amplitude > 0.48, "Omega: ", omega);
		CHECK_MESSAGE(result.largest < 0.52, "Omega: ", omega);
		CHECK_MESSAGE(result.crossings == doctest::Approx(60.0 * omega / Math::PI).epsilon(0.012), "Omega: ", omega);
	}
}

// An angular spring without damping keeps swinging.
void test_angular(const Server &server) {
	World world(server, true);
	RID body = world.add_body(Transform3D(Basis(Vector3(0, 1, 0), 0.5), Vector3()));
	const double inertia = 0.4 * World::MASS * 0.5 * 0.5;
	world.add_spring(RID(), body, inertia * 10.0 * 10.0, 0.0, true);
	const Swing result = swing(world, body, 60.0, true);
	CHECK(result.amplitude > 0.47);
	CHECK(result.largest < 0.52);
	CHECK(result.crossings == doctest::Approx(60.0 * 10.0 / Math::PI).epsilon(0.02));
}

// The damping of a spring is its own.
void test_damping(const Server &server) {
	const double omega = 10.0;
	const double ratio = 0.05;
	World world(server, true);
	RID body = world.add_body(Transform3D(Basis(), Vector3(0, 0.5, 0)));
	world.add_spring(RID(), body, World::MASS * omega * omega, 2.0 * ratio * omega * World::MASS);
	swing(world, body, 1.0);
	const Swing result = swing(world, body, 1.0);
	// The largest distance is just after the first second ends.
	CHECK(result.largest < 0.5 * Math::exp(-ratio * omega * 1.0) * 1.05);
	CHECK(result.largest > 0.5 * Math::exp(-ratio * omega * 1.4));
}

// A loaded spring rests where it should.
void test_rest_position(const Server &server) {
	World world(server, true, 9.8);
	const double omega = 10.0;
	RID body = world.add_body(Transform3D());
	world.add_spring(RID(), body, World::MASS * omega * omega, 2.0 * omega * World::MASS);
	swing(world, body, 5.0);
	CHECK(world.get_y(body) == doctest::Approx(-9.8 / (omega * omega)).epsilon(0.002));
}

// Springs stay stable when they are stiff or share a body.
void test_stability(const Server &server) {
	for (const double omega : { 30.0, 45.0, 60.0, 120.0, 1000.0 }) {
		{
			World world(server, true);
			RID body = world.add_body(Transform3D(Basis(), Vector3(0, 0.5, 0)));
			world.add_spring(RID(), body, World::MASS * omega * omega, 0.0);
			CHECK_MESSAGE(swing(world, body, 10.0).largest < 0.55, "One spring, omega: ", omega);
		}
		if (omega < 200.0) {
			// A chain of ten bodies. Stiffer ones already fall apart in official Godot.
			World world(server, true);
			RID last;
			for (int i = 0; i < 10; i++) {
				RID link = world.add_body(Transform3D(Basis(), Vector3(0, i == 9 ? 0.5 : 0.0, 0)));
				world.add_spring(last, link, World::MASS * omega * omega, 0.0);
				last = link;
			}
			CHECK_MESSAGE(swing(world, last, 10.0).largest < 0.8, "Chain, omega: ", omega);
		}
		{
			// Eight springs on one body.
			World world(server, true);
			RID center = world.add_body(Transform3D(Basis(), Vector3(0, 0.5, 0)));
			for (int i = 0; i < 8; i++) {
				world.add_spring(RID(), center, World::MASS * omega * omega, 0.0);
			}
			CHECK_MESSAGE(swing(world, center, 10.0).largest < 0.55, "Eight springs, omega: ", omega);
		}
	}
}

// Springs are the same as in official Godot by default.
void test_default(const Server &server) {
	World world(server, false);
	RID body = world.add_body(Transform3D(Basis(), Vector3(0, 0.5, 0)));
	world.add_spring(RID(), body, World::MASS * 100.0, 0.0);
	CHECK(swing(world, body, 10.0).amplitude < 0.01);
}

TEST_CASE("[Fork][JoltPhysics] Springs lose energy only through their own damping") {
	const Server server;
	test_keeps_swinging(server);
	test_angular(server);
	test_damping(server);
	test_rest_position(server);
	test_stability(server);
}

TEST_CASE("[Fork][JoltPhysics] Springs are the same as in official Godot by default") {
	const Server server;
	test_default(server);
}

} // namespace TestForkSprings3D

#endif // !PHYSICS_3D_DISABLED && MODULE_JOLT_PHYSICS_ENABLED
