// SPDX-License-Identifier: MIT
#include "mathdot_body_reactions.h"

#include "core/object/class_db.h"

using namespace mathdot_reactions;

static Vector3 flat(const Vector3 &p_v, const Vector3 &p_up) {
	return p_v - p_up * p_v.dot(p_up);
}

// "LeftHand", "mixamorig:LeftHand", "Bip01 L Hand", "hand.L", "hand_l" ...
static bool name_has(const String &p_name, const char *p_word) {
	static const char *helpers[] = { "ik", "fk", "twist", "roll", "target", "pole", "ctrl", "control", "weapon", "prop", "attach", "socket", "nub", "end" };
	const String name = p_name.get_slice(":", p_name.get_slice_count(":") - 1).to_snake_case().replace(".", "_").replace(" ", "_").replace("-", "_");
	if (!name.contains(p_word)) {
		return false;
	}
	for (const String &part : name.split("_", false)) {
		for (const char *helper : helpers) {
			if (part == helper) {
				return false;
			}
		}
	}
	return true;
}

static int depth_of(Skeleton3D *p_skeleton, int p_bone) {
	int depth = 0;
	while ((p_bone = p_skeleton->get_bone_parent(p_bone)) >= 0) {
		depth++;
	}
	return depth;
}

// The topmost bone with the word in its name that isn't part of the legs and
// isn't on the same branch as the other one.
int MathdotBodyReactions3D::_find_end(Skeleton3D *p_skeleton, const char *p_word, const LocalVector<bool> &p_legs, int p_other) const {
	int best = -1;
	int best_depth = 0;
	for (int i = 0; i < p_skeleton->get_bone_count(); i++) {
		if (p_legs[i] || !name_has(p_skeleton->get_bone_name(i), p_word)) {
			continue;
		}
		if (p_other >= 0) {
			bool same_branch = false;
			for (int b = i; b >= 0; b = p_skeleton->get_bone_parent(b)) {
				same_branch = same_branch || b == p_other;
			}
			if (same_branch) {
				continue;
			}
		}
		const int depth = depth_of(p_skeleton, i);
		if (best < 0 || depth < best_depth) {
			best = i;
			best_depth = depth;
		}
	}
	return best;
}

void MathdotBodyReactions3D::_add(int p_bone, Part p_part, int p_below, double p_share, int p_next) {
	if (joint_count == MAX_JOINTS) {
		return;
	}
	Joint &j = joints[joint_count++];
	j = Joint();
	j.bone = p_bone;
	j.part = p_part;
	j.below = p_below;
	j.share = p_share;
	j.next_bone = p_next;
}

void MathdotBodyReactions3D::_find() {
	Skeleton3D *sk = get_skeleton();
	clear_reactions();
	joint_count = 0;
	hips_bone = neck_bone = -1;
	problem = String();
	looked = true;
	if (!sk) {
		return;
	}
	known_version = sk->get_version();
	const int count = sk->get_bone_count();
	if (count == 0) {
		return;
	}

	// Whatever carries a foot has to stay as it is.
	LocalVector<bool> legs;
	legs.resize(count);
	for (bool &leg : legs) {
		leg = false;
	}
	Vector3 feet;
	int feet_count = 0;
	for (int i = 0; i < count; i++) {
		const String name = sk->get_bone_name(i);
		const bool foot = name_has(name, "foot") || name_has(name, "toe") || name_has(name, "ankle") || name_has(name, "hoof");
		if (!foot && !still_names.has(name)) {
			continue;
		}
		if (foot) {
			feet += sk->get_bone_global_rest(i).origin;
			feet_count++;
		}
		for (int b = i; b >= 0 && !legs[b]; b = sk->get_bone_parent(b)) {
			legs[b] = true;
		}
	}

	const int head = head_name.is_empty() ? _find_end(sk, "head", legs, -1) : sk->find_bone(head_name);
	if (head < 0 || feet_count == 0) {
		problem = head < 0 ? "No head found among the skeleton's bones. Name it in head_bone." : "No feet found among the skeleton's bones. Name what must stay still in still_bones.";
		if (head < 0) {
			WARN_PRINT(String(sk->get_name()) + ": " + problem);
			return;
		}
	}
	int hands[2];
	hands[0] = left_hand_name.is_empty() ? _find_end(sk, "hand", legs, -1) : sk->find_bone(left_hand_name);
	hands[1] = right_hand_name.is_empty() ? _find_end(sk, "hand", legs, hands[0]) : sk->find_bone(right_hand_name);
	if (left_hand_name.is_empty() && !right_hand_name.is_empty() && hands[0] == hands[1]) {
		hands[0] = _find_end(sk, "hand", legs, hands[1]);
	}

	LocalVector<int> trunk; // from the hips up to the head
	for (int b = head; b >= 0 && !legs[b]; b = sk->get_bone_parent(b)) {
		trunk.insert(0, b);
		hips_bone = sk->get_bone_parent(b);
	}
	if (trunk.is_empty()) {
		problem = "The head carries the feet in this skeleton, so nothing can move.";
		return;
	}
	const Vector3 head_rest = sk->get_bone_global_rest(head).origin;
	const Vector3 bottom = feet_count ? feet / feet_count : sk->get_bone_global_rest(hips_bone >= 0 ? hips_bone : trunk[0]).origin;
	up = Vector3();
	const Vector3 tall = head_rest - bottom;
	up[tall.abs().max_axis_index()] = tall[tall.abs().max_axis_index()] < 0 ? -1 : 1;
	size = MAX(1e-4, double(Math::abs(tall.dot(up))) / 1.5);

	// Arms: what lies between a hand and the trunk.
	LocalVector<int> arms[2];
	int top_of_spine = 0; // highest trunk bone that carries an arm
	for (int a = 0; a < 2; a++) {
		int b = hands[a] >= 0 && !legs[hands[a]] ? sk->get_bone_parent(hands[a]) : -1;
		for (; b >= 0 && !legs[b] && !trunk.has(b); b = sk->get_bone_parent(b)) {
			arms[a].insert(0, b);
		}
		if (b < 0 || legs[b]) {
			arms[a].clear();
			continue;
		}
		top_of_spine = MAX(top_of_spine, int(trunk.find(b)));
	}
	if (arms[0].is_empty() && arms[1].is_empty()) {
		top_of_spine = MAX(0, int(trunk.size()) - 3);
	}
	top_of_spine = MIN(top_of_spine, int(trunk.size()) - 2);

	double shares = 0;
	LocalVector<double> share;
	for (int i = 0; i <= top_of_spine; i++) {
		// In some skeletons the neck carries the arms; it should bend less.
		share.push_back(name_has(sk->get_bone_name(trunk[i]), "neck") ? 0.3 : 1.0);
		shares += share[i];
	}
	// Skeletons differ in where the back begins to bend. Together the joints
	// should carry the head equally far in all of them.
	double reach = 0;
	for (int i = 0; i <= top_of_spine; i++) {
		reach += share[i] / shares * double((head_rest - sk->get_bone_global_rest(trunk[i]).origin).dot(up)) / size;
	}
	give = CLAMP(0.27 / MAX(reach, 1e-3), 0.4, 1.5);
	int below = -1;
	LocalVector<int> joint_of;
	joint_of.resize(trunk.size());
	for (int i = 0; i < int(trunk.size()); i++) {
		const bool is_head = i == int(trunk.size()) - 1;
		const Part part = is_head ? HEAD : (i <= top_of_spine ? SPINE : NECK);
		_add(trunk[i], part, below, part == SPINE ? share[i] / shares : (is_head ? 1.0 : 1.0 / (int(trunk.size()) - 2 - top_of_spine)));
		below = joint_of[i] = joint_count - 1;
	}
	neck_bone = trunk[MIN(top_of_spine + 1, int(trunk.size()) - 1)];

	for (int a = 0; a < 2; a++) {
		const LocalVector<int> &arm = arms[a];
		if (arm.size() < 2) {
			continue;
		}
		// Some skeletons split the arm into more bones; the first of each part carries the rest.
		int fore = -1;
		for (int i = 1; i < int(arm.size()) && fore < 0; i++) {
			const String name = sk->get_bone_name(arm[i]);
			if (name_has(name, "fore") || name_has(name, "lower") || name_has(name, "elbow")) {
				fore = i;
			}
		}
		if (fore < 0) {
			fore = arm.size() - 1;
		}
		int upper = -1;
		for (int i = 0; i < fore && upper < 0; i++) {
			const String name = sk->get_bone_name(arm[i]);
			if (name_has(name, "arm") && !name_has(name, "shoulder")) {
				upper = i;
			}
		}
		if (upper < 0) {
			upper = fore - 1;
		}
		int on = joint_of[trunk.find(sk->get_bone_parent(arm[0]))];
		if (upper > 0) {
			_add(arm[upper - 1], SHOULDER, on, 1, arm[upper]);
			on = joint_count - 1;
		}
		_add(arm[upper], UPPER_ARM, on, 1, arm[fore]);
		_add(arm[fore], FOREARM, joint_count - 1, 1, hands[a]);
	}
	// Only used to notice turning, so any level direction will do.
	front = up.cross(Vector3(up.y, up.z, up.x)).normalized();
	update_configuration_warnings();
}

void MathdotBodyReactions3D::_skeleton_changed(Skeleton3D *p_old, Skeleton3D *p_new) {
	SkeletonModifier3D::_skeleton_changed(p_old, p_new);
	looked = false;
}

void MathdotBodyReactions3D::_set_active(bool p_active) {
	if (!p_active) {
		clear_reactions();
	}
}

void MathdotBodyReactions3D::clear_reactions() {
	for (int i = 0; i < joint_count; i++) {
		joints[i].turn = joints[i].velocity = joints[i].push = joints[i].change = Vector3();
	}
	follower.known = false;
	given_acceleration = Vector3();
	given_turning = 0;
	lean = lean_velocity = Vector3();
	look = look_velocity = 0;
	at_rest = true;
}

void MathdotBodyReactions3D::set_motion(const Vector3 &p_acceleration, double p_turning) {
	ERR_FAIL_COND(!p_acceleration.is_finite() || !std::isfinite(p_turning));
	given_acceleration = p_acceleration.limit_length(200);
	given_turning = CLAMP(p_turning, -30.0, 30.0);
}

bool MathdotBodyReactions3D::add_hit(const Vector3 &p_place, const Vector3 &p_direction, double p_strength) {
	ERR_FAIL_COND_V_MSG(!p_place.is_finite() || !p_direction.is_finite() || !std::isfinite(p_strength), false, "A hit needs finite numbers.");
	Skeleton3D *sk = get_skeleton();
	if (!sk || !is_active() || !is_inside_tree()) {
		return false;
	}
	if (!looked || known_version != sk->get_version()) {
		_find();
	}
	const double strength = CLAMP(p_strength, 0.0, 3.0) * hit_strength;
	if (joint_count == 0 || strength <= 0) {
		return false;
	}
	const Transform3D to_body = sk->get_global_transform().affine_inverse();
	const Vector3 place = to_body.xform(p_place);
	const Vector3 direction = to_body.basis.xform(p_direction).normalized();
	if (direction == Vector3() || !direction.is_finite()) {
		return false;
	}
	const Vector3 sideways = flat(direction, up);
	const Vector3 bend = up.cross(sideways); // tips the body the way the blow goes

	// Where did it land? An arm takes a part of the blow, and so does the head.
	int struck_arm = -1;
	real_t nearest = 0.13 * size;
	for (int i = 0; i < joint_count; i++) {
		const Joint &j = joints[i];
		if (j.part != UPPER_ARM && j.part != FOREARM) {
			continue;
		}
		const Vector3 a = sk->get_bone_global_pose(j.bone).origin;
		const Vector3 b = sk->get_bone_global_pose(j.next_bone).origin;
		const real_t t = CLAMP((place - a).dot(b - a) / MAX(real_t(1e-9), (b - a).length_squared()), real_t(j.part == UPPER_ARM ? 0.25 : 0.0), real_t(1));
		const real_t distance = place.distance_to(a + (b - a) * t);
		if (distance < nearest) {
			nearest = distance;
			struck_arm = i;
		}
	}
	const double neck_height = sk->get_bone_global_pose(neck_bone).origin.dot(up);
	const double in_head = Math::smoothstep(0.0, 0.12, (double(place.dot(up)) - neck_height) / size);
	const double trunk = 1 - 0.45 * in_head - (struck_arm >= 0 ? 0.15 : 0.0);

	for (int i = 0; i < joint_count; i++) {
		Joint &j = joints[i];
		const Nature &n = nature(j.part);
		const Vector3 pivot = sk->get_bone_global_pose(j.bone).origin;
		const Vector3 lever = (place - pivot) / real_t(size);
		Vector3 turn;
		if (j.part == SPINE) {
			// Joints under the blow give way; joints above it fold over it.
			const double over = Math::smoothstep(-0.12, 0.12, double(lever.dot(up))) * 1.35 - 0.35;
			turn = bend * real_t(0.95 * over);
			// Off the middle it turns the trunk too.
			turn += up * real_t(0.75 * CLAMP(double(flat(lever, up).cross(direction).dot(up)) / 0.16, -1.0, 1.0));
			turn *= real_t(trunk * give * j.share);
		} else if (j.part == NECK || j.part == HEAD) {
			turn = bend * real_t((j.part == HEAD ? 0.60 : 0.35) * j.share * in_head);
			turn += up * real_t(0.65 * j.share * in_head * CLAMP(double(flat(lever, up).cross(direction).dot(up)) / 0.09, -1.0, 1.0));
		} else if (struck_arm >= 0 && (i == struck_arm || i == joints[struck_arm].below)) {
			const Vector3 torque = lever.cross(direction);
			turn = torque.limit_length(0.3) * real_t((i == struck_arm ? 0.8 : 0.45) / 0.3 * arm_strength);
		}
		j.push += (turn * real_t(strength * kick(n))).limit_length(n.cap * n.speed * 5);
		j.push = j.push.limit_length(n.cap * n.speed * 6);
	}
	at_rest = false;
	return true;
}

void MathdotBodyReactions3D::_lean(Skeleton3D *p_skeleton, double p_delta) {
	Vector3 acceleration = given_acceleration;
	double turning = given_turning;
	const Transform3D body = p_skeleton->get_global_transform();
	const Basis turned = body.basis.orthonormalized();
	const Vector3 world_up = turned.xform(up);
	if (follow_motion) {
		const Vector3 facing = turned.xform(front);
		if (!follower.known || p_delta <= 0 || body.origin.distance_to(follower.place) > 2.0 + follower.velocity.length() * 0.3) {
			follower.jump(body.origin, facing); // the first picture, or a teleport
		} else {
			follower.step(body.origin, facing, p_delta);
		}
		acceleration = follower.acceleration;
		turning = follower.facing.cross(follower.facing_velocity).dot(world_up);
	}
	Vector3 tip;
	double wanted_look = 0;
	if (lean_strength > 0) {
		// A person leans until gravity and the push balance; the trunk shows a part of it.
		const Vector3 along = flat(turned.xform_inv(acceleration), up);
		const double speeding = along.length();
		if (speeding > 1e-4) {
			tip = up.cross(along) * real_t(0.28 * std::tanh(std::atan(speeding / 9.81) * 0.65 / 0.28) / speeding * lean_strength);
		}
		wanted_look = 0.30 * std::tanh(turning * 0.10 / 0.30) * lean_strength;
	}
	const double w = 7;
	const int steps = MAX(1, int(std::ceil(p_delta * 120 - 1e-6)));
	const real_t h = p_delta / steps;
	for (int i = 0; i < steps; i++) {
		lean_velocity += ((tip - lean) * real_t(w * w) - lean_velocity * real_t(2 * w)) * h;
		lean += lean_velocity * h;
		look_velocity += ((wanted_look - look) * w * w - look_velocity * 2 * w) * h;
		look += look_velocity * h;
	}
	if (tip.length_squared() < 1e-7 && lean.length_squared() < 1e-7 && lean_velocity.length_squared() < 1e-6 && Math::abs(wanted_look) < 1e-3 && Math::abs(look) < 1e-3 && Math::abs(look_velocity) < 1e-3) {
		lean = lean_velocity = Vector3();
		look = look_velocity = 0;
	}
}

void MathdotBodyReactions3D::_process_modification(double p_delta) {
	Skeleton3D *sk = get_skeleton();
	if (!sk) {
		return;
	}
	if (!looked || known_version != sk->get_version()) {
		_find();
	}
	if (joint_count == 0 || !std::isfinite(p_delta) || p_delta < 0) {
		return;
	}
	const double delta = MIN(p_delta, 0.1);
	_lean(sk, delta);
	const bool upright = lean == Vector3() && look == 0;
	if (still(joints, joint_count)) {
		for (int i = 0; i < joint_count; i++) {
			joints[i].turn = joints[i].velocity = joints[i].push = Vector3();
		}
		at_rest = upright;
		if (upright) {
			return;
		}
	} else {
		at_rest = false;
		step(joints, joint_count, delta);
	}

	// Read the whole pose first: writing one bone moves the ones above it.
	Transform3D poses[MAX_JOINTS];
	Vector3 tips[MAX_JOINTS];
	for (int i = 0; i < joint_count; i++) {
		poses[i] = sk->get_bone_global_pose(joints[i].bone);
		if (joints[i].next_bone >= 0) {
			tips[i] = sk->get_bone_global_pose(joints[i].next_bone).origin;
		}
	}
	const Vector3 middle = poses[0].origin;
	for (int i = 0; i < joint_count; i++) {
		const Joint &j = joints[i];
		const Nature &n = nature(j.part);
		if (!sk->is_bone_enabled(j.bone)) {
			continue;
		}
		Vector3 turn = j.turn;
		if (j.part == SHOULDER || j.part == UPPER_ARM || j.part == FOREARM) {
			turn *= real_t(arm_strength);
			const Vector3 bone = tips[i] - poses[i].origin;
			if (j.part == UPPER_ARM) {
				// The body is in the way of an arm that swings inwards.
				const Vector3 outwards = flat(poses[i].origin - middle, up).normalized();
				const Vector3 axis = bone.cross(outwards).normalized();
				const real_t inwards = turn.dot(axis);
				if (inwards < 0) {
					turn -= axis * (inwards * real_t(0.85));
				}
			} else if (j.part == FOREARM && i > 0) {
				// An elbow is a hinge, and it doesn't bend backwards.
				const Vector3 upper = (poses[i].origin - poses[i - 1].origin).normalized();
				const Vector3 hinge = upper.cross(bone.normalized());
				const real_t bent = hinge.length();
				if (bent < 0.02) {
					turn = Vector3();
				} else {
					const real_t angle = Math::atan2(bent, upper.dot(bone.normalized()));
					const Vector3 axis = hinge / bent;
					turn = axis * CLAMP(turn.dot(axis) * MIN(real_t(1), bent * 5), MIN(real_t(0), real_t(0.06) - angle), MAX(real_t(0), real_t(2.4) - angle));
				}
			}
		}
		turn = soft(turn, n.cap);
		if (j.part == SPINE) {
			turn += lean * real_t(give * j.share) + up * real_t(look * 0.35 * j.share);
		} else if (j.part == HEAD) {
			// The head stays level and looks into the curve.
			turn += lean * real_t(-0.55 * give) + up * real_t(look * 0.65);
		}
		const double angle = turn.length();
		if (angle < 1e-6) {
			continue;
		}
		const Vector3 axis = poses[i].basis.orthonormalized().xform_inv(turn / real_t(angle)).normalized();
		const Quaternion before = sk->get_bone_pose_rotation(j.bone);
		const Quaternion rest = sk->get_bone_rest(j.bone).basis.get_rotation_quaternion();
		const double allowed = MAX(n.total, double(before.angle_to(rest)));
		Quaternion after = (before * Quaternion(axis, angle)).normalized();
		if (after.angle_to(rest) > allowed) {
			double least = 0;
			double most = angle;
			for (int k = 0; k < 8; k++) {
				const double half = (least + most) / 2;
				((before * Quaternion(axis, half)).normalized().angle_to(rest) > allowed ? most : least) = half;
			}
			after = (before * Quaternion(axis, least)).normalized();
		}
		sk->set_bone_pose_rotation(j.bone, after);
	}
}

PackedStringArray MathdotBodyReactions3D::get_reacting_bones() {
	PackedStringArray names;
	Skeleton3D *sk = get_skeleton();
	if (!sk) {
		return names;
	}
	if (!looked || known_version != sk->get_version()) {
		_find();
	}
	for (int i = 0; i < joint_count; i++) {
		names.push_back(sk->get_bone_name(joints[i].bone));
	}
	return names;
}

void MathdotBodyReactions3D::set_follow_motion(bool p_value) {
	follow_motion = p_value;
	follower.known = false;
}

void MathdotBodyReactions3D::set_head_bone(const String &p_name) {
	head_name = p_name;
	looked = false;
}

void MathdotBodyReactions3D::set_left_hand_bone(const String &p_name) {
	left_hand_name = p_name;
	looked = false;
}

void MathdotBodyReactions3D::set_right_hand_bone(const String &p_name) {
	right_hand_name = p_name;
	looked = false;
}

void MathdotBodyReactions3D::set_still_bones(const PackedStringArray &p_names) {
	still_names = p_names;
	looked = false;
}

PackedStringArray MathdotBodyReactions3D::get_configuration_warnings() const {
	PackedStringArray warnings = SkeletonModifier3D::get_configuration_warnings();
	if (!problem.is_empty()) {
		warnings.push_back(problem);
	}
	return warnings;
}

void MathdotBodyReactions3D::_bind_methods() {
	ClassDB::bind_method(D_METHOD("add_hit", "place", "direction", "strength"), &MathdotBodyReactions3D::add_hit, DEFVAL(1.0));
	ClassDB::bind_method(D_METHOD("set_motion", "acceleration", "turning"), &MathdotBodyReactions3D::set_motion);
	ClassDB::bind_method(D_METHOD("clear_reactions"), &MathdotBodyReactions3D::clear_reactions);
	ClassDB::bind_method(D_METHOD("is_at_rest"), &MathdotBodyReactions3D::is_at_rest);
	ClassDB::bind_method(D_METHOD("get_reacting_bones"), &MathdotBodyReactions3D::get_reacting_bones);
	ClassDB::bind_method(D_METHOD("set_hit_strength", "strength"), &MathdotBodyReactions3D::set_hit_strength);
	ClassDB::bind_method(D_METHOD("get_hit_strength"), &MathdotBodyReactions3D::get_hit_strength);
	ClassDB::bind_method(D_METHOD("set_arm_strength", "strength"), &MathdotBodyReactions3D::set_arm_strength);
	ClassDB::bind_method(D_METHOD("get_arm_strength"), &MathdotBodyReactions3D::get_arm_strength);
	ClassDB::bind_method(D_METHOD("set_lean_strength", "strength"), &MathdotBodyReactions3D::set_lean_strength);
	ClassDB::bind_method(D_METHOD("get_lean_strength"), &MathdotBodyReactions3D::get_lean_strength);
	ClassDB::bind_method(D_METHOD("set_follow_motion", "follow"), &MathdotBodyReactions3D::set_follow_motion);
	ClassDB::bind_method(D_METHOD("is_following_motion"), &MathdotBodyReactions3D::is_following_motion);
	ClassDB::bind_method(D_METHOD("set_head_bone", "name"), &MathdotBodyReactions3D::set_head_bone);
	ClassDB::bind_method(D_METHOD("get_head_bone"), &MathdotBodyReactions3D::get_head_bone);
	ClassDB::bind_method(D_METHOD("set_left_hand_bone", "name"), &MathdotBodyReactions3D::set_left_hand_bone);
	ClassDB::bind_method(D_METHOD("get_left_hand_bone"), &MathdotBodyReactions3D::get_left_hand_bone);
	ClassDB::bind_method(D_METHOD("set_right_hand_bone", "name"), &MathdotBodyReactions3D::set_right_hand_bone);
	ClassDB::bind_method(D_METHOD("get_right_hand_bone"), &MathdotBodyReactions3D::get_right_hand_bone);
	ClassDB::bind_method(D_METHOD("set_still_bones", "names"), &MathdotBodyReactions3D::set_still_bones);
	ClassDB::bind_method(D_METHOD("get_still_bones"), &MathdotBodyReactions3D::get_still_bones);

	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "hit_strength", PROPERTY_HINT_RANGE, "0,3,0.01"), "set_hit_strength", "get_hit_strength");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "arm_strength", PROPERTY_HINT_RANGE, "0,2,0.01"), "set_arm_strength", "get_arm_strength");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "lean_strength", PROPERTY_HINT_RANGE, "0,3,0.01"), "set_lean_strength", "get_lean_strength");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "follow_motion"), "set_follow_motion", "is_following_motion");
	ADD_GROUP("Bones", "");
	ADD_PROPERTY(PropertyInfo(Variant::STRING, "head_bone"), "set_head_bone", "get_head_bone");
	ADD_PROPERTY(PropertyInfo(Variant::STRING, "left_hand_bone"), "set_left_hand_bone", "get_left_hand_bone");
	ADD_PROPERTY(PropertyInfo(Variant::STRING, "right_hand_bone"), "set_right_hand_bone", "get_right_hand_bone");
	ADD_PROPERTY(PropertyInfo(Variant::PACKED_STRING_ARRAY, "still_bones"), "set_still_bones", "get_still_bones");
}
