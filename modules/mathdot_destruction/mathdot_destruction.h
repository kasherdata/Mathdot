// SPDX-License-Identifier: MIT
#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/variant.h"
class MathdotBreakGraph : public RefCounted {
 GDCLASS(MathdotBreakGraph,RefCounted);
protected: static void _bind_methods();
public: PackedByteArray propagate(const PackedInt32Array &p_offsets,const PackedInt32Array &p_dependencies,const PackedByteArray &p_released,int p_event) const;
};
