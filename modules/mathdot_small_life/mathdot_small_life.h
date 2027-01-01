// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/node_3d.h"
#include "scene/3d/multimesh_instance_3d.h"
#include "scene/resources/multimesh.h"
#include "life_core.h"
#include <vector>
class MathdotSmallLife3D:public Node3D{
 GDCLASS(MathdotSmallLife3D,Node3D);
 struct Batch{md_life::Habitat data;std::array<MultiMeshInstance3D*,3> nodes{};std::array<Ref<MultiMesh>,3> mm;std::array<Vector<float>,3> buffer;std::array<Vector3,2> pivots{};};
 std::vector<Batch> batches;
 double accumulator=0,cheap_distance=18,dropped_time=0;
 int max_agents=512,total=0,seed=1;
 bool enabled=true,automatic=true,forward_positive=false;
 Vector3 focus;String last_error;
 static md_life::V cv(Vector3 v){return {v.x,v.y,v.z};}
 static Vector3 gv(md_life::V v){return Vector3(v.x,v.y,v.z);}
 void refresh(float alpha);
 void remove_batch(Batch &b);
 protected:
 static void _bind_methods();
 void _notification(int p_what);
 public:
 int add_habitat(int species,int count,const AABB& bounds,const Ref<Mesh>& body,const Ref<Mesh>& wing_l=Ref<Mesh>(),const Ref<Mesh>& wing_r=Ref<Mesh>());
 bool set_attachment_pivots(int habitat,Vector3 left,Vector3 right);
 bool set_perch_edges(int habitat,const PackedVector3Array& pairs);
 bool set_obstacles(int habitat,const Array& boxes);
 int stimulate(Vector3 world_position,double radius,double strength,int kind);
 bool advance(double delta);
 void clear_habitats();
 Array inspect_agents(int habitat) const;
 void set_focus(Vector3 p){if(p.is_finite())focus=p;}
 void set_seed(int s){seed=s;}int get_seed()const{return seed;}
 void set_enabled(bool e){enabled=e;for(auto&b:batches)for(auto*n:b.nodes)if(n)n->set_visible(e);set_process(enabled&&automatic&&total>0);}bool is_enabled()const{return enabled;}
 void set_automatic(bool e){automatic=e;set_process(enabled&&automatic&&total>0);}bool is_automatic()const{return automatic;}
 void set_cheap_distance(double d){if(std::isfinite(d))cheap_distance=md_life::clamp(d,2,1000);}double get_cheap_distance()const{return cheap_distance;}
 void set_forward_positive(bool s){forward_positive=s;}bool is_forward_positive()const{return forward_positive;}
 int get_agent_count()const{return total;}
 double get_dropped_time()const{return dropped_time;}
 String get_last_error()const{return last_error;}
 MathdotSmallLife3D(){batches.reserve(16);}
};
