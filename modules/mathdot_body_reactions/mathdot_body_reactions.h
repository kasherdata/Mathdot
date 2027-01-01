// SPDX-License-Identifier: MIT
#pragma once

#include "reaction_core.h"

#include "scene/3d/skeleton_modifier_3d.h"

// Flinching and leaning on top of any animation. Turns bones above the hips
// only; hips, legs and feet stay as the animation or a foot modifier left them.
class MathdotBodyReactions3D : public SkeletonModifier3D {
	GDCLASS(MathdotBodyReactions3D, SkeletonModifier3D);

	static constexpr int MAX_JOINTS = 24;

	mathdot_reactions::Joint joints[MAX_JOINTS];
	int joint_count = 0;
	int hips_bone = -1; // what the lowest joint hangs on
	int neck_bone = -1; // first bone above the shoulders
	uint64_t known_version = 0;
	bool looked = false;
	String problem;

	String head_name;
	String left_hand_name;
	String right_hand_name;
	PackedStringArray still_names;

	double hit_strength = 1;
	double lean_strength = 1;
	double arm_strength = 1;
	bool follow_motion = true;

	Vector3 up = Vector3(0, 1, 0); // in the skeleton's space, from the rest pose
	Vector3 front = Vector3(0, 0, 1);
	double size = 1; // body height divided by 1.7 m, in the skeleton's units

	double give = 1; // how far the back bends for a blow

	mathdot_reactions::Follower follower;
	Vector3 given_acceleration;
	double given_turning = 0;
	Vector3 lean; // what the trunk does now
	Vector3 lean_velocity;
	double look = 0; // turn of the upper body into the curve
	double look_velocity = 0;
	bool at_rest = true;

	void _find();
	int _find_end(Skeleton3D *p_skeleton, const char *p_word, const LocalVector<bool> &p_legs, int p_other) const;
	void _add(int p_bone, mathdot_reactions::Part p_part, int p_below, double p_share, int p_next = -1);
	void _lean(Skeleton3D *p_skeleton, double p_delta);

protected:
	static void _bind_methods();
	void _skeleton_changed(Skeleton3D *p_old, Skeleton3D *p_new) override;
	void _set_active(bool p_active) override;
	void _process_modification(double p_delta) override;

public:
	bool add_hit(const Vector3 &p_place, const Vector3 &p_direction, double p_strength = 1);
	void set_motion(const Vector3 &p_acceleration, double p_turning);
	void clear_reactions();
	bool is_at_rest() const { return at_rest; }
	PackedStringArray get_reacting_bones();

	void set_hit_strength(double p_value) { hit_strength = CLAMP(p_value, 0.0, 3.0); }
	double get_hit_strength() const { return hit_strength; }
	void set_lean_strength(double p_value) { lean_strength = CLAMP(p_value, 0.0, 3.0); }
	double get_lean_strength() const { return lean_strength; }
	void set_arm_strength(double p_value) { arm_strength = CLAMP(p_value, 0.0, 2.0); }
	double get_arm_strength() const { return arm_strength; }
	void set_follow_motion(bool p_value);
	bool is_following_motion() const { return follow_motion; }
	void set_head_bone(const String &p_name);
	String get_head_bone() const { return head_name; }
	void set_left_hand_bone(const String &p_name);
	String get_left_hand_bone() const { return left_hand_name; }
	void set_right_hand_bone(const String &p_name);
	String get_right_hand_bone() const { return right_hand_name; }
	void set_still_bones(const PackedStringArray &p_names);
	PackedStringArray get_still_bones() const { return still_names; }

	PackedStringArray get_configuration_warnings() const override;
	bool has_process() const override { return true; }
};
