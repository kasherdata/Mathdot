#pragma once
#include "core/object/ref_counted.h"
#include "scene/resources/mesh.h"
class MathdotOutfitRestQA : public RefCounted {
 GDCLASS(MathdotOutfitRestQA,RefCounted);
 Dictionary audit_impl(const Ref<ArrayMesh>&p_body,const Array&p_layers,const Dictionary&p_recipe,bool p_require_layer_charts) const;
protected:
 static void _bind_methods();
public:
 Dictionary audit(const Ref<ArrayMesh>&p_body,const Array&p_layers,const Dictionary&p_recipe) const;
 // Separate named scoped diagnostic: sampled pose geometry, never layer order certification.
 Dictionary audit_pose_geometry(const Ref<ArrayMesh>&p_body,const Array&p_layers,const Dictionary&p_recipe) const;
};
