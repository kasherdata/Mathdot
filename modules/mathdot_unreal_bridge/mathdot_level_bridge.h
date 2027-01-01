#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/variant.h"
class MathdotLevelBridge : public RefCounted {
	GDCLASS(MathdotLevelBridge, RefCounted);
protected:
	static void _bind_methods();
public:
	Dictionary convert_world(const Dictionary &p_trs, const Array &p_origin_cm = Array()) const;
	Dictionary load_static_glb(const PackedByteArray &p_bytes) const;
};
