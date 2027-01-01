#include "mathdot_ground_marks.h"

#include "core/math/math_funcs.h"
#include "core/object/class_db.h"
#include "core/object/object.h"
#include "core/templates/local_vector.h"
#include "scene/main/scene_tree.h"

#include <cmath>
#include <cstring>

static constexpr double WORLD_LIMIT = 1000000.0;
static constexpr float MAX_STAMP_RADIUS = 3.0f;

double MathdotGroundMarks::_cell_size() const {
    return double(map_size) / resolution;
}

bool MathdotGroundMarks::_to_cell(const Vector2 &p_world, Vector2i &r_cell) const {
    if (!p_world.is_finite() || std::abs(double(p_world.x)) > WORLD_LIMIT || std::abs(double(p_world.y)) > WORLD_LIMIT) {
        return false;
    }
    const double unit = _cell_size();
    r_cell = Vector2i(int32_t(std::floor(double(p_world.x) / unit)), int32_t(std::floor(double(p_world.y) / unit)));
    return true;
}

void MathdotGroundMarks::_decay(Cell &r_cell) const {
    const double elapsed = now - r_cell.time;
    if (elapsed <= 0.0) {
        return;
    }
    for (int channel = 0; channel < 4; ++channel) {
        r_cell.strength[channel] *= float(std::exp2(-elapsed / half_life[channel]));
        if (r_cell.strength[channel] < EPSILON) {
            r_cell.strength[channel] = 0.0f;
        }
    }
    if (r_cell.strength[GRASS] == 0.0f) {
        r_cell.push = Vector2();
    }
    r_cell.time = now;
}

void MathdotGroundMarks::_prune() {
    LocalVector<Vector2i> expired;
    for (KeyValue<Vector2i, Cell> &entry : cells) {
        _decay(entry.value);
        if (entry.value.strength[0] == 0.0f && entry.value.strength[1] == 0.0f && entry.value.strength[2] == 0.0f && entry.value.strength[3] == 0.0f) {
            expired.push_back(entry.key);
        }
    }
    for (const Vector2i &key : expired) {
        cells.erase(key);
    }
}

bool MathdotGroundMarks::_insert(const Vector2i &p_cell, MarkKind p_kind, float p_value, const Vector2 &p_push) {
    if (p_value < EPSILON) {
        return true;
    }
    Cell *entry = cells.getptr(p_cell);
    if (!entry) {
        if (cells.size() >= MAX_CELLS) {
            return false;
        }
        Cell value;
        value.time = now;
        cells.insert(p_cell, value);
        entry = cells.getptr(p_cell);
    }
    _decay(*entry);
    if (p_value >= entry->strength[p_kind]) {
        entry->strength[p_kind] = p_value;
        if (p_kind == GRASS) {
            entry->push = p_push;
        }
    }
    dirty = true;
    return true;
}

bool MathdotGroundMarks::_stamp(const Vector2 &p_position, const Vector2 &p_forward, float p_half_width, float p_half_length, MarkKind p_kind, float p_strength, int p_foot) {
    Vector2i center_cell;
    if (!_to_cell(p_position, center_cell) || p_kind < FOOTPRINT || p_kind > WET ||
            !std::isfinite(p_half_width) || !std::isfinite(p_half_length) || !std::isfinite(p_strength) ||
            p_half_width <= 0.0f || p_half_length <= 0.0f ||
            p_half_width > MAX_STAMP_RADIUS || p_half_length > MAX_STAMP_RADIUS ||
            !p_forward.is_finite()) {
        return false;
    }
    p_strength = CLAMP(p_strength, 0.0f, 1.0f);
    if (p_strength == 0.0f) {
        return true;
    }

    Vector2 axis = p_forward.length_squared() > 0.000001f ? p_forward.normalized() : Vector2(0, 1);
    const Vector2 side = Vector2(axis.y, -axis.x);
    const double unit = _cell_size();
    const int extent = int(std::ceil(MAX(p_half_width, p_half_length) * 1.5 / unit)) + 1;
    const Vector2 push = p_forward.length_squared() > 0.000001f ? p_forward.normalized() : Vector2();

    // First collect touched samples so a capacity refusal never inserts half a mark.
    struct Touch {
        Vector2i coord;
        float value;
    };
    LocalVector<Touch> touched;
    int missing = 0;
    for (int z = -extent; z <= extent; ++z) {
        for (int x = -extent; x <= extent; ++x) {
            const Vector2i coord = center_cell + Vector2i(x, z);
            const Vector2 delta = Vector2((double(coord.x) + 0.5) * unit - p_position.x,
                    (double(coord.y) + 0.5) * unit - p_position.y);
            const float along = delta.dot(axis) / p_half_length;
            float across = delta.dot(side) / p_half_width;
            if (p_foot != 0) {
                // Rounded heel, broader toe box, medial arch. Opposite feet mirror
                // the small waist offset without shifting the supplied center.
                const float toe = CLAMP((along + 0.4f) / 0.9f, 0.0f, 1.0f);
                const float arch = MAX(0.0f, 1.0f - std::abs(along + 0.15f) * 3.0f);
                across = (across - 0.14f * p_foot * arch) / (0.76f + 0.24f * toe);
            }
            const float r2 = along * along + across * across;
            const float value = MAX(0.0f, 1.0f - r2);
            const float mark = p_strength * value * value;
            if (mark < EPSILON) {
                continue;
            }
            touched.push_back({ coord, mark });
            missing += cells.has(coord) ? 0 : 1;
        }
    }
    if (touched.is_empty()) {
        return false;
    }
    if (cells.size() + missing > MAX_CELLS) {
        _prune();
        missing = 0;
        for (const Touch &touch : touched) {
            missing += cells.has(touch.coord) ? 0 : 1;
        }
        if (cells.size() + missing > MAX_CELLS) {
            return false;
        }
    }
    for (const Touch &touch : touched) {
        _insert(touch.coord, p_kind, touch.value, push);
    }
    return true;
}

bool MathdotGroundMarks::add_footprint(const Vector3 &p_world, const Vector2 &p_forward, bool p_left, float p_width, float p_length, float p_strength) {
    return _stamp(Vector2(p_world.x, p_world.z), p_forward, p_width * 0.5f, p_length * 0.5f, FOOTPRINT, p_strength, p_left ? -1 : 1);
}

bool MathdotGroundMarks::add_round_mark(const Vector3 &p_world, MarkKind p_kind, float p_radius, float p_strength, const Vector2 &p_push) {
    return _stamp(Vector2(p_world.x, p_world.z), p_push, p_radius, p_radius, p_kind, p_strength, 0);
}

bool MathdotGroundMarks::register_character(Node3D *p_character, float p_radius, float p_strength, float p_spacing) {
    if (!p_character || !p_character->is_inside_tree() || !std::isfinite(p_radius) || !std::isfinite(p_strength) ||
            !std::isfinite(p_spacing) || p_radius <= 0.0f || p_radius > MAX_STAMP_RADIUS ||
            p_spacing < 0.02f || p_spacing > 3.0f) {
        return false;
    }
    const ObjectID id = p_character->get_instance_id();
    for (int index = 0; index < walkers.size(); ++index) {
        if (walkers[index].id == id) {
            walkers.remove_at(index);
            break;
        }
    }
    if (walkers.size() >= MAX_WALKERS) {
        return false;
    }
    const Vector3 position = p_character->get_global_position();
    walkers.push_back({ id, Vector2(position.x, position.z), p_radius, CLAMP(p_strength, 0.0f, 1.0f), p_spacing });
    return true;
}

void MathdotGroundMarks::unregister_character(Node3D *p_character) {
    if (!p_character) {
        return;
    }
    const ObjectID id = p_character->get_instance_id();
    for (int index = walkers.size() - 1; index >= 0; --index) {
        if (walkers[index].id == id) {
            walkers.remove_at(index);
        }
    }
}

void MathdotGroundMarks::_update_walkers() {
    for (int index = walkers.size() - 1; index >= 0; --index) {
        Walker &walker = walkers.write[index];
        Node3D *character = Object::cast_to<Node3D>(ObjectDB::get_instance(walker.id));
        if (!character || !character->is_inside_tree()) {
            walkers.remove_at(index);
            continue;
        }
        const Vector3 position = character->get_global_position();
        const Vector2 current(position.x, position.z);
        if (!current.is_finite()) {
            continue;
        }
        const Vector2 travel = current - walker.last_stamp;
        const float distance = travel.length();
        if (distance < walker.spacing) {
            continue;
        }
        const Vector2 direction = travel / distance;
        // Teleports or unusually large intervals must not stamp a line through
        // the world. The most recent endpoint still receives an actual mark.
        const int count = distance > 64.0f * walker.spacing ? 1 : int(distance / walker.spacing);
        const Vector2 start = distance > 64.0f * walker.spacing ? current - direction * walker.spacing : walker.last_stamp;
        for (int step_index = 1; step_index <= count; ++step_index) {
            const Vector2 where = start + direction * (walker.spacing * step_index);
            _stamp(where, direction, walker.radius, walker.radius, GRASS, walker.strength, 0);
            walker.last_stamp = where;
        }
    }
}

Vector2 MathdotGroundMarks::_target_position() const {
    const Node3D *target = follow_target.is_empty() ? nullptr : Object::cast_to<Node3D>(get_node_or_null(follow_target));
    const Vector3 position = target && target->is_inside_tree() ? target->get_global_position() : get_global_position();
    return Vector2(position.x, position.z);
}

Vector2 MathdotGroundMarks::get_window_origin() const {
    const double unit = _cell_size();
    return Vector2(window_cell.x * unit, window_cell.y * unit);
}

Dictionary MathdotGroundMarks::sample(const Vector3 &p_world) const {
    Dictionary result;
    Vector2i coord;
    Cell cell;
    const bool valid = _to_cell(Vector2(p_world.x, p_world.z), coord);
    const Cell *entry = valid ? cells.getptr(coord) : nullptr;
    if (entry) {
        cell = *entry;
        _decay(cell);
    }
    const Vector2i relative = coord - window_cell;
    result["visible"] = valid && has_window && relative.x >= 0 && relative.y >= 0 && relative.x < resolution && relative.y < resolution;
    result["footprint"] = cell.strength[FOOTPRINT];
    result["grass"] = cell.strength[GRASS];
    result["scorch"] = cell.strength[SCORCH];
    result["wet"] = cell.strength[WET];
    result["push"] = cell.push * cell.strength[GRASS];
    return result;
}

void MathdotGroundMarks::_reset_map() {
    cells.clear();
    has_window = false;
    dirty = true;
    scalar_texture.unref();
    push_texture.unref();
    scalar_image.unref();
    push_image.unref();
    for (const Ref<ShaderMaterial> &material : materials) {
        material->set_shader_parameter("mathdot_marks_span", 0.0f);
    }
}

void MathdotGroundMarks::clear_marks() {
    cells.clear();
    dirty = true;
}

void MathdotGroundMarks::set_map_size(float p_size) {
    if (!std::isfinite(p_size) || p_size < 8.0f || p_size > 128.0f || map_size == p_size) {
        return;
    }
    map_size = p_size;
    _reset_map();
}

void MathdotGroundMarks::set_resolution(int p_resolution) {
    if ((p_resolution != 128 && p_resolution != 256 && p_resolution != 512 && p_resolution != 1024) || resolution == p_resolution) {
        return;
    }
    resolution = p_resolution;
    _reset_map();
}

void MathdotGroundMarks::set_update_hz(float p_hz) {
    if (std::isfinite(p_hz)) {
        update_hz = CLAMP(p_hz, 1.0f, 60.0f);
    }
}

void MathdotGroundMarks::set_follow_target(const NodePath &p_target) {
    follow_target = p_target;
    dirty = true;
}

void MathdotGroundMarks::set_automatic_update(bool p_enabled) {
    automatic_update = p_enabled;
    set_process_internal(p_enabled && is_inside_tree());
}

#define MARK_HALF_LIFE_SETTER(NAME, KIND) \
    void MathdotGroundMarks::set_##NAME##_half_life(float p_seconds) { \
        if (std::isfinite(p_seconds) && p_seconds > 0.0f) { \
            _prune(); \
            half_life[KIND] = CLAMP(p_seconds, 0.1f, 3600.0f); \
            dirty = true; \
        } \
    }

MARK_HALF_LIFE_SETTER(footprint, FOOTPRINT)
MARK_HALF_LIFE_SETTER(grass, GRASS)
MARK_HALF_LIFE_SETTER(scorch, SCORCH)
MARK_HALF_LIFE_SETTER(wet, WET)
#undef MARK_HALF_LIFE_SETTER

void MathdotGroundMarks::advance(double p_delta) {
    if (!std::isfinite(p_delta) || p_delta < 0.0) {
        return;
    }
    now += p_delta;
    refresh_elapsed += p_delta;
    _update_walkers();
    if (refresh_elapsed >= 1.0 / update_hz) {
        refresh();
        refresh_elapsed = 0.0;
    }
}

void MathdotGroundMarks::refresh() {
    if (!is_inside_tree()) {
        return;
    }
    Vector2i center;
    if (!_to_cell(_target_position(), center)) {
        return;
    }
    const Vector2i new_window = center - Vector2i(resolution / 2, resolution / 2);
    const bool moved = !has_window || new_window != window_cell;
    const bool alive_before_prune = !cells.is_empty();
    _prune();
    if (!dirty && !moved && !alive_before_prune) {
        return;
    }
    window_cell = new_window;
    has_window = true;
    const int bytes = resolution * resolution * 4;
    scalar_bytes.resize(bytes);
    push_bytes.resize(bytes);
    uint8_t *scalars = scalar_bytes.ptrw();
    uint8_t *push = push_bytes.ptrw();
    memset(scalars, 0, bytes);
    // Direction is signed, encoded with a zero at byte 128. Exact zero for
    // untouched cells, and no diffusion from cleared/reused memory.
    memset(push, 128, bytes);
    for (const KeyValue<Vector2i, Cell> &entry : cells) {
        const Vector2i local = entry.key - window_cell;
        if (local.x < 0 || local.y < 0 || local.x >= resolution || local.y >= resolution) {
            continue;
        }
        const int offset = (local.y * resolution + local.x) * 4;
        for (int channel = 0; channel < 4; ++channel) {
            scalars[offset + channel] = uint8_t(CLAMP(int(std::round(entry.value.strength[channel] * 255.0f)), 0, 255));
        }
        const Vector2 vector = entry.value.push * entry.value.strength[GRASS];
        push[offset] = uint8_t(CLAMP(int(std::round(vector.x * 127.0f)) + 128, 1, 255));
        push[offset + 1] = uint8_t(CLAMP(int(std::round(vector.y * 127.0f)) + 128, 1, 255));
    }
    if (scalar_image.is_null()) {
        scalar_image = Image::create_from_data(resolution, resolution, false, Image::FORMAT_RGBA8, scalar_bytes);
        push_image = Image::create_from_data(resolution, resolution, false, Image::FORMAT_RGBA8, push_bytes);
        scalar_texture = ImageTexture::create_from_image(scalar_image);
        push_texture = ImageTexture::create_from_image(push_image);
    } else {
        if (scalar_image->get_data() != scalar_bytes) {
            scalar_image->set_data(resolution, resolution, false, Image::FORMAT_RGBA8, scalar_bytes);
            scalar_texture->update(scalar_image);
        }
        if (push_image->get_data() != push_bytes) {
            push_image->set_data(resolution, resolution, false, Image::FORMAT_RGBA8, push_bytes);
            push_texture->update(push_image);
        }
    }
    _refresh_materials();
    dirty = false;
}

void MathdotGroundMarks::_refresh_materials() {
    for (const Ref<ShaderMaterial> &material : materials) {
        material->set_shader_parameter("mathdot_marks_scalar", scalar_texture);
        material->set_shader_parameter("mathdot_marks_push", push_texture);
        material->set_shader_parameter("mathdot_marks_origin", get_window_origin());
        material->set_shader_parameter("mathdot_marks_span", map_size);
        material->set_shader_parameter("mathdot_marks_resolution", float(resolution));
    }
}

void MathdotGroundMarks::bind_material(const Ref<ShaderMaterial> &p_material) {
    if (p_material.is_null() || materials.has(p_material)) {
        return;
    }
    materials.push_back(p_material);
    if (!has_window) {
        refresh();
    }
    if (has_window) {
        _refresh_materials();
    }
}

void MathdotGroundMarks::unbind_material(const Ref<ShaderMaterial> &p_material) {
    const int index = materials.find(p_material);
    if (index >= 0) {
        materials.remove_at(index);
        p_material->set_shader_parameter("mathdot_marks_span", 0.0f);
    }
}

void MathdotGroundMarks::_notification(int p_what) {
    if (p_what == NOTIFICATION_READY) {
        set_process_internal(automatic_update);
        refresh();
    } else if (p_what == NOTIFICATION_INTERNAL_PROCESS) {
        advance(get_process_delta_time());
    }
}

void MathdotGroundMarks::_bind_methods() {
    ClassDB::bind_method(D_METHOD("set_map_size", "meters"), &MathdotGroundMarks::set_map_size);
    ClassDB::bind_method(D_METHOD("get_map_size"), &MathdotGroundMarks::get_map_size);
    ClassDB::bind_method(D_METHOD("set_resolution", "pixels"), &MathdotGroundMarks::set_resolution);
    ClassDB::bind_method(D_METHOD("get_resolution"), &MathdotGroundMarks::get_resolution);
    ClassDB::bind_method(D_METHOD("set_update_hz", "hz"), &MathdotGroundMarks::set_update_hz);
    ClassDB::bind_method(D_METHOD("get_update_hz"), &MathdotGroundMarks::get_update_hz);
    ClassDB::bind_method(D_METHOD("set_follow_target", "target"), &MathdotGroundMarks::set_follow_target);
    ClassDB::bind_method(D_METHOD("get_follow_target"), &MathdotGroundMarks::get_follow_target);
    ClassDB::bind_method(D_METHOD("set_automatic_update", "enabled"), &MathdotGroundMarks::set_automatic_update);
    ClassDB::bind_method(D_METHOD("is_automatic_update"), &MathdotGroundMarks::is_automatic_update);

#define BIND_HALF_LIFE(NAME) \
    ClassDB::bind_method(D_METHOD("set_" #NAME "_half_life", "seconds"), &MathdotGroundMarks::set_##NAME##_half_life); \
    ClassDB::bind_method(D_METHOD("get_" #NAME "_half_life"), &MathdotGroundMarks::get_##NAME##_half_life); \
    ADD_PROPERTY(PropertyInfo(Variant::FLOAT, #NAME "_half_life", PROPERTY_HINT_RANGE, "0.1,3600,0.1,or_greater,suffix:s"), "set_" #NAME "_half_life", "get_" #NAME "_half_life");
    BIND_HALF_LIFE(footprint)
    BIND_HALF_LIFE(grass)
    BIND_HALF_LIFE(scorch)
    BIND_HALF_LIFE(wet)
#undef BIND_HALF_LIFE

    ClassDB::bind_method(D_METHOD("add_footprint", "world", "forward", "left", "width", "length", "strength"), &MathdotGroundMarks::add_footprint, DEFVAL(0.18f), DEFVAL(0.30f), DEFVAL(1.0f));
    ClassDB::bind_method(D_METHOD("add_round_mark", "world", "kind", "radius", "strength", "push"), &MathdotGroundMarks::add_round_mark, DEFVAL(1.0f), DEFVAL(Vector2()));
    ClassDB::bind_method(D_METHOD("register_character", "character", "radius", "strength", "spacing"), &MathdotGroundMarks::register_character, DEFVAL(0.3f), DEFVAL(1.0f), DEFVAL(0.15f));
    ClassDB::bind_method(D_METHOD("unregister_character", "character"), &MathdotGroundMarks::unregister_character);
    ClassDB::bind_method(D_METHOD("bind_material", "material"), &MathdotGroundMarks::bind_material);
    ClassDB::bind_method(D_METHOD("unbind_material", "material"), &MathdotGroundMarks::unbind_material);
    ClassDB::bind_method(D_METHOD("get_scalar_texture"), &MathdotGroundMarks::get_scalar_texture);
    ClassDB::bind_method(D_METHOD("get_push_texture"), &MathdotGroundMarks::get_push_texture);
    ClassDB::bind_static_method("MathdotGroundMarks", D_METHOD("get_shader_include"), &MathdotGroundMarks::get_shader_include);
    ClassDB::bind_method(D_METHOD("get_window_origin"), &MathdotGroundMarks::get_window_origin);
    ClassDB::bind_method(D_METHOD("sample", "world"), &MathdotGroundMarks::sample);
    ClassDB::bind_method(D_METHOD("get_active_cell_count"), &MathdotGroundMarks::get_active_cell_count);
    ClassDB::bind_method(D_METHOD("get_character_count"), &MathdotGroundMarks::get_character_count);
    ClassDB::bind_method(D_METHOD("clear_marks"), &MathdotGroundMarks::clear_marks);
    ClassDB::bind_method(D_METHOD("advance", "delta"), &MathdotGroundMarks::advance);
    ClassDB::bind_method(D_METHOD("refresh"), &MathdotGroundMarks::refresh);

    ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "map_size", PROPERTY_HINT_RANGE, "8,128,0.1,suffix:m"), "set_map_size", "get_map_size");
    ADD_PROPERTY(PropertyInfo(Variant::INT, "resolution", PROPERTY_HINT_ENUM, "128:128,256:256,512:512,1024:1024"), "set_resolution", "get_resolution");
    ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "update_hz", PROPERTY_HINT_RANGE, "1,60,1,suffix:Hz"), "set_update_hz", "get_update_hz");
    ADD_PROPERTY(PropertyInfo(Variant::NODE_PATH, "follow_target", PROPERTY_HINT_NODE_PATH_VALID_TYPES, "Node3D"), "set_follow_target", "get_follow_target");
    ADD_PROPERTY(PropertyInfo(Variant::BOOL, "automatic_update"), "set_automatic_update", "is_automatic_update");

    BIND_ENUM_CONSTANT(FOOTPRINT);
    BIND_ENUM_CONSTANT(GRASS);
    BIND_ENUM_CONSTANT(SCORCH);
    BIND_ENUM_CONSTANT(WET);
}

Ref<ShaderInclude> MathdotGroundMarks::get_shader_include() {
    Ref<ShaderInclude> include;
    include.instantiate();
    include->set_code(R"MARKSHADER(
uniform sampler2D mathdot_marks_scalar : filter_linear, repeat_disable;
uniform sampler2D mathdot_marks_push : filter_linear, repeat_disable;
uniform vec2 mathdot_marks_origin;
uniform float mathdot_marks_span = 0.0;
uniform float mathdot_marks_resolution = 512.0;

vec2 mathdot_marks_uv(vec2 world_xz) {
    return (world_xz - mathdot_marks_origin) / max(mathdot_marks_span, 0.0001);
}

bool mathdot_marks_inside(vec2 uv) {
    return mathdot_marks_span > 0.0 && all(greaterThanEqual(uv, vec2(0.0))) && all(lessThan(uv, vec2(1.0)));
}

float mathdot_marks_edge_weight(vec2 uv) {
    float border = min(min(uv.x, uv.y), min(1.0 - uv.x, 1.0 - uv.y));
    return smoothstep(0.0, 2.0 / max(mathdot_marks_resolution, 1.0), border);
}

// RGBA: pressed footprint depth fraction, grass compression, scorch, wetness.
vec4 mathdot_marks_values(vec2 world_xz) {
    vec2 uv = mathdot_marks_uv(world_xz);
    if (!mathdot_marks_inside(uv)) {
        return vec4(0.0);
    }
    return texture(mathdot_marks_scalar, uv) * mathdot_marks_edge_weight(uv);
}

vec2 mathdot_marks_grass_push(vec2 world_xz) {
    vec2 uv = mathdot_marks_uv(world_xz);
    if (!mathdot_marks_inside(uv)) {
        return vec2(0.0);
    }
    return ((texture(mathdot_marks_push, uv).rg * 255.0 - 128.0) / 127.0) * mathdot_marks_edge_weight(uv);
}

// Height is NEGATIVE pressed depth in meters. Returns world-space normal
// of the dent on a horizontal surface; combine with the material normal
// using tangent-space conversion appropriate to the surface.
vec3 mathdot_marks_dent_normal(vec2 world_xz, float depth_meters) {
    float step_meters = mathdot_marks_span / max(mathdot_marks_resolution, 1.0);
    if (step_meters <= 0.0) {
        return vec3(0.0, 1.0, 0.0);
    }
    vec2 dx = vec2(step_meters, 0.0);
    vec2 dz = vec2(0.0, step_meters);
    float dhdx = -depth_meters * (mathdot_marks_values(world_xz + dx).r - mathdot_marks_values(world_xz - dx).r) / (2.0 * step_meters);
    float dhdz = -depth_meters * (mathdot_marks_values(world_xz + dz).r - mathdot_marks_values(world_xz - dz).r) / (2.0 * step_meters);
    return normalize(vec3(-dhdx, 1.0, -dhdz));
}

// Sample once at blade root. Convert world XZ push to blade-local axes before
// adding the existing bending_grass wind, and limit the final bend angle.
vec2 mathdot_marks_bend_wind(vec2 world_xz, mat4 world_to_local, vec2 wind, float strength) {
    vec2 push = mathdot_marks_grass_push(world_xz);
    vec3 local_push = (world_to_local * vec4(push.x, 0.0, push.y, 0.0)).xyz;
    vec2 combined = wind + local_push.xz * strength;
    return combined * min(1.0, 1.2 / max(length(combined), 0.0001));
}
)MARKSHADER");
    return include;
}
