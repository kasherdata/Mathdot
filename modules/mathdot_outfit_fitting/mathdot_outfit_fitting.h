#pragma once
#include "core/object/ref_counted.h"
#include "scene/resources/mesh.h"

class MathdotOutfitFitting : public RefCounted {
	GDCLASS(MathdotOutfitFitting, RefCounted);
protected:
	static void _bind_methods();
public:
	Dictionary fit(const Ref<ArrayMesh> &p_source_body, const Ref<ArrayMesh> &p_target_body,
			const Ref<ArrayMesh> &p_garment, const Dictionary &p_recipe) const;
};
