#pragma once
#include "core/object/ref_counted.h"
#include "scene/resources/mesh.h"
class MathdotOutfitRestQA : public RefCounted {
 GDCLASS(MathdotOutfitRestQA,RefCounted);
protected:
 static void _bind_methods();
public:
 Dictionary audit(const Ref<ArrayMesh>&p_body,const Array&p_layers,const Dictionary&p_recipe) const;
};
