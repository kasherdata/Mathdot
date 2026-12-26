/**************************************************************************/
/*  mathdot_motion.cpp                                                    */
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


#include "mathdot_motion.h"

#include "core/object/class_db.h"

static constexpr double UNREACHABLE = -1.0;

// MathdotSpring

void MathdotSpring::set_frequency(double p_frequency) {
	ERR_FAIL_COND_MSG(!(p_frequency >= 0.0), "The frequency can't be negative.");
	frequency = p_frequency;
}

void MathdotSpring::set_damping_ratio(double p_ratio) {
	ERR_FAIL_COND_MSG(!(p_ratio >= 0.0), "The damping ratio can't be negative.");
	damping_ratio = p_ratio;
}

Vector3 MathdotSpring::advance(double p_delta) {
	ERR_FAIL_COND_V(!(p_delta >= 0.0), position);
	// The solution of x'' = -2 z w x' - w^2 x, written as x = c x0 + s v0.
	const double w = Math::TAU * frequency;
	const double z = damping_ratio;
	const double decay = z * w;
	double c; // Position from position.
	double s; // Position from velocity.
	if (w * p_delta < 1e-9) {
		c = 1.0;
		s = p_delta;
	} else if (Math::abs(z - 1.0) < 1e-6) {
		const double e = Math::exp(-decay * p_delta);
		c = e * (1.0 + decay * p_delta);
		s = e * p_delta;
	} else if (z < 1.0) {
		const double e = Math::exp(-decay * p_delta);
		const double swing = w * Math::sqrt(1.0 - z * z);
		s = e * Math::sin(swing * p_delta) / swing;
		c = e * Math::cos(swing * p_delta) + decay * s;
	} else {
		// Two plain exponentials. The slow one is written so that it doesn't lose digits with much damping.
		const double root = w * Math::sqrt(z * z - 1.0);
		const double fast = decay + root;
		const double slow = w * w / fast;
		const double e_slow = Math::exp(-slow * p_delta);
		const double e_fast = Math::exp(-fast * p_delta);
		s = (e_slow - e_fast) / (2.0 * root);
		c = (fast * e_slow - slow * e_fast) / (2.0 * root);
	}
	const Vector3 offset = position - target;
	const Vector3 next = offset * c + velocity * s;
	velocity = velocity * (c - 2.0 * decay * s) - offset * (w * w * s);
	position = target + next;
	return position;
}

void MathdotSpring::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_position", "position"), &MathdotSpring::set_position);
	ClassDB::bind_method(D_METHOD("get_position"), &MathdotSpring::get_position);
	ClassDB::bind_method(D_METHOD("set_velocity", "velocity"), &MathdotSpring::set_velocity);
	ClassDB::bind_method(D_METHOD("get_velocity"), &MathdotSpring::get_velocity);
	ClassDB::bind_method(D_METHOD("set_target", "target"), &MathdotSpring::set_target);
	ClassDB::bind_method(D_METHOD("get_target"), &MathdotSpring::get_target);
	ClassDB::bind_method(D_METHOD("set_frequency", "frequency"), &MathdotSpring::set_frequency);
	ClassDB::bind_method(D_METHOD("get_frequency"), &MathdotSpring::get_frequency);
	ClassDB::bind_method(D_METHOD("set_damping_ratio", "damping_ratio"), &MathdotSpring::set_damping_ratio);
	ClassDB::bind_method(D_METHOD("get_damping_ratio"), &MathdotSpring::get_damping_ratio);
	ClassDB::bind_method(D_METHOD("advance", "delta"), &MathdotSpring::advance);

	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "position"), "set_position", "get_position");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "velocity"), "set_velocity", "get_velocity");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "target"), "set_target", "get_target");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "frequency"), "set_frequency", "get_frequency");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "damping_ratio"), "set_damping_ratio", "get_damping_ratio");
}

// MathdotMove

void MathdotMove::Axis::plan(double p_from, double p_to, double p_velocity, double p_max_speed, double p_max_acceleration) {
	const double a = p_max_acceleration;
	start = p_from;
	start_velocity = p_velocity;
	end = p_to;
	// Where it would stop if it braked now decides the direction.
	const double stop = p_from + p_velocity * Math::abs(p_velocity) / (2.0 * a);
	const double sign = p_to >= stop ? 1.0 : -1.0;
	const double distance = (p_to - p_from) * sign;
	const double v = p_velocity * sign;
	// Speed up to the peak, cruise if it is limited, and brake. If it starts too fast, the first part slows it down to the limit.
	double peak = Math::sqrt(MAX(0.0, a * distance + 0.5 * v * v));
	double cruise = 0.0;
	if (peak > p_max_speed) {
		peak = p_max_speed;
		const double first = (peak + v) * 0.5 * Math::abs(peak - v) / a;
		cruise = MAX(0.0, (distance - first - 0.5 * peak * peak / a) / peak);
	}
	peak = v <= p_max_speed ? MAX(peak, v) : peak;
	acceleration[0] = (peak >= v ? a : -a) * sign;
	time[0] = Math::abs(peak - v) / a;
	time[1] = cruise;
	acceleration[1] = -a * sign;
	time[2] = peak / a;
}

void MathdotMove::Axis::sample(double p_time, double &r_position, double &r_velocity) const {
	if (p_time <= 0.0) {
		r_position = start;
		r_velocity = start_velocity;
		return;
	}
	if (p_time >= duration()) {
		r_position = end;
		r_velocity = 0.0;
		return;
	}
	const double from_end = duration() - p_time;
	if (from_end <= time[2]) {
		// Counted from the end, so that it arrives exactly.
		r_velocity = -acceleration[1] * from_end;
		r_position = end + 0.5 * acceleration[1] * from_end * from_end;
		return;
	}
	const double t = MIN(p_time, time[0]);
	r_velocity = start_velocity + acceleration[0] * t;
	r_position = start + (start_velocity + 0.5 * acceleration[0] * t) * t + r_velocity * MAX(0.0, p_time - time[0]);
}

void MathdotMove::plan(const Vector3 &p_from, const Vector3 &p_to, const Vector3 &p_velocity, double p_max_speed, double p_max_acceleration) {
	ERR_FAIL_COND_MSG(!(p_max_speed > 0.0) || !(p_max_acceleration > 0.0), "The maximum speed and acceleration must be above 0.");
	ERR_FAIL_COND(!p_from.is_finite() || !p_to.is_finite() || !p_velocity.is_finite());
	// Share the limits between the axes, so that they also hold for the whole move.
	const Vector3 change = (p_to - p_from).abs();
	Vector3 share = change + p_velocity.abs() * p_velocity.length() / p_max_acceleration;
	share = share.length() > 0.0 ? share.normalized() : Vector3(1, 1, 1).normalized();
	duration = 0.0;
	for (int i = 0; i < 3; i++) {
		if (change[i] == 0.0 && p_velocity[i] == 0.0) {
			axes[i] = Axis();
			axes[i].start = p_from[i];
			axes[i].end = p_to[i];
			continue;
		}
		axes[i].plan(p_from[i], p_to[i], p_velocity[i], p_max_speed * share[i], p_max_acceleration * share[i]);
		duration = MAX(duration, axes[i].duration());
	}
	// Slow the other axes down until all of them arrive together. A weaker push never makes a move shorter.
	for (int i = 0; i < 3; i++) {
		if (axes[i].duration() == 0.0 || axes[i].duration() >= duration * (1.0 - 1e-12)) {
			continue;
		}
		double low = 0.0;
		double high = 1.0;
		for (int step = 0; step < 60; step++) {
			const double middle = (low + high) * 0.5;
			Axis axis;
			axis.plan(p_from[i], p_to[i], p_velocity[i], p_max_speed * share[i], p_max_acceleration * share[i] * middle);
			if (axis.duration() <= duration) {
				high = middle;
				axes[i] = axis;
			} else {
				low = middle;
			}
		}
	}
}

Vector3 MathdotMove::get_position(double p_time) const {
	double position[3];
	double velocity[3];
	for (int i = 0; i < 3; i++) {
		axes[i].sample(p_time, position[i], velocity[i]);
	}
	return Vector3(position[0], position[1], position[2]);
}

Vector3 MathdotMove::get_velocity(double p_time) const {
	double position[3];
	double velocity[3];
	for (int i = 0; i < 3; i++) {
		axes[i].sample(p_time, position[i], velocity[i]);
	}
	return Vector3(velocity[0], velocity[1], velocity[2]);
}

void MathdotMove::_bind_methods() {
	ClassDB::bind_method(D_METHOD("plan", "from", "to", "velocity", "max_speed", "max_acceleration"), &MathdotMove::plan);
	ClassDB::bind_method(D_METHOD("get_duration"), &MathdotMove::get_duration);
	ClassDB::bind_method(D_METHOD("get_position", "time"), &MathdotMove::get_position);
	ClassDB::bind_method(D_METHOD("get_velocity", "time"), &MathdotMove::get_velocity);
}

// MathdotSway

void MathdotSway::set_pull(double p_pull) {
	ERR_FAIL_COND_MSG(!(p_pull >= 0.0), "The pull can't be negative.");
	pull = p_pull;
}

void MathdotSway::set_seed(uint64_t p_seed) {
	seed = p_seed;
	random.seed(p_seed);
}

Vector3 MathdotSway::advance(double p_delta) {
	ERR_FAIL_COND_V(!(p_delta >= 0.0), position);
	const double kept = Math::exp(-pull * p_delta);
	const double push = size * Math::sqrt(1.0 - kept * kept);
	for (int i = 0; i < 3; i++) {
		position[i] = kept * position[i] + push * random.randfn(0.0, 1.0);
	}
	return position;
}

MathdotSway::MathdotSway() {
	random.seed(0);
}

void MathdotSway::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_position", "position"), &MathdotSway::set_position);
	ClassDB::bind_method(D_METHOD("get_position"), &MathdotSway::get_position);
	ClassDB::bind_method(D_METHOD("set_size", "size"), &MathdotSway::set_size);
	ClassDB::bind_method(D_METHOD("get_size"), &MathdotSway::get_size);
	ClassDB::bind_method(D_METHOD("set_pull", "pull"), &MathdotSway::set_pull);
	ClassDB::bind_method(D_METHOD("get_pull"), &MathdotSway::get_pull);
	ClassDB::bind_method(D_METHOD("set_seed", "seed"), &MathdotSway::set_seed);
	ClassDB::bind_method(D_METHOD("get_seed"), &MathdotSway::get_seed);
	ClassDB::bind_method(D_METHOD("advance", "delta"), &MathdotSway::advance);

	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "position"), "set_position", "get_position");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "size"), "set_size", "get_size");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "pull"), "set_pull", "get_pull");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "seed"), "set_seed", "get_seed");
}

// MathdotTracker

void MathdotTracker::set_noise(double p_noise) {
	ERR_FAIL_COND_MSG(!(p_noise > 0.0), "The noise must be above 0.");
	noise = p_noise;
}

void MathdotTracker::set_agility(double p_agility) {
	ERR_FAIL_COND_MSG(!(p_agility > 0.0), "The agility must be above 0.");
	agility = p_agility;
}

void MathdotTracker::_predict(double p_delta) {
	const double d = p_delta;
	// The acceleration is unknown, and as large as the agility for about a tenth of a second at a time.
	const double q = agility * agility * 0.1;
	position += velocity * d;
	position_variance += 2.0 * d * covariance + d * d * velocity_variance + q * d * d * d / 3.0;
	covariance += d * velocity_variance + q * d * d / 2.0;
	velocity_variance += q * d;
}

Vector3 MathdotTracker::update(const Vector3 &p_measured, double p_delta) {
	ERR_FAIL_COND_V(!(p_delta >= 0.0) || !p_measured.is_finite(), position);
	if (!started) {
		started = true;
		position = p_measured;
		velocity = Vector3();
		position_variance = noise * noise;
		// It could already be moving.
		velocity_variance = agility * agility * 0.1;
		covariance = 0.0;
		return position;
	}
	_predict(p_delta);
	const double total = position_variance + noise * noise;
	const double gain = position_variance / total;
	const double velocity_gain = covariance / total;
	const Vector3 miss = p_measured - position;
	position += miss * gain;
	velocity += miss * velocity_gain;
	velocity_variance -= velocity_gain * covariance;
	covariance *= 1.0 - gain;
	position_variance *= 1.0 - gain;
	return position;
}

Vector3 MathdotTracker::skip(double p_delta) {
	ERR_FAIL_COND_V(!(p_delta >= 0.0), position);
	if (started) {
		_predict(p_delta);
	}
	return position;
}

void MathdotTracker::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_noise", "noise"), &MathdotTracker::set_noise);
	ClassDB::bind_method(D_METHOD("get_noise"), &MathdotTracker::get_noise);
	ClassDB::bind_method(D_METHOD("set_agility", "agility"), &MathdotTracker::set_agility);
	ClassDB::bind_method(D_METHOD("get_agility"), &MathdotTracker::get_agility);
	ClassDB::bind_method(D_METHOD("update", "measured", "delta"), &MathdotTracker::update);
	ClassDB::bind_method(D_METHOD("skip", "delta"), &MathdotTracker::skip);
	ClassDB::bind_method(D_METHOD("predict", "ahead"), &MathdotTracker::predict);
	ClassDB::bind_method(D_METHOD("reset"), &MathdotTracker::reset);
	ClassDB::bind_method(D_METHOD("get_position"), &MathdotTracker::get_position);
	ClassDB::bind_method(D_METHOD("get_velocity"), &MathdotTracker::get_velocity);

	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "noise"), "set_noise", "get_noise");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "agility"), "set_agility", "get_agility");
}

// MathdotGait

void MathdotGait::set_offsets(const PackedFloat64Array &p_offsets) {
	offsets = p_offsets;
	// Legs that are new start in step with the first one. Lost legs are dropped.
	const int old_count = phases.size();
	phases.resize(offsets.size());
	double *w = phases.ptrw();
	for (int i = old_count; i < phases.size(); i++) {
		w[i] = i == 0 ? Math::fposmod(offsets[0], 1.0) : Math::fposmod(w[0] - offsets[0] + offsets[i], 1.0);
	}
}

void MathdotGait::set_phases(const PackedFloat64Array &p_phases) {
	ERR_FAIL_COND_MSG(p_phases.size() != offsets.size(), "There must be as many phases as offsets.");
	phases = p_phases;
}

void MathdotGait::scatter(uint64_t p_seed) {
	RandomPCG random(p_seed);
	double *w = phases.ptrw();
	for (int i = 0; i < phases.size(); i++) {
		w[i] = random.randd();
	}
}

PackedFloat64Array MathdotGait::advance(double p_delta) {
	ERR_FAIL_COND_V(!(p_delta >= 0.0), phases);
	const int count = phases.size();
	if (count == 0) {
		return phases;
	}
	// Each leg is pulled by the average of all legs, measured from where it should be. Small steps keep long frames stable.
	const int steps = CLAMP((int)Math::ceil(p_delta * MAX(Math::abs(coupling), 1.0) * 4.0), 1, 1000);
	const double h = p_delta / steps;
	double *w = phases.ptrw();
	const double *offset = offsets.ptr();
	for (int step = 0; step < steps; step++) {
		double x = 0.0;
		double y = 0.0;
		for (int i = 0; i < count; i++) {
			const double angle = Math::TAU * (w[i] - offset[i]);
			x += Math::cos(angle);
			y += Math::sin(angle);
		}
		x /= count;
		y /= count;
		for (int i = 0; i < count; i++) {
			const double angle = Math::TAU * (w[i] - offset[i]);
			const double pull = coupling * (y * Math::cos(angle) - x * Math::sin(angle)) / Math::TAU;
			w[i] = Math::fposmod(w[i] + h * (speed + pull), 1.0);
		}
	}
	return phases;
}

double MathdotGait::get_error() const {
	double x = 0.0;
	double y = 0.0;
	for (int i = 0; i < phases.size(); i++) {
		x += Math::cos(Math::TAU * (phases[i] - offsets[i]));
		y += Math::sin(Math::TAU * (phases[i] - offsets[i]));
	}
	const double middle = Math::atan2(y, x) / Math::TAU;
	double worst = 0.0;
	for (int i = 0; i < phases.size(); i++) {
		const double off = Math::fposmod(phases[i] - offsets[i] - middle + 0.5, 1.0) - 0.5;
		worst = MAX(worst, Math::abs(off));
	}
	return worst;
}

void MathdotGait::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_offsets", "offsets"), &MathdotGait::set_offsets);
	ClassDB::bind_method(D_METHOD("get_offsets"), &MathdotGait::get_offsets);
	ClassDB::bind_method(D_METHOD("set_phases", "phases"), &MathdotGait::set_phases);
	ClassDB::bind_method(D_METHOD("get_phases"), &MathdotGait::get_phases);
	ClassDB::bind_method(D_METHOD("set_speed", "speed"), &MathdotGait::set_speed);
	ClassDB::bind_method(D_METHOD("get_speed"), &MathdotGait::get_speed);
	ClassDB::bind_method(D_METHOD("set_coupling", "coupling"), &MathdotGait::set_coupling);
	ClassDB::bind_method(D_METHOD("get_coupling"), &MathdotGait::get_coupling);
	ClassDB::bind_method(D_METHOD("scatter", "seed"), &MathdotGait::scatter);
	ClassDB::bind_method(D_METHOD("advance", "delta"), &MathdotGait::advance);
	ClassDB::bind_method(D_METHOD("get_error"), &MathdotGait::get_error);

	ADD_PROPERTY(PropertyInfo(Variant::PACKED_FLOAT64_ARRAY, "offsets"), "set_offsets", "get_offsets");
	ADD_PROPERTY(PropertyInfo(Variant::PACKED_FLOAT64_ARRAY, "phases"), "set_phases", "get_phases");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "speed"), "set_speed", "get_speed");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "coupling"), "set_coupling", "get_coupling");
}

// MathdotSpin

void MathdotSpin::set_rotation(const Quaternion &p_rotation) {
	ERR_FAIL_COND_MSG(!p_rotation.is_normalized(), "The rotation must be normalized.");
	const Vector3 kept = get_angular_momentum();
	turn[0] = p_rotation.x;
	turn[1] = p_rotation.y;
	turn[2] = p_rotation.z;
	turn[3] = p_rotation.w;
	const Vector3 local = p_rotation.xform_inv(kept);
	momentum[0] = local.x;
	momentum[1] = local.y;
	momentum[2] = local.z;
}

Quaternion MathdotSpin::get_rotation() const {
	return Quaternion(turn[0], turn[1], turn[2], turn[3]).normalized();
}

void MathdotSpin::set_inertia(const Vector3 &p_inertia) {
	ERR_FAIL_COND_MSG(!(p_inertia.x > 0.0 && p_inertia.y > 0.0 && p_inertia.z > 0.0), "The inertia must be above 0 along every axis.");
	const Vector3 kept = get_angular_velocity();
	inertia = p_inertia;
	set_angular_velocity(kept);
}

void MathdotSpin::set_angular_velocity(const Vector3 &p_velocity) {
	const Vector3 local = get_rotation().xform_inv(p_velocity);
	for (int i = 0; i < 3; i++) {
		momentum[i] = local[i] * inertia[i];
	}
}

Vector3 MathdotSpin::get_angular_velocity() const {
	return get_rotation().xform(Vector3(momentum[0] / inertia.x, momentum[1] / inertia.y, momentum[2] / inertia.z));
}

Vector3 MathdotSpin::get_angular_momentum() const {
	return get_rotation().xform(Vector3(momentum[0], momentum[1], momentum[2]));
}

void MathdotSpin::apply_torque_impulse(const Vector3 &p_impulse) {
	const Vector3 local = get_rotation().xform_inv(p_impulse);
	for (int i = 0; i < 3; i++) {
		momentum[i] += local[i];
	}
}

void MathdotSpin::_spin(int p_axis, double p_time) {
	const double angle = p_time * momentum[p_axis] / inertia[p_axis];
	const int b = (p_axis + 1) % 3;
	const int c = (p_axis + 2) % 3;
	// The momentum stays where it is in the world, so it turns the other way as seen from the body.
	const double cosine = Math::cos(angle);
	const double sine = Math::sin(angle);
	const double mb = momentum[b];
	const double mc = momentum[c];
	momentum[b] = cosine * mb + sine * mc;
	momentum[c] = cosine * mc - sine * mb;
	// Turn the body: multiply by the quaternion of a rotation around its own axis.
	const double half_cosine = Math::cos(angle * 0.5);
	const double half_sine = Math::sin(angle * 0.5);
	const double qa = turn[p_axis];
	const double qb = turn[b];
	const double qc = turn[c];
	const double qw = turn[3];
	turn[p_axis] = qa * half_cosine + qw * half_sine;
	turn[b] = qb * half_cosine + qc * half_sine;
	turn[c] = qc * half_cosine - qb * half_sine;
	turn[3] = qw * half_cosine - qa * half_sine;
}

Quaternion MathdotSpin::advance(double p_delta) {
	ERR_FAIL_COND_V(!Math::is_finite(p_delta), get_rotation());
	_spin(0, p_delta * 0.5);
	_spin(1, p_delta * 0.5);
	_spin(2, p_delta);
	_spin(1, p_delta * 0.5);
	_spin(0, p_delta * 0.5);
	const double length = Math::sqrt(turn[0] * turn[0] + turn[1] * turn[1] + turn[2] * turn[2] + turn[3] * turn[3]);
	for (double &part : turn) {
		part /= length;
	}
	return get_rotation();
}

Vector3 MathdotSpin::box_inertia(const Vector3 &p_size, double p_mass) {
	const Vector3 squared = p_size * p_size;
	return Vector3(squared.y + squared.z, squared.x + squared.z, squared.x + squared.y) * (p_mass / 12.0);
}

void MathdotSpin::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_rotation", "rotation"), &MathdotSpin::set_rotation);
	ClassDB::bind_method(D_METHOD("get_rotation"), &MathdotSpin::get_rotation);
	ClassDB::bind_method(D_METHOD("set_inertia", "inertia"), &MathdotSpin::set_inertia);
	ClassDB::bind_method(D_METHOD("get_inertia"), &MathdotSpin::get_inertia);
	ClassDB::bind_method(D_METHOD("set_angular_velocity", "angular_velocity"), &MathdotSpin::set_angular_velocity);
	ClassDB::bind_method(D_METHOD("get_angular_velocity"), &MathdotSpin::get_angular_velocity);
	ClassDB::bind_method(D_METHOD("get_angular_momentum"), &MathdotSpin::get_angular_momentum);
	ClassDB::bind_method(D_METHOD("apply_torque_impulse", "impulse"), &MathdotSpin::apply_torque_impulse);
	ClassDB::bind_method(D_METHOD("advance", "delta"), &MathdotSpin::advance);
	ClassDB::bind_static_method("MathdotSpin", D_METHOD("box_inertia", "size", "mass"), &MathdotSpin::box_inertia);

	ADD_PROPERTY(PropertyInfo(Variant::QUATERNION, "rotation"), "set_rotation", "get_rotation");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "inertia"), "set_inertia", "get_inertia");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "angular_velocity"), "set_angular_velocity", "get_angular_velocity");
}

// MathdotMotion

// Finds the first time after 0 at which a polynomial of degree 4 or less becomes 0, or -1.
// Between two extremes in a row, a polynomial crosses 0 at most once. The extremes are the roots of its derivative.
static int find_roots(const double *p_coefficients, int p_degree, double p_from, double p_to, double *r_roots) {
	auto value = [&](double p_x) {
		double sum = 0.0;
		for (int i = p_degree; i >= 0; i--) {
			sum = sum * p_x + p_coefficients[i];
		}
		return sum;
	};
	if (p_degree == 0) {
		return 0;
	}
	double derivative[4];
	for (int i = 0; i < p_degree; i++) {
		derivative[i] = p_coefficients[i + 1] * (i + 1);
	}
	double stops[6];
	int stop_count = 0;
	stops[stop_count++] = p_from;
	stop_count += find_roots(derivative, p_degree - 1, p_from, p_to, stops + 1);
	stops[stop_count++] = p_to;
	int count = 0;
	for (int i = 0; i + 1 < stop_count; i++) {
		double low = stops[i];
		double high = stops[i + 1];
		const double at_low = value(low);
		const double at_high = value(high);
		if (at_high == 0.0) {
			r_roots[count++] = high;
			continue;
		}
		if (at_low == 0.0 || (at_low < 0.0) == (at_high < 0.0)) {
			continue;
		}
		for (int step = 0; step < 200; step++) {
			const double middle = (low + high) * 0.5;
			if (middle <= low || middle >= high) {
				break;
			}
			if ((value(middle) < 0.0) == (at_low < 0.0)) {
				low = middle;
			} else {
				high = middle;
			}
		}
		r_roots[count++] = (low + high) * 0.5;
	}
	return count;
}

double MathdotMotion::intercept_time(const Vector3 &p_offset, const Vector3 &p_relative_velocity, double p_speed, const Vector3 &p_gravity) {
	ERR_FAIL_COND_V(!p_offset.is_finite() || !p_relative_velocity.is_finite() || !p_gravity.is_finite() || !(p_speed >= 0.0), UNREACHABLE);
	double c[5] = {};
	for (int i = 0; i < 3; i++) {
		const double d = p_offset[i];
		const double u = p_relative_velocity[i];
		const double g = p_gravity[i];
		c[0] += d * d;
		c[1] += 2.0 * d * u;
		c[2] += u * u - d * g;
		c[3] -= u * g;
		c[4] += 0.25 * g * g;
	}
	c[2] -= p_speed * p_speed;
	if (c[0] == 0.0) {
		return 0.0;
	}
	int degree = 4;
	while (degree > 0 && c[degree] == 0.0) {
		degree--;
	}
	if (degree == 0) {
		return UNREACHABLE;
	}
	// No root is larger than this (Fujiwara's bound).
	double limit = 0.0;
	for (int i = 0; i < degree; i++) {
		limit = MAX(limit, Math::pow(Math::abs(c[i] / c[degree]), 1.0 / (degree - i)));
	}
	double roots[5];
	const int count = find_roots(c, degree, 0.0, limit * 2.0, roots);
	return count > 0 && Math::is_finite(roots[0]) ? roots[0] : UNREACHABLE;
}

Vector3 MathdotMotion::intercept_direction(const Vector3 &p_offset, const Vector3 &p_relative_velocity, double p_speed, const Vector3 &p_gravity) {
	const double time = intercept_time(p_offset, p_relative_velocity, p_speed, p_gravity);
	if (time <= 0.0) {
		return Vector3();
	}
	return (p_offset / time + p_relative_velocity - p_gravity * (0.5 * time)).normalized();
}

// The shortest way for something that can only turn in circles of a given radius. It is always two arcs with a line or
// a third arc in between.
struct Drive {
	double parts[3] = {}; // Two arcs in radians, and the middle one in radians, or in radii if it is a line.
	int turns[3] = {}; // 1 is left (counterclockwise with Y up), -1 is right, 0 is a line.
	double length = Math::INF;
};

static Drive find_drive(double p_x, double p_y, double p_from, double p_to) {
	// The positions only have 32 bits. Without some tolerance, a drive that ends a hair too early would take a full circle more.
	auto turn = [](double p_angle) {
		const double angle = Math::fposmod(p_angle, Math::TAU);
		return Math::TAU - angle < 1e-5 ? 0.0 : angle;
	};
	Drive best;
	auto offer = [&](double p_first, double p_middle, double p_last, int p_a, int p_b, int p_c) {
		const double length = p_first + p_middle + p_last;
		if (length < best.length) {
			best.length = length;
			best.parts[0] = p_first;
			best.parts[1] = p_middle;
			best.parts[2] = p_last;
			best.turns[0] = p_a;
			best.turns[1] = p_b;
			best.turns[2] = p_c;
		}
	};
	const double from_x = Math::cos(p_from);
	const double from_y = Math::sin(p_from);
	const double to_x = Math::cos(p_to);
	const double to_y = Math::sin(p_to);
	for (const int first : { 1, -1 }) {
		for (const int last : { 1, -1 }) {
			// The centers of the two circles.
			const double x = p_x - last * to_y + first * from_y;
			const double y = p_y + last * to_x - first * from_x;
			const double squared = x * x + y * y;
			const double angle = Math::atan2(y, x);
			if (first == last) {
				const double heading = squared > 1e-10 ? angle : p_from;
				offer(turn(first * (heading - p_from)), Math::sqrt(squared), turn(first * (p_to - heading)), first, 0, last);
				// Three circles in a row.
				if (squared <= 16.0 && squared > 1e-10) {
					const double middle = Math::TAU - 2.0 * Math::asin(MIN(1.0, Math::sqrt(squared) / 4.0));
					// The direction in which it leaves the first circle.
					const double leave = angle + first * middle * 0.5;
					const double begin = turn(first * (leave - p_from));
					const double after = leave - first * middle;
					offer(begin, middle, turn(first * (p_to - after)), first, -first, first);
				}
			} else if (squared >= 4.0 - 1e-5) {
				const double line = Math::sqrt(MAX(0.0, squared - 4.0));
				const double heading = angle + first * Math::atan2(2.0, line);
				offer(turn(first * (heading - p_from)), line, turn(last * (p_to - heading)), first, 0, last);
			}
		}
	}
	return best;
}

double MathdotMotion::drive_length(const Vector2 &p_from, double p_from_angle, const Vector2 &p_to, double p_to_angle, double p_radius) {
	ERR_FAIL_COND_V_MSG(!(p_radius > 0.0), 0.0, "The radius must be above 0.");
	const Drive drive = find_drive(((double)p_to.x - p_from.x) / p_radius, ((double)p_to.y - p_from.y) / p_radius, p_from_angle, p_to_angle);
	return drive.length * p_radius;
}

PackedVector2Array MathdotMotion::drive_path(const Vector2 &p_from, double p_from_angle, const Vector2 &p_to, double p_to_angle, double p_radius, double p_spacing) {
	PackedVector2Array points;
	ERR_FAIL_COND_V_MSG(!(p_radius > 0.0) || !(p_spacing > 0.0), points, "The radius and the spacing must be above 0.");
	const Drive drive = find_drive(((double)p_to.x - p_from.x) / p_radius, ((double)p_to.y - p_from.y) / p_radius, p_from_angle, p_to_angle);
	const double steps = Math::ceil(drive.length * p_radius / p_spacing);
	ERR_FAIL_COND_V_MSG(!(steps < 10000000.0), points, "The spacing is too small for a path of this length.");
	const int count = MAX(1, (int)steps);
	points.resize(count + 1);
	Vector2 *w = points.ptrw();
	for (int i = 0; i <= count; i++) {
		double left = drive.length * i / count;
		double x = 0.0;
		double y = 0.0;
		double angle = p_from_angle;
		for (int part = 0; part < 3; part++) {
			const double run = MIN(left, drive.parts[part]);
			left -= run;
			if (drive.turns[part] == 0) {
				x += Math::cos(angle) * run;
				y += Math::sin(angle) * run;
			} else {
				const int side = drive.turns[part];
				x += side * (Math::sin(angle + side * run) - Math::sin(angle));
				y -= side * (Math::cos(angle + side * run) - Math::cos(angle));
				angle += side * run;
			}
		}
		w[i] = Vector2(p_from.x + x * p_radius, p_from.y + y * p_radius);
	}
	w[count] = p_to;
	return points;
}

PackedFloat64Array MathdotMotion::balance_gains(const PackedFloat64Array &p_change, const PackedFloat64Array &p_control, const PackedFloat64Array &p_state_cost, const PackedFloat64Array &p_control_cost, double p_delta) {
	PackedFloat64Array gains;
	const int n = p_state_cost.size();
	const int m = p_control_cost.size();
	ERR_FAIL_COND_V_MSG(n == 0 || m == 0 || n > 32 || m > 32, gains, "There must be 1 to 32 costs for the state, and for the control.");
	ERR_FAIL_COND_V_MSG(p_change.size() != n * n, gains, "The change must have as many rows and columns as there are state costs.");
	ERR_FAIL_COND_V_MSG(p_control.size() != n * m, gains, "The control must have a row for each state cost, and a column for each control cost.");
	ERR_FAIL_COND_V(!(p_delta > 0.0), gains);
	for (int i = 0; i < m; i++) {
		ERR_FAIL_COND_V_MSG(!(p_control_cost[i] > 0.0), gains, "The control costs must be above 0.");
	}

	typedef LocalVector<double> Matrix;
	auto multiply = [](const Matrix &p_a, const Matrix &p_b, int p_rows, int p_inner, int p_columns, Matrix &r_result) {
		r_result.resize(p_rows * p_columns);
		for (int i = 0; i < p_rows; i++) {
			for (int j = 0; j < p_columns; j++) {
				double sum = 0.0;
				for (int k = 0; k < p_inner; k++) {
					sum += p_a[i * p_inner + k] * p_b[k * p_columns + j];
				}
				r_result[i * p_columns + j] = sum;
			}
		}
	};
	auto transpose = [](const Matrix &p_a, int p_rows, int p_columns, Matrix &r_result) {
		r_result.resize(p_rows * p_columns);
		for (int i = 0; i < p_rows; i++) {
			for (int j = 0; j < p_columns; j++) {
				r_result[j * p_rows + i] = p_a[i * p_columns + j];
			}
		}
	};

	// What one step does: e^(A dt), and its integral times B, from the exponential of both together.
	const int size = n + m;
	Matrix both;
	both.resize(size * size);
	double largest = 0.0;
	for (int i = 0; i < size * size; i++) {
		both[i] = 0.0;
	}
	for (int i = 0; i < n; i++) {
		double row = 0.0;
		for (int j = 0; j < n; j++) {
			both[i * size + j] = p_change[i * n + j] * p_delta;
			row += Math::abs(both[i * size + j]);
		}
		for (int j = 0; j < m; j++) {
			both[i * size + n + j] = p_control[i * m + j] * p_delta;
			row += Math::abs(both[i * size + n + j]);
		}
		largest = MAX(largest, row);
	}
	ERR_FAIL_COND_V(!Math::is_finite(largest), gains);
	const int halvings = largest > 0.5 ? (int)Math::ceil(Math::log2(largest * 2.0)) : 0;
	for (double &value : both) {
		value /= Math::pow(2.0, halvings);
	}
	Matrix step;
	Matrix term;
	Matrix next;
	step.resize(size * size);
	for (int i = 0; i < size * size; i++) {
		step[i] = i % (size + 1) == 0 ? 1.0 : 0.0;
	}
	term = step;
	for (int i = 1; i < 20; i++) {
		multiply(term, both, size, size, size, next);
		for (int j = 0; j < size * size; j++) {
			term[j] = next[j] / i;
			step[j] += term[j];
		}
	}
	for (int i = 0; i < halvings; i++) {
		multiply(step, step, size, size, size, next);
		step = next;
	}
	Matrix a;
	Matrix b;
	a.resize(n * n);
	b.resize(n * m);
	for (int i = 0; i < n; i++) {
		for (int j = 0; j < n; j++) {
			a[i * n + j] = step[i * size + j];
		}
		for (int j = 0; j < m; j++) {
			b[i * m + j] = step[i * size + n + j];
		}
	}

	// Repeat the Riccati equation until the reaction stops changing.
	Matrix at;
	Matrix bt;
	transpose(a, n, n, at);
	transpose(b, n, m, bt);
	Matrix p;
	p.resize(n * n);
	for (int i = 0; i < n * n; i++) {
		p[i] = i % (n + 1) == 0 ? p_state_cost[i / n] : 0.0;
	}
	Matrix k;
	k.resize(m * n);
	for (double &value : k) {
		value = 0.0;
	}
	bool settled = false;
	for (int iteration = 0; iteration < 100000 && !settled; iteration++) {
		Matrix pa;
		Matrix pb;
		Matrix left;
		Matrix right;
		multiply(p, a, n, n, n, pa);
		multiply(p, b, n, n, m, pb);
		multiply(bt, pb, m, n, m, left);
		multiply(bt, pa, m, n, n, right);
		for (int i = 0; i < m; i++) {
			left[i * m + i] += p_control_cost[i];
		}
		// Solve left * k = right.
		for (int column = 0; column < m; column++) {
			int pivot = column;
			for (int row = column + 1; row < m; row++) {
				if (Math::abs(left[row * m + column]) > Math::abs(left[pivot * m + column])) {
					pivot = row;
				}
			}
			ERR_FAIL_COND_V_MSG(!(Math::abs(left[pivot * m + column]) > 0.0), gains, "This can't be balanced.");
			for (int i = 0; i < m; i++) {
				SWAP(left[column * m + i], left[pivot * m + i]);
			}
			for (int i = 0; i < n; i++) {
				SWAP(right[column * n + i], right[pivot * n + i]);
			}
			for (int row = 0; row < m; row++) {
				if (row == column) {
					continue;
				}
				const double factor = left[row * m + column] / left[column * m + column];
				for (int i = 0; i < m; i++) {
					left[row * m + i] -= factor * left[column * m + i];
				}
				for (int i = 0; i < n; i++) {
					right[row * n + i] -= factor * right[column * n + i];
				}
			}
		}
		double change = 0.0;
		double scale = 0.0;
		for (int i = 0; i < m; i++) {
			for (int j = 0; j < n; j++) {
				const double value = right[i * n + j] / left[i * m + i];
				change = MAX(change, Math::abs(value - k[i * n + j]));
				scale = MAX(scale, Math::abs(value));
				k[i * n + j] = value;
			}
		}
		ERR_FAIL_COND_V_MSG(!Math::is_finite(scale), gains, "This can't be balanced.");
		// P = Q + A' P (A - B K). If the control can't stop something that grows, then P grows for ever.
		Matrix bk;
		multiply(b, k, n, m, n, bk);
		Matrix closed(a);
		for (int i = 0; i < n * n; i++) {
			closed[i] -= bk[i];
		}
		Matrix pc;
		multiply(p, closed, n, n, n, pc);
		const Matrix previous(p);
		multiply(at, pc, n, n, n, p);
		for (int i = 0; i < n; i++) {
			p[i * n + i] += p_state_cost[i];
			for (int j = 0; j < i; j++) {
				p[i * n + j] = p[j * n + i] = (p[i * n + j] + p[j * n + i]) * 0.5;
			}
		}
		double cost_change = 0.0;
		double cost_scale = 0.0;
		for (int i = 0; i < n * n; i++) {
			cost_change = MAX(cost_change, Math::abs(p[i] - previous[i]));
			cost_scale = MAX(cost_scale, Math::abs(p[i]));
		}
		ERR_FAIL_COND_V_MSG(!(cost_scale < 1e100), gains, "This can't be balanced.");
		settled = iteration > 0 && change <= 1e-12 * scale && cost_change <= 1e-9 * cost_scale;
	}
	ERR_FAIL_COND_V_MSG(!settled, gains, "This can't be balanced.");
	gains.resize(m * n);
	for (int i = 0; i < m * n; i++) {
		gains.set(i, k[i]);
	}
	return gains;
}

// The exact solution of v' = turning x v + acceleration.
PackedVector3Array MathdotMotion::curve(const Vector3 &p_velocity, const Vector3 &p_acceleration, const Vector3 &p_turning, double p_delta) {
	const double turning = Math::sqrt((double)p_turning.x * p_turning.x + (double)p_turning.y * p_turning.y + (double)p_turning.z * p_turning.z);
	const double angle = turning * p_delta;
	const double square = angle * angle;
	// sin(a) / a, (1 - cos(a)) / a^2, (a - sin(a)) / a^3 and (a^2 / 2 - 1 + cos(a)) / a^4.
	double s1, s2, s3, s4;
	if (Math::abs(angle) < 0.3) {
		// The first terms of their series, because the formulas lose digits here.
		s1 = 1.0 - square / 6.0 * (1.0 - square / 20.0 * (1.0 - square / 42.0 * (1.0 - square / 72.0)));
		s2 = 0.5 * (1.0 - square / 12.0 * (1.0 - square / 30.0 * (1.0 - square / 56.0 * (1.0 - square / 90.0))));
		s3 = 1.0 / 6.0 * (1.0 - square / 20.0 * (1.0 - square / 42.0 * (1.0 - square / 72.0 * (1.0 - square / 110.0))));
		s4 = 1.0 / 24.0 * (1.0 - square / 30.0 * (1.0 - square / 56.0 * (1.0 - square / 90.0 * (1.0 - square / 132.0))));
	} else {
		s1 = Math::sin(angle) / angle;
		s2 = (1.0 - Math::cos(angle)) / square;
		s3 = (angle - Math::sin(angle)) / (square * angle);
		s4 = (square * 0.5 - 1.0 + Math::cos(angle)) / (square * square);
	}
	const Vector3 turn = p_turning * p_delta;
	const Vector3 velocity_once = turn.cross(p_velocity);
	const Vector3 velocity_twice = turn.cross(velocity_once);
	const Vector3 push_once = turn.cross(p_acceleration);
	const Vector3 push_twice = turn.cross(push_once);
	PackedVector3Array result;
	result.push_back((p_velocity + velocity_once * s2 + velocity_twice * s3) * p_delta + (p_acceleration * 0.5 + push_once * s3 + push_twice * s4) * (p_delta * p_delta));
	result.push_back(p_velocity + velocity_once * s1 + velocity_twice * s2 + (p_acceleration + push_once * s2 + push_twice * s3) * p_delta);
	return result;
}

// Finds the allowed push that is closest to the wanted one with Dykstra's method.
Vector3 MathdotMotion::stay_safe(const Vector3 &p_push, const Vector3 &p_velocity, const PackedVector3Array &p_directions, const PackedFloat64Array &p_gaps, double p_braking, double p_max_push, double p_delta) {
	static constexpr int ROUNDS = 40;
	ERR_FAIL_COND_V_MSG(p_directions.size() != p_gaps.size(), p_push, "There must be a gap for each direction.");
	ERR_FAIL_COND_V_MSG(!(p_braking > 0.0) || !(p_delta > 0.0) || !(p_max_push > 0.0), p_push, "The braking, the largest push and the time step must be above 0.");
	const int count = p_directions.size();
	LocalVector<double> limits;
	LocalVector<Vector3> directions;
	LocalVector<double> taken;
	for (int i = 0; i < count; i++) {
		// The highest speed from which it can still stop in time, after one more step.
		const double step = p_braking * p_delta;
		const double fastest = Math::sqrt(step * step + 2.0 * p_braking * MAX(p_gaps[i], 0.0)) - step;
		directions.push_back(p_directions[i].normalized());
		limits.push_back((fastest - directions[i].dot(p_velocity)) / p_delta);
		taken.push_back(0.0);
	}
	Vector3 push = p_push;
	Vector3 taken_by_grip;
	for (int round = 0; round < ROUNDS; round++) {
		double change = 0.0;
		for (int i = 0; i < count; i++) {
			// Give back what this limit took in the last round, and then take only what is still needed.
			const double toward = directions[i].dot(push) + taken[i];
			const double now = MAX(toward - limits[i], 0.0);
			push += directions[i] * (taken[i] - now);
			change = MAX(change, Math::abs(taken[i] - now));
			taken[i] = now;
		}
		const Vector3 wanted = push + taken_by_grip;
		const Vector3 limited = wanted.limit_length(p_max_push);
		change = MAX(change, (double)limited.distance_to(push));
		taken_by_grip = wanted - limited;
		push = limited;
		if (change < 1e-6 * p_max_push) {
			break;
		}
	}
	return push;
}

void MathdotMotion::_bind_methods() {
	ClassDB::bind_static_method("MathdotMotion", D_METHOD("curve", "velocity", "acceleration", "turning", "delta"), &MathdotMotion::curve);
	ClassDB::bind_static_method("MathdotMotion", D_METHOD("stay_safe", "push", "velocity", "directions", "gaps", "braking", "max_push", "delta"), &MathdotMotion::stay_safe);
	ClassDB::bind_static_method("MathdotMotion", D_METHOD("intercept_time", "offset", "relative_velocity", "speed", "gravity"), &MathdotMotion::intercept_time, DEFVAL(Vector3()));
	ClassDB::bind_static_method("MathdotMotion", D_METHOD("intercept_direction", "offset", "relative_velocity", "speed", "gravity"), &MathdotMotion::intercept_direction, DEFVAL(Vector3()));
	ClassDB::bind_static_method("MathdotMotion", D_METHOD("drive_length", "from", "from_angle", "to", "to_angle", "radius"), &MathdotMotion::drive_length);
	ClassDB::bind_static_method("MathdotMotion", D_METHOD("drive_path", "from", "from_angle", "to", "to_angle", "radius", "spacing"), &MathdotMotion::drive_path);
	ClassDB::bind_static_method("MathdotMotion", D_METHOD("balance_gains", "change", "control", "state_cost", "control_cost", "delta"), &MathdotMotion::balance_gains);
}
