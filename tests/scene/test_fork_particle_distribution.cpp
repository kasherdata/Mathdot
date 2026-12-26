/**************************************************************************/
/*  test_fork_particle_distribution.cpp                                   */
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

TEST_FORCE_LINK(test_fork_particle_distribution)

#include "core/config/project_settings.h"

#ifndef _3D_DISABLED

#include "scene/3d/cpu_particles_3d.h"
#include "scene/main/scene_tree.h"
#include "scene/main/window.h"
#include "servers/rendering/rendering_server.h"

namespace TestForkParticleDistribution {

const char *SETTING = "rendering/particles/even_distribution";

struct EvenDistribution {
	const Variant previous = ProjectSettings::get_singleton()->get_setting(SETTING);
	EvenDistribution(bool p_enabled) { ProjectSettings::get_singleton()->set_setting(SETTING, p_enabled); }
	~EvenDistribution() { ProjectSettings::get_singleton()->set_setting(SETTING, previous); }
};

// Emits many particles at once, and returns where they are after a second. All of them move at 1 m/s, or not at all.
LocalVector<Vector3> emit(CPUParticles3D::EmissionShape p_shape, float p_speed, float p_spread = 45.0, float p_flatness = 0.0, const Vector3 &p_direction = Vector3(1, 0, 0), bool p_flat = false) {
	CPUParticles3D *particles = memnew(CPUParticles3D);
	particles->set_emitting(false);
	SceneTree::get_singleton()->get_root()->add_child(particles);
	particles->set_amount(20000);
	particles->set_lifetime(10.0);
	particles->set_explosiveness_ratio(1.0);
	particles->set_use_fixed_seed(true);
	particles->set_seed(1234);
	particles->set_gravity(Vector3());
	particles->set_emission_shape(p_shape);
	particles->set_emission_sphere_radius(1.0);
	particles->set_direction(p_direction);
	particles->set_spread(p_spread);
	particles->set_flatness(p_flatness);
	particles->set_param_min(CPUParticles3D::PARAM_INITIAL_LINEAR_VELOCITY, p_speed);
	particles->set_param_max(CPUParticles3D::PARAM_INITIAL_LINEAR_VELOCITY, p_speed);
	particles->set_particle_flag(CPUParticles3D::PARTICLE_FLAG_DISABLE_Z, p_flat);
	particles->request_particles_process(1.0);
	particles->set_emitting(true);
	particles->notification(Node::NOTIFICATION_INTERNAL_PROCESS);
	RenderingServer::get_singleton()->emit_signal("frame_pre_draw");

	// 12 numbers for the transform, 4 for the color and 4 custom ones.
	const Vector<float> buffer = RenderingServer::get_singleton()->multimesh_get_buffer(particles->get_base());
	LocalVector<Vector3> positions;
	for (int i = 0; i < buffer.size(); i += 20) {
		positions.push_back(Vector3(buffer[i + 3], buffer[i + 7], buffer[i + 11]));
	}
	memdelete(particles);
	REQUIRE(positions.size() == 20000);
	return positions;
}

// The share of particles within a distance of the origin.
double get_share_within(const LocalVector<Vector3> &p_positions, double p_distance) {
	int count = 0;
	for (const Vector3 &position : p_positions) {
		count += position.length() < p_distance;
	}
	return count / (double)p_positions.size();
}

double get_widest_angle(const LocalVector<Vector3> &p_positions, const Vector3 &p_direction) {
	double angle = 0.0;
	for (const Vector3 &position : p_positions) {
		angle = MAX(angle, (double)position.angle_to(p_direction));
	}
	return Math::rad_to_deg(angle);
}

// The share of particles within an angle (in degrees) of a direction.
double get_share_towards(const LocalVector<Vector3> &p_positions, const Vector3 &p_direction, double p_angle) {
	int count = 0;
	for (const Vector3 &position : p_positions) {
		count += position.angle_to(p_direction) < Math::deg_to_rad(p_angle);
	}
	return count / (double)p_positions.size();
}

TEST_CASE("[Fork][SceneTree][CPUParticles3D] Particles fill a sphere evenly") {
	const EvenDistribution even(true);
	const LocalVector<Vector3> positions = emit(CPUParticles3D::EMISSION_SHAPE_SPHERE, 0.0);
	for (const double radius : { 0.25, 0.5, 0.8 }) {
		CHECK(Math::abs(get_share_within(positions, radius) - radius * radius * radius) < 0.015);
	}
	CHECK(get_share_within(positions, 1.0001) == 1.0);

	// A circle in 2D.
	const LocalVector<Vector3> flat = emit(CPUParticles3D::EMISSION_SHAPE_SPHERE, 0.0, 45.0, 0.0, Vector3(1, 0, 0), true);
	for (const double radius : { 0.25, 0.5, 0.8 }) {
		CHECK(Math::abs(get_share_within(flat, radius) - radius * radius) < 0.015);
	}
}

TEST_CASE("[Fork][SceneTree][CPUParticles3D] Particles spread evenly within the angle") {
	const EvenDistribution even(true);
	for (const Vector3 &direction : { Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(1, -2, 3).normalized() }) {
		for (const double spread : { 10.0, 45.0, 120.0, 180.0 }) {
			const LocalVector<Vector3> positions = emit(CPUParticles3D::EMISSION_SHAPE_POINT, 1.0, spread, 0.0, direction);
			CHECK_MESSAGE(get_widest_angle(positions, direction) < spread + 0.1, "Spread: ", spread);
			// The area of a cone on a sphere is 1 - cos(angle).
			const double expected = (1.0 - Math::cos(Math::deg_to_rad(spread / 2.0))) / (1.0 - Math::cos(Math::deg_to_rad(spread)));
			CHECK_MESSAGE(Math::abs(get_share_towards(positions, direction, spread / 2.0) - expected) < 0.015, "Spread: ", spread);
		}
	}

	const LocalVector<Vector3> positions = emit(CPUParticles3D::EMISSION_SHAPE_POINT, 1.0, 180.0);
	const double poles = get_share_towards(positions, Vector3(0, 1, 0), 20.0) + get_share_towards(positions, Vector3(0, -1, 0), 20.0);
	CHECK(poles == doctest::Approx(1.0 - Math::cos(Math::deg_to_rad(20.0))).epsilon(0.1));
}

TEST_CASE("[Fork][SceneTree][CPUParticles3D] Flatness still makes the spread flat") {
	const EvenDistribution even(true);
	for (const double spread : { 45.0, 150.0 }) {
		for (const double flatness : { 0.5, 1.0 }) {
			const LocalVector<Vector3> positions = emit(CPUParticles3D::EMISSION_SHAPE_POINT, 1.0, spread, flatness);
			CHECK(get_widest_angle(positions, Vector3(1, 0, 0)) < spread + 0.1);
			if (flatness == 1.0) {
				for (const Vector3 &position : positions) {
					REQUIRE(Math::abs(position.y) < 0.001);
				}
			}
		}
	}
}

TEST_CASE("[Fork][SceneTree][CPUParticles3D] Particles are the same as in official Godot by default") {
	CHECK(get_share_within(emit(CPUParticles3D::EMISSION_SHAPE_SPHERE, 0.0), 0.5) == doctest::Approx(0.5).epsilon(0.05));
	CHECK(get_widest_angle(emit(CPUParticles3D::EMISSION_SHAPE_POINT, 1.0), Vector3(1, 0, 0)) > 58.0);
}

} // namespace TestForkParticleDistribution

#endif // _3D_DISABLED
