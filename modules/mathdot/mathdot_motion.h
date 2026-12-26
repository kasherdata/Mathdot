/**************************************************************************/
/*  mathdot_motion.h                                                      */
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

#include "core/math/random_pcg.h"
#include "core/object/ref_counted.h"

// Moves a value to its target like a damped spring. The step is exact, so the motion is the same at any frame rate.
class MathdotSpring : public RefCounted {
	GDCLASS(MathdotSpring, RefCounted);

	Vector3 position;
	Vector3 velocity;
	Vector3 target;
	double frequency = 1.0;
	double damping_ratio = 1.0;

protected:
	static void _bind_methods();

public:
	void set_position(const Vector3 &p_position) { position = p_position; }
	Vector3 get_position() const { return position; }
	void set_velocity(const Vector3 &p_velocity) { velocity = p_velocity; }
	Vector3 get_velocity() const { return velocity; }
	void set_target(const Vector3 &p_target) { target = p_target; }
	Vector3 get_target() const { return target; }
	void set_frequency(double p_frequency);
	double get_frequency() const { return frequency; }
	void set_damping_ratio(double p_ratio);
	double get_damping_ratio() const { return damping_ratio; }

	Vector3 advance(double p_delta);
};

// The fastest move with a limited speed and acceleration, that stops exactly at its end.
class MathdotMove : public RefCounted {
	GDCLASS(MathdotMove, RefCounted);

	struct Axis {
		double start = 0.0;
		double start_velocity = 0.0;
		double end = 0.0;
		double acceleration[2] = {}; // Of the first and the last part. In between, the speed is constant.
		double time[3] = {};

		double duration() const { return time[0] + time[1] + time[2]; }
		void plan(double p_from, double p_to, double p_velocity, double p_max_speed, double p_max_acceleration);
		void sample(double p_time, double &r_position, double &r_velocity) const;
	};

	Axis axes[3];
	double duration = 0.0;

protected:
	static void _bind_methods();

public:
	void plan(const Vector3 &p_from, const Vector3 &p_to, const Vector3 &p_velocity, double p_max_speed, double p_max_acceleration);
	double get_duration() const { return duration; }
	Vector3 get_position(double p_time) const;
	Vector3 get_velocity(double p_time) const;
};

// Natural, random sway of the same size at any frame rate (an Ornstein-Uhlenbeck process).
class MathdotSway : public RefCounted {
	GDCLASS(MathdotSway, RefCounted);

	Vector3 position;
	double size = 1.0;
	double pull = 1.0;
	uint64_t seed = 0;
	RandomPCG random;

protected:
	static void _bind_methods();

public:
	void set_position(const Vector3 &p_position) { position = p_position; }
	Vector3 get_position() const { return position; }
	void set_size(double p_size) { size = p_size; }
	double get_size() const { return size; }
	void set_pull(double p_pull);
	double get_pull() const { return pull; }
	void set_seed(uint64_t p_seed);
	uint64_t get_seed() const { return seed; }

	Vector3 advance(double p_delta);

	MathdotSway();
};

// Follows a shaky signal without trailing behind it (a Kalman filter for constant velocity).
class MathdotTracker : public RefCounted {
	GDCLASS(MathdotTracker, RefCounted);

	Vector3 position;
	Vector3 velocity;
	double noise = 0.002;
	double agility = 5.0;
	// How uncertain the position and the velocity are, and how the two are related.
	double position_variance = 0.0;
	double velocity_variance = 0.0;
	double covariance = 0.0;
	bool started = false;

	void _predict(double p_delta);

protected:
	static void _bind_methods();

public:
	void set_noise(double p_noise);
	double get_noise() const { return noise; }
	void set_agility(double p_agility);
	double get_agility() const { return agility; }

	Vector3 update(const Vector3 &p_measured, double p_delta);
	Vector3 skip(double p_delta);
	Vector3 predict(double p_ahead) const { return position + velocity * p_ahead; }
	void reset() { started = false; }
	Vector3 get_position() const { return position; }
	Vector3 get_velocity() const { return velocity; }
};

// Clocks that pull each other into a rhythm, for walks with any number of legs (the Kuramoto model).
class MathdotGait : public RefCounted {
	GDCLASS(MathdotGait, RefCounted);

	PackedFloat64Array offsets;
	PackedFloat64Array phases;
	double speed = 1.0;
	double coupling = 6.0;

protected:
	static void _bind_methods();

public:
	void set_offsets(const PackedFloat64Array &p_offsets);
	PackedFloat64Array get_offsets() const { return offsets; }
	void set_phases(const PackedFloat64Array &p_phases);
	PackedFloat64Array get_phases() const { return phases; }
	void set_speed(double p_speed) { speed = p_speed; }
	double get_speed() const { return speed; }
	void set_coupling(double p_coupling) { coupling = p_coupling; }
	double get_coupling() const { return coupling; }

	void scatter(uint64_t p_seed);
	PackedFloat64Array advance(double p_delta);
	double get_error() const;
};

// A body without any forces on it, that tumbles as it does in reality.
class MathdotSpin : public RefCounted {
	GDCLASS(MathdotSpin, RefCounted);

	Vector3 inertia = Vector3(1, 1, 1);
	double momentum[3] = {}; // Along the axes of the body.
	double turn[4] = { 0, 0, 0, 1 }; // The rotation in 64 bits.

	void _spin(int p_axis, double p_time);

protected:
	static void _bind_methods();

public:
	void set_rotation(const Quaternion &p_rotation);
	Quaternion get_rotation() const;
	void set_inertia(const Vector3 &p_inertia);
	Vector3 get_inertia() const { return inertia; }
	void set_angular_velocity(const Vector3 &p_velocity);
	Vector3 get_angular_velocity() const;
	Vector3 get_angular_momentum() const;

	void apply_torque_impulse(const Vector3 &p_impulse);
	Quaternion advance(double p_delta);
	static Vector3 box_inertia(const Vector3 &p_size, double p_mass);
};

// Formulas for aiming, steering and balancing.
class MathdotMotion : public RefCounted {
	GDCLASS(MathdotMotion, RefCounted);

protected:
	static void _bind_methods();

public:
	static double intercept_time(const Vector3 &p_offset, const Vector3 &p_relative_velocity, double p_speed, const Vector3 &p_gravity);
	static Vector3 intercept_direction(const Vector3 &p_offset, const Vector3 &p_relative_velocity, double p_speed, const Vector3 &p_gravity);

	static double drive_length(const Vector2 &p_from, double p_from_angle, const Vector2 &p_to, double p_to_angle, double p_radius);
	static PackedVector2Array drive_path(const Vector2 &p_from, double p_from_angle, const Vector2 &p_to, double p_to_angle, double p_radius, double p_spacing);

	static PackedVector3Array curve(const Vector3 &p_velocity, const Vector3 &p_acceleration, const Vector3 &p_turning, double p_delta);
	static Vector3 stay_safe(const Vector3 &p_push, const Vector3 &p_velocity, const PackedVector3Array &p_directions, const PackedFloat64Array &p_gaps, double p_braking, double p_max_push, double p_delta);

	static PackedFloat64Array balance_gains(const PackedFloat64Array &p_change, const PackedFloat64Array &p_control, const PackedFloat64Array &p_state_cost, const PackedFloat64Array &p_control_cost, double p_delta);
};
