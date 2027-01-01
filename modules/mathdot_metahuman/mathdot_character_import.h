// SPDX-License-Identifier: MIT
#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/variant.h"
class MathdotCharacterImport : public RefCounted {
	GDCLASS(MathdotCharacterImport, RefCounted);
protected:
	static void _bind_methods();
public:
	Dictionary reduce_influences(const PackedInt32Array &bones,const PackedFloat32Array &weights,int cap=8) const;
};

