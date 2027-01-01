#include "character_mark_geometry.h"
#include "core/object/class_db.h"
#include "core/math/math_funcs.h"

namespace {
constexpr int MAX_VERTICES = 250000;
constexpr int MAX_TRIANGLE_INDICES = 1500000;

Dictionary failure(const String &p_message) {
    Dictionary d;
    d["ok"] = false;
    d["error"] = p_message;
    return d;
}

Vector3 segment_bary(const Vector3 &p, const Vector3 &a, const Vector3 &b, const Vector3 &wa, const Vector3 &wb) {
    const Vector3 e = b - a;
    const real_t len2 = e.length_squared();
    return wa.lerp(wb, len2 > CMP_EPSILON2 ? CLAMP((p - a).dot(e) / len2, real_t(0), real_t(1)) : real_t(0));
}

// Closest point on a triangle, retaining the barycentric weights for sampling
// the corresponding unposed triangle. Degenerate triangles are skipped by caller.
Vector3 closest_bary(const Vector3 &p, const Vector3 &a, const Vector3 &b, const Vector3 &c) {
    const Vector3 e = b - a, f = c - a, v = p - a;
    const real_t ee = e.dot(e), ff = f.dot(f), ef = e.dot(f);
    const real_t den = ee * ff - ef * ef;
    if (den > 0) {
        const real_t u = (ff * v.dot(e) - ef * v.dot(f)) / den;
        const real_t w = (ee * v.dot(f) - ef * v.dot(e)) / den;
        if (u >= 0 && w >= 0 && u + w <= 1) {
            return Vector3(1 - u - w, u, w);
        }
    }
    const Vector3 candidates[3] = {
        segment_bary(p, a, b, Vector3(1, 0, 0), Vector3(0, 1, 0)),
        segment_bary(p, b, c, Vector3(0, 1, 0), Vector3(0, 0, 1)),
        segment_bary(p, c, a, Vector3(0, 0, 1), Vector3(1, 0, 0))
    };
    real_t best = INFINITY;
    Vector3 result;
    for (int i = 0; i < 3; i++) {
        const Vector3 &q = candidates[i];
        const real_t dist = p.distance_squared_to(a * q.x + b * q.y + c * q.z);
        if (dist < best) {
            best = dist;
            result = q;
        }
    }
    return result;
}
}

void MathdotCharacterMarkGeometry::_bind_methods() {
    ClassDB::bind_method(D_METHOD("prepare", "mesh"), &MathdotCharacterMarkGeometry::prepare);
    ClassDB::bind_method(D_METHOD("pose_vertices", "rest", "bones", "weights", "pose", "mesh_to_world"), &MathdotCharacterMarkGeometry::pose_vertices);
    ClassDB::bind_method(D_METHOD("splash", "rest", "posed", "triangles", "point", "direction", "radius"), &MathdotCharacterMarkGeometry::splash);
    ClassDB::bind_method(D_METHOD("soak", "posed", "height", "previous", "retained"), &MathdotCharacterMarkGeometry::soak);
}

Dictionary MathdotCharacterMarkGeometry::prepare(const Ref<ArrayMesh> &p_mesh) const {
    if (p_mesh.is_null() || p_mesh->get_surface_count() == 0) {
        return failure("ArrayMesh with triangle surfaces required.");
    }
    Ref<ArrayMesh> copy;
    copy.instantiate();
    copy->set_custom_aabb(p_mesh->get_custom_aabb());
    copy->set_lightmap_size_hint(p_mesh->get_lightmap_size_hint());
    copy->set_shadow_mesh(p_mesh->get_shadow_mesh());
    // Blend shapes are kept. Marks follow them, because they are stored per
    // vertex; only the search for the struck triangle ignores them.
    copy->set_blend_shape_mode(p_mesh->get_blend_shape_mode());
    for (int b = 0; b < p_mesh->get_blend_shape_count(); b++) {
        copy->add_blend_shape(p_mesh->get_blend_shape_name(b));
    }
    PackedVector3Array rest;
    PackedInt32Array bones, triangles;
    PackedFloat32Array weights;
    for (int s = 0; s < p_mesh->get_surface_count(); s++) {
        if (p_mesh->surface_get_primitive_type(s) != Mesh::PRIMITIVE_TRIANGLES) {
            return failure("Only triangle surfaces are supported.");
        }
        uint64_t format = p_mesh->surface_get_format(s);
        if (format & Mesh::ARRAY_FORMAT_CUSTOM3 || format & Mesh::ARRAY_FLAG_USE_2D_VERTICES) {
            return failure("CUSTOM3 is reserved for this opt-in material; two-dimensional/custom3 occupied meshes are unsupported.");
        }
        Array arrays = p_mesh->surface_get_arrays(s);
        PackedVector3Array vertices = arrays[Mesh::ARRAY_VERTEX];
        PackedInt32Array indices = arrays[Mesh::ARRAY_INDEX];
        PackedInt32Array src_bones = arrays[Mesh::ARRAY_BONES];
        PackedFloat32Array src_weights = arrays[Mesh::ARRAY_WEIGHTS];
        const int count = vertices.size();
        const int offset = rest.size();
        const int stride = (format & Mesh::ARRAY_FLAG_USE_8_BONE_WEIGHTS) ? 8 : 4;
        if (count <= 0 || offset + count > MAX_VERTICES) {
            return failure("Vertex count exceeds 250,000 or surface is empty.");
        }
        const bool skinned = !src_bones.is_empty() || !src_weights.is_empty();
        if (skinned && (src_bones.size() != count * stride || src_weights.size() != count * stride)) {
            return failure("Invalid bone/weight arrays.");
        }
        if (indices.is_empty()) {
            indices.resize(count);
            for (int i = 0; i < count; i++) {
                indices.write[i] = i;
            }
        }
        if (indices.size() % 3 || triangles.size() + indices.size() > MAX_TRIANGLE_INDICES) {
            return failure("Invalid or over-budget triangle list.");
        }
        PackedFloat32Array custom;
        custom.resize(count * 4);
        bones.resize((offset + count) * 8);
        weights.resize((offset + count) * 8);
        for (int i = 0; i < count; i++) {
            const Vector3 v = vertices[i];
            if (!v.is_finite()) {
                return failure("Nonfinite vertex.");
            }
            custom.write[i * 4] = v.x;
            custom.write[i * 4 + 1] = v.y;
            custom.write[i * 4 + 2] = v.z;
            custom.write[i * 4 + 3] = float(offset + i);
            for (int k = 0; k < 8; k++) {
                const int dst = (offset + i) * 8 + k;
                if (skinned && k < stride) {
                    const int b = src_bones[i * stride + k];
                    const float w = src_weights[i * stride + k];
                    if (b < 0 || !Math::is_finite(w) || w < 0) {
                        return failure("Nonfinite/negative skin weight or invalid bone.");
                    }
                    bones.write[dst] = b;
                    weights.write[dst] = w;
                } else {
                    bones.write[dst] = 0;
                    weights.write[dst] = 0;
                }
            }
        }
        for (int i = 0; i < indices.size(); i++) {
            const int index = indices[i];
            if (index < 0 || index >= count) {
                return failure("Triangle index outside surface.");
            }
            triangles.push_back(offset + index);
        }
        rest.append_array(vertices);
        arrays[Mesh::ARRAY_CUSTOM3] = custom;
        format &= ~(uint64_t(Mesh::ARRAY_FORMAT_CUSTOM_MASK) << Mesh::ARRAY_FORMAT_CUSTOM3_SHIFT);
        format |= uint64_t(Mesh::ARRAY_CUSTOM_RGBA_FLOAT) << Mesh::ARRAY_FORMAT_CUSTOM3_SHIFT;
        copy->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, p_mesh->surface_get_blend_shape_arrays(s),
                p_mesh->surface_get_lods(s), BitField<Mesh::ArrayFormat>(format));
        if (copy->get_surface_count() != s + 1) {
            return failure("Could not prepare surface.");
        }
        copy->surface_set_material(s, p_mesh->surface_get_material(s));
        copy->surface_set_name(s, p_mesh->surface_get_name(s));
    }
    Dictionary d;
    d["ok"] = true;
    d["mesh"] = copy;
    d["rest"] = rest;
    d["bones"] = bones;
    d["weights"] = weights;
    d["triangles"] = triangles;
    return d;
}

PackedVector3Array MathdotCharacterMarkGeometry::pose_vertices(const PackedVector3Array &p_rest,
        const PackedInt32Array &p_bones, const PackedFloat32Array &p_weights,
        const Array &p_pose, const Transform3D &p_world) const {
    PackedVector3Array result;
    const int count = p_rest.size();
    if (count <= 0 || count > MAX_VERTICES || p_bones.size() != count * 8 || p_weights.size() != count * 8 || !p_world.is_finite()) {
        return result;
    }
    Vector<Transform3D> transforms;
    transforms.resize(p_pose.size());
    for (int i = 0; i < p_pose.size(); i++) {
        if (p_pose[i].get_type() != Variant::TRANSFORM3D) {
            return PackedVector3Array();
        }
        transforms.write[i] = p_pose[i];
        if (!transforms[i].is_finite()) {
            return PackedVector3Array();
        }
    }
    result.resize(count);
    const Vector3 *src = p_rest.ptr();
    const int32_t *nodes = p_bones.ptr();
    const float *weights = p_weights.ptr();
    Vector3 *dst = result.ptrw();
    for (int i = 0; i < count; i++) {
        Vector3 point = src[i];
        if (!point.is_finite()) {
            return PackedVector3Array();
        }
        for (int k = 0; k < 8; k++) {
            const float w = weights[i * 8 + k];
            if (!Math::is_finite(w) || w < 0) {
                return PackedVector3Array();
            }
            if (w > 0) {
                const int b = nodes[i * 8 + k];
                if (b < 0 || b >= transforms.size()) {
                    return PackedVector3Array();
                }
                point += (transforms[b].xform(src[i]) - src[i]) * w;
            }
        }
        dst[i] = p_world.xform(point);
        if (!dst[i].is_finite()) {
            return PackedVector3Array();
        }
    }
    return result;
}

Dictionary MathdotCharacterMarkGeometry::splash(const PackedVector3Array &p_rest, const PackedVector3Array &p_posed,
        const PackedInt32Array &p_triangles, const Vector3 &p_point, const Vector3 &p_direction,
        double p_radius) const {
    if (p_rest.size() != p_posed.size() || p_rest.is_empty() || p_rest.size() > MAX_VERTICES ||
            p_triangles.size() % 3 || p_triangles.size() > MAX_TRIANGLE_INDICES || !p_point.is_finite() ||
            !p_direction.is_finite() || p_direction.length_squared() < CMP_EPSILON2 || !Math::is_finite(p_radius) || p_radius <= 0 || p_radius > 10) {
        return failure("Invalid splash input.");
    }
    real_t best = p_radius * p_radius;
    const Vector3 direction = p_direction.normalized();
    Vector3 hit_weights;
    int chosen = -1;
    for (int t = 0; t < p_triangles.size(); t += 3) {
        const int i = p_triangles[t], j = p_triangles[t + 1], k = p_triangles[t + 2];
        if (i < 0 || j < 0 || k < 0 || i >= p_rest.size() || j >= p_rest.size() || k >= p_rest.size()) {
            return failure("Invalid triangle index.");
        }
        const Vector3 a = p_posed[i], b = p_posed[j], c = p_posed[k];
        // Godot uses clockwise front-facing triangles.
        const Vector3 n = (c - a).cross(b - a);
        if (n.length_squared() < 1e-20 || n.dot(direction) >= 0) {
            continue;
        }
        const Vector3 r = (p_rest[k] - p_rest[i]).cross(p_rest[j] - p_rest[i]);
        if (r.length_squared() < 1e-20) {
            continue;
        }
        const Vector3 w = closest_bary(p_point, a, b, c);
        const real_t dist = p_point.distance_squared_to(a * w.x + b * w.y + c * w.z);
        if (dist < best) {
            best = dist;
            chosen = t;
            hit_weights = w;
        }
    }
    if (chosen < 0) {
        return failure("No front-facing posed triangle inside splash radius.");
    }
    const int i = p_triangles[chosen], j = p_triangles[chosen + 1], k = p_triangles[chosen + 2];
    const Vector3 e = p_rest[j] - p_rest[i], f = p_rest[k] - p_rest[i];
    const Vector3 u = p_posed[j] - p_posed[i], v = p_posed[k] - p_posed[i];
    const Vector3 rn = f.cross(e).normalized(), pn = v.cross(u).normalized();
    // Exact affine tangent map at the selected triangle. Extend through depth
    // by a scale derived from the tangent-area ratio; not a volumetric solve.
    // Deep enough for a nose or a fold; the shader keeps the far side clean.
    const real_t normal_scale = Math::sqrt(v.cross(u).length() / f.cross(e).length());
    const Basis rest_basis(e, f, rn);
    if (Math::abs(rest_basis.determinant()) < 1e-12) {
        return failure("Ill-conditioned rest triangle.");
    }
    const Basis map = Basis(u, v, pn * normal_scale) * rest_basis.inverse();
    Vector3 tangent = direction - pn * direction.dot(pn);
    if (tangent.length_squared() < 1e-6) {
        tangent = u;
    }
    tangent.normalize();
    Vector3 side = pn.cross(tangent).normalized();
    const real_t minor = p_radius * CLAMP(-direction.dot(pn), real_t(0.45), real_t(1));
    Dictionary d;
    d["ok"] = true;
    d["center"] = p_rest[i] * hit_weights.x + p_rest[j] * hit_weights.y + p_rest[k] * hit_weights.z;
    d["row_x"] = map.transposed().xform(tangent) / real_t(p_radius);
    d["row_y"] = map.transposed().xform(side) / minor;
    d["row_z"] = map.transposed().xform(pn) / real_t(p_radius * 0.7);
    // Which way fluids run, as an angle from row_x to row_y; 9 on level ground.
    const Vector3 down = Vector3(0, -1, 0) + pn * pn.y;
    d["down"] = down.length() > 0.5 ? Math::atan2(down.dot(side), down.dot(tangent)) : real_t(9);
    d["triangle"] = Vector3i(i, j, k);
    d["barycentric"] = hit_weights;
    return d;
}

PackedByteArray MathdotCharacterMarkGeometry::soak(const PackedVector3Array &p_posed, double p_height,
        const PackedByteArray &p_previous, double p_retained) const {
    PackedByteArray result;
    if (p_posed.is_empty() || p_posed.size() > MAX_VERTICES || !Math::is_finite(p_height) ||
            !Math::is_finite(p_retained) || p_retained < 0 || p_retained > 1 ||
            (!p_previous.is_empty() && p_previous.size() != p_posed.size())) {
        return result;
    }
    result.resize(p_posed.size());
    uint8_t *dst = result.ptrw();
    const uint8_t *old = p_previous.ptr();
    for (int i = 0; i < p_posed.size(); i++) {
        if (!p_posed[i].is_finite()) {
            return PackedByteArray();
        }
        const int retained = p_previous.is_empty() ? 0 : int(Math::round(old[i] * p_retained));
        // 2 cm transition softens the waterline without repainting on animation.
        const int wet = int(Math::round(CLAMP((p_height - p_posed[i].y) * 50.0, 0.0, 1.0) * 255.0));
        dst[i] = MAX(wet, retained);
    }
    return result;
}
