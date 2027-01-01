// SPDX-License-Identifier: MIT
#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/variant.h"
class MathdotMistGrid : public RefCounted {
 GDCLASS(MathdotMistGrid,RefCounted);
protected: static void _bind_methods();
public: Dictionary step_grid(const PackedFloat32Array &p_density,const PackedByteArray &p_solid,const PackedFloat32Array &p_target,const PackedFloat32Array &p_wakes,const Dictionary &p_settings) const;
};
