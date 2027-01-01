#pragma once

#include "core/object/object_id.h"
#include "core/templates/hash_map.h"
#include "core/templates/vector.h"
#include "scene/3d/node_3d.h"
#include "scene/resources/image_texture.h"
#include "scene/resources/material.h"
#include "scene/resources/shader_include.h"

class MathdotGroundMarks : public Node3D {
    GDCLASS(MathdotGroundMarks, Node3D);

public:
    enum MarkKind {
        FOOTPRINT,
        GRASS,
        SCORCH,
        WET,
    };

private:
    // Marks live in square tiles of world cells, so that fading and packing run
    // over plain arrays. Empty tiles are freed, and far ones when there are too many.
    static constexpr int TILE_SHIFT = 5;
    static constexpr int TILE_SIDE = 1 << TILE_SHIFT;
    static constexpr int TILE_CELLS = TILE_SIDE * TILE_SIDE;
    struct Tile {
        float strength[4][TILE_CELLS] = {};
        Vector2 push[TILE_CELLS];
        double time = 0;
        bool used[4] = {}; // Kinds of marks this tile holds.
    };
    struct Walker {
        ObjectID id;
        Vector2 last_stamp;
        float radius = 0.3f;
        float strength = 1.0f;
        float spacing = 0.15f;
    };

    // The largest window touches 33 x 33 tiles, so this always covers it.
    static constexpr int MAX_TILES = 2048;
    static constexpr int MAX_WALKERS = 256;
    static constexpr float EPSILON = 1.0f / 255.0f;

    HashMap<Vector2i, Tile *> tiles;
    Vector<Walker> walkers;
    Vector<Ref<ShaderMaterial>> materials;
    // Two of each, used in turn: a separate render thread may still read the last one.
    Ref<Image> scalar_images[2], push_images[2];
    int next_image = 0;
    Ref<ImageTexture> scalar_texture, push_texture;
    Vector2i window_cell;
    NodePath follow_target;
    bool automatic_update = true;
    int resolution = 512;
    float map_size = 30.0f;
    float update_hz = 15.0f;
    float half_life[4] = { 20.0f, 5.0f, 35.0f, 10.0f };
    double now = 0;
    double refresh_elapsed = 0;
    bool dirty = true;
    bool has_window = false;

    double _cell_size() const;
    bool _to_cell(const Vector2 &p_world, Vector2i &r_cell) const;
    void _refresh_materials();
    void _update_walkers();
    void _decay(Tile &r_tile) const;
    Tile *_get_or_add_tile(const Vector2i &p_key);
    void _drop_far_tiles();
    void _free_tiles();
    void _prune();
    bool _stamp(const Vector2 &p_position, const Vector2 &p_forward, float p_half_width, float p_half_length, MarkKind p_kind, float p_strength, int p_foot);
    void _reset_map();
    Vector2 _target_position() const;

protected:
    static void _bind_methods();
    void _notification(int p_what);

public:
    void set_map_size(float p_size);
    float get_map_size() const { return map_size; }
    void set_resolution(int p_resolution);
    int get_resolution() const { return resolution; }
    void set_update_hz(float p_hz);
    float get_update_hz() const { return update_hz; }
    void set_follow_target(const NodePath &p_target);
    NodePath get_follow_target() const { return follow_target; }
    void set_automatic_update(bool p_enabled);
    bool is_automatic_update() const { return automatic_update; }

    void set_footprint_half_life(float p_seconds);
    float get_footprint_half_life() const { return half_life[FOOTPRINT]; }
    void set_grass_half_life(float p_seconds);
    float get_grass_half_life() const { return half_life[GRASS]; }
    void set_scorch_half_life(float p_seconds);
    float get_scorch_half_life() const { return half_life[SCORCH]; }
    void set_wet_half_life(float p_seconds);
    float get_wet_half_life() const { return half_life[WET]; }

    bool add_footprint(const Vector3 &p_world, const Vector2 &p_forward, bool p_left, float p_width = 0.18f, float p_length = 0.30f, float p_strength = 1.0f);
    bool add_round_mark(const Vector3 &p_world, MarkKind p_kind, float p_radius, float p_strength = 1.0f, const Vector2 &p_push = Vector2());
    bool register_character(Node3D *p_character, float p_radius = 0.3f, float p_strength = 1.0f, float p_spacing = 0.15f);
    void unregister_character(Node3D *p_character);

    void bind_material(const Ref<ShaderMaterial> &p_material);
    void unbind_material(const Ref<ShaderMaterial> &p_material);
    Ref<ImageTexture> get_scalar_texture() const { return scalar_texture; }
    Ref<ImageTexture> get_push_texture() const { return push_texture; }
    static Ref<ShaderInclude> get_shader_include();
    Vector2 get_window_origin() const;
    Dictionary sample(const Vector3 &p_world) const;
    int get_active_cell_count() const;
    int get_character_count() const { return walkers.size(); }
    void clear_marks();
    void advance(double p_delta);
    void refresh();

    ~MathdotGroundMarks();
};
VARIANT_ENUM_CAST(MathdotGroundMarks::MarkKind);
