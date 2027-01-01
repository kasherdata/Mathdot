// SPDX-License-Identifier: MIT
#include "mathdot_rain.h"
#include "rain_ground_shader.h"

#include "core/config/engine.h"
#include "core/object/class_db.h"
#include "core/templates/hash_map.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/multimesh_instance_3d.h"
#include "scene/main/viewport.h"
#include "scene/resources/3d/box_shape_3d.h"
#include "scene/resources/3d/primitive_meshes.h"
#include "scene/resources/3d/world_3d.h"
#include "servers/physics_3d/direct_states/physics_direct_space_state_3d.h"

MathdotRain::MathdotRain() {}
MathdotRain::~MathdotRain() {}

double MathdotRain::_cell_size() const {
    return span / double(grid_size);
}

uint32_t MathdotRain::_hash(Vector2i p_cell, uint32_t p_salt) {
    // Unsigned arithmetic intentionally wraps; world-cell identity is independent
    // of the current window origin and insertion order.
    uint32_t h = uint32_t(p_cell.x) * 0x9e3779b1U ^ uint32_t(p_cell.y) * 0x85ebca77U ^ p_salt;
    h ^= h >> 16;
    h *= 0x7feb352dU;
    h ^= h >> 15;
    h *= 0x846ca68bU;
    return h ^ (h >> 16);
}

double MathdotRain::_unit(uint32_t p_hash) {
    return double(p_hash) / 4294967296.0;
}

Vector2 MathdotRain::_sample_xz(Vector2i p_cell) const {
    // Keep the rain column and collision sample at the *same* subcell point.
    // Bounded deterministic jitter avoids the appearance of rows.
    double h = _cell_size();
    double jx = (_unit(_hash(p_cell, uint32_t(seed) ^ 0x8327819bU)) - 0.5) * 0.56;
    double jz = (_unit(_hash(p_cell, uint32_t(seed) ^ 0xa19f62e7U)) - 0.5) * 0.56;
    return Vector2((double(p_cell.x) + 0.5 + jx) * h, (double(p_cell.y) + 0.5 + jz) * h);
}

MathdotRain::Contact MathdotRain::_ray(PhysicsDirectSpaceState3D *p_space, Vector2 p_xz, double p_top, double p_bottom, uint32_t p_mask) const {
    Contact result;
    if (!p_space || p_mask == 0 || p_top <= p_bottom) {
        return result;
    }
    PS3DT::RayParameters params;
    params.from = Vector3(p_xz.x, p_top, p_xz.y);
    params.to = Vector3(p_xz.x, p_bottom, p_xz.y);
    params.collision_mask = p_mask;
    params.collide_with_bodies = true;
    params.collide_with_areas = false;
    params.hit_from_inside = false;
    params.hit_back_faces = true;
    PS3DT::RayResult hit;
    if (p_space->intersect_ray(params, hit)) {
        result.valid = true;
        result.position = hit.position;
        result.normal = hit.normal.length_squared() > CMP_EPSILON2 ? hit.normal.normalized() : Vector3(0, 1, 0);
    }
    return result;
}

MathdotRain::Contact MathdotRain::_choose_contact(const Contact &p_cover, const Contact &p_moving) const {
    if (p_moving.valid && (!p_cover.valid || p_moving.position.y > p_cover.position.y)) {
        return p_moving;
    }
    return p_cover;
}

MathdotRain::DropState MathdotRain::_drop_state(Vector2i p_coord, const Cell &p_cell, double p_time) const {
    DropState state;
    if (!p_cell.scanned || _unit(_hash(p_coord, uint32_t(seed) ^ 0x3e2b670dU)) >= rain_amount) {
        return state;
    }
    state.selected = true;
    state.impact = _choose_contact(p_cell.cover, p_cell.moving);
    double hit_y = state.impact.valid ? double(state.impact.position.y) : floor_y;
    Vector2 pos = _sample_xz(p_coord);
    state.phase = _unit(_hash(p_coord, uint32_t(seed) ^ 0x51a80237U));
    double cycle = ceiling_y - floor_y + fall_speed * 0.25;
    double y = ceiling_y - Math::fposmod(p_time * fall_speed + state.phase * cycle, cycle);
    if (y >= hit_y) {
        state.bottom = Vector3(pos.x, y, pos.y);
        state.top = Vector3(pos.x, MIN(ceiling_y, y + fall_speed * shutter_time), pos.y);
        state.visible = state.top.y > state.bottom.y;
    } else if (state.impact.valid) {
        state.splash_age = (hit_y - y) / fall_speed;
    }
    return state;
}

Vector2 MathdotRain::_follow_position() const {
    Node3D *target = nullptr;
    if (!follow_target.is_empty()) {
        target = Object::cast_to<Node3D>(get_node_or_null(follow_target));
    }
    if (!target && get_viewport()) {
        target = get_viewport()->get_camera_3d();
    }
    Vector3 position = target ? target->get_global_position() : get_global_position();
    return Vector2(position.x, position.z);
}

int MathdotRain::_index(Vector2i p_world_cell) const {
    if (!has_origin) {
        return -1;
    }
    Vector2i local = p_world_cell - first_cell;
    if (local.x < 0 || local.y < 0 || local.x >= grid_size || local.y >= grid_size) {
        return -1;
    }
    return local.y * grid_size + local.x;
}

MathdotRain::Cell MathdotRain::_read_cell(Vector2i p_world_cell) const {
    int index = _index(p_world_cell);
    return index < 0 || index >= cells.size() ? Cell() : cells[index];
}

void MathdotRain::_move_map(Vector2i p_first) {
    if (has_origin && !invalidated && first_cell == p_first && cells.size() == grid_size * grid_size) {
        return;
    }

    Vector<Cell> replacement;
    replacement.resize(grid_size * grid_size);
    bool reuse = has_origin && !invalidated && cells.size() == replacement.size();
    Cell *out = replacement.ptrw();
    if (reuse) {
        for (int z = 0; z < grid_size; ++z) {
            for (int x = 0; x < grid_size; ++x) {
                out[z * grid_size + x] = _read_cell(p_first + Vector2i(x, z));
            }
        }
    } else {
        for (int n = 0; n < replacement.size(); ++n) {
            out[n] = Cell();
        }
        edges.clear();
    }

    cells = replacement;
    first_cell = p_first;
    has_origin = true;
    invalidated = false;
    pending_index = 0;
    edges_dirty = true;
    // Keep only still-overlapping drips while newly exposed columns are scanned.
    if (reuse) {
        Vector<Edge> retained;
        for (const Edge &edge : edges) {
            Vector2i key(edge.key.x, edge.key.y);
            Vector2i neighbor = key + (edge.key.z == 0 ? Vector2i(1, 0) : Vector2i(0, 1));
            if (_index(key) >= 0 && _index(neighbor) >= 0) {
                retained.push_back(edge);
            }
        }
        edges = retained;
    }
    _upload_depth();
}

void MathdotRain::_scan(PhysicsDirectSpaceState3D *p_space) {
    last_scan_rays = 0;
    if (!p_space || !has_origin) {
        return;
    }
    Cell *cell_data = cells.ptrw();
    int scanned_count = 0;
    while (pending_index < cells.size() && scanned_count < scan_budget) {
        int i = pending_index++;
        if (cell_data[i].scanned) {
            continue;
        }
        Vector2i coord = first_cell + Vector2i(i % grid_size, i / grid_size);
        cell_data[i].cover = _ray(p_space, _sample_xz(coord), ceiling_y, floor_y, cover_mask);
        cell_data[i].scanned = true;
        ++scanned_count;
        if (cover_mask != 0) {
            ++last_scan_rays;
        }
    }
    total_rays += last_scan_rays;
    if (scanned_count > 0) {
        _upload_depth();
    }
    if (is_depth_ready() && edges_dirty) {
        _update_edges(p_space);
    }
}

void MathdotRain::_update_edges(PhysicsDirectSpaceState3D *p_space) {
    if (!p_space || !is_depth_ready()) {
        return;
    }
    HashMap<Vector3i, Edge> previous;
    for (const Edge &edge : edges) {
        previous.insert(edge.key, edge);
    }
    Vector<Edge> updated;
    // The two positive neighbor directions visit every grid edge exactly once.
    // Keep a bounded number of actual steep roof/arch/tree height transitions.
    for (int z = 0; z < grid_size && updated.size() < EDGE_CAPACITY; ++z) {
        for (int x = 0; x < grid_size && updated.size() < EDGE_CAPACITY; ++x) {
            Vector2i a = first_cell + Vector2i(x, z);
            const Cell &ca = cells[z * grid_size + x];
            if (!ca.scanned || !ca.cover.valid) {
                continue;
            }
            for (int axis = 0; axis < 2 && updated.size() < EDGE_CAPACITY; ++axis) {
                Vector2i b = a + (axis == 0 ? Vector2i(1, 0) : Vector2i(0, 1));
                int bi = _index(b);
                if (bi < 0) {
                    continue;
                }
                const Cell &cb = cells[bi];
                if (!cb.scanned || !cb.cover.valid || Math::abs(ca.cover.position.y - cb.cover.position.y) < 1.0) {
                    continue;
                }

                bool a_high = ca.cover.position.y > cb.cover.position.y;
                real_t high_y = a_high ? ca.cover.position.y : cb.cover.position.y;
                real_t low_y = a_high ? cb.cover.position.y : ca.cover.position.y;
                Vector3i key(a.x, a.y, axis);
                const Edge *saved = previous.getptr(key);
                if (saved && saved->high_y == high_y && saved->low_y == low_y) {
                    updated.push_back(*saved);
                    continue;
                }

                Vector2 high_xz = _sample_xz(a_high ? a : b);
                Vector2 low_xz = _sample_xz(a_high ? b : a);
                Contact high_contact = a_high ? ca.cover : cb.cover;
                Contact low_contact = a_high ? cb.cover : ca.cover;
                // Locate the actual high/low transition to within 1/16 of the
                // sample separation; landing is a real low-side collision.
                double threshold = (high_y + low_y) * 0.5;
                for (int step_index = 0; step_index < 4; ++step_index) {
                    Vector2 mid = high_xz.lerp(low_xz, 0.5);
                    Contact middle = _ray(p_space, mid, ceiling_y, floor_y, cover_mask);
                    ++total_rays;
                    if (middle.valid && middle.position.y >= threshold) {
                        high_xz = mid;
                        high_contact = middle;
                    } else {
                        // No hit: this edge would drain out of the scene, so
                        // decline the drip rather than invent a landing.
                        if (!middle.valid) {
                            low_contact = Contact();
                        } else {
                            low_contact = middle;
                        }
                        low_xz = mid;
                    }
                }
                if (!low_contact.valid || high_contact.position.y - low_contact.position.y < 0.5) {
                    continue;
                }
                Edge edge;
                edge.key = key;
                edge.high_y = high_y;
                edge.low_y = low_y;
                edge.start = Vector3(low_xz.x, high_contact.position.y, low_xz.y);
                edge.landing = low_contact;
                updated.push_back(edge);
            }
        }
    }
    edges = updated;
    edges_dirty = false;
}

bool MathdotRain::_anything_moving(PhysicsDirectSpaceState3D *p_space, Vector2i p_cell, int p_side, double p_bottom) {
    const double side = p_side * _cell_size();
    if (probe.is_null()) {
        probe.instantiate();
    }
    const Vector3 size(side, ceiling_y - p_bottom, side);
    if (probe->get_size() != size) {
        probe->set_size(size);
    }
    PS3DT::ShapeParameters params;
    params.shape_rid = probe->get_rid();
    params.transform.origin = Vector3(p_cell.x * _cell_size() + side * 0.5, (ceiling_y + p_bottom) * 0.5, p_cell.y * _cell_size() + side * 0.5);
    params.collision_mask = moving_mask;
    params.collide_with_areas = false;
    PS3DT::ShapeResult hit;
    return p_space->intersect_shape(params, &hit, 1) > 0;
}

void MathdotRain::_scan_moving(PhysicsDirectSpaceState3D *p_space) {
    if (!has_origin || moving_mask == 0 || rain_amount <= 0.0 || !p_space) {
        return;
    }
    Cell *moving_cells = cells.ptrw();
    // A ray for every column is dear. Look first for blocks of cells with anything moving in them.
    static constexpr int COARSE = 16;
    static constexpr int FINE = 4;
    for (int i = 0; i < cells.size(); ++i) {
        moving_cells[i].moving = Contact();
    }
    for (int big_z = 0; big_z < grid_size; big_z += COARSE) {
        for (int big_x = 0; big_x < grid_size; big_x += COARSE) {
            if (!_anything_moving(p_space, first_cell + Vector2i(big_x, big_z), COARSE, floor_y)) {
                continue;
            }
            for (int block = 0; block < (COARSE / FINE) * (COARSE / FINE); ++block) {
                const int from_x = big_x + block % (COARSE / FINE) * FINE;
                const int from_z = big_z + block / (COARSE / FINE) * FINE;
                if (from_x >= grid_size || from_z >= grid_size || !_anything_moving(p_space, first_cell + Vector2i(from_x, from_z), FINE, floor_y)) {
                    continue;
                }
                for (int z = from_z; z < MIN(from_z + FINE, grid_size); ++z) {
                    for (int x = from_x; x < MIN(from_x + FINE, grid_size); ++x) {
                        Cell &cell = moving_cells[z * grid_size + x];
                        const Vector2i coord = first_cell + Vector2i(x, z);
                        if (!cell.scanned || _unit(_hash(coord, uint32_t(seed) ^ 0x3e2b670dU)) >= rain_amount) {
                            continue;
                        }
                        // Do not allow cover geometry below the first static
                        // hit (e.g. a character underneath a roof).
                        const double bound = cell.cover.valid ? double(cell.cover.position.y) : floor_y;
                        cell.moving = _ray(p_space, _sample_xz(coord), ceiling_y, bound, moving_mask);
                    }
                }
            }
        }
    }

    Edge *drips = edges.ptrw();
    for (int i = 0; i < edges.size(); ++i) {
        Edge &edge = drips[i];
        edge.moving = _ray(p_space, Vector2(edge.start.x, edge.start.z), edge.start.y, edge.landing.position.y, moving_mask);
    }
}

void MathdotRain::_upload_depth() {
    if (depth_image.is_null() || depth_image->get_width() != grid_size) {
        depth_image = Image::create_empty(grid_size, grid_size, false, Image::FORMAT_RGBAF);
    }
    for (int z = 0; z < grid_size; ++z) {
        for (int x = 0; x < grid_size; ++x) {
            const Cell &cell = cells[z * grid_size + x];
            depth_image->set_pixel(x, z, Color(cell.cover.valid ? cell.cover.position.y : floor_y, cell.cover.valid ? 1.0 : 0.0, cell.scanned ? 1.0 : 0.0, 1.0));
        }
    }
    if (depth_texture.is_null()) {
        depth_texture = ImageTexture::create_from_image(depth_image);
    } else if (depth_texture->get_width() != grid_size) {
        depth_texture->set_image(depth_image);
    } else {
        depth_texture->update(depth_image);
    }
}

void MathdotRain::_create_visuals() {
    if (streak_node) {
        return;
    }
    Ref<StandardMaterial3D> material;
    material.instantiate();
    material->set_shading_mode(BaseMaterial3D::SHADING_MODE_UNSHADED);
    material->set_transparency(BaseMaterial3D::TRANSPARENCY_ALPHA);
    material->set_flag(BaseMaterial3D::FLAG_ALBEDO_FROM_VERTEX_COLOR, true);
    material->set_albedo(Color(1, 1, 1, 1));

    Ref<BoxMesh> box;
    box.instantiate();
    box->set_size(Vector3(1, 1, 1));
    box->set_material(material);

    Ref<TorusMesh> ring;
    ring.instantiate();
    ring->set_outer_radius(1.0);
    ring->set_inner_radius(0.82);
    ring->set_rings(16);
    ring->set_ring_segments(4);
    ring->set_material(material);

    streak_mesh.instantiate();
    splash_mesh.instantiate();
    streak_mesh->set_transform_format(MultiMesh::TRANSFORM_3D);
    splash_mesh->set_transform_format(MultiMesh::TRANSFORM_3D);
    streak_mesh->set_use_colors(true);
    splash_mesh->set_use_colors(true);
    streak_mesh->set_mesh(box);
    splash_mesh->set_mesh(ring);

    streak_node = memnew(MultiMeshInstance3D);
    splash_node = memnew(MultiMeshInstance3D);
    add_child(streak_node, false, INTERNAL_MODE_BACK);
    add_child(splash_node, false, INTERNAL_MODE_BACK);
    streak_node->set_as_top_level(true);
    splash_node->set_as_top_level(true);
    streak_node->set_global_transform(Transform3D());
    splash_node->set_global_transform(Transform3D());
    streak_node->set_physics_interpolation_mode(PHYSICS_INTERPOLATION_MODE_OFF);
    splash_node->set_physics_interpolation_mode(PHYSICS_INTERPOLATION_MODE_OFF);
    streak_node->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
    splash_node->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
    streak_node->set_multimesh(streak_mesh);
    splash_node->set_multimesh(splash_mesh);
    _resize_visuals();
}

void MathdotRain::_resize_visuals() {
    if (streak_mesh.is_null() || splash_mesh.is_null()) {
        return;
    }
    // One drop or two splash sprays per column; allocate once per quality
    // setting, and reuse same GPU resource and CPU buffers thereafter.
    int impact_capacity = grid_size * grid_size + EDGE_CAPACITY;
    streak_mesh->set_visible_instance_count(0);
    splash_mesh->set_visible_instance_count(0);
    streak_mesh->set_instance_count(2 * impact_capacity);
    splash_mesh->set_instance_count(impact_capacity);
    streak_buffer.resize(streak_mesh->get_instance_count() * INSTANCE_FLOATS);
    splash_buffer.resize(splash_mesh->get_instance_count() * INSTANCE_FLOATS);
    _hide_visuals();
}

void MathdotRain::_hide_visuals() {
    if (streak_mesh.is_valid()) {
        streak_mesh->set_visible_instance_count(0);
    }
    if (splash_mesh.is_valid()) {
        splash_mesh->set_visible_instance_count(0);
    }
    visible_streaks = 0;
    visible_splashes = 0;
    visible_drips = 0;
}

void MathdotRain::_write_instance(float *p_buffer, int p_index, const Transform3D &p_transform, const Color &p_color) {
    float *w = p_buffer + p_index * INSTANCE_FLOATS;
    // Godot MultiMesh bulk 3D transform layout is three basis rows with
    // appended origin components, then four color components.
    for (int row = 0; row < 3; ++row) {
        w[row * 4] = p_transform.basis.rows[row][0];
        w[row * 4 + 1] = p_transform.basis.rows[row][1];
        w[row * 4 + 2] = p_transform.basis.rows[row][2];
        w[row * 4 + 3] = p_transform.origin[row];
    }
    w[12] = p_color.r;
    w[13] = p_color.g;
    w[14] = p_color.b;
    w[15] = p_color.a;
}

void MathdotRain::_write_streak(float *p_buffer, int &r_count, int p_capacity, Vector3 p_bottom, Vector3 p_top, double p_width, const Color &p_color) const {
    Vector3 ray = p_top - p_bottom;
    real_t extent = ray.length();
    if (r_count >= p_capacity || extent <= CMP_EPSILON || p_color.a <= 0.0f) {
        return;
    }
    Vector3 up = ray / extent;
    Vector3 side = up.cross(Vector3(0, 0, 1));
    if (side.length_squared() < CMP_EPSILON2) {
        side = up.cross(Vector3(1, 0, 0));
    }
    side.normalize();
    Vector3 third = side.cross(up);
    Basis basis(side * real_t(p_width), up * extent, third * real_t(p_width));
    _write_instance(p_buffer, r_count++, Transform3D(basis, (p_bottom + p_top) * 0.5), p_color);
}

void MathdotRain::_write_splash(float *p_buffer, int &r_count, int p_capacity, const Contact &p_contact, double p_age, double p_duration, const Color &p_color) const {
    if (!p_contact.valid || p_age < 0.0 || p_age >= p_duration || r_count >= p_capacity) {
        return;
    }
    real_t phase = p_age / p_duration;
    real_t radius = 0.025 + phase * 0.15;
    Vector3 up = p_contact.normal;
    Vector3 side = up.cross(Vector3(0, 0, 1));
    if (side.length_squared() < CMP_EPSILON2) {
        side = up.cross(Vector3(1, 0, 0));
    }
    side.normalize();
    Basis basis(side * radius, up * 0.02, side.cross(up) * radius);
    Color color = p_color;
    color.a *= (1.0 - phase) * 0.8;
    _write_instance(p_buffer, r_count++, Transform3D(basis, p_contact.position + up * 0.012), color);
}

void MathdotRain::_render(double p_time) {
    if (!enabled || !has_origin || rain_amount <= 0.0 || streak_mesh.is_null()) {
        _hide_visuals();
        return;
    }
    int streak_count = 0;
    int splash_count = 0;
    int drips_count = 0;
    float *streak_out = streak_buffer.ptrw();
    float *splash_out = splash_buffer.ptrw();
    int streak_cap = streak_mesh->get_instance_count();
    int splash_cap = splash_mesh->get_instance_count();

    for (int i = 0; i < cells.size(); ++i) {
        const Cell &cell = cells[i];
        Vector2i coord = first_cell + Vector2i(i % grid_size, i / grid_size);
        DropState state = _drop_state(coord, cell, p_time);
        if (!state.selected) {
            continue;
        }
        if (state.visible) {
            _write_streak(streak_out, streak_count, streak_cap, state.bottom, state.top, streak_width, rain_color);
        } else if (state.impact.valid && state.splash_age >= 0.0) {
            // This is an actual ray hit, not a screen-space impostor location.
            double age = state.splash_age;
            const Contact &hit = state.impact;
            double phase = state.phase;
            _write_splash(splash_out, splash_count, splash_cap, hit, age, 0.22, rain_color);
            if (age < 0.16) {
                Vector3 tangent = hit.normal.cross(Vector3(0, 0, 1));
                if (tangent.length_squared() < CMP_EPSILON2) {
                    tangent = hit.normal.cross(Vector3(1, 0, 0));
                }
                tangent.normalize();
                Vector3 third = tangent.cross(hit.normal);
                double angle = phase * Math::TAU;
                tangent = tangent * Math::cos(angle) + third * Math::sin(angle);
                Color spray = rain_color;
                spray.a *= 1.0 - age / 0.16;
                real_t t = age;
                real_t height = MAX(real_t(0.0), real_t(1.1) * t - real_t(4.9) * t * t);
                for (int sign = -1; sign <= 1; sign += 2) {
                    Vector3 p = hit.position + tangent * real_t(sign * t * 0.8) + hit.normal * (height + 0.015);
                    _write_streak(streak_out, streak_count, streak_cap, p, p + hit.normal * 0.025, streak_width * 0.8, spray);
                }
            }
        }
    }
    // Drips follow only verified static height discontinuities, landing on an
    // actual collider. Moving collision objects may intercept the drop first.
    for (const Edge &edge : edges) {
        Vector2i coord(edge.key.x, edge.key.y);
        uint32_t salt = uint32_t(seed) ^ uint32_t(edge.key.z) ^ 0xf18db745U;
        double phase = _unit(_hash(coord, salt));
        if (phase >= rain_amount) {
            continue;
        }
        Contact hit = _choose_contact(edge.landing, edge.moving);
        if (!hit.valid || hit.position.y >= edge.start.y) {
            continue;
        }
        double speed = fall_speed * 0.45;
        double cycle = (edge.start.y - hit.position.y) / speed + 0.6;
        // The static distance controls the phase to avoid a jumping drip when
        // a moving character enters the lower column.
        double stable_cycle = (edge.start.y - edge.landing.position.y) / speed + 0.6;
        double time = Math::fposmod(p_time + phase * stable_cycle, stable_cycle);
        double y = edge.start.y - time * speed;
        if (time < cycle && y >= hit.position.y) {
            int old_count = streak_count;
            _write_streak(streak_out, streak_count, streak_cap, Vector3(edge.start.x, y, edge.start.z), Vector3(edge.start.x, MIN(double(edge.start.y), y + speed * shutter_time), edge.start.z), streak_width * 1.4, rain_color);
            drips_count += streak_count - old_count;
        } else if (y < hit.position.y) {
            _write_splash(splash_out, splash_count, splash_cap, hit, (hit.position.y - y) / speed, 0.25, rain_color);
        }
    }

    // Bound the instance culling volume exactly to the current world window.
    // Top-level child transforms are identity, so world positions are local
    // MultiMesh positions. Old buffer slots are invisible by explicit count.
    Vector2 map_origin = get_map_origin();
    AABB bounds(Vector3(map_origin.x - 0.5, floor_y - 0.5, map_origin.y - 0.5), Vector3(span + 1.0, ceiling_y - floor_y + 1.0, span + 1.0));
    streak_mesh->set_custom_aabb(bounds);
    splash_mesh->set_custom_aabb(bounds);
    streak_mesh->set_buffer(streak_buffer);
    splash_mesh->set_buffer(splash_buffer);
    streak_mesh->set_visible_instance_count(streak_count);
    splash_mesh->set_visible_instance_count(splash_count);
    visible_streaks = streak_count - drips_count;
    visible_splashes = splash_count;
    visible_drips = drips_count;
}

void MathdotRain::_notification(int p_what) {
    switch (p_what) {
        case NOTIFICATION_READY: {
            if (!Engine::get_singleton()->is_editor_hint()) {
                _create_visuals();
                set_physics_process(true);
                set_process(true);
            }
        } break;
        case NOTIFICATION_PHYSICS_PROCESS: {
            if (!enabled) {
                _hide_visuals();
                return;
            }
            double dt = get_physics_process_delta_time();
            elapsed += dt;
            double target = CLAMP(rain_amount * 2.0, 0.0, 1.0);
            double tau = target >= wetness ? wet_time : dry_time;
            wetness = target + (wetness - target) * Math::exp(-dt / tau);
            Vector2 follow = _follow_position();
            double h = _cell_size();
            // Refuse pathological/unrepresentable positions instead of wrapping
            // the world lattice or moving rain to the wrong region.
            if (!Math::is_finite(follow.x) || !Math::is_finite(follow.y) || Math::abs(follow.x / h) > 1.0e8 || Math::abs(follow.y / h) > 1.0e8) {
                has_origin = false;
                invalidated = true;
                _hide_visuals();
                return;
            }
            Vector2i first(int(Math::floor(follow.x / h)) - grid_size / 2, int(Math::floor(follow.y / h)) - grid_size / 2);
            Ref<World3D> world = get_world_3d();
            if (world.is_null()) {
                _hide_visuals();
                return;
            }
            PhysicsDirectSpaceState3D *space = world->get_direct_space_state();
            _move_map(first);
            _scan(space);
            _scan_moving(space);
        } break;
        case NOTIFICATION_PROCESS: {
            if (!Engine::get_singleton()->is_editor_hint()) {
                double t = elapsed + Engine::get_singleton()->get_physics_interpolation_fraction() * get_physics_process_delta_time();
                _render(t);
            }
        } break;
        case NOTIFICATION_EXIT_TREE: {
            // Internally owned children remain on the node when it is moved
            // between scenes. Rescan world immediately on reentry.
            has_origin = false;
            invalidated = true;
            _hide_visuals();
        } break;
    }
}

void MathdotRain::set_enabled(bool p_value) {
    if (enabled == p_value) {
        return;
    }
    enabled = p_value;
    if (!enabled) {
        wetness = 0.0;
        _hide_visuals();
    } else {
        invalidate_depth();
    }
}
bool MathdotRain::is_enabled() const { return enabled; }
void MathdotRain::set_follow_target(const NodePath &p_value) { follow_target = p_value; }
NodePath MathdotRain::get_follow_target() const { return follow_target; }

void MathdotRain::set_grid_size(int p_value) {
    int next = CLAMP(p_value, 8, 128);
    if (next != grid_size) {
        grid_size = next;
        invalidate_depth();
        _resize_visuals();
    }
}
int MathdotRain::get_grid_size() const { return grid_size; }
void MathdotRain::set_span(double p_value) {
    ERR_FAIL_COND(!Math::is_finite(p_value));
    double next = CLAMP(p_value, 4.0, 128.0);
    if (next != span) {
        span = next;
        invalidate_depth();
    }
}
double MathdotRain::get_span() const { return span; }
void MathdotRain::set_ceiling_y(double p_value) {
    ERR_FAIL_COND(!Math::is_finite(p_value) || p_value <= floor_y + 0.5);
    if (ceiling_y != p_value) {
        ceiling_y = p_value;
        invalidate_depth();
    }
}
double MathdotRain::get_ceiling_y() const { return ceiling_y; }
void MathdotRain::set_floor_y(double p_value) {
    ERR_FAIL_COND(!Math::is_finite(p_value) || p_value >= ceiling_y - 0.5);
    if (floor_y != p_value) {
        floor_y = p_value;
        invalidate_depth();
    }
}
double MathdotRain::get_floor_y() const { return floor_y; }
void MathdotRain::set_rain_amount(double p_value) {
    ERR_FAIL_COND(!Math::is_finite(p_value));
    double next = CLAMP(p_value, 0.0, 1.0);
    if (next == 0.0 && rain_amount > 0.0) {
        for (Cell &cell : cells) {
            cell.moving = Contact();
        }
        for (Edge &edge : edges) {
            edge.moving = Contact();
        }
        _hide_visuals();
    }
    rain_amount = next;
}
double MathdotRain::get_rain_amount() const { return rain_amount; }
void MathdotRain::set_fall_speed(double p_value) {
    ERR_FAIL_COND(!Math::is_finite(p_value));
    fall_speed = CLAMP(p_value, 0.5, 40.0);
}
double MathdotRain::get_fall_speed() const { return fall_speed; }
void MathdotRain::set_shutter_time(double p_value) {
    ERR_FAIL_COND(!Math::is_finite(p_value));
    shutter_time = CLAMP(p_value, 0.001, 0.12);
}
double MathdotRain::get_shutter_time() const { return shutter_time; }
void MathdotRain::set_streak_width(double p_value) {
    ERR_FAIL_COND(!Math::is_finite(p_value));
    streak_width = CLAMP(p_value, 0.001, 0.06);
}
double MathdotRain::get_streak_width() const { return streak_width; }
void MathdotRain::set_wet_time(double p_value) {
    ERR_FAIL_COND(!Math::is_finite(p_value));
    wet_time = CLAMP(p_value, 0.1, 3600.0);
}
double MathdotRain::get_wet_time() const { return wet_time; }
void MathdotRain::set_dry_time(double p_value) {
    ERR_FAIL_COND(!Math::is_finite(p_value));
    dry_time = CLAMP(p_value, 0.1, 3600.0);
}
double MathdotRain::get_dry_time() const { return dry_time; }
void MathdotRain::set_surface_tolerance(double p_value) {
    ERR_FAIL_COND(!Math::is_finite(p_value));
    surface_tolerance = CLAMP(p_value, 0.0, 0.5);
}
double MathdotRain::get_surface_tolerance() const { return surface_tolerance; }
void MathdotRain::set_scan_budget(int p_value) { scan_budget = CLAMP(p_value, 1, 16384); }
int MathdotRain::get_scan_budget() const { return scan_budget; }
void MathdotRain::set_cover_mask(uint32_t p_value) {
    if (p_value != cover_mask) {
        cover_mask = p_value;
        invalidate_depth();
    }
}
uint32_t MathdotRain::get_cover_mask() const { return cover_mask; }
void MathdotRain::set_moving_mask(uint32_t p_value) {
    if (p_value != moving_mask) {
        moving_mask = p_value;
        for (Cell &cell : cells) {
            cell.moving = Contact();
        }
        for (Edge &edge : edges) {
            edge.moving = Contact();
        }
    }
}
uint32_t MathdotRain::get_moving_mask() const { return moving_mask; }
void MathdotRain::set_seed(int p_value) {
    if (p_value != seed) {
        seed = p_value;
        invalidate_depth();
    }
}
int MathdotRain::get_seed() const { return seed; }
void MathdotRain::set_wet_outside_map(bool p_value) { wet_outside_map = p_value; }
bool MathdotRain::get_wet_outside_map() const { return wet_outside_map; }
void MathdotRain::set_rain_color(const Color &p_value) { rain_color = p_value; }
Color MathdotRain::get_rain_color() const { return rain_color; }

void MathdotRain::invalidate_depth() {
    invalidated = true;
    has_origin = false;
    _hide_visuals();
}
bool MathdotRain::is_depth_ready() const { return has_origin && !invalidated && pending_index >= cells.size(); }
Ref<ImageTexture> MathdotRain::get_depth_texture() const { return depth_texture; }
Vector2 MathdotRain::get_map_origin() const { return Vector2(first_cell) * _cell_size(); }
Dictionary MathdotRain::get_depth_at(Vector3 p_world_position) const {
    Dictionary d;
    d["scanned"] = false;
    d["valid"] = false;
    d["exposed"] = false;
    d["height"] = floor_y;
    if (!enabled || !has_origin || !p_world_position.is_finite()) {
        return d;
    }
    double h = _cell_size();
    if (Math::abs(p_world_position.x / h) > 1.0e8 || Math::abs(p_world_position.z / h) > 1.0e8) {
        return d;
    }
    Vector2i coord(int(Math::floor(p_world_position.x / h)), int(Math::floor(p_world_position.z / h)));
    int index = _index(coord);
    if (index < 0) {
        return d;
    }
    const Cell &cell = cells[index];
    Contact current = _choose_contact(cell.cover, cell.moving);
    d["scanned"] = cell.scanned;
    d["valid"] = cell.cover.valid;
    d["height"] = cell.cover.valid ? cell.cover.position.y : floor_y;
    d["sample_xz"] = _sample_xz(coord);
    d["exposed"] = cell.scanned && cell.cover.valid && p_world_position.y >= cell.cover.position.y - surface_tolerance;
    d["impact_valid"] = current.valid;
    d["impact_position"] = current.position;
    d["impact_normal"] = current.normal;
    return d;
}
bool MathdotRain::is_exposed(Vector3 p_world_position) const { return bool(get_depth_at(p_world_position)["exposed"]); }
double MathdotRain::get_wetness() const { return enabled ? wetness : 0.0; }
double MathdotRain::get_rain_time() const { return elapsed; }
int MathdotRain::get_last_scan_rays() const { return last_scan_rays; }
int64_t MathdotRain::get_total_scan_rays() const { return total_rays; }

Dictionary MathdotRain::get_drop_at(Vector3 p_world_position, double p_time) const {
    Dictionary result;
    result["selected"] = false;
    result["visible"] = false;
    result["bottom"] = Vector3();
    result["top"] = Vector3();
    result["splash_age"] = -1.0;
    if (!enabled || !has_origin || !p_world_position.is_finite() || !Math::is_finite(p_time) || p_time < 0.0) {
        return result;
    }
    double h = _cell_size();
    if (Math::abs(p_world_position.x / h) > 1.0e8 || Math::abs(p_world_position.z / h) > 1.0e8) {
        return result;
    }
    Vector2i coord(int(Math::floor(p_world_position.x / h)), int(Math::floor(p_world_position.z / h)));
    int i = _index(coord);
    if (i < 0) {
        return result;
    }
    DropState state = _drop_state(coord, cells[i], p_time);
    result["selected"] = state.selected;
    result["visible"] = state.visible;
    result["bottom"] = state.bottom;
    result["top"] = state.top;
    result["splash_age"] = state.splash_age;
    return result;
}
int MathdotRain::get_visible_streaks() const { return visible_streaks; }
int MathdotRain::get_visible_splashes() const { return visible_splashes; }
int MathdotRain::get_visible_drips() const { return visible_drips; }

void MathdotRain::update_ground_material(const Ref<ShaderMaterial> &p_material) const {
    ERR_FAIL_COND(p_material.is_null());
    p_material->set_shader_parameter(SNAME("mathdot_rain_depth"), depth_texture);
    p_material->set_shader_parameter(SNAME("mathdot_rain_origin"), get_map_origin());
    p_material->set_shader_parameter(SNAME("mathdot_rain_span"), span);
    p_material->set_shader_parameter(SNAME("mathdot_rain_y_tolerance"), surface_tolerance);
    // Invalid map is conservative: never show a wetness texture from an old
    // world or quality configuration alongside the new coordinates.
    p_material->set_shader_parameter(SNAME("mathdot_rain_level"), enabled && has_origin ? wetness : 0.0);
    p_material->set_shader_parameter(SNAME("mathdot_rain_amount"), enabled && has_origin ? rain_amount : 0.0);
    p_material->set_shader_parameter(SNAME("mathdot_rain_time"), elapsed);
    p_material->set_shader_parameter(SNAME("mathdot_rain_outside"), wet_outside_map ? 1.0 : 0.0);
}
String MathdotRain::get_ground_shader_code() { return String::utf8(MATHDOT_RAIN_GROUND_SHADER); }

#define RAIN_BIND_PROPERTY(m_name, m_type, m_hint, m_text) \
    ClassDB::bind_method(D_METHOD("set_" #m_name, "value"), &MathdotRain::set_##m_name); \
    ClassDB::bind_method(D_METHOD("get_" #m_name), &MathdotRain::get_##m_name); \
    ADD_PROPERTY(PropertyInfo(Variant::m_type, #m_name, m_hint, m_text), "set_" #m_name, "get_" #m_name)

void MathdotRain::_bind_methods() {
    ClassDB::bind_method(D_METHOD("set_enabled", "enabled"), &MathdotRain::set_enabled);
    ClassDB::bind_method(D_METHOD("is_enabled"), &MathdotRain::is_enabled);
    ADD_PROPERTY(PropertyInfo(Variant::BOOL, "enabled"), "set_enabled", "is_enabled");
    RAIN_BIND_PROPERTY(follow_target, NODE_PATH, PROPERTY_HINT_NODE_PATH_VALID_TYPES, "Node3D");
    ADD_GROUP("Depth picture", "");
    RAIN_BIND_PROPERTY(grid_size, INT, PROPERTY_HINT_RANGE, "8,128,1");
    RAIN_BIND_PROPERTY(span, FLOAT, PROPERTY_HINT_RANGE, "4,128,0.1,suffix:m");
    RAIN_BIND_PROPERTY(ceiling_y, FLOAT, PROPERTY_HINT_NONE, "");
    RAIN_BIND_PROPERTY(floor_y, FLOAT, PROPERTY_HINT_NONE, "");
    RAIN_BIND_PROPERTY(scan_budget, INT, PROPERTY_HINT_RANGE, "1,16384,1");
    RAIN_BIND_PROPERTY(cover_mask, INT, PROPERTY_HINT_LAYERS_3D_PHYSICS, "");
    RAIN_BIND_PROPERTY(moving_mask, INT, PROPERTY_HINT_LAYERS_3D_PHYSICS, "");
    RAIN_BIND_PROPERTY(surface_tolerance, FLOAT, PROPERTY_HINT_RANGE, "0,0.5,0.005,suffix:m");
    ADD_GROUP("Rain", "");
    RAIN_BIND_PROPERTY(rain_amount, FLOAT, PROPERTY_HINT_RANGE, "0,1,0.01");
    RAIN_BIND_PROPERTY(fall_speed, FLOAT, PROPERTY_HINT_RANGE, "0.5,40,0.1,suffix:m/s");
    RAIN_BIND_PROPERTY(shutter_time, FLOAT, PROPERTY_HINT_RANGE, "0.001,0.12,0.001,suffix:s");
    RAIN_BIND_PROPERTY(streak_width, FLOAT, PROPERTY_HINT_RANGE, "0.001,0.06,0.001,suffix:m");
    RAIN_BIND_PROPERTY(seed, INT, PROPERTY_HINT_NONE, "");
    RAIN_BIND_PROPERTY(rain_color, COLOR, PROPERTY_HINT_NONE, "");
    ADD_GROUP("Wetness", "");
    RAIN_BIND_PROPERTY(wet_outside_map, BOOL, PROPERTY_HINT_NONE, "");
    RAIN_BIND_PROPERTY(wet_time, FLOAT, PROPERTY_HINT_RANGE, "0.1,3600,0.1,suffix:s");
    RAIN_BIND_PROPERTY(dry_time, FLOAT, PROPERTY_HINT_RANGE, "0.1,3600,0.1,suffix:s");

    ClassDB::bind_method(D_METHOD("invalidate_depth"), &MathdotRain::invalidate_depth);
    ClassDB::bind_method(D_METHOD("is_depth_ready"), &MathdotRain::is_depth_ready);
    ClassDB::bind_method(D_METHOD("get_depth_texture"), &MathdotRain::get_depth_texture);
    ClassDB::bind_method(D_METHOD("get_map_origin"), &MathdotRain::get_map_origin);
    ClassDB::bind_method(D_METHOD("get_depth_at", "world_position"), &MathdotRain::get_depth_at);
    ClassDB::bind_method(D_METHOD("is_exposed", "world_position"), &MathdotRain::is_exposed);
    ClassDB::bind_method(D_METHOD("get_wetness"), &MathdotRain::get_wetness);
    ClassDB::bind_method(D_METHOD("get_rain_time"), &MathdotRain::get_rain_time);
    ClassDB::bind_method(D_METHOD("get_last_scan_rays"), &MathdotRain::get_last_scan_rays);
    ClassDB::bind_method(D_METHOD("get_total_scan_rays"), &MathdotRain::get_total_scan_rays);
    ClassDB::bind_method(D_METHOD("get_drop_at", "world_position", "time"), &MathdotRain::get_drop_at);
    ClassDB::bind_method(D_METHOD("get_visible_streaks"), &MathdotRain::get_visible_streaks);
    ClassDB::bind_method(D_METHOD("get_visible_splashes"), &MathdotRain::get_visible_splashes);
    ClassDB::bind_method(D_METHOD("get_visible_drips"), &MathdotRain::get_visible_drips);
    ClassDB::bind_method(D_METHOD("update_ground_material", "material"), &MathdotRain::update_ground_material);
    ClassDB::bind_static_method("MathdotRain", D_METHOD("get_ground_shader_code"), &MathdotRain::get_ground_shader_code);
}
#undef RAIN_BIND_PROPERTY

