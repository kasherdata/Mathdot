// SPDX-License-Identifier: MIT
#include "mathdot_small_life.h"
#include "core/object/class_db.h"
void MathdotSmallLife3D::_bind_methods(){
 ClassDB::bind_method(D_METHOD("add_habitat","species","count","bounds","body","wing_left","wing_right"),&MathdotSmallLife3D::add_habitat,DEFVAL(Ref<Mesh>()),DEFVAL(Ref<Mesh>()));
 ClassDB::bind_method(D_METHOD("set_attachment_pivots","habitat","left","right"),&MathdotSmallLife3D::set_attachment_pivots);
 ClassDB::bind_method(D_METHOD("set_perch_edges","habitat","pairs"),&MathdotSmallLife3D::set_perch_edges);
 ClassDB::bind_method(D_METHOD("set_obstacles","habitat","boxes"),&MathdotSmallLife3D::set_obstacles);
 ClassDB::bind_method(D_METHOD("stimulate","world_position","radius","strength","kind"),&MathdotSmallLife3D::stimulate);
 ClassDB::bind_method(D_METHOD("advance","delta"),&MathdotSmallLife3D::advance);
 ClassDB::bind_method(D_METHOD("clear_habitats"),&MathdotSmallLife3D::clear_habitats);
 ClassDB::bind_method(D_METHOD("inspect_agents","habitat"),&MathdotSmallLife3D::inspect_agents);
 ClassDB::bind_method(D_METHOD("set_focus","world_position"),&MathdotSmallLife3D::set_focus);
 ClassDB::bind_method(D_METHOD("set_seed","value"),&MathdotSmallLife3D::set_seed);ClassDB::bind_method(D_METHOD("get_seed"),&MathdotSmallLife3D::get_seed);
 ClassDB::bind_method(D_METHOD("set_enabled","value"),&MathdotSmallLife3D::set_enabled);ClassDB::bind_method(D_METHOD("is_enabled"),&MathdotSmallLife3D::is_enabled);
 ClassDB::bind_method(D_METHOD("set_automatic","value"),&MathdotSmallLife3D::set_automatic);ClassDB::bind_method(D_METHOD("is_automatic"),&MathdotSmallLife3D::is_automatic);
 ClassDB::bind_method(D_METHOD("set_cheap_distance","metres"),&MathdotSmallLife3D::set_cheap_distance);ClassDB::bind_method(D_METHOD("get_cheap_distance"),&MathdotSmallLife3D::get_cheap_distance);
 ClassDB::bind_method(D_METHOD("set_forward_positive","value"),&MathdotSmallLife3D::set_forward_positive);ClassDB::bind_method(D_METHOD("is_forward_positive"),&MathdotSmallLife3D::is_forward_positive);
 ClassDB::bind_method(D_METHOD("get_agent_count"),&MathdotSmallLife3D::get_agent_count);ClassDB::bind_method(D_METHOD("get_dropped_time"),&MathdotSmallLife3D::get_dropped_time);ClassDB::bind_method(D_METHOD("get_last_error"),&MathdotSmallLife3D::get_last_error);
 ADD_PROPERTY(PropertyInfo(Variant::INT,"seed"),"set_seed","get_seed");
 ADD_PROPERTY(PropertyInfo(Variant::BOOL,"enabled"),"set_enabled","is_enabled");
 ADD_PROPERTY(PropertyInfo(Variant::BOOL,"automatic"),"set_automatic","is_automatic");
 ADD_PROPERTY(PropertyInfo(Variant::FLOAT,"cheap_distance",PROPERTY_HINT_RANGE,"2,1000,1"),"set_cheap_distance","get_cheap_distance");
 ADD_PROPERTY(PropertyInfo(Variant::BOOL,"forward_positive"),"set_forward_positive","is_forward_positive");
}
int MathdotSmallLife3D::add_habitat(int species,int count,const AABB& box,const Ref<Mesh>& body,const Ref<Mesh>& wing_l,const Ref<Mesh>& wing_r){
 if(batches.size()>=16||count<1||total+count>max_agents||body.is_null()||wing_l.is_valid()!=wing_r.is_valid()){last_error="Invalid mesh, batch or total population budget.";return -1;}
 Batch b;if(!b.data.init(species,count,{cv(box.position),cv(box.get_end())},uint32_t(seed)^((uint32_t(batches.size())+1)*0x51ed270bu))){last_error="Invalid species/count/habitat.";return -1;}
 const Ref<Mesh> meshes[]={body,wing_l,wing_r};
 for(int j=0;j<3;j++){if(meshes[j].is_null())continue;b.mm[j].instantiate();b.mm[j]->set_transform_format(MultiMesh::TRANSFORM_3D);b.mm[j]->set_mesh(meshes[j]);b.mm[j]->set_instance_count(count);b.mm[j]->set_custom_aabb(box.grow(2));b.buffer[j].resize(count*12);auto*node=memnew(MultiMeshInstance3D);node->set_multimesh(b.mm[j]);add_child(node,false,Node::INTERNAL_MODE_BACK);node->set_visible(enabled);b.nodes[j]=node;}
 batches.push_back(std::move(b));total+=count;last_error="";set_process(enabled&&automatic);refresh(1);return int(batches.size()-1);
}
bool MathdotSmallLife3D::set_attachment_pivots(int h,Vector3 left,Vector3 right){if(h<0||h>=int(batches.size())||!left.is_finite()||!right.is_finite()||left.length()>10||right.length()>10){last_error="Invalid attachment pivots.";return false;}batches[h].pivots={left,right};return true;}
bool MathdotSmallLife3D::set_perch_edges(int h,const PackedVector3Array& pairs){if(h<0||h>=int(batches.size())||pairs.size()%2||pairs.size()>512){last_error="Invalid habitat/edge pairs.";return false;}std::vector<md_life::Edge> e;for(int i=0;i<pairs.size();i+=2)e.push_back({cv(pairs[i]),cv(pairs[i+1])});if(!batches[h].data.set_edges(e)){last_error="Edge outside habitat or degenerate.";return false;}return true;}
bool MathdotSmallLife3D::set_obstacles(int h,const Array& boxes){if(h<0||h>=int(batches.size())||boxes.size()>32){last_error="Invalid habitat/obstacle budget.";return false;}std::vector<md_life::Box> v;for(int i=0;i<boxes.size();i++){if(boxes[i].get_type()!=Variant::AABB){last_error="Expected AABB.";return false;}AABB box=boxes[i];v.push_back({cv(box.position),cv(box.get_end())});}if(!batches[h].data.set_blockers(v)){last_error="Invalid obstacle or overlaps current animal.";return false;}return true;}
int MathdotSmallLife3D::stimulate(Vector3 p,double radius,double strength,int kind){
 if(!p.is_finite()||!std::isfinite(radius)||radius<=0||!std::isfinite(strength)||strength<0||strength>1||kind<0||kind>3){last_error="Invalid stimulus.";return -1;}
 Transform3D t=get_global_transform();if(std::abs(t.basis.determinant())<1e-8){last_error="Singular scene transform.";return -1;}
 Vector3 local=t.affine_inverse().xform(p);int hits=0;for(auto&b:batches)for(auto&a:b.data.agents){double d=t.xform(gv(a.pos)).distance_to(p);if(d<radius){uint64_t old=a.reacts;b.data.scare(a,cv(local),strength*(1-d/radius),kind);if(old!=a.reacts)hits++;}}return hits;
}
bool MathdotSmallLife3D::advance(double dt){if(!std::isfinite(dt)||dt<0||dt>1){last_error="Invalid delta.";return false;}if(!enabled)return true;double accepted=std::min(dt,.1);dropped_time+=dt-accepted;accumulator+=accepted;constexpr double tick=1./30.;int steps=0;while(accumulator+1e-10>=tick&&steps<3){for(auto&b:batches)b.data.step(tick);accumulator-=tick;steps++;}refresh(float(md_life::clamp(accumulator/tick,0,1)));return true;}
void MathdotSmallLife3D::refresh(float alpha){
 Transform3D world=get_global_transform();
 for(auto &b:batches){
  auto &agents=b.data.agents;
  float *out[3]={nullptr,nullptr,nullptr};for(int j=0;j<3;j++)if(b.mm[j].is_valid())out[j]=b.buffer[j].ptrw();
  for(int i=0;i<int(agents.size());i++){
   auto&a=agents[i];Vector3 pos=gv(a.prev+(a.pos-a.prev)*alpha);
   double yaw=a.prev_yaw+md_life::wrap(a.yaw-a.prev_yaw)*alpha+(forward_positive?md_life::PI:0);
   double pitch=a.prev_pitch+(a.pitch-a.prev_pitch)*alpha;
   double fade=1-md_life::clamp((world.xform(pos).distance_to(focus)-cheap_distance)/8,0,1);
   double flap=a.prev_flap+(a.flap-a.prev_flap)*alpha;
   if(a.state!=md_life::PERCHED)flap*=fade;
   double roll=a.prev_roll+(a.roll-a.prev_roll)*alpha;
   double fold=a.prev_fold+(a.fold-a.prev_fold)*alpha;
   Basis base=Basis(Vector3(0,1,0),yaw)*Basis(Vector3(1,0,0),pitch)*Basis(Vector3(0,0,1),roll);
   base.scale_local(Vector3(a.size,a.size,a.size));
   for(int k=0;k<3;k++){if(!out[k])continue;Basis r=base;if(k){Vector3 axis=md_life::config[b.data.species].ground?Vector3(1,0,0):md_life::config[b.data.species].swim?Vector3(0,1,0):Vector3(0,0,1);r=base;if(b.data.species==md_life::GULL||b.data.species==md_life::PIGEON||b.data.species==md_life::BAT)r=r*Basis(Vector3(0,1,0),(k==1?1:-1)*1.35*fold);r=r*Basis(axis,(k==1?-1:1)*flap);}Vector3 origin=pos;if(k){Vector3 pivot=b.pivots[k-1];origin+=base.xform(pivot)-r.xform(pivot);}float*dst=out[k]+i*12;for(int row=0;row<3;row++){dst[row*4]=r[row][0];dst[row*4+1]=r[row][1];dst[row*4+2]=r[row][2];dst[row*4+3]=origin[row];}}
  }
  for(int j=0;j<3;j++)if(b.mm[j].is_valid())b.mm[j]->set_buffer(b.buffer[j]);
 }
}
Array MathdotSmallLife3D::inspect_agents(int habitat)const{Array rows;if(habitat<0||habitat>=int(batches.size()))return rows;for(auto&a:batches[habitat].data.agents){Dictionary d;d["position"]=gv(a.pos);d["velocity"]=gv(a.vel);d["state"]=a.state;d["perch"]=a.perch;d["decisions"]=int64_t(a.decisions);d["landings"]=int64_t(a.landings);d["reacts"]=int64_t(a.reacts);d["avoidances"]=int64_t(a.avoidances);rows.push_back(d);}return rows;}
void MathdotSmallLife3D::remove_batch(Batch&b){for(auto*n:b.nodes)if(n){n->hide();n->queue_free();}}
void MathdotSmallLife3D::clear_habitats(){for(auto&b:batches)remove_batch(b);batches.clear();total=0;accumulator=0;set_process(false);}
void MathdotSmallLife3D::_notification(int p_what){if(p_what==NOTIFICATION_PROCESS&&enabled&&automatic)advance(get_process_delta_time());}
