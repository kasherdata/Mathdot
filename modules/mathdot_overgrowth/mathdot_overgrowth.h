// SPDX-License-Identifier: MIT
#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/variant.h"
class MathdotOvergrowth : public RefCounted {
 GDCLASS(MathdotOvergrowth, RefCounted);
protected:
 static void _bind_methods();
public:
 Dictionary generate(const PackedVector3Array &p_triangles,const Vector3 &p_start,const Vector3 &p_normal,const Dictionary &p_settings) const;
};
