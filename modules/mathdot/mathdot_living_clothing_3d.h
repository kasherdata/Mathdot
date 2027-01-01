/**************************************************************************/
/*  mathdot_living_clothing_3d.h                                          */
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

#include "mathdot_plant_growth.h"

#include "scene/3d/node_3d.h"
#include "scene/resources/material.h"
#include "scene/resources/multimesh.h"

class DirectionalLight3D;
class MeshInstance3D;
class MultiMeshInstance3D;
class Skeleton3D;
class SkeletonModifier3D;

// Lets leaves, flowers and bark grow on a garment while the game runs. They follow the body and moving cloth,
// turn to the sun, shake in the wind and with every step, and wither when their sap runs out.
class MathdotLivingClothing3D : public Node3D {
	GDCLASS(MathdotLivingClothing3D, Node3D);

private:
	NodePath garment_path;
	NodePath cloth_path;
	int surface_index = -1;
	bool vertex_colors = false;
	Vector3 heart;
	int seed = 7;

	bool plants = true;
	float spacing = 0.0235f;
	int roots = 14;
	int most_leaves = 4600;
	float leaf_size = 0.05f;
	Color leaf_color = Color(0.2f, 0.36f, 0.19f);
	Color young_leaf_color = Color(0.5f, 0.27f, 0.2f);
	Color petal_color = Color(0.72f, 0.12f, 0.17f);
	Color stem_color = Color(0.36f, 0.34f, 0.2f);
	float sway = 1.0f;
	float detail_bias = 1.0f;

	PackedInt32Array leaf_surfaces;
	PackedInt32Array petal_surfaces;
	PackedInt32Array thorn_surfaces;
	PackedInt32Array vine_surfaces;
	Color vine_color = Color(0.3f, 0.24f, 0.14f);
	float vine_width = 0.011f;
	float shown_wilt = 0.0f;

	NodePath sun_path;
	float sunlight = 1.0f;
	Vector3 wind;
	float wind_gusts = 0.5f;

	bool bark = false;
	float bark_size = 0.062f;
	float bark_thickness = 0.014f;
	Color bark_color = Color(0.36f, 0.26f, 0.19f);
	float bark_hold = 1.5f;
	float bark_everywhere = 0.0f;

	Ref<Mesh> leaf_mesh;
	Ref<Mesh> petal_mesh;
	Ref<Mesh> bark_mesh;
	Ref<Material> leaf_material;
	Ref<Material> petal_material;
	Ref<Material> bark_material;

	MathdotGarmentSurface surface;
	MathdotPlantGrowth growth;

	struct Plate {
		MathdotGarmentSurface::Place place;
		Vector3 position;
		Vector3 normal;
		Vector2 along;
		float curve = 0.0f; // Of the garment across the plate, in radians per meter.
		float seed = 0.0f;
		float bark = 1.0f;
		bool broken = false;
	};

	struct Brace {
		Vector3 center;
		float start = 0.0f;
		float duration = 0.3f;
		float radius = 0.35f;
		float end = 0.0f;
	};

	enum PieceKind {
		PIECE_LEAF,
		PIECE_PETAL,
		PIECE_THORN,
	};

	// A leaf, petal or thorn that is modeled into the garment. It gets a bone of its own, so its material stays as it is.
	struct Piece {
		PieceKind kind = PIECE_LEAF;
		Vector3 stalk; // In the mesh, as the rest of these.
		Vector3 way; // To the tip.
		Vector3 up;
		Vector3 out; // Off the garment.
		int bones[MathdotGarmentSurface::MOST_BONES] = {};
		float weights[MathdotGarmentSurface::MOST_BONES] = {};
		int bone_count = 0;
		float seed = 0.0f;
		float length = 0.05f;
		float uneven = 0.0f;
		float far_out = 0.0f; // 0 at the heart, 1 at the far end.
		float size = 1.0f;
		float wait = 0.0f; // Seconds until it grows.
		float wilt = 0.0f;
		float brown = 0.0f;
		Vector3 facing = Vector3(0, 0, 1);
		Vector3 swing;
		Vector3 swing_speed;
		Vector3 last_position = Vector3(Math::INF, 0, 0);
		Vector3 last_speed;
	};

	enum BatchKind {
		BATCH_LEAF,
		BATCH_PETAL,
		BATCH_STEM,
		BATCH_BERRY,
		BATCH_BARK,
		BATCH_MAX,
	};

	// How closely the camera looks, so that nothing is done that can't be seen.
	struct Detail {
		bool seen = true;
		float leaves = 1.0f; // The share of leaves that is drawn. Those that are left get larger.
		float leaf_scale = 1.0f;
		float leaf_pixels = 1000.0f; // The height of a leaf on the screen.
	};

	// What all leaves share in one update. They are worked on in parts, on several threads.
	struct NodeJob {
		float delta = 0.0f;
		bool first = false;
		bool any_bark = false;
		Vector3 to_sun;
		float brightness = 0.0f;
		Vector3 shift;
		Color green;
		Color young_green;
		Color wood;
		float keep_light = 1.0f;
		float *leaves = nullptr;
		float *stems = nullptr;
	};

	struct Part {
		MathdotLivingClothing3D *who = nullptr;
		uint32_t part = 0;
	};

	struct Batch {
		MultiMeshInstance3D *node = nullptr;
		Ref<MultiMesh> multimesh;
		Vector<float> buffer;
		float *write = nullptr;
		int count = 0;
		int capacity = 0;
	};

	// A leaf, petal or piece of bark on its way to the ground.
	struct Bit {
		BatchKind kind = BATCH_LEAF;
		Vector3 position;
		Vector3 speed;
		float angle = 0.0f;
		float spin = 0.0f;
		float size = 0.05f;
		float seed = 0.0f;
		float age = 0.0f;
		bool lies = false;
		Color color;
	};

	struct Frame {
		Vector3 position;
		Vector3 side;
		Vector3 along;
		Vector3 normal;
	};

	// How a swing goes on over a frame, exactly for a push that holds still during it.
	struct SwingStep {
		float keep_place = 1.0f;
		float place_from_speed = 0.0f;
		float speed_from_place = 0.0f;
		float keep_speed = 1.0f;
	};
	static constexpr uint32_t NODES_IN_PART = 256;
	static constexpr int SWING_KINDS = 8;
	SwingStep leaf_steps[SWING_KINDS];
	SwingStep flower_step;

	LocalVector<Plate> plates;
	LocalVector<Piece> pieces;
	Ref<Mesh> source_mesh;
	Ref<ArrayMesh> own_mesh;
	RID own_skeleton;
	LocalVector<Ref<Material>> dry_materials; // For each surface with pieces, or none.
	LocalVector<Ref<Material>> own_overrides; // What the garment had there.
	LocalVector<Brace> braces;
	LocalVector<Bit> bits;
	Batch batches[BATCH_MAX];
	RandomPCG random;
	Detail detail;
	NodeJob job;
	AABB seen_box;
	uint64_t last_frame = UINT64_MAX;
	static LocalVector<MathdotLivingClothing3D *> everybody; // In the scene.
	LocalVector<uint8_t> drawn; // For each leaf: 1 if it is drawn, 2 if its stem is.

	LocalVector<int> bind_bones;
	LocalVector<Transform3D> bind_poses;
	LocalVector<Vector3> mesh_vertices; // As in the mesh.
	LocalVector<Vector3> skinned; // Now, from the origin of the frame.
	LocalVector<int> cloth_points; // For each vertex the point of the cloth that moves it, or -1.
	int cloth_tries = 10; // In how many more frames to look for those that aren't found.
	bool connected_late = false;
	Vector3 origin;
	Vector3 last_origin;
	float ground = 0.0f;

	ObjectID garment_id;
	ObjectID skeleton_id;
	ObjectID sun_id;
	uint64_t sun_search = 0;
	bool dirty = true;
	bool built = false;
	bool plant_dirty = true;
	double waiting = 0.0;
	float time = 0.0f;
	uint64_t frame_usec = 0;
	float pending_shake = 0.0f;

	void _make_dirty();
	void _make_plant_dirty();
	void _clear();
	bool _build();
	void _build_plates();
	void _setup_growth();
	void _make_batches();
	void _update_looks();
	MeshInstance3D *_get_garment() const;
	bool _is_piece_surface(int p_surface) const;
	bool _is_vine_surface(int p_surface) const;
	void _update_vines(bool p_all);
	void _build_pieces(MeshInstance3D *p_garment);
	void _drop_pieces();
	void _grow_piece(Piece &r_piece, float p_delta) const;
	void _update_pieces(float p_delta, const Vector3 &p_to_sun, float p_brightness, bool p_first, bool p_seen);
	void _swing(Vector3 &r_swing, Vector3 &r_speed, Vector3 &r_last_position, Vector3 &r_last_speed, const Vector3 &p_position, float p_length, float p_seed, float p_delta, const Vector3 &p_shift, bool p_first, Vector3 *r_air = nullptr);
	DirectionalLight3D *_find_sun();
	void _skin(bool p_points = true);
	class ClothHold;
	SkeletonModifier3D *_find_cloth(MeshInstance3D *p_garment) const;
	void _read_cloth();
	Frame _get_frame(const MathdotGarmentSurface::Place &p_place, const Vector2 &p_along) const;
	bool _is_in_sight(const AABB &p_box) const;
	Detail _get_detail();
	void _begin_update(float p_delta);
	void _update_nodes(uint32_t p_part);
	void _update_flowers();
	void _finish_update();
	void _do_part(uint32_t p_part, Part *p_parts);
	void _do_flowers(uint32_t p_index, MathdotLivingClothing3D **p_all);
	static void _update_all(LocalVector<MathdotLivingClothing3D *> &p_all);
	bool _prepare();
	bool _is_due();
	void _keep_drawn(BatchKind p_kind, uint8_t p_bit);
	void _before_draw();
	void _update_bits(float p_delta);
	Vector3 _get_wind(const Vector3 &p_at) const;
	float _get_bark_at(const Vector3 &p_rest) const;
	bool _to_rest(const Vector3 &p_world, Vector3 &r_rest);
	static SwingStep _make_step(float p_frequency, float p_damping, float p_delta);

	void _begin(BatchKind p_kind);
	static void _write(float *p_to, const Vector3 &p_x, const Vector3 &p_y, const Vector3 &p_z, const Vector3 &p_at, const Color &p_color, float p_a, float p_b, float p_c, float p_d);
	static void _write_blade(float *p_to, const Vector3 &p_at, float p_size, const Vector3 &p_way, const Vector3 &p_normal, float p_bend, float p_fold, float p_wilt, float p_seed, const Color &p_color);
	static bool _write_stem(float *p_to, const Vector3 &p_from, float p_radius_from, const Vector3 &p_to_end, float p_radius_to, const Color &p_color);
	float *_make_room(BatchKind p_kind, int p_count);
	void _put(BatchKind p_kind, const Vector3 &p_x, const Vector3 &p_y, const Vector3 &p_z, const Vector3 &p_at, const Color &p_color, float p_a, float p_b, float p_c, float p_d);
	void _put_blade(BatchKind p_kind, const Vector3 &p_at, float p_size, const Vector3 &p_way, const Vector3 &p_normal, float p_bend, float p_fold, float p_wilt, float p_seed, const Color &p_color);
	void _put_stem(const Vector3 &p_from, float p_radius_from, const Vector3 &p_to, float p_radius_to, const Color &p_color);
	void _finish_batch(BatchKind p_kind);
	void _put_flower(const MathdotPlantGrowth::Flower &p_flower, const Frame &p_frame, const Vector3 &p_axis, float p_scale);

protected:
	static void _bind_methods();
	void _notification(int p_what);

public:
	virtual PackedStringArray get_configuration_warnings() const override;

	void set_garment(const NodePath &p_path);
	NodePath get_garment() const { return garment_path; }
	void set_cloth(const NodePath &p_path);
	NodePath get_cloth() const { return cloth_path; }
	void set_surface(int p_surface);
	int get_surface() const { return surface_index; }
	void set_use_vertex_colors(bool p_enable);
	bool is_using_vertex_colors() const { return vertex_colors; }
	void set_heart(const Vector3 &p_heart);
	Vector3 get_heart() const { return heart; }
	void set_seed(int p_seed);
	int get_seed() const { return seed; }

	void set_plants(bool p_enable);
	bool has_plants() const { return plants; }
	void set_spacing(float p_spacing);
	float get_spacing() const { return spacing; }
	void set_roots(int p_roots);
	int get_roots() const { return roots; }
	void set_most_leaves(int p_most);
	int get_most_leaves() const { return most_leaves; }
	void set_grow_speed(float p_speed);
	float get_grow_speed() const;
	void set_leaf_size(float p_size) { leaf_size = p_size; }
	float get_leaf_size() const { return leaf_size; }
	void set_leaf_color(const Color &p_color) { leaf_color = p_color; }
	Color get_leaf_color() const { return leaf_color; }
	void set_young_leaf_color(const Color &p_color) { young_leaf_color = p_color; }
	Color get_young_leaf_color() const { return young_leaf_color; }
	void set_stem_color(const Color &p_color) { stem_color = p_color; }
	Color get_stem_color() const { return stem_color; }

	void set_leaf_surfaces(const PackedInt32Array &p_surfaces);
	PackedInt32Array get_leaf_surfaces() const { return leaf_surfaces; }
	void set_petal_surfaces(const PackedInt32Array &p_surfaces);
	PackedInt32Array get_petal_surfaces() const { return petal_surfaces; }
	void set_thorn_surfaces(const PackedInt32Array &p_surfaces);
	PackedInt32Array get_thorn_surfaces() const { return thorn_surfaces; }

	void set_vine_surfaces(const PackedInt32Array &p_surfaces);
	PackedInt32Array get_vine_surfaces() const { return vine_surfaces; }
	void set_vine_color(const Color &p_color);
	Color get_vine_color() const { return vine_color; }
	void set_vine_width(float p_width);
	float get_vine_width() const { return vine_width; }

	void set_flower_amount(float p_amount) { growth.flower_amount = p_amount; }
	float get_flower_amount() const { return growth.flower_amount; }
	void set_flower_size(float p_size) { growth.flower_size = MAX(p_size, 0.001f); }
	float get_flower_size() const { return growth.flower_size; }
	void set_flower_life(float p_life) { growth.flower_life = p_life; }
	float get_flower_life() const { return growth.flower_life; }
	void set_petals(int p_petals) { growth.petals = CLAMP(p_petals, 0, 100); }
	int get_petals() const { return growth.petals; }
	void set_petal_color(const Color &p_color) { petal_color = p_color; }
	Color get_petal_color() const { return petal_color; }

	void set_sap(float p_sap) { growth.sap = CLAMP(p_sap, 0.0f, 1.0f); }
	float get_sap() const { return growth.sap; }
	void set_sap_rate(float p_rate) { growth.sap_rate = p_rate; }
	float get_sap_rate() const { return growth.sap_rate; }
	void set_gloom(float p_gloom) { growth.gloom_goal = CLAMP(p_gloom, 0.0f, 1.0f); }
	float get_gloom() const { return growth.gloom_goal; }
	void set_wither_time(float p_time) { growth.wither_time = MAX(p_time, 0.1f); }
	float get_wither_time() const { return growth.wither_time; }
	void set_least_leaves(float p_share) { growth.least_leaves = CLAMP(p_share, 0.0f, 1.0f); }
	float get_least_leaves() const { return growth.least_leaves; }
	void set_joy(float p_joy) { growth.joy_goal = CLAMP(p_joy, -1.0f, 1.0f); }
	float get_joy() const { return growth.joy_goal; }
	void set_guard(float p_guard) { growth.guard_goal = CLAMP(p_guard, 0.0f, 1.0f); }
	float get_guard() const { return growth.guard_goal; }

	void set_sun(const NodePath &p_path);
	NodePath get_sun() const { return sun_path; }
	void set_sunlight(float p_sunlight) { sunlight = CLAMP(p_sunlight, 0.0f, 1.0f); }
	float get_sunlight() const { return sunlight; }
	void set_sun_follow(float p_follow) { growth.sun_follow = MAX(p_follow, 0.0f); }
	float get_sun_follow() const { return growth.sun_follow; }
	void set_sun_time(float p_time) { growth.sun_time = MAX(p_time, 0.01f); }
	float get_sun_time() const { return growth.sun_time; }

	void set_wind(const Vector3 &p_wind) { wind = p_wind; }
	Vector3 get_wind() const { return wind; }
	void set_wind_gusts(float p_gusts) { wind_gusts = MAX(p_gusts, 0.0f); }
	float get_wind_gusts() const { return wind_gusts; }
	void set_detail_bias(float p_bias) { detail_bias = MAX(p_bias, 0.01f); }
	float get_detail_bias() const { return detail_bias; }
	void set_sway(float p_sway) { sway = MAX(p_sway, 0.0f); }
	float get_sway() const { return sway; }

	void set_bark(bool p_enable);
	bool has_bark() const { return bark; }
	void set_bark_size(float p_size);
	float get_bark_size() const { return bark_size; }
	void set_bark_thickness(float p_thickness) { bark_thickness = p_thickness; }
	float get_bark_thickness() const { return bark_thickness; }
	void set_bark_color(const Color &p_color) { bark_color = p_color; }
	Color get_bark_color() const { return bark_color; }
	void set_bark_hold(float p_seconds) { bark_hold = MAX(p_seconds, 0.0f); }
	float get_bark_hold() const { return bark_hold; }
	void set_bark_everywhere(float p_amount) { bark_everywhere = CLAMP(p_amount, 0.0f, 1.0f); }
	float get_bark_everywhere() const { return bark_everywhere; }

	void set_leaf_mesh(const Ref<Mesh> &p_mesh);
	Ref<Mesh> get_leaf_mesh() const { return leaf_mesh; }
	void set_petal_mesh(const Ref<Mesh> &p_mesh);
	Ref<Mesh> get_petal_mesh() const { return petal_mesh; }
	void set_bark_mesh(const Ref<Mesh> &p_mesh);
	Ref<Mesh> get_bark_mesh() const { return bark_mesh; }
	void set_leaf_material(const Ref<Material> &p_material);
	Ref<Material> get_leaf_material() const { return leaf_material; }
	void set_petal_material(const Ref<Material> &p_material);
	Ref<Material> get_petal_material() const { return petal_material; }
	void set_bark_material(const Ref<Material> &p_material);
	Ref<Material> get_bark_material() const { return bark_material; }

	void restart();
	void grow(float p_seconds);
	void advance(float p_delta);
	void touch(const Vector3 &p_point);
	int cut(const Vector3 &p_point, float p_radius);
	void shake(float p_strength);
	void brace(const Vector3 &p_from, float p_seconds, float p_radius);
	float hit(const Vector3 &p_point, float p_strength);
	float get_bark_at(const Vector3 &p_point);

	int get_leaf_count() const;
	int get_flower_count() const { return growth.flowers.size(); }
	int get_piece_count() const { return pieces.size(); }
	PackedVector3Array get_piece_stalks() const;
	float get_coverage() const { return growth.get_coverage(); }
	float get_sun_alignment() const;
	float get_frame_time() const { return frame_usec / 1000.0f; }
};
