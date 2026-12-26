/**************************************************************************/
/*  test_fork_mass_properties_2d.cpp                                      */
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

TEST_FORCE_LINK(test_fork_mass_properties_2d)

#include "core/config/project_settings.h"
#include "modules/modules_enabled.gen.h"

#if !defined(PHYSICS_2D_DISABLED) && defined(MODULE_GODOT_PHYSICS_2D_ENABLED)

#include "servers/physics_2d/physics_server_2d.h"

namespace TestForkMassProperties2D {

struct Body {
	PhysicsServer2D *server = PhysicsServer2D::get_singleton();
	RID space = server->space_create();
	RID body = server->body_create();
	LocalVector<RID> shapes;

	Body() {
		server->space_set_active(space, true);
		server->body_set_mode(body, PS2DE::BODY_MODE_RIGID);
		server->body_set_param(body, PS2DE::BODY_PARAM_GRAVITY_SCALE, 0.0);
		server->body_set_space(body, space);
	}

	void add(RID p_shape, const Variant &p_data, const Transform2D &p_transform = Transform2D()) {
		server->shape_set_data(p_shape, p_data);
		server->body_add_shape(body, p_shape, p_transform);
		shapes.push_back(p_shape);
	}

	void add_polygon(const Vector<Vector2> &p_points, const Transform2D &p_transform = Transform2D()) {
		add(server->convex_polygon_shape_create(), p_points, p_transform);
	}

	double get_inertia() {
		server->step(0.001);
		return server->body_get_param(body, PS2DE::BODY_PARAM_INERTIA);
	}

	Vector2 get_center() {
		server->step(0.001);
		return server->body_get_param(body, PS2DE::BODY_PARAM_CENTER_OF_MASS);
	}

	~Body() {
		server->free_rid(body);
		for (const RID &shape : shapes) {
			server->free_rid(shape);
		}
		server->free_rid(space);
	}
};

struct ExactMassProperties {
	const String setting = "physics/2d/exact_mass_properties";
	const Variant previous = ProjectSettings::get_singleton()->get_setting(setting);

	ExactMassProperties() { ProjectSettings::get_singleton()->set_setting(setting, true); }
	~ExactMassProperties() { ProjectSettings::get_singleton()->set_setting(setting, previous); }
};

// Adds up small squares, as an independent reference for the inertia of a capsule along the Y axis.
double get_capsule_inertia(double p_radius, double p_height) {
	const int steps = 1000;
	const double half_length = p_height * 0.5 - p_radius;
	double count = 0.0;
	double sum = 0.0;
	for (int i = 0; i < steps; i++) {
		for (int j = 0; j < steps; j++) {
			const double x = (i + 0.5) / steps * p_radius;
			const double y = (j + 0.5) / steps * p_height * 0.5;
			const double over = MAX(0.0, y - half_length);
			if (x * x + over * over <= p_radius * p_radius) {
				count += 1.0;
				sum += x * x + y * y;
			}
		}
	}
	return sum / count;
}

const Vector<Vector2> right_triangle = { Vector2(0, 0), Vector2(90, 0), Vector2(0, 90) };

TEST_CASE("[SceneTree][Fork][PhysicsServer2D] Shapes have their real inertia and center of mass") {
	ExactMassProperties exact;
	{
		Body body;
		body.add_polygon(right_triangle);
		CHECK(body.get_center().is_equal_approx(Vector2(30, 30)));
		CHECK(body.get_inertia() == doctest::Approx(90.0 * 90.0 / 9.0).epsilon(0.0001));
	}
	{
		// Far from the origin of the shape, and with the points the other way around.
		Body body;
		body.add_polygon({ Vector2(5000, 5090), Vector2(5090, 5000), Vector2(5000, 5000) });
		CHECK(body.get_center().distance_to(Vector2(5030, 5030)) < 0.001);
		CHECK(body.get_inertia() == doctest::Approx(90.0 * 90.0 / 9.0).epsilon(0.0001));
	}
	{
		Body body;
		body.add(body.server->capsule_shape_create(), Vector2(10, 60));
		CHECK(body.get_inertia() == doctest::Approx(get_capsule_inertia(10, 60)).epsilon(0.001));
	}
	{
		Vector<Vector2> disc;
		for (int i = 0; i < 24; i++) {
			disc.push_back(Vector2(50, 0).rotated(Math::TAU * i / 24));
		}
		const double c = Math::cos(Math::TAU / 24);
		Body body;
		body.add_polygon(disc);
		CHECK(body.get_inertia() == doctest::Approx(50.0 * 50.0 * (2.0 + c) / 6.0).epsilon(0.0001));
	}
}

TEST_CASE("[SceneTree][Fork][PhysicsServer2D] Mass properties don't depend on how a shape is made") {
	ExactMassProperties exact;
	const Transform2D transform = Transform2D(0.7, Size2(2.0, 0.5), 0.3, Vector2(40, -20));
	Body whole;
	whole.add(whole.server->rectangle_shape_create(), Vector2(30, 10), transform);
	Body parts;
	parts.add_polygon({ Vector2(-30, -10), Vector2(30, -10), Vector2(-30, 10) }, transform);
	parts.add_polygon({ Vector2(30, -10), Vector2(30, 10), Vector2(-30, 10) }, transform);
	CHECK(whole.get_center().distance_to(parts.get_center()) < 0.001);
	CHECK(whole.get_inertia() == doctest::Approx(parts.get_inertia()).epsilon(0.0001));

	// The same rectangle as a transformed polygon.
	Vector<Vector2> points;
	for (const Vector2 &point : { Vector2(-30, -10), Vector2(30, -10), Vector2(30, 10), Vector2(-30, 10) }) {
		points.push_back(transform.xform(point));
	}
	Body polygon;
	polygon.add_polygon(points);
	CHECK(whole.get_center().distance_to(polygon.get_center()) < 0.001);
	CHECK(whole.get_inertia() == doctest::Approx(polygon.get_inertia()).epsilon(0.0001));
}

TEST_CASE("[SceneTree][Fork][PhysicsServer2D] Shapes without an area weigh nothing, unless there is nothing else") {
	ExactMassProperties exact;
	Body body;
	body.add(body.server->circle_shape_create(), 10.0);
	body.add(body.server->segment_shape_create(), Rect2(100, 0, 200, 100));
	CHECK(body.get_center().is_zero_approx());
	CHECK(body.get_inertia() == doctest::Approx(50.0).epsilon(0.0001));

	Body segment;
	segment.add(segment.server->segment_shape_create(), Rect2(-50, 0, 50, 0));
	CHECK(segment.get_inertia() == doctest::Approx(100.0 * 100.0 / 12.0).epsilon(0.0001));
}

TEST_CASE("[SceneTree][Fork][PhysicsServer2D] Custom mass properties are kept") {
	ExactMassProperties exact;
	Body body;
	body.add_polygon(right_triangle);
	body.server->body_set_param(body.body, PS2DE::BODY_PARAM_CENTER_OF_MASS, Vector2(0, 0));
	CHECK(body.get_center() == Vector2(0, 0));
	CHECK(body.get_inertia() == doctest::Approx(900.0 + 1800.0).epsilon(0.0001));
	body.server->body_set_param(body.body, PS2DE::BODY_PARAM_INERTIA, 123.0);
	CHECK(body.get_inertia() == doctest::Approx(123.0));
}

TEST_CASE("[SceneTree][Fork][PhysicsServer2D] Mass properties are the same as in official Godot by default") {
	Body body;
	body.add_polygon(right_triangle);
	CHECK(body.get_center() == Vector2(0, 0));
	CHECK(body.get_inertia() == doctest::Approx(1350.0));
}

} // namespace TestForkMassProperties2D

#endif // !PHYSICS_2D_DISABLED && MODULE_GODOT_PHYSICS_2D_ENABLED
