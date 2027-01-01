#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/variant.h"
#include "scene/resources/mesh.h"

// Stateless operations. Mesh preparation is editor/loading work; paint operations
// consume immutable CPU snapshots and are suitable for worker threads.
class MathdotCharacterMarkGeometry : public RefCounted {
    GDCLASS(MathdotCharacterMarkGeometry, RefCounted);
protected:
    static void _bind_methods();
public:
    Dictionary prepare(const Ref<ArrayMesh> &p_mesh) const;
    PackedVector3Array pose_vertices(const PackedVector3Array &p_rest,
            const PackedInt32Array &p_bones, const PackedFloat32Array &p_weights,
            const Array &p_pose, const Transform3D &p_world) const;
    Dictionary splash(const PackedVector3Array &p_rest, const PackedVector3Array &p_posed,
            const PackedInt32Array &p_triangles, const Vector3 &p_point, const Vector3 &p_direction,
            double p_radius) const;
    PackedByteArray soak(const PackedVector3Array &p_posed, double p_height,
            const PackedByteArray &p_previous, double p_retained) const;
};
