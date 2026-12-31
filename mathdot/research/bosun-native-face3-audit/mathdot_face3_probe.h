#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/variant.h"
class MathdotFace3Probe : public RefCounted {
 GDCLASS(MathdotFace3Probe, RefCounted);
protected:
 static void _bind_methods();
public:
 static int real_bits();
 static PackedFloat64Array closest_points(const PackedVector3Array &queries);
};
