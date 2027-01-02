#pragma once
#include "core/object/ref_counted.h"
#include "scene/resources/mesh.h"

class MathdotOutfitFitting : public RefCounted {
	GDCLASS(MathdotOutfitFitting, RefCounted);
	Dictionary fit_with_offset(const Ref<ArrayMesh> &p_source_body, const Ref<ArrayMesh> &p_target_body,
			const Ref<ArrayMesh> &p_garment, const Dictionary &p_recipe, double p_target_offset) const;
protected:
	static void _bind_methods();
public:
	Dictionary fit(const Ref<ArrayMesh> &p_source_body, const Ref<ArrayMesh> &p_target_body,
			const Ref<ArrayMesh> &p_garment, const Dictionary &p_recipe) const;
	Dictionary fit_layered(const Ref<ArrayMesh> &p_source_body, const Ref<ArrayMesh> &p_target_body,
			const Array &p_layers, const Dictionary &p_qa_recipe, const Dictionary &p_proposal) const;
};
