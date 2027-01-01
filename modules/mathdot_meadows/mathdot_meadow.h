// SPDX-License-Identifier: MIT
#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/variant.h"
class MathdotMeadowBaker : public RefCounted {
 GDCLASS(MathdotMeadowBaker, RefCounted);
protected: static void _bind_methods();
public: Dictionary bake_tile(const Dictionary &p_settings,const PackedFloat32Array &p_density,const PackedFloat32Array &p_height,int p_grid_side) const;
};
