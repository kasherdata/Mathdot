// SPDX-License-Identifier: MIT
#include "mathdot_window_3d.h"
#include "window_core.h"
#include "window_shader.h"
#include "scene/resources/3d/primitive_meshes.h"
#include "scene/resources/shader.h"
#include "core/object/class_db.h"
Ref<ShaderMaterial> MathdotWindow3D::shared_material;
MathdotWindow3D::MathdotWindow3D() {
    Ref<QuadMesh> q; q.instantiate(); q->set_size(aperture_size); set_mesh(q);
    set_cast_shadows_setting(SHADOW_CASTING_SETTING_OFF);
}
void MathdotWindow3D::_notification(int p_what) {
    if(p_what==NOTIFICATION_READY) refresh();
}
void MathdotWindow3D::refresh() {
    if (!is_inside_tree()) return;
    if (shared_material.is_null()) {
        Ref<Shader> s; s.instantiate(); s->set_code(MATHDOT_WINDOW_SHADER);
        shared_material.instantiate(); shared_material->set_shader(s);
    }
    if (get_material_override()!=shared_material) set_material_override(shared_material);
    auto v=mathdot_windows::style(uint32_t(room_seed));
    set_instance_shader_parameter("window_layout",Vector4(aperture_size.x,aperture_size.y,depth,reverse_face?-1.f:1.f));
    set_instance_shader_parameter("room_style",Vector4(v[0],v[1],v[2],v[3]));
    set_instance_shader_parameter("room_control",Vector4(dusk,detail,dirt,flat_comparator?1.f:0.f));
    if(street_energy>0.f && !street_light) {
        street_light=memnew(OmniLight3D);
        add_child(street_light,false,Node::INTERNAL_MODE_BACK);
        street_light->set_shadow(false);
        street_light->set_param(Light3D::PARAM_RANGE,2.6f);
        street_light->set_color(Color(1.f,.64f,.32f));
    }
    if(street_light) {
        street_light->set_position(Vector3(0,-aperture_size.y*.25f,reverse_face?-.32f:.32f));
        street_light->set_param(Light3D::PARAM_ENERGY,street_energy*mathdot_windows::dusk_amount(dusk,v[0]));
        street_light->set_visible(street_energy>0.f);
    }
}
void MathdotWindow3D::set_aperture_size(Vector2 v) {
    if(!v.is_finite()) return;
    aperture_size=Vector2(CLAMP(v.x,.1f,20.f),CLAMP(v.y,.1f,20.f));
    // Only replace the originally generated quad; custom/shared meshes remain unchanged.
    Ref<QuadMesh> q=get_mesh(); if(q.is_valid()) { Ref<QuadMesh> own=q->duplicate(); own->set_size(aperture_size); set_mesh(own); }
    refresh();
}
#define WINDOW_FLOAT_SETTER(name,member,low,high) void MathdotWindow3D::set_##name(float v){if(!Math::is_finite(v))return;member=CLAMP(v,low,high);refresh();}
WINDOW_FLOAT_SETTER(room_depth,depth,.3f,12.f)
void MathdotWindow3D::set_dusk(float v) {
    if(!Math::is_finite(v)) return;
    dusk=CLAMP(v,0.f,1.f);
    if(!is_inside_tree()) return;
    set_instance_shader_parameter("room_control",Vector4(dusk,detail,dirt,flat_comparator?1.f:0.f));
    if(street_light) {
        auto style=mathdot_windows::style(uint32_t(room_seed));
        street_light->set_param(Light3D::PARAM_ENERGY,street_energy*mathdot_windows::dusk_amount(dusk,style[0]));
    }
}
WINDOW_FLOAT_SETTER(detail,detail,0.f,1.f)
WINDOW_FLOAT_SETTER(dirt,dirt,0.f,1.f)
WINDOW_FLOAT_SETTER(street_energy,street_energy,0.f,4.f)
#undef WINDOW_FLOAT_SETTER
void MathdotWindow3D::set_room_seed(int v){room_seed=v;refresh();}
void MathdotWindow3D::set_reverse_face(bool v){reverse_face=v;refresh();}
void MathdotWindow3D::set_flat_comparator(bool v){flat_comparator=v;refresh();}
void MathdotWindow3D::_bind_methods() {
#define WINDOW_BIND(name, getter, kind, hint, range) \
    ClassDB::bind_method(D_METHOD("set_" #name, "value"), &MathdotWindow3D::set_##name); \
    ClassDB::bind_method(D_METHOD(#getter), &MathdotWindow3D::getter); \
    ADD_PROPERTY(PropertyInfo(Variant::kind, #name, hint, range), "set_" #name, #getter);
    WINDOW_BIND(aperture_size,get_aperture_size,VECTOR2,PROPERTY_HINT_NONE,"")
    WINDOW_BIND(room_depth,get_room_depth,FLOAT,PROPERTY_HINT_RANGE,"0.3,12,0.01,suffix:m")
    WINDOW_BIND(dusk,get_dusk,FLOAT,PROPERTY_HINT_RANGE,"0,1,0.001")
    WINDOW_BIND(detail,get_detail,FLOAT,PROPERTY_HINT_RANGE,"0,1,0.01")
    WINDOW_BIND(dirt,get_dirt,FLOAT,PROPERTY_HINT_RANGE,"0,1,0.01")
    WINDOW_BIND(street_energy,get_street_energy,FLOAT,PROPERTY_HINT_RANGE,"0,4,0.01")
    WINDOW_BIND(room_seed,get_room_seed,INT,PROPERTY_HINT_NONE,"")
    WINDOW_BIND(reverse_face,is_reverse_face,BOOL,PROPERTY_HINT_NONE,"")
    WINDOW_BIND(flat_comparator,is_flat_comparator,BOOL,PROPERTY_HINT_NONE,"")
#undef WINDOW_BIND
}
