/**************************************************************************/
/*  test_mathdot_motion.h                                                 */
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

#include "../mathdot_motion.h"

#include "core/math/random_pcg.h"
#include "tests/test_macros.h"

namespace TestMathdotMotion {

TEST_CASE("[Mathdot][Spring] The motion is exact and doesn't depend on the frame rate") {
	for (const double ratio : { 0.0, 0.2, 0.999999, 1.0, 1.0001, 3.0, 500.0 }) {
		CAPTURE(ratio);
		Vector3 ends[3];
		int i = 0;
		for (const int fps : { 10, 60, 1000 }) {
			Ref<MathdotSpring> spring;
			spring.instantiate();
			spring->set_frequency(2.0);
			spring->set_damping_ratio(ratio);
			spring->set_position(Vector3(1, 2, 3));
			spring->set_velocity(Vector3(-4, 0, 5));
			spring->set_target(Vector3(0, 1, 0));
			for (int frame = 0; frame < fps * 2; frame++) {
				(void)spring->advance(1.0 / fps);
			}
			ends[i++] = spring->get_position();
		}
		CHECK(ends[0].distance_to(ends[1]) < 0.001);
		CHECK(ends[2].distance_to(ends[1]) < 0.01);
	}
	// Without damping, it swings for ever: after 1000 whole swings it is back where it was.
	Ref<MathdotSpring> spring;
	spring.instantiate();
	spring->set_damping_ratio(0.0);
	spring->set_position(Vector3(1, 0, 0));
	for (int frame = 0; frame < 60000; frame++) {
		(void)spring->advance(1.0 / 60.0);
	}
	CHECK(spring->get_position().x == doctest::Approx(1.0).epsilon(0.01));
	// The textbook solution for critical damping.
	spring->set_damping_ratio(1.0);
	spring->set_position(Vector3(1, 0, 0));
	spring->set_velocity(Vector3());
	(void)spring->advance(0.3);
	CHECK(spring->get_position().x == doctest::Approx(Math::exp(-Math::TAU * 0.3) * (1.0 + Math::TAU * 0.3)));
}

TEST_CASE("[Mathdot][Move] A move is as fast as the limits allow, and stops exactly at its end") {
	Ref<MathdotMove> move;
	move.instantiate();
	// Half the way speeding up and half braking: 2 * sqrt(10 / 4).
	move->plan(Vector3(), Vector3(10, 0, 0), Vector3(), 100.0, 4.0);
	CHECK(move->get_duration() == doctest::Approx(3.16228).epsilon(0.0001));
	// With a speed limit: 10 / 2 + 2 / 4.
	move->plan(Vector3(), Vector3(10, 0, 0), Vector3(), 2.0, 4.0);
	CHECK(move->get_duration() == doctest::Approx(5.5));
	move->plan(Vector3(1, 1, 1), Vector3(1, 1, 1), Vector3(), 2.0, 4.0);
	CHECK(move->get_duration() == 0.0);

	RandomPCG random(1);
	for (int test = 0; test < 500; test++) {
		CAPTURE(test);
		Vector3 from;
		Vector3 to;
		Vector3 velocity;
		for (int i = 0; i < 3; i++) {
			from[i] = random.random(-10.0, 10.0);
			to[i] = random.random(-10.0, 10.0);
			velocity[i] = test % 3 == 0 ? 0.0 : random.random(-4.0, 4.0);
		}
		const double max_speed = random.random(1.0, 8.0);
		const double max_acceleration = random.random(1.0, 8.0);
		move->plan(from, to, velocity, max_speed, max_acceleration);
		const double duration = move->get_duration();
		CHECK(move->get_position(0.0).is_equal_approx(from));
		CHECK(move->get_velocity(0.0).is_equal_approx(velocity));
		CHECK(move->get_position(duration).is_equal_approx(to));
		CHECK(move->get_velocity(duration).length() < 0.001);
		CHECK(move->get_position(duration - 0.0001).distance_to(to) < 0.001);
		Vector3 last = from;
		Vector3 last_velocity = velocity;
		bool smooth = true;
		bool limited = true;
		for (int i = 1; i <= 1000; i++) {
			const double step = duration / 1000.0;
			const Vector3 now = move->get_position(step * i);
			const Vector3 now_velocity = move->get_velocity(step * i);
			smooth = smooth && now.distance_to(last + (now_velocity + last_velocity) * 0.5 * step) < 0.002;
			limited = limited && now_velocity.length() <= Math::sqrt(max_speed * max_speed + velocity.length_squared()) * 1.001 && now_velocity.distance_to(last_velocity) <= max_acceleration * step * 1.01 + 0.0001;
			last = now;
			last_velocity = now_velocity;
		}
		CHECK(smooth);
		CHECK(limited);
	}
}

TEST_CASE("[Mathdot][Sway] The sway has the same size at any frame rate") {
	for (const int fps : { 20, 60, 240 }) {
		CAPTURE(fps);
		Ref<MathdotSway> sway;
		sway.instantiate();
		sway->set_seed(5);
		sway->set_size(2.0);
		sway->set_pull(3.0);
		double sum = 0.0;
		for (int i = 0; i < fps * 20000; i++) {
			sum += sway->advance(1.0 / fps).length_squared() / 3.0;
		}
		CHECK(Math::sqrt(sum / (fps * 20000)) == doctest::Approx(2.0).epsilon(0.02));
	}
}

TEST_CASE("[Mathdot][Tracker] The tracker is steadier than the signal, and doesn't lag") {
	for (const int fps : { 45, 90, 144 }) {
		CAPTURE(fps);
		RandomPCG random(3);
		Ref<MathdotTracker> tracker;
		tracker.instantiate();
		tracker->set_noise(0.002);
		double raw_error = 0.0;
		double error = 0.0;
		double lag = 0.0;
		for (int i = 0; i < fps * 60; i++) {
			const double t = (double)i / fps;
			const Vector3 truth(0.3 * Math::sin(2.0 * t), 0.1 * Math::sin(5.0 * t), 0.0);
			const Vector3 speed(0.6 * Math::cos(2.0 * t), 0.5 * Math::cos(5.0 * t), 0.0);
			const Vector3 measured = truth + Vector3(random.randfn(0.0, 0.002), random.randfn(0.0, 0.002), random.randfn(0.0, 0.002));
			const Vector3 tracked = tracker->update(measured, 1.0 / fps);
			if (t > 1.0) {
				raw_error += measured.distance_squared_to(truth);
				error += tracked.distance_squared_to(truth);
				lag += (truth - tracked).dot(speed) / speed.length_squared() * (speed.length_squared() > 0.05 ? 1.0 : 0.0);
			}
		}
		CHECK(Math::sqrt(error) < Math::sqrt(raw_error) * 0.95);
		CHECK(Math::abs(lag / (fps * 59)) < 0.002);
	}
}

TEST_CASE("[Mathdot][Gait] Any start settles into the walk") {
	const PackedFloat64Array walks[] = {
		{ 0.0, 0.5, 0.5, 0.0 },
		{ 0.0, 0.5, 0.0, 0.5, 0.0, 0.5 },
		{ 0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875 },
	};
	for (const PackedFloat64Array &walk : walks) {
		Ref<MathdotGait> gait;
		gait.instantiate();
		gait->set_offsets(walk);
		int settled = 0;
		for (int seed = 0; seed < 300; seed++) {
			gait->scatter(seed);
			for (int i = 0; i < 60 * 3; i++) {
				gait->advance(1.0 / 60.0);
			}
			settled += gait->get_error() < 0.02;
		}
		CHECK(settled >= 299);
	}
	// A new leg starts where it belongs.
	Ref<MathdotGait> gait;
	gait.instantiate();
	gait->set_offsets({ 0.0, 0.5 });
	gait->advance(0.3);
	gait->set_offsets({ 0.0, 0.5, 0.25 });
	CHECK(gait->get_error() < 0.0001);
}

TEST_CASE("[Mathdot][Spin] A thrown box tumbles, and keeps its momentum and energy") {
	auto spin_for = [](double p_seconds, int p_fps) {
		Ref<MathdotSpin> spin;
		spin.instantiate();
		spin->set_inertia(Vector3(1.0, 2.0, 3.1));
		spin->set_angular_velocity(Vector3(0.05, 5.0, 0.05));
		for (int i = 0; i < (int)Math::round(p_seconds * p_fps); i++) {
			(void)spin->advance(1.0 / p_fps);
		}
		return spin;
	};
	CHECK(Math::rad_to_deg(spin_for(5.0, 60)->get_rotation().angle_to(spin_for(5.0, 12000)->get_rotation())) < 0.2);
	// It flips over: the middle axis points the other way at some time. It wouldn't if it kept its angular velocity.
	bool flipped = false;
	Ref<MathdotSpin> spin = spin_for(0.0, 60);
	const Vector3 momentum = spin->get_angular_momentum();
	const double energy = spin->get_angular_velocity().dot(momentum);
	for (int i = 0; i < 60 * 600; i++) {
		const Quaternion rotation = spin->advance(1.0 / 60.0);
		flipped = flipped || rotation.xform(Vector3(0, 1, 0)).y < -0.9;
	}
	CHECK(flipped);
	CHECK(spin->get_angular_momentum().distance_to(momentum) < 0.00001 * momentum.length());
	CHECK(spin->get_angular_velocity().dot(momentum) == doctest::Approx(energy).epsilon(0.02));
	CHECK(MathdotSpin::box_inertia(Vector3(1, 2, 3), 12.0).is_equal_approx(Vector3(13, 10, 5)));
}

TEST_CASE("[Mathdot][Motion] Aim hits a moving target") {
	CHECK(MathdotMotion::intercept_time(Vector3(10, 0, 0), Vector3(), 5.0, Vector3()) == doctest::Approx(2.0));
	// It runs away as fast as the shot.
	CHECK(MathdotMotion::intercept_time(Vector3(10, 0, 0), Vector3(5, 0, 0), 5.0, Vector3()) == -1.0);
	CHECK(MathdotMotion::intercept_direction(Vector3(100, 0, 0), Vector3(), 5.0, Vector3(0, -9.8, 0)) == Vector3());
	RandomPCG random(7);
	const Vector3 gravity(0, -9.8, 0);
	int hits = 0;
	for (int i = 0; i < 5000; i++) {
		const Vector3 offset(random.random(-30.0, 30.0), random.random(-10.0, 10.0), random.random(-30.0, 30.0));
		const Vector3 velocity(random.random(-8.0, 8.0), random.random(-3.0, 3.0), random.random(-8.0, 8.0));
		const double speed = random.random(5.0, 45.0);
		const double time = MathdotMotion::intercept_time(offset, velocity, speed, gravity);
		// Search for a hit by trying many times. The shot covers a ball that grows around a falling point.
		auto gap = [&](double p_time) {
			return (offset + velocity * p_time - gravity * (0.5 * p_time * p_time)).length() - speed * p_time;
		};
		double first = -1.0;
		for (int step = 1; step < 4000 && first < 0.0; step++) {
			first = gap(step * 0.0025) <= 0.0 ? step * 0.0025 : -1.0;
		}
		if (first > 0.0) {
			hits++;
			CHECK(time <= first);
			CHECK(time > first - 0.0026);
			const Vector3 direction = MathdotMotion::intercept_direction(offset, velocity, speed, gravity);
			CHECK((direction * speed * time + gravity * (0.5 * time * time)).distance_to(offset + velocity * time) < 0.001);
		} else if (time > 0.0 && time < 9.99) {
			CHECK(Math::abs(gap(time)) < 0.001);
		}
	}
	CHECK(hits > 3000);
}

TEST_CASE("[Mathdot][Motion] A drive ends at the right place and heading, and no other drive is shorter") {
	CHECK(MathdotMotion::drive_length(Vector2(), 0.0, Vector2(5, 0), 0.0, 1.0) == doctest::Approx(5.0));
	CHECK(MathdotMotion::drive_length(Vector2(1, 1), 2.0, Vector2(1, 1), 2.0, 1.0) == doctest::Approx(0.0));
	RandomPCG random(9);
	for (int test = 0; test < 2000; test++) {
		CAPTURE(test);
		const double radius = random.random(0.5, 3.0);
		// A random drive with up to three parts. The formula can't be longer.
		Vector2 at;
		double heading = random.random(-4.0, 4.0);
		const double from_heading = heading;
		double length = 0.0;
		for (int part = 0; part < 3; part++) {
			const int side = (int)random.rand(3) - 1;
			const double run = random.random(0.0, 5.0) * radius;
			length += run;
			if (side == 0) {
				at += Vector2(Math::cos(heading), Math::sin(heading)) * run;
			} else {
				const double turn = side * run / radius;
				at += Vector2(Math::sin(heading + turn) - Math::sin(heading), Math::cos(heading) - Math::cos(heading + turn)) * side * radius;
				heading += turn;
			}
		}
		const double shortest = MathdotMotion::drive_length(Vector2(), from_heading, at, heading, radius);
		CHECK(shortest <= length + 0.001);
		const PackedVector2Array path = MathdotMotion::drive_path(Vector2(), from_heading, at, heading, radius, 0.01);
		REQUIRE(path.size() > 1);
		// The last step isn't rounded to the end on purpose, so that a wrong path shows.
		const int last = path.size() - 1;
		CHECK(path[last].distance_to(path[last - 1]) < 0.0101);
		double sum = 0.0;
		for (int i = 1; i <= last; i++) {
			sum += path[i].distance_to(path[i - 1]);
		}
		CHECK(sum == doctest::Approx(shortest).epsilon(0.001));
		if (shortest > 0.1) {
			const Vector2 arrival = (path[last] - path[last - 1]).normalized();
			CHECK(arrival.dot(Vector2(Math::cos(heading), Math::sin(heading))) > 0.999);
		}
	}
}

TEST_CASE("[Mathdot][Motion] A pole on a cart balances itself") {
	// The state is position, speed, angle and turning speed of a 1 m pole of 0.1 kg on a cart of 1 kg.
	const double g = 9.8;
	const double cart = 1.0;
	const double pole = 0.1;
	const double half = 0.5;
	const double total = cart + pole;
	const double lever = half * (4.0 / 3.0 - pole / total);
	const PackedFloat64Array change = { 0, 1, 0, 0, 0, 0, -pole * half * g / (total * lever), 0, 0, 0, 0, 1, 0, 0, g / lever, 0 };
	const PackedFloat64Array control = { 0, 1.0 / total + pole * half / (total * total * lever), 0, -1.0 / (total * lever) };
	const PackedFloat64Array gains = MathdotMotion::balance_gains(change, control, { 1, 1, 10, 1 }, { 0.1 }, 1.0 / 60.0);
	REQUIRE(gains.size() == 4);
	for (const double lean : { 5.0, 20.0, 35.0 }) {
		CAPTURE(lean);
		double x = 0.0;
		double v = 0.0;
		double angle = Math::deg_to_rad(lean);
		double turn = 0.0;
		for (int i = 0; i < 60 * 20; i++) {
			const double push = CLAMP(-(gains[0] * x + gains[1] * v + gains[2] * angle + gains[3] * turn), -20.0, 20.0);
			for (int step = 0; step < 20; step++) {
				const double h = 1.0 / 1200.0;
				const double sine = Math::sin(angle);
				const double cosine = Math::cos(angle);
				const double part = (push + pole * half * turn * turn * sine) / total;
				const double turning = (g * sine - cosine * part) / (half * (4.0 / 3.0 - pole * cosine * cosine / total));
				v += h * (part - pole * half * turning * cosine / total);
				turn += h * turning;
				x += h * v;
				angle += h * turn;
			}
		}
		CHECK(Math::abs(angle) < 0.001);
		CHECK(Math::abs(x) < 0.01);
	}
	ERR_PRINT_OFF;
	CHECK(MathdotMotion::balance_gains({ 1 }, { 0 }, { 1 }, { 1 }, 0.1).is_empty()); // The control does nothing.
	CHECK(MathdotMotion::balance_gains({ 1, 2 }, { 1 }, { 1 }, { 1 }, 0.1).is_empty());
	ERR_PRINT_ON;
}

} // namespace TestMathdotMotion
