// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/skeleton_modifier_3d.h"
#include "reaction_core.h"
#include <array>

class MathdotBodyReactions3D : public SkeletonModifier3D {
	GDCLASS(MathdotBodyReactions3D, SkeletonModifier3D);

	static constexpr int MAX_BONES = 12, MAX_CHAIN = 512, MAX_HITS = 16;
	struct Bone {
		int index = -1;
		double cap = 0, total = 0, hit_gain = 0, lean_gain = 0;
		mathdot_reactions::State state;
	};
	struct Hit { Vector3 place, direction; double strength = 0, radius = 1; };
	std::array<Bone, MAX_BONES> bones;
	std::array<int, MAX_CHAIN> chain_indices{}, chain_parents{};
	std::array<Hit, MAX_HITS> hits;
	int count = 0, chain_count = 0, hit_count = 0, last_consumed_hits = 0, last_effective_hits = 0;
	uint64_t skeleton_version = 0;
	Vector3 motion_velocity, motion_acceleration;
	double motion_yaw = 0;
	String last_error;
	bool fail(const String &p_error);
	void invalidate();
	bool valid_layout(Skeleton3D *p_skeleton);
protected:
	static void _bind_methods();
	void _skeleton_changed(Skeleton3D *p_old, Skeleton3D *p_new) override;
	void _set_active(bool p_active) override;
	void _process_modification(double p_delta) override;
public:
	bool configure(const PackedStringArray &p_bones, const PackedStringArray &p_protected,
			const PackedFloat32Array &p_offset_degrees, const PackedFloat32Array &p_total_degrees,
			const PackedFloat32Array &p_hit_weights, const PackedFloat32Array &p_lean_weights);
	bool add_hit(const Vector3 &p_world_place, const Vector3 &p_world_direction, double p_strength, double p_radius = 0.8);
	bool set_motion(const Vector3 &p_world_velocity, const Vector3 &p_world_acceleration, double p_yaw_radians_per_second);
	void clear_reactions();
	bool is_configured() const { return count > 0; }
	String get_last_error() const { return last_error; }
	int get_pending_hits() const { return hit_count; }
	int get_last_consumed_hits() const { return last_consumed_hits; }
	int get_last_effective_hits() const { return last_effective_hits; }
	bool has_process() const override { return count > 0; }
};
