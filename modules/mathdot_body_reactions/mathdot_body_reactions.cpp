// SPDX-License-Identifier: MIT
#include "mathdot_body_reactions.h"
#include "core/object/class_db.h"
#include <cmath>

using mathdot_reactions::V;
static V to_v(const Vector3 &v) { return { double(v.x), double(v.y), double(v.z) }; }
static Vector3 to_g(const V &v) { return Vector3(v.x, v.y, v.z); }
static bool valid_basis(const Basis &b) {
	return b.is_finite() && std::isfinite(double(b.determinant())) && b.determinant() > 1e-10;
}
static constexpr double PI_D = 3.14159265358979323846;
static constexpr double OMEGA = 14.0;
static double rotation_angle(const Quaternion &a, const Quaternion &b) {
	return 2 * std::acos(std::clamp(std::abs(double(a.dot(b))), 0., 1.));
}
bool MathdotBodyReactions3D::fail(const String &p_error) { last_error = p_error; return false; }
void MathdotBodyReactions3D::clear_reactions() {
	hit_count = 0; last_effective_hits = 0; last_consumed_hits = 0; motion_velocity = {}; motion_acceleration = {}; motion_yaw = 0;
	for (int i = 0; i < count; ++i) bones[i].state = {};
}
void MathdotBodyReactions3D::invalidate() { clear_reactions(); count = 0; chain_count = 0; }
void MathdotBodyReactions3D::_skeleton_changed(Skeleton3D *, Skeleton3D *) {
	invalidate(); last_error = "Skeleton changed; configure again.";
}
void MathdotBodyReactions3D::_set_active(bool p_active) { if (!p_active) clear_reactions(); }
bool MathdotBodyReactions3D::configure(const PackedStringArray &p_bones, const PackedStringArray &p_protected,
		const PackedFloat32Array &p_offset_degrees, const PackedFloat32Array &p_total_degrees,
		const PackedFloat32Array &p_hit_weights, const PackedFloat32Array &p_lean_weights) {
	Skeleton3D *sk = get_skeleton();
	const int n = p_bones.size();
	if (!sk || n < 1 || n > MAX_BONES || sk->get_bone_count() > MAX_CHAIN || p_protected.size() < 3 || p_protected.size() > 16 ||
			p_offset_degrees.size() != n || p_total_degrees.size() != n || p_hit_weights.size() != n || p_lean_weights.size() != n) {
		return fail("Configure an attached skeleton (1-12 reaction bones, 3-16 protected bones, matching arrays, at most 512 skeleton bones).");
	}
	std::array<bool, MAX_CHAIN> protected_set{};
	std::array<int, MAX_CHAIN> indices{}, parents{};
	int chains = 0;
	std::array<int, 16> protected_ids{};
	for (int i = 0; i < p_protected.size(); ++i) {
		int b = sk->find_bone(p_protected[i]);
		if (b < 0) return fail("Protected bone not found: " + p_protected[i]);
		for (int j = 0; j < i; ++j) if (protected_ids[j] == b) return fail("Duplicate protected bone.");
		protected_ids[i] = b;
		int steps = 0;
		while (b >= 0) {
			if (b >= sk->get_bone_count() || ++steps > MAX_CHAIN) return fail("Invalid protected hierarchy.");
			if (protected_set[b]) break;
			protected_set[b] = true;
			int parent = sk->get_bone_parent(b);
			indices[chains] = b; parents[chains++] = parent;
			b = parent;
		}
	}
	std::array<Bone, MAX_BONES> next{};
	for (int i = 0; i < n; ++i) {
		int b = sk->find_bone(p_bones[i]);
		double cap = p_offset_degrees[i], total = p_total_degrees[i], hit = p_hit_weights[i], lean = p_lean_weights[i];
		if (b < 0 || protected_set[b] || !sk->is_bone_enabled(b)) return fail("Reaction bone missing, disabled, protected, or ancestor of protected bone: " + p_bones[i]);
		for (int j = 0; j < i; ++j) if (next[j].index == b) return fail("Duplicate reaction bone.");
		if (!std::isfinite(cap) || !std::isfinite(total) || !std::isfinite(hit) || !std::isfinite(lean) ||
				cap <= 0 || cap > 40 || total < cap || total > 179 || hit < 0 || hit > 1 || lean < 0 || lean > 1) {
			return fail("Limits: offset >0..40 degrees, total >= offset..179 degrees, weights 0..1.");
		}
		next[i] = { b, cap * PI_D / 180, total * PI_D / 180, hit, lean, {} };
	}
	clear_reactions(); bones = next; count = n; chain_count = chains;
	chain_indices = indices; chain_parents = parents; skeleton_version = sk->get_version(); last_error = "";
	return true;
}
bool MathdotBodyReactions3D::valid_layout(Skeleton3D *p_skeleton) {
	if (!p_skeleton || p_skeleton->get_version() != skeleton_version) { invalidate(); return fail("Skeleton layout changed; configure again."); }
	// Parent edits do not bump Skeleton3D version. Check every protected ancestry link.
	for (int i = 0; i < chain_count; ++i) {
		if (p_skeleton->get_bone_parent(chain_indices[i]) != chain_parents[i]) {
			invalidate(); return fail("Protected hierarchy changed; configure again.");
		}
	}
	return true;
}
bool MathdotBodyReactions3D::add_hit(const Vector3 &p_world_place, const Vector3 &p_world_direction, double p_strength, double p_radius) {
	const double len = p_world_direction.length();
	if (!count || !is_active()) return fail("Configure and activate before adding reactions.");
	if (!p_world_place.is_finite() || !p_world_direction.is_finite() || !std::isfinite(len) || len <= 1e-6 ||
			!std::isfinite(p_strength) || p_strength < 0 || p_strength > 1 || !std::isfinite(p_radius) || p_radius < .05 || p_radius > 5) {
		return fail("Hit requires finite position, nonzero direction, strength 0..1 and radius .05..5 m.");
	}
	if (hit_count == MAX_HITS) return fail("16 queued hits already pending; retry/coalesce next update.");
	hits[hit_count++] = { p_world_place, p_world_direction / len, p_strength, p_radius }; last_error = "";
	return true;
}
bool MathdotBodyReactions3D::set_motion(const Vector3 &p_world_velocity, const Vector3 &p_world_acceleration, double p_yaw_radians_per_second) {
	if (!count || !is_active()) return fail("Configure and activate before setting motion.");
	if (!p_world_velocity.is_finite() || !p_world_acceleration.is_finite() || p_world_velocity.length() > 100 ||
			p_world_acceleration.length() > 200 || !std::isfinite(p_yaw_radians_per_second) || std::abs(p_yaw_radians_per_second) > 30) {
		return fail("Finite bounded velocity (100 m/s), acceleration (200 m/s^2), yaw (30 rad/s) required.");
	}
	motion_velocity = p_world_velocity; motion_acceleration = p_world_acceleration; motion_yaw = p_yaw_radians_per_second; last_error = "";
	return true;
}
void MathdotBodyReactions3D::_process_modification(double p_delta) {
	if (!count) return;
	Skeleton3D *sk = get_skeleton();
	if (!valid_layout(sk)) return;
	if (!std::isfinite(p_delta) || p_delta < 0 || !std::isfinite(double(get_influence())) || get_influence() < 0 || get_influence() > 1) { fail("Invalid modifier delta/influence."); return; }
	bool idle = hit_count == 0 && motion_acceleration == Vector3() && motion_yaw == 0;
	if (idle) {
		for (int i = 0; i < count; ++i) {
			const auto &s = bones[i].state;
			if (s.rotation.length() != 0 || s.velocity.length() != 0 || s.lean.length() != 0) { idle = false; break; }
		}
	}
	if (idle) return;
	const Transform3D world = sk->get_global_transform();
	if (!world.origin.is_finite() || !valid_basis(world.basis)) { fail("Singular or reflected skeleton frame; no changes applied."); return; }
	const Vector3 up = world.basis.get_column(1).normalized();
	Vector3 accel = motion_acceleration + up.cross(motion_velocity) * motion_yaw;
	accel -= up * accel.dot(up);
	// Whole upper-body tilt vector in world space. 12 degrees maximum target.
	const Vector3 lean_axis = to_g(mathdot_reactions::limited(to_v(up.cross(accel)) * .025, 12 * PI_D / 180));
	std::array<Vector3, MAX_BONES> pivots;
	std::array<Basis, MAX_BONES> inv_frames;
	std::array<Quaternion, MAX_BONES> rotations;
	std::array<double, MAX_BONES> room{};
	for (int i = 0; i < count; ++i) {
		const int b = bones[i].index;
		Transform3D pose = world * sk->get_bone_global_pose(b);
		Basis rest = sk->get_bone_rest(b).basis;
		Quaternion q = sk->get_bone_pose_rotation(b);
		if (!sk->is_bone_enabled(b) || !pose.origin.is_finite() || !valid_basis(pose.basis) || !valid_basis(rest) || !q.is_finite() ||
				std::abs(double(q.length_squared()) - 1) > .01) {
			fail("Invalid/disabled reaction bone pose; no changes applied."); return;
		}
		pivots[i] = pose.origin;
		inv_frames[i] = pose.basis.orthonormalized().transposed();
		rotations[i] = q.normalized();
		room[i] = std::max(0., bones[i].total - rotation_angle(rotations[i], rest.orthonormalized().get_rotation_quaternion()));
	}
	// A hit direction points into the character. Bias lever up so a hit
	// through a bone's center still bends it in the incoming direction.
	// Bound a worst-case simultaneous burst; later pulses remain queued.
	const int consumed = std::min(hit_count, 4);
	std::array<bool, 4> affected{};
	for (int i = 0; i < count; ++i) {
		Bone &b = bones[i];
		for (int j = 0; j < consumed; ++j) {
			const Hit &h = hits[j];
			const Vector3 lever = h.place - pivots[i];
			const double dist = lever.length();
			if (!std::isfinite(dist) || dist > 5 * h.radius) continue;
			double ratio = dist / h.radius;
			const double gain = h.strength * b.hit_gain / (1 + ratio * ratio);
			Vector3 torque = (lever + up * (0.25 * h.radius)).cross(h.direction);
			if (torque.length_squared() < 1e-9) torque = up.cross(h.direction);
			if (torque.length_squared() < 1e-9) continue;
			if (gain > 0) {
				b.state.hit(to_v(inv_frames[i].xform(torque.normalized())), gain, b.cap, OMEGA);
				affected[j] = true;
			}
		}
	}
	if (hit_count) {
		last_effective_hits = 0;
		last_consumed_hits = consumed;
		for (int j = 0; j < consumed; ++j) last_effective_hits += affected[j] ? 1 : 0;
	}
	for (int j = consumed; j < hit_count; ++j) hits[j-consumed] = hits[j];
	hit_count -= consumed;
	const double dt = std::min(p_delta, 1.0);
	for (int i = 0; i < count; ++i) {
		Bone &b = bones[i];
		V v = b.state.step(dt, OMEGA, to_v(inv_frames[i].xform(lean_axis)) * b.lean_gain, b.cap, room[i]);
		double theta = v.length();
		if (theta <= 1e-7) continue;
		// Local additive rotation atop the pose produced by animation and prior modifiers.
		sk->set_bone_pose_rotation(b.index, (rotations[i] * Quaternion(to_g(v * (1 / theta)), theta)).normalized());
	}
	last_error = "";
}
void MathdotBodyReactions3D::_bind_methods() {
	ClassDB::bind_method(D_METHOD("configure", "reaction_bones", "protected_bones", "offset_degrees", "total_degrees", "hit_weights", "lean_weights"), &MathdotBodyReactions3D::configure);
	ClassDB::bind_method(D_METHOD("add_hit", "world_place", "world_direction", "strength", "radius"), &MathdotBodyReactions3D::add_hit, DEFVAL(0.8));
	ClassDB::bind_method(D_METHOD("set_motion", "world_velocity", "world_acceleration", "yaw_radians_per_second"), &MathdotBodyReactions3D::set_motion);
	ClassDB::bind_method(D_METHOD("clear_reactions"), &MathdotBodyReactions3D::clear_reactions);
	ClassDB::bind_method(D_METHOD("is_configured"), &MathdotBodyReactions3D::is_configured);
	ClassDB::bind_method(D_METHOD("get_last_error"), &MathdotBodyReactions3D::get_last_error);
	ClassDB::bind_method(D_METHOD("get_pending_hits"), &MathdotBodyReactions3D::get_pending_hits);
	ClassDB::bind_method(D_METHOD("get_last_consumed_hits"), &MathdotBodyReactions3D::get_last_consumed_hits);
	ClassDB::bind_method(D_METHOD("get_last_effective_hits"), &MathdotBodyReactions3D::get_last_effective_hits);
}
