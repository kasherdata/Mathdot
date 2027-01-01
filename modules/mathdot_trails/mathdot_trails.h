// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/node_3d.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/light_3d.h"
#include "scene/resources/material.h"
#include "trail_core.h"

class MathdotRibbonBuffer {
	MeshInstance3D *instance = nullptr;
	Ref<ArrayMesh> mesh;
	Ref<StandardMaterial3D> material;
	PackedByteArray positions, attributes;
	int capacity = 0, previous = 0;
public:
	void upload(Node3D *owner, const std::vector<mathdot_trails::Vertex> &vertices, Color color);
};

class MathdotWeaponTrail3D : public Node3D {
	GDCLASS(MathdotWeaponTrail3D, Node3D);
	NodePath blade_base, blade_tip;
	bool enabled = true, emitting = true;
	double lifetime = 0.35, sample_rate = 240, width = 1, end_width = 1, elapsed = 0;
	Color color = Color(0.65, 0.9, 1, 0.8);
	mathdot_trails::History history;
	std::vector<mathdot_trails::Edge> edges;
	std::vector<mathdot_trails::Vertex> triangles;
	MathdotRibbonBuffer buffer;
	void refresh();
protected:
	static void _bind_methods();
	void _notification(int p_what);
public:
	void set_blade_base(NodePath v) { blade_base=v; }
	NodePath get_blade_base() const { return blade_base; }
	void set_blade_tip(NodePath v) { blade_tip=v; }
	NodePath get_blade_tip() const { return blade_tip; }
	void set_enabled(bool v);
	bool is_enabled() const { return enabled; }
	void set_emitting(bool v);
	bool is_emitting() const { return emitting; }
	void set_lifetime(double v);
	double get_lifetime() const { return lifetime; }
	void set_sample_rate(double v);
	double get_sample_rate() const { return sample_rate; }
	void set_width(double v);
	double get_width() const { return width; }
	void set_end_width(double v);
	double get_end_width() const { return end_width; }
	void set_color(Color v) { color=v; }
	Color get_color() const { return color; }
	void clear();
	void sample_blade(Vector3 base,Vector3 tip,double time_seconds);
	PackedVector3Array get_sampled_edges() const;
	PackedVector3Array get_ribbon_vertices() const;
};

class MathdotLightning3D : public Node3D {
	GDCLASS(MathdotLightning3D, Node3D);
	Array target_paths;
	PackedVector3Array points;
	int seed = 1, segments = 12, branch_count = 1, light_count = 0;
	double flicker_hz = 14, width = 0.055, displacement = .09, elapsed=0, light_energy=0.8, light_range=2.0;
	bool enabled=true;
	Color color=Color(0.55,0.85,1,0.9);
	std::vector<mathdot_trails::V3> targets;
	std::vector<std::vector<mathdot_trails::V3>> paths;
	std::vector<mathdot_trails::Edge> edges;
	std::vector<mathdot_trails::Vertex> triangles;
	Vector<OmniLight3D *> lights;
	MathdotRibbonBuffer buffer;
	void refresh(uint32_t tick);
protected:
	static void _bind_methods();
	void _notification(int p_what);
public:
	void set_target_paths(Array v) {target_paths=v;}
	Array get_target_paths() const {return target_paths;}
	void set_points(PackedVector3Array v) {points=v;}
	PackedVector3Array get_points() const {return points;}
	void set_seed(int v) {seed=v;}
	int get_seed() const {return seed;}
	void set_segments(int v) {segments=CLAMP(v,2,64);}
	int get_segments() const {return segments;}
	void set_branch_count(int v) {branch_count=CLAMP(v,0,8);}
	int get_branch_count() const {return branch_count;}
	void set_light_count(int v) {light_count=CLAMP(v,0,16);}
	int get_light_count() const {return light_count;}
	void set_flicker_hz(double v);
	double get_flicker_hz() const {return flicker_hz;}
	void set_width(double v);
	double get_width() const {return width;}
	void set_displacement(double v);
	double get_displacement() const {return displacement;}
	void set_light_energy(double v);
	double get_light_energy() const {return light_energy;}
	void set_light_range(double v);
	double get_light_range() const {return light_range;}
	void set_enabled(bool v);
	bool is_enabled() const {return enabled;}
	void set_color(Color v) {color=v;}
	Color get_color() const {return color;}
	void rebuild(int tick);
	Array get_bolt_paths() const;
	PackedVector3Array get_ribbon_vertices() const;
};
