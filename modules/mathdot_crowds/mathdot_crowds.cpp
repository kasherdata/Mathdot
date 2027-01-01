// SPDX-License-Identifier: MIT
#include "mathdot_crowds.h"
#include "core/object/class_db.h"
#include "core/variant/typed_array.h"
using namespace mathdot_crowds;
void MathdotCrowd3D::_bind_methods(){
 ClassDB::bind_method(D_METHOD("configure","count","half_extent","seed","points","kinds","weights"),&MathdotCrowd3D::configure,DEFVAL(PackedVector3Array()),DEFVAL(PackedInt32Array()),DEFVAL(PackedFloat32Array()));
 ClassDB::bind_method(D_METHOD("set_hero","local_position","local_velocity","enabled"),&MathdotCrowd3D::set_hero,DEFVAL(true));
 ClassDB::bind_method(D_METHOD("alarm","local_position","radius","seconds"),&MathdotCrowd3D::alarm);
 ClassDB::bind_method(D_METHOD("advance","steps"),&MathdotCrowd3D::advance);
 ClassDB::bind_method(D_METHOD("set_automatic","value"),&MathdotCrowd3D::set_automatic);
 ClassDB::bind_method(D_METHOD("is_automatic"),&MathdotCrowd3D::is_automatic);
 ClassDB::bind_method(D_METHOD("is_pending"),&MathdotCrowd3D::is_pending);
 ClassDB::bind_method(D_METHOD("get_count"),&MathdotCrowd3D::get_count);
 ClassDB::bind_method(D_METHOD("get_ticks"),&MathdotCrowd3D::get_ticks);
 ClassDB::bind_method(D_METHOD("get_dropped_ticks"),&MathdotCrowd3D::get_dropped_ticks);
 ClassDB::bind_method(D_METHOD("get_hero_overlap_samples"),&MathdotCrowd3D::get_hero_overlap_samples);
 ClassDB::bind_method(D_METHOD("get_snapshot","alpha"),&MathdotCrowd3D::get_snapshot,DEFVAL(1.0));
 ClassDB::bind_method(D_METHOD("get_render_buffer","local_camera","close_distance","fade_distance","positive_z","alpha"),&MathdotCrowd3D::get_render_buffer,DEFVAL(false),DEFVAL(1.0));
 ADD_PROPERTY(PropertyInfo(Variant::BOOL,"automatic"),"set_automatic","is_automatic");
 ClassDB::bind_method(D_METHOD("set_autostart","value"),&MathdotCrowd3D::set_autostart); ClassDB::bind_method(D_METHOD("get_autostart"),&MathdotCrowd3D::get_autostart);
 ClassDB::bind_method(D_METHOD("set_population","value"),&MathdotCrowd3D::set_population); ClassDB::bind_method(D_METHOD("get_population"),&MathdotCrowd3D::get_population);
 ClassDB::bind_method(D_METHOD("set_extent","value"),&MathdotCrowd3D::set_extent); ClassDB::bind_method(D_METHOD("get_extent"),&MathdotCrowd3D::get_extent);
 ClassDB::bind_method(D_METHOD("set_spawn_seed","value"),&MathdotCrowd3D::set_spawn_seed); ClassDB::bind_method(D_METHOD("get_spawn_seed"),&MathdotCrowd3D::get_spawn_seed);
 ADD_PROPERTY(PropertyInfo(Variant::BOOL,"autostart"),"set_autostart","get_autostart");
 ADD_PROPERTY(PropertyInfo(Variant::INT,"population",PROPERTY_HINT_RANGE,"1,512,1"),"set_population","get_population");
 ADD_PROPERTY(PropertyInfo(Variant::FLOAT,"half_extent",PROPERTY_HINT_RANGE,"4,128,.1,suffix:m"),"set_extent","get_extent");
 ADD_PROPERTY(PropertyInfo(Variant::INT,"spawn_seed"),"set_spawn_seed","get_spawn_seed");
 ADD_SIGNAL(MethodInfo("snapshot_changed"));
}
MathdotCrowd3D::~MathdotCrowd3D(){if(pending())WorkerThreadPool::get_singleton()->wait_for_task_completion(task);}
void MathdotCrowd3D::run(void *data){Work*w=static_cast<Work*>(data);for(int k=0;k<w->count;k++)w->state.step();}
void MathdotCrowd3D::update_processing(){if(is_inside_tree())set_physics_process(pending()||(automatic&&!model.a.empty()));}
void MathdotCrowd3D::consume(){
 WorkerThreadPool::get_singleton()->wait_for_task_completion(task);
 task=WorkerThreadPool::INVALID_TASK_ID;
 std::swap(model,work.state);emit_signal(SNAME("snapshot_changed"));
}
void MathdotCrowd3D::_notification(int what){
 if(what==NOTIFICATION_READY){if(autostart&&model.a.empty()&&!configure(population,extent,spawn_seed))ERR_PRINT("MathdotCrowd3D: population does not fit; configure refused.");update_processing();}
 if(what!=NOTIFICATION_PHYSICS_PROCESS)return;
 WorkerThreadPool*pool=WorkerThreadPool::get_singleton();
 if(automatic)accumulator+=get_physics_process_delta_time();
 if(accumulator>.15){dropped+=uint64_t((accumulator-.15)/DT);accumulator=.15;}
 if(pending()){if(!pool->is_task_completed(task))return;consume();}
 if(automatic&&!model.a.empty()&&accumulator+1e-9>=DT){
  work.state=model;work.state.set_hero(hero,hero_velocity,have_hero);
  if(has_fear){work.state.panic(event.point,event.radius,event.seconds);has_fear=false;}
  work.count=std::min(2,int((accumulator+1e-9)/DT));accumulator=std::max(0.,accumulator-work.count*DT);
  task=pool->add_native_task(&MathdotCrowd3D::run,&work,false,"Mathdot crowd");
 }
 update_processing();
}
bool MathdotCrowd3D::configure(int count,double requested_extent,int64_t seed,PackedVector3Array points,PackedInt32Array kinds,PackedFloat32Array weights){
 if(pending()||points.size()!=kinds.size()||points.size()!=weights.size())return false;
 std::vector<Place> marks;marks.reserve(points.size());
 for(int i=0;i<points.size();i++){Vector3 p=points[i];if(!p.is_finite())return false;marks.push_back({{p.x,p.z},kinds[i],weights[i]});}
 if(!model.init(count,requested_extent,uint64_t(seed),marks))return false;
 accumulator=0;dropped=0;has_fear=false;update_processing();emit_signal(SNAME("snapshot_changed"));return true;
}
bool MathdotCrowd3D::set_hero(Vector3 p,Vector3 v,bool enabled){
 if(!p.is_finite()||!v.is_finite()||v.length()>100)return false;
 hero={p.x,p.z};hero_velocity={v.x,v.z};have_hero=enabled;return true;
}
bool MathdotCrowd3D::alarm(Vector3 p,double radius,double seconds){
 if(!p.is_finite()||!std::isfinite(radius)||radius<=0||radius>256||!std::isfinite(seconds)||seconds<=0||seconds>60||has_fear)return false;
 event={{p.x,p.z},radius,seconds};has_fear=true;return true;
}
void MathdotCrowd3D::set_automatic(bool value){automatic=value;accumulator=0;update_processing();}
int MathdotCrowd3D::advance(int steps){
 if(pending()||automatic||model.a.empty()||steps<1||steps>1200)return -1;
 model.set_hero(hero,hero_velocity,have_hero);
 if(has_fear){model.panic(event.point,event.radius,event.seconds);has_fear=false;}
 for(int k=0;k<steps;k++)model.step();
 emit_signal(SNAME("snapshot_changed"));return steps;
}
PackedFloat32Array MathdotCrowd3D::get_snapshot(double alpha)const{
 if(!std::isfinite(alpha))return PackedFloat32Array();
 alpha=std::clamp(alpha,0.,1.);
 PackedFloat32Array out;out.resize(model.a.size()*12);float *w=out.ptrw();int j=0;
 for(const Person&p:model.a){V x=p.old+(p.p-p.old)*alpha;w[j++]=x.x;w[j++]=x.z;w[j++]=p.old_yaw+std::remainder(p.yaw-p.old_yaw,TAU)*alpha;w[j++]=std::fmod(p.old_phase+std::fmod(p.phase-p.old_phase+1.,1.)*alpha,1.);w[j++]=p.scale;w[j++]=p.body;w[j++]=p.tint;w[j++]=p.action;w[j++]=p.v.norm();w[j++]=p.radius;w[j++]=p.old.x;w[j++]=p.old.z;}
 return out;
}
PackedFloat32Array MathdotCrowd3D::get_render_buffer(Vector3 camera,double close_distance,double fade_distance,bool positive_z,double alpha)const{
 PackedFloat32Array out;
 if(!std::isfinite(alpha)||!camera.is_finite()||!std::isfinite(close_distance)||close_distance<0||!std::isfinite(fade_distance)||fade_distance<.05)return out;
 alpha=std::clamp(alpha,0.,1.);out.resize(model.a.size()*20);float*w=out.ptrw();int k=0;
 for(const Person&p:model.a){
  V x=p.old+(p.p-p.old)*alpha;double yaw=p.old_yaw+std::remainder(p.yaw-p.old_yaw,TAU)*alpha+(positive_z?PI:0);float c=std::cos(yaw)*p.scale,s=std::sin(yaw)*p.scale;
  w[k++]=c;w[k++]=0;w[k++]=s;w[k++]=x.x;
  w[k++]=0;w[k++]=p.scale;w[k++]=0;w[k++]=0;
  w[k++]=-s;w[k++]=0;w[k++]=c;w[k++]=x.z;
  w[k++]=.55f+.42f*p.tint;w[k++]=.65f+.25f*p.body;w[k++]=.96f-.36f*p.tint;w[k++]=1;
  w[k++]=std::fmod(p.old_phase+std::fmod(p.phase-p.old_phase+1.,1.)*alpha,1.);w[k++]=p.action+p.body*.999;w[k++]=std::clamp(p.v.norm()/.7,0.,1.);
  double dist=std::sqrt((x.x-camera.x)*(x.x-camera.x)+camera.y*camera.y+(x.z-camera.z)*(x.z-camera.z));
  w[k++]=std::clamp((dist-close_distance)/fade_distance,0.,1.);
 }
 return out;
}
