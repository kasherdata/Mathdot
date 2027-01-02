// SPDX-License-Identifier: MIT
#include "mathdot_forest_tree.h"
#include "forest_shaders.h"
#include "scene/resources/material.h"
#include "scene/resources/3d/primitive_meshes.h"
#include "scene/resources/particle_process_material.h"
#include "scene/3d/gpu_particles_3d.h"
#include <unordered_map>
#include "scene/resources/mesh.h"
#include "scene/resources/image_texture.h"
#include "scene/resources/shader.h"
#include "core/io/image.h"
#include "core/object/class_db.h"
#include "scene/main/node.h"
#include "scene/main/scene_tree.h"
#include "core/os/memory.h"
static Vector3 gv(md_forest::V p){return Vector3(p.x,p.y,p.z);}
static Ref<ShaderMaterial> material(const char*code){Ref<Shader> s;s.instantiate();s->set_code(code);Ref<ShaderMaterial> m;m.instantiate();m->set_shader(s);return m;}
static Ref<ImageTexture> image(const std::vector<uint8_t>&src,int w,int h){PackedByteArray b;b.resize(src.size());memcpy(b.ptrw(),src.data(),src.size());return ImageTexture::create_from_image(Image::create_from_data(w,h,false,Image::FORMAT_RGBA8,b));}
MeshInstance3D*MathdotForestTree3D::picture()const{Node*n=get_node_or_null(NodePath("ForestPicture"));return n&&n->has_meta("md_forest_generated")?Object::cast_to<MeshInstance3D>(n):nullptr;}
void MathdotForestTree3D::apply_properties(){if(get_mesh().is_null())return;set_instance_shader_parameter("wind_strength",wind_strength);set_instance_shader_parameter("leaf_loss",leaf_loss);if(auto*p=picture())p->set_instance_shader_parameter("wind_strength",wind_strength);}
void MathdotForestTree3D::set_wind_strength(float p){if(std::isfinite(p)){wind_strength=std::clamp(p,0.0f,2.0f);apply_properties();}}
void MathdotForestTree3D::set_leaf_loss(float p){if(std::isfinite(p)){leaf_loss=std::clamp(p,0.0f,1.0f);apply_properties();}}
void MathdotForestTree3D::scatter_leaves(float amount){
 if(species==md_forest::DEAD||amount<=0||!is_inside_tree()||get_mesh().is_null())return;
 auto *p=Object::cast_to<GPUParticles3D>(get_node_or_null(NodePath("ForestLeafFall")));
 if(p&&!p->has_meta("md_forest_generated"))return;
 if(!p){
  if(get_node_or_null(NodePath("ForestLeafFall")))return;
  p=memnew(GPUParticles3D);p->set_name("ForestLeafFall");p->set_meta("md_forest_generated",true);add_child(p);
  p->set_emitting(false);p->set_one_shot(true);p->set_lifetime(2.5);p->set_explosiveness_ratio(.8);p->set_use_local_coordinates(false);
  p->set_position(Vector3(0,height*.65,0));p->set_visibility_aabb(AABB(Vector3(-height,-height,-height),Vector3(height*2,height*2,height*2)));
  Ref<ParticleProcessMaterial> pm;pm.instantiate();pm->set_emission_shape(ParticleProcessMaterial::EMISSION_SHAPE_SPHERE);pm->set_emission_sphere_radius(height*.24);pm->set_direction(Vector3(1,.1,0));pm->set_spread(160);pm->set_gravity(Vector3(.3,-2.3,0));pm->set_param(ParticleProcessMaterial::PARAM_INITIAL_LINEAR_VELOCITY,Vector2(.35,1.1));pm->set_param(ParticleProcessMaterial::PARAM_ANGULAR_VELOCITY,Vector2(-160,160));pm->set_param(ParticleProcessMaterial::PARAM_SCALE,Vector2(.65,1.35));p->set_process_material(pm);
  Ref<QuadMesh> leaf;leaf.instantiate();leaf->set_size(Vector2(height*.012,height*.025));Ref<StandardMaterial3D> mat;mat.instantiate();mat->set_albedo(Color(.18,.34,.07));mat->set_cull_mode(BaseMaterial3D::CULL_DISABLED);leaf->set_material(mat);p->set_draw_pass_mesh(0,leaf);
 }
 p->set_amount(std::clamp(int(amount*120),6,60));p->set_emitting(true);p->restart();
}
void MathdotForestTree3D::shake(float strength,float shed){if(!std::isfinite(strength)||!std::isfinite(shed))return;shake_amount=std::clamp(strength,0.0f,1.0f);float before=leaf_loss;set_leaf_loss(leaf_loss+std::clamp(shed,0.0f,1.0f));scatter_leaves(leaf_loss-before);set_instance_shader_parameter("shake_strength",shake_amount);set_process(shake_amount>.001f);}
void MathdotForestTree3D::_notification(int p_what){if(p_what==NOTIFICATION_READY){apply_properties();set_process(false);}if(p_what==NOTIFICATION_PROCESS){shake_amount*=std::exp(-4.0*get_process_delta_time());if(shake_amount<.001f){shake_amount=0;set_process(false);}set_instance_shader_parameter("shake_strength",shake_amount);}}
bool MathdotForestTree3D::bake(){
 if(!is_inside_tree()){last_error="Add the tree node to a scene before baking.";return false;}
 if(root_base>0&&(species!=md_forest::OAK||picture_enabled||bark_detail>0||pine_fascicles>0)){last_error="Root base options are isolated oak geometry-only diagnostics; no bark or foliage option.";return false;}
 if(pine_fascicles>0&&(species!=md_forest::PINE||picture_enabled)){last_error="Pine fascicles require pine geometry only; no picture transition.";return false;}
 if(bark_detail>0&&picture_enabled){last_error="Bark detail requires geometry-only trees; picture transition remains unverified.";return false;}
 if(picture_enabled&&lod_end<=lod_start){last_error="Picture transition end must exceed start.";return false;}
 Node *existing=get_node_or_null(NodePath("ForestPicture")); if(existing&&(!picture()||!existing->has_meta("md_forest_generated"))){last_error="ForestPicture is occupied by an unrelated node.";return false;}
 auto tree=md_forest::generate(species,uint64_t(tree_seed),height,root_base);if(tree.tris.empty()){last_error=root_base>0?"Root base geometry guard refused; no mesh published.":"Invalid tree settings.";return false;}
 if(pine_fascicles>0&&!md_forest::narrow_pine_fascicles(tree)){last_error="Original pine blade layout not recognized; no mesh published.";return false;}
 Ref<ArrayMesh> mesh;mesh.instantiate();
 for(int leaf=0;leaf<2;leaf++){
  PackedVector3Array verts,norm;PackedColorArray color;PackedVector2Array uv;PackedInt32Array all,l1,l2;
  struct Key{std::array<float,11> v;bool operator==(const Key&b)const{return v==b.v;}};
  struct Hash{size_t operator()(const Key&k)const{size_t h=0;for(float f:k.v)h=(h*16777619u)^std::hash<float>{}(f);return h;}};
  std::unordered_map<Key,int,Hash> unique;
  for(const auto&t:tree.tris)if(t.leaf==bool(leaf)){
   auto append=[&](PackedInt32Array& indices,double scale){
    for(const auto&v:t.a){const auto p=t.leaf?v.anchor+(v.p-v.anchor)*scale:v.p;
     Key key{{float(p.x),float(p.y),float(p.z),float(v.n.x),float(v.n.y),float(v.n.z),float(v.c.x),float(v.c.y),float(v.c.z),float(v.wind),float(v.id)}};
     auto it=unique.find(key);int idx;if(it!=unique.end()){idx=it->second;}else{idx=verts.size();unique.emplace(key,idx);verts.push_back(gv(p));norm.push_back(gv(v.n));color.push_back(Color(v.c.x,v.c.y,v.c.z,v.wind));uv.push_back(Vector2(v.id,0));}indices.push_back(idx);
    }
   };
   append(all,1.0);if(t.lod>=1)append(l1,t.leaf?std::sqrt(2.0):1.0);if(t.lod>=2)append(l2,t.leaf?2.0:1.0);
  }
  if(verts.is_empty()){continue;}Array a;a.resize(Mesh::ARRAY_MAX);a[Mesh::ARRAY_VERTEX]=verts;a[Mesh::ARRAY_NORMAL]=norm;a[Mesh::ARRAY_COLOR]=color;a[Mesh::ARRAY_TEX_UV]=uv;a[Mesh::ARRAY_INDEX]=all;
  Dictionary lods;if(l1.size()<all.size())lods[0.08f]=l1;if(l2.size()<l1.size())lods[0.18f]=l2;
  mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES,a,TypedArray<Array>(),lods);
  const bool detail=bark_detail>0&&leaf==0;auto m=material(detail?forest_bark_detail_shader:forest_mesh_shader);if(detail)m->set_shader_parameter("bark_detail_mode",bark_detail);m->set_shader_parameter("foliage",bool(leaf));m->set_shader_parameter("center",gv(tree.center));m->set_shader_parameter("tree_height",height);m->set_shader_parameter("use_picture",picture_enabled);m->set_shader_parameter("lod_start",lod_start);m->set_shader_parameter("lod_end",lod_end);mesh->surface_set_material(mesh->get_surface_count()-1,m);
 }
 // Inflate culling bounds for shader displacement (up to declared wind/shake maxima).
 AABB box=mesh->get_aabb();double margin=2*(.07*height+.08*height+.06)+.15*height;box=box.grow(margin);mesh->set_custom_aabb(box);
 if(picture_enabled){
  auto atlas=md_forest::atlas(tree,atlas_size);if(atlas.rgba.empty()){last_error="Picture bake failed.";return false;}
  double r=tree.radius*atlas_size/(atlas_size-4.0);PackedVector3Array v;v.push_back(Vector3(-r,-r,0));v.push_back(Vector3(r,-r,0));v.push_back(Vector3(r,r,0));v.push_back(Vector3(-r,r,0));PackedVector2Array u;u.push_back(Vector2(0,1));u.push_back(Vector2(1,1));u.push_back(Vector2(1,0));u.push_back(Vector2(0,0));PackedInt32Array idx;for(int i:{0,2,1,0,3,2})idx.push_back(i);Array a;a.resize(Mesh::ARRAY_MAX);a[Mesh::ARRAY_VERTEX]=v;a[Mesh::ARRAY_TEX_UV]=u;a[Mesh::ARRAY_INDEX]=idx;
  Ref<ArrayMesh> card;card.instantiate();card->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES,a);card->set_custom_aabb(box);
  auto m=material(forest_card_shader);m->set_shader_parameter("color_atlas",image(atlas.rgba,atlas.width,atlas.height));m->set_shader_parameter("normal_atlas",image(atlas.normal,atlas.width,atlas.height));m->set_shader_parameter("center",gv(tree.center));m->set_shader_parameter("tree_height",height);m->set_shader_parameter("radius",r);m->set_shader_parameter("tile",float(atlas_size));m->set_shader_parameter("lod_start",lod_start);m->set_shader_parameter("lod_end",lod_end);card->surface_set_material(0,m);
  MeshInstance3D *p=picture();if(!p){p=memnew(MeshInstance3D);p->set_name("ForestPicture");p->set_meta("md_forest_generated",true);add_child(p);if(get_owner())p->set_owner(get_owner());else if(is_inside_tree()&&get_tree()->get_edited_scene_root()==this)p->set_owner(this);}
  p->set_mesh(card);p->set_visibility_range_begin(lod_start);p->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);set_visibility_range_end(lod_end);
 }else {if(auto*p=picture()){remove_child(p);p->queue_free();}set_visibility_range_end(0);}
 set_mesh(mesh);apply_properties();last_error="";return true;
}
void MathdotForestTree3D::_bind_methods(){
 ClassDB::bind_method(D_METHOD("bake"),&MathdotForestTree3D::bake);
 ClassDB::bind_method(D_METHOD("shake","strength","shed"),&MathdotForestTree3D::shake,DEFVAL(0.0));
 ClassDB::bind_method(D_METHOD("get_last_error"),&MathdotForestTree3D::get_last_error);
#define PROP(TYPE,NAME,SET,GET,HINT,TEXT) ClassDB::bind_method(D_METHOD(#SET,"value"),&MathdotForestTree3D::SET);ClassDB::bind_method(D_METHOD(#GET),&MathdotForestTree3D::GET);ADD_PROPERTY(PropertyInfo(Variant::TYPE,NAME,HINT,TEXT),#SET,#GET)
 PROP(INT,"species",set_species,get_species,PROPERTY_HINT_ENUM,"Oak,Cypress,Palm,Olive,Pine,Dead,Bush");
 PROP(INT,"tree_seed",set_tree_seed,get_tree_seed,PROPERTY_HINT_NONE,"");
 PROP(FLOAT,"height",set_height,get_height,PROPERTY_HINT_RANGE,"0.5,30,0.1");
 PROP(INT,"atlas_size",set_atlas_size,get_atlas_size,PROPERTY_HINT_RANGE,"32,256,16");
 PROP(INT,"pine_fascicles",set_pine_fascicles,get_pine_fascicles,PROPERTY_HINT_ENUM,"Legacy,Narrow Cluster");
 PROP(INT,"root_base",set_root_base,get_root_base,PROPERTY_HINT_ENUM,"Legacy,Buried Base,Flared Collar");
 PROP(INT,"bark_detail",set_bark_detail,get_bark_detail,PROPERTY_HINT_ENUM,"Legacy,Colour Only,Colour and Relief");
 PROP(BOOL,"picture_enabled",set_picture_enabled,is_picture_enabled,PROPERTY_HINT_NONE,"");
 PROP(FLOAT,"lod_start",set_lod_start,get_lod_start,PROPERTY_HINT_RANGE,"4,1000,1");
 PROP(FLOAT,"lod_end",set_lod_end,get_lod_end,PROPERTY_HINT_RANGE,"5,2000,1");
 PROP(FLOAT,"wind_strength",set_wind_strength,get_wind_strength,PROPERTY_HINT_RANGE,"0,2,.01");
 PROP(FLOAT,"leaf_loss",set_leaf_loss,get_leaf_loss,PROPERTY_HINT_RANGE,"0,1,.01");
 ClassDB::bind_method(D_METHOD("set_bake_now","value"),&MathdotForestTree3D::set_bake_now);ClassDB::bind_method(D_METHOD("get_bake_now"),&MathdotForestTree3D::get_bake_now);ADD_PROPERTY(PropertyInfo(Variant::BOOL,"bake_now",PROPERTY_HINT_NONE,"",PROPERTY_USAGE_EDITOR),"set_bake_now","get_bake_now");
#undef PROP
}
