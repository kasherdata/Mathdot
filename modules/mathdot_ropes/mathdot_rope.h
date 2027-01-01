// SPDX-License-Identifier: MIT
#pragma once

#include "rope_core.h"

#include "scene/3d/physics/area_3d.h"
#include "scene/3d/physics/collision_shape_3d.h"
#include "scene/3d/visual_instance_3d.h"
#include "scene/resources/3d/box_shape_3d.h"

// A rope, a chain or a strap, with something hanging from it if wanted.
// Simulated and drawn in world space; does nothing while it hangs still.
class MathdotRope3D : public GeometryInstance3D {
	GDCLASS(MathdotRope3D, GeometryInstance3D);

public:
	enum Look {
		LOOK_ROPE,
		LOOK_CHAIN,
	};

private:
	static constexpr int MAX_TOUCHING = mathdot_ropes::Rope::MAX_OBSTACLES;
	static constexpr int RINGS = 4; // rings of the tube for one piece of the simulation
	static constexpr int SIDES = 12;

	mathdot_ropes::Rope solver;
	std::array<mathdot_ropes::V, mathdot_ropes::Rope::MAX_SEG + 1> previous{};
	bool automatic = true;
	bool restart_queued = false;
	bool anchors_queued = false;

	NodePath start_node;
	NodePath end_node;
	NodePath hanging_node;
	bool fixed_end = true;
	Vector3 end_offset = Vector3(2, 0, 0);
	double rope_length = 2.5;
	int segments = 16;
	double radius = 0.025;
	Look look = LOOK_ROPE;
	double hanging_weight = 5;
	double hanging_radius = 0;
	double damping = 0.5;
	Vector3 wind;
	double gusts = 0;
	uint32_t collision_mask = 0;

	ObjectID start_id, end_id, hanging_id;
	Basis hanging_basis;
	LocalVector<ObjectID> watchers;

	RID mesh;
	RID multimesh;
	int rings = 0;
	int links = 0;

	Area3D *sensor = nullptr;
	BoxShape3D *sensor_box = nullptr;
	CollisionShape3D *sensor_shape = nullptr;
	struct Touching {
		ObjectID id;
		Vector3 from_a, from_b;
		bool known = false;
	};
	LocalVector<Touching> touching;

	Node3D *_node(const NodePath &p_path, ObjectID &r_id, const char *p_what);
	void _watch(Node3D *p_node);
	void _forget();
	void _queue_restart();
	void _restart();
	void _queue_anchors();
	void _update_anchors();
	bool _anchor_places(Vector3 &r_start, Vector3 &r_end) const;
	void _tick(double p_delta);
	void _update_obstacles();
	void _body_entered(Node3D *p_body);
	void _body_exited(Node3D *p_body);
	void _make_sensor();
	void _fit_sensor();
	void _update_processing();
	void _make_mesh();
	void _draw(double p_fraction);
	void _draw_tube(const mathdot_ropes::Rope &p_rope);
	void _draw_links(const mathdot_ropes::Rope &p_rope);
	void _hang(const mathdot_ropes::Rope &p_rope);

protected:
	static void _bind_methods();
	void _notification(int p_what);

public:
	// By code, without anchor nodes: all places in world coordinates.
	bool configure(const Vector3 &p_start, const Vector3 &p_end, bool p_both, double p_length, int p_segments = 16);
	bool set_anchor_positions(const Vector3 &p_start, const Vector3 &p_end);
	bool apply_impulse(const Vector3 &p_point, const Vector3 &p_velocity);
	int advance(double p_seconds);
	void restart() { _restart(); }

	bool is_sleeping() const { return solver.asleep; }
	bool is_overstretched() const { return solver.overstretched; }
	uint64_t get_ticks() const { return solver.ticks; }
	double get_current_length() const { return solver.total(); }
	PackedVector3Array get_points() const;
	int get_link_count() const { return links; }

	void set_automatic(bool p_value);
	bool is_automatic() const { return automatic; }
	void set_start_node(const NodePath &p_path);
	NodePath get_start_node() const { return start_node; }
	void set_end_node(const NodePath &p_path);
	NodePath get_end_node() const { return end_node; }
	void set_hanging_node(const NodePath &p_path);
	NodePath get_hanging_node() const { return hanging_node; }
	void set_fixed_end(bool p_value);
	bool is_fixed_end() const { return fixed_end; }
	void set_end_offset(const Vector3 &p_value);
	Vector3 get_end_offset() const { return end_offset; }
	void set_rope_length(double p_value);
	double get_rope_length() const { return rope_length; }
	void set_segments(int p_value);
	int get_segments() const { return segments; }
	void set_radius(double p_value);
	double get_radius() const { return radius; }
	void set_look(Look p_value);
	Look get_look() const { return look; }
	void set_hanging_weight(double p_value);
	double get_hanging_weight() const { return hanging_weight; }
	void set_hanging_radius(double p_value);
	double get_hanging_radius() const { return hanging_radius; }
	void set_damping(double p_value);
	double get_damping() const { return damping; }
	bool set_wind(const Vector3 &p_value);
	void _set_wind(const Vector3 &p_value) { set_wind(p_value); }
	Vector3 get_wind() const { return wind; }
	void set_gusts(double p_value);
	double get_gusts() const { return gusts; }
	void set_collision_mask(uint32_t p_value);
	uint32_t get_collision_mask() const { return collision_mask; }

	AABB get_aabb() const override;
	PackedStringArray get_configuration_warnings() const override;
	MathdotRope3D();
	~MathdotRope3D();
};

VARIANT_ENUM_CAST(MathdotRope3D::Look);

// Sits unseen under an anchor and tells the rope when it moves, so that a
// sleeping rope needn't look every frame.
class MathdotRopeWatcher : public Node3D {
	GDCLASS(MathdotRopeWatcher, Node3D);

public:
	Callable moved;

protected:
	void _notification(int p_what) {
		if (p_what == NOTIFICATION_TRANSFORM_CHANGED && moved.is_valid()) {
			moved.call();
		}
	}
};
