/**************************************************************************/
/*  test_fork_swings_3d.cpp                                               */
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

TEST_FORCE_LINK(test_fork_swings_3d)

#include "modules/modules_enabled.gen.h"

#if !defined(PHYSICS_3D_DISABLED) && defined(MODULE_JOLT_PHYSICS_ENABLED)

#include "tests/servers/fork_jolt_world.h"

namespace TestForkSwings3D {

using namespace ForkJoltWorld;

const char *SETTING = "physics/jolt_physics_3d/joints/swings_keep_energy";
const double GRAVITY = 9.8;

// Joins two points. Without a first body, the second one hangs from the world.
void add_joint(World &p_world, PS3DE::JointType p_type, RID p_a, const Vector3 &p_point_a, RID p_b, const Vector3 &p_point_b) {
	PhysicsServer3D *server = p_world.server;
	const RID a = p_a.is_valid() ? p_a : p_b;
	const RID b = p_a.is_valid() ? p_b : RID();
	const Vector3 point_a = p_a.is_valid() ? p_point_a : p_point_b;
	const Vector3 point_b = p_a.is_valid() ? p_point_b : p_point_a;
	RID joint = server->joint_create();
	switch (p_type) {
		case PS3DE::JOINT_TYPE_HINGE: {
			server->joint_make_hinge(joint, a, Transform3D(Basis(), point_a), b, Transform3D(Basis(), point_b));
		} break;
		case PS3DE::JOINT_TYPE_CONE_TWIST: {
			server->joint_make_cone_twist(joint, a, Transform3D(Basis(), point_a), b, Transform3D(Basis(), point_b));
			server->cone_twist_joint_set_param(joint, PS3DE::CONE_TWIST_JOINT_SWING_SPAN, Math::PI);
			server->cone_twist_joint_set_param(joint, PS3DE::CONE_TWIST_JOINT_TWIST_SPAN, Math::PI);
		} break;
		case PS3DE::JOINT_TYPE_6DOF: {
			server->joint_make_generic_6dof(joint, a, Transform3D(Basis(), point_a), b, Transform3D(Basis(), point_b));
			for (Vector3::Axis axis : { Vector3::AXIS_X, Vector3::AXIS_Y, Vector3::AXIS_Z }) {
				server->generic_6dof_joint_set_param(joint, axis, PS3DE::G6DOF_JOINT_LINEAR_LOWER_LIMIT, 0.0);
				server->generic_6dof_joint_set_param(joint, axis, PS3DE::G6DOF_JOINT_LINEAR_UPPER_LIMIT, 0.0);
				server->generic_6dof_joint_set_flag(joint, axis, PS3DE::G6DOF_JOINT_FLAG_ENABLE_LINEAR_LIMIT, true);
				server->generic_6dof_joint_set_flag(joint, axis, PS3DE::G6DOF_JOINT_FLAG_ENABLE_ANGULAR_LIMIT, false);
			}
		} break;
		default: {
			server->joint_make_pin(joint, a, point_a, b, point_b);
		} break;
	}
	p_world.rids.push_back(joint);
}

// Balls in a row, each hanging from the one before it. The angle is measured from straight down.
LocalVector<RID> add_chain(World &p_world, PS3DE::JointType p_type, int p_count, double p_length, double p_angle) {
	LocalVector<RID> links;
	const Basis basis(Vector3(0, 0, 1), p_angle);
	for (int i = 0; i < p_count; i++) {
		RID link = p_world.add_body(Transform3D(basis, basis.xform(Vector3(0, -p_length * (i + 1), 0))));
		add_joint(p_world, p_type, i > 0 ? links[i - 1] : RID(), Vector3(), link, Vector3(0, p_length, 0));
		links.push_back(link);
	}
	return links;
}

double get_energy(const World &p_world, const LocalVector<RID> &p_bodies) {
	double energy = 0.0;
	for (const RID &body : p_bodies) {
		const Vector3 v = p_world.server->body_get_state(body, PS3DE::BODY_STATE_LINEAR_VELOCITY);
		const Vector3 w = p_world.server->body_get_state(body, PS3DE::BODY_STATE_ANGULAR_VELOCITY);
		energy += World::MASS * (0.5 * v.length_squared() + 0.05 * w.length_squared() + GRAVITY * p_world.get_y(body));
	}
	return energy;
}

double run(World &p_world, const LocalVector<RID> &p_bodies, double p_seconds) {
	const int steps = Math::round(p_seconds / World::STEP);
	double sum = 0.0;
	for (int i = 0; i < steps; i++) {
		p_world.step();
		sum += get_energy(p_world, p_bodies);
	}
	return sum / steps;
}

double get_lowest_energy(int p_count) {
	return -World::MASS * GRAVITY * p_count * (p_count + 1) / 2.0;
}

// The largest gap between two points that a joint should hold together.
double get_gap(const World &p_world, const LocalVector<RID> &p_links) {
	double gap = 0.0;
	Vector3 previous;
	for (const RID &link : p_links) {
		const Transform3D transform = p_world.get_transform(link);
		gap = MAX(gap, (transform.xform(Vector3(0, 1, 0)) - previous).length());
		previous = transform.origin;
	}
	return gap;
}

// The energy above the lowest possible one that is left after a minute, compared to the first second.
double get_remaining_energy(World &p_world, const LocalVector<RID> &p_links) {
	const double lowest = get_lowest_energy(p_links.size());
	const double start = run(p_world, p_links, 1.0) - lowest;
	run(p_world, p_links, 58.0);
	return (run(p_world, p_links, 1.0) - lowest) / start;
}

// Objects keep swinging.
void test_keeps_swinging(const Server &server) {
	for (const PS3DE::JointType type : { PS3DE::JOINT_TYPE_PIN, PS3DE::JOINT_TYPE_HINGE, PS3DE::JOINT_TYPE_CONE_TWIST, PS3DE::JOINT_TYPE_6DOF }) {
		World world(server, SETTING, true, GRAVITY);
		const LocalVector<RID> links = add_chain(world, type, 1, 1.0, 1.0);
		CHECK_MESSAGE(get_remaining_energy(world, links) == doctest::Approx(1.0).epsilon(0.01), "Joint type: ", (int)type);
		CHECK_MESSAGE(get_gap(world, links) < 0.0001, "Joint type: ", (int)type);
	}
}

// So do chains, even though the solver is less exact for them.
void test_chains(const Server &server) {
	for (const int count : { 3, 10 }) {
		World world(server, SETTING, true, GRAVITY);
		const LocalVector<RID> links = add_chain(world, PS3DE::JOINT_TYPE_PIN, count, 1.0, 1.0);
		const double remaining = get_remaining_energy(world, links);
		CHECK_MESSAGE(remaining > 0.85, "Links: ", count);
		CHECK_MESSAGE(remaining < 1.03, "Links: ", count);
	}
}

// A small swing takes as long as it should.
void test_period(const Server &server) {
	World world(server, SETTING, true, GRAVITY);
	const LocalVector<RID> links = add_chain(world, PS3DE::JOINT_TYPE_PIN, 1, 1.0, 0.1);
	int crossings = 0;
	double last = 0.0;
	for (int i = 0; i < 3600; i++) {
		world.step();
		const double x = world.get_transform(links[0]).origin.x;
		crossings += x * last < 0.0;
		last = x;
	}
	// The ball turns along with its rod, which adds its own inertia.
	const double period = Math::TAU * Math::sqrt((1.0 + 0.4 * 0.5 * 0.5) / GRAVITY) * (1.0 + 0.1 * 0.1 / 16.0);
	CHECK(Math::abs(crossings - 120.0 / period) <= 1.0);
}

// A chain that hangs still stays that way.
void test_rest(const Server &server) {
	World world(server, SETTING, true, GRAVITY);
	const LocalVector<RID> links = add_chain(world, PS3DE::JOINT_TYPE_PIN, 5, 1.0, 0.0);
	run(world, links, 5.0);
	CHECK(world.get_y(links[4]) == doctest::Approx(-5.0).epsilon(0.002));
	CHECK(Vector3(world.server->body_get_state(links[4], PS3DE::BODY_STATE_LINEAR_VELOCITY)).length() < 0.001);
}

// Nothing gains energy, however fast it turns.
void test_fast_turns(const Server &server) {
	for (const double speed : { 20.0, 30.0, 45.0, 60.0, 100.0, 400.0 }) {
		World world(server, SETTING, true, 0.0);
		const LocalVector<RID> links = add_chain(world, PS3DE::JOINT_TYPE_PIN, 3, 1.0, 1.0);
		double start = 0.0;
		for (const RID &link : links) {
			const Vector3 w(0, 0, speed);
			const Vector3 v = w.cross(world.get_transform(link).origin);
			world.server->body_set_state(link, PS3DE::BODY_STATE_ANGULAR_VELOCITY, w);
			world.server->body_set_state(link, PS3DE::BODY_STATE_LINEAR_VELOCITY, v);
			start += World::MASS * (0.5 * v.length_squared() + 0.05 * w.length_squared());
		}
		double largest = 0.0;
		double last = 0.0;
		for (int i = 0; i < 3600; i++) {
			world.step();
			double energy = 0.0;
			for (const RID &link : links) {
				const Vector3 v = world.server->body_get_state(link, PS3DE::BODY_STATE_LINEAR_VELOCITY);
				const Vector3 w = world.server->body_get_state(link, PS3DE::BODY_STATE_ANGULAR_VELOCITY);
				energy += World::MASS * (0.5 * v.length_squared() + 0.05 * w.length_squared());
			}
			largest = MAX(largest, energy);
			last = energy;
		}
		// The velocity points straight from one position to the next one. For half a radian per step, that takes 1 / cos(0.25)^2 = 1.065
		// times the energy of the velocity along the circle. This is a difference in measuring, and doesn't grow.
		CHECK_MESSAGE(largest < start * 1.08, "Speed: ", speed);
		CHECK_MESSAGE(last < start * 1.08, "Speed: ", speed);
	}
}

// Nor does a heavy ball on a chain of light ones, which is hard for the solver.
void test_heavy_end(const Server &server) {
	for (const double ratio : { 5.0, 20.0, 100.0, 1000.0 }) {
		for (const double angle : { 0.8, 1.1, 1.4, 1.7 }) {
			World world(server, SETTING, true, GRAVITY);
			const LocalVector<RID> links = add_chain(world, PS3DE::JOINT_TYPE_PIN, 8, 1.0, angle);
			world.server->body_set_param(links[7], PS3DE::BODY_PARAM_MASS, World::MASS * ratio);
			double start = 0.0;
			double largest = 0.0;
			for (int i = 0; i < 900; i++) {
				world.step();
				// Without the small part of the rotation.
				double energy = World::MASS * GRAVITY * (28.0 + 8.0 * ratio);
				for (int j = 0; j < 8; j++) {
					const Vector3 v = world.server->body_get_state(links[j], PS3DE::BODY_STATE_LINEAR_VELOCITY);
					energy += World::MASS * (j == 7 ? ratio : 1.0) * (0.5 * v.length_squared() + GRAVITY * world.get_y(links[j]));
				}
				start = i == 0 ? energy : start;
				largest = MAX(largest, energy);
			}
			CHECK_MESSAGE(largest < start * 1.05, "Mass ratio: ", ratio, ", angle: ", angle);
		}
	}
}

TEST_CASE("[Fork][JoltPhysics] Hanging objects keep swinging") {
	const Server server;
	test_keeps_swinging(server);
	test_chains(server);
	test_period(server);
	test_rest(server);
	test_fast_turns(server);
	test_heavy_end(server);
}

TEST_CASE("[Fork][JoltPhysics] Hanging objects are the same as in official Godot by default") {
	const Server server;
	World world(server, SETTING, false, GRAVITY);
	CHECK(get_remaining_energy(world, add_chain(world, PS3DE::JOINT_TYPE_PIN, 1, 1.0, 1.0)) == doctest::Approx(0.272263).epsilon(0.02));
}

} // namespace TestForkSwings3D

#endif // !PHYSICS_3D_DISABLED && MODULE_JOLT_PHYSICS_ENABLED
