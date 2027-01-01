// SPDX-License-Identifier: MIT
#pragma once

#include "core/math/vector2i.h"
#include "core/math/vector3i.h"
#include "core/templates/vector.h"
#include "scene/3d/node_3d.h"
#include "scene/resources/image_texture.h"
#include "scene/resources/material.h"
#include "scene/resources/multimesh.h"

class BoxShape3D;
class MultiMeshInstance3D;
class PhysicsDirectSpaceState3D;

class MathdotRain : public Node3D {
    GDCLASS(MathdotRain, Node3D);

    struct Contact {
        bool valid = false;
        Vector3 position;
        Vector3 normal = Vector3(0, 1, 0);
    };

    struct Cell {
        bool scanned = false;
        Contact cover;
        Contact moving;
    };

    struct DropState {
        bool selected = false;
        bool visible = false;
        Vector3 bottom;
        Vector3 top;
        Contact impact;
        double splash_age = -1.0;
        double phase = 0.0;
    };

    struct Edge {
        Vector3i key;
        real_t high_y = 0.0;
        real_t low_y = 0.0;
        Vector3 start;
        Contact landing;
        Contact moving;
    };

    static constexpr int EDGE_CAPACITY = 256;
    static constexpr int INSTANCE_FLOATS = 16;

    bool enabled = true;
    NodePath follow_target;
    int grid_size = 64;
    double span = 30.0;
    double ceiling_y = 12.0;
    double floor_y = -6.0;
    double rain_amount = 0.45;
    double fall_speed = 10.0;
    double shutter_time = 0.025;
    double streak_width = 0.009;
    double wet_time = 18.0;
    double dry_time = 50.0;
    double surface_tolerance = 0.12;
    int scan_budget = 512;
    uint32_t cover_mask = 1;
    uint32_t moving_mask = 2;
    int seed = 1337;
    bool wet_outside_map = true;
    Color rain_color = Color(0.65, 0.78, 0.90, 0.4);

    Ref<BoxShape3D> probe;
    Vector<Cell> cells;
    Vector<Edge> edges;
    Vector2i first_cell;
    bool has_origin = false;
    bool invalidated = true;
    int pending_index = 0;
    int64_t total_rays = 0;
    int last_scan_rays = 0;
    int visible_streaks = 0;
    int visible_splashes = 0;
    int visible_drips = 0;
    bool edges_dirty = true;
    double elapsed = 0.0;
    double wetness = 0.0;

    Ref<Image> depth_image;
    Ref<ImageTexture> depth_texture;
    Ref<MultiMesh> streak_mesh;
    Ref<MultiMesh> splash_mesh;
    MultiMeshInstance3D *streak_node = nullptr;
    MultiMeshInstance3D *splash_node = nullptr;
    Vector<float> streak_buffer;
    Vector<float> splash_buffer;

    double _cell_size() const;
    static uint32_t _hash(Vector2i p_cell, uint32_t p_salt);
    static double _unit(uint32_t p_hash);
    Vector2 _sample_xz(Vector2i p_cell) const;
    Contact _ray(PhysicsDirectSpaceState3D *p_space, Vector2 p_xz, double p_top, double p_bottom, uint32_t p_mask) const;
    Contact _choose_contact(const Contact &p_cover, const Contact &p_moving) const;
    DropState _drop_state(Vector2i p_coord, const Cell &p_cell, double p_time) const;
    Vector2 _follow_position() const;
    int _index(Vector2i p_world_cell) const;
    Cell _read_cell(Vector2i p_world_cell) const;
    void _move_map(Vector2i p_first);
    void _scan(PhysicsDirectSpaceState3D *p_space);
    void _update_edges(PhysicsDirectSpaceState3D *p_space);
    bool _anything_moving(PhysicsDirectSpaceState3D *p_space, Vector2i p_cell, int p_side, double p_bottom);
    void _scan_moving(PhysicsDirectSpaceState3D *p_space);
    void _upload_depth();
    void _create_visuals();
    void _resize_visuals();
    void _hide_visuals();
    void _render(double p_time);
    static void _write_instance(float *p_buffer, int p_index, const Transform3D &p_transform, const Color &p_color);
    void _write_streak(float *p_buffer, int &r_count, int p_capacity, Vector3 p_bottom, Vector3 p_top, double p_width, const Color &p_color) const;
    void _write_splash(float *p_buffer, int &r_count, int p_capacity, const Contact &p_contact, double p_age, double p_duration, const Color &p_color) const;

protected:
    static void _bind_methods();
    void _notification(int p_what);

public:
    void set_enabled(bool p_value);
    bool is_enabled() const;
    void set_follow_target(const NodePath &p_value);
    NodePath get_follow_target() const;
    void set_grid_size(int p_value);
    int get_grid_size() const;
    void set_span(double p_value);
    double get_span() const;
    void set_ceiling_y(double p_value);
    double get_ceiling_y() const;
    void set_floor_y(double p_value);
    double get_floor_y() const;
    void set_rain_amount(double p_value);
    double get_rain_amount() const;
    void set_fall_speed(double p_value);
    double get_fall_speed() const;
    void set_shutter_time(double p_value);
    double get_shutter_time() const;
    void set_streak_width(double p_value);
    double get_streak_width() const;
    void set_wet_time(double p_value);
    double get_wet_time() const;
    void set_dry_time(double p_value);
    double get_dry_time() const;
    void set_surface_tolerance(double p_value);
    double get_surface_tolerance() const;
    void set_scan_budget(int p_value);
    int get_scan_budget() const;
    void set_cover_mask(uint32_t p_value);
    uint32_t get_cover_mask() const;
    void set_moving_mask(uint32_t p_value);
    uint32_t get_moving_mask() const;
    void set_seed(int p_value);
    int get_seed() const;
    void set_wet_outside_map(bool p_value);
    bool get_wet_outside_map() const;
    void set_rain_color(const Color &p_value);
    Color get_rain_color() const;

    void invalidate_depth();
    bool is_depth_ready() const;
    Ref<ImageTexture> get_depth_texture() const;
    Vector2 get_map_origin() const;
    Dictionary get_depth_at(Vector3 p_world_position) const;
    bool is_exposed(Vector3 p_world_position) const;
    double get_wetness() const;
    double get_rain_time() const;
    int get_last_scan_rays() const;
    int64_t get_total_scan_rays() const;
    Dictionary get_drop_at(Vector3 p_world_position, double p_time) const;
    int get_visible_streaks() const;
    int get_visible_splashes() const;
    int get_visible_drips() const;

    void update_ground_material(const Ref<ShaderMaterial> &p_material) const;
    static String get_ground_shader_code();

    MathdotRain();
    ~MathdotRain();
};

