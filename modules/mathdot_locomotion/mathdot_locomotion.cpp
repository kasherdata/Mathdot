// SPDX-License-Identifier: MIT
#include "mathdot_locomotion.h"
#include "core/object/class_db.h"
#include <cmath>
using md_loco::V;
using md_loco::Q;
using md_loco::Pose;
static V cv(Vector3 v){return {double(v.x),double(v.y),double(v.z)};}
static Vector3 gv(V v){return Vector3(v.x,v.y,v.z);}
static Q cq(Quaternion q){return {double(q.x),double(q.y),double(q.z),double(q.w)};}
static Quaternion gq(Q q){return Quaternion(q.x,q.y,q.z,q.w);}
void MathdotLocomotion3D::_bind_methods(){
 ClassDB::bind_method(D_METHOD("configure","bones"),&MathdotLocomotion3D::configure);
 ClassDB::bind_method(D_METHOD("begin_transition","seconds"),&MathdotLocomotion3D::begin_transition,DEFVAL(0.22));
 ClassDB::bind_method(D_METHOD("reset_history"),&MathdotLocomotion3D::reset_history);
 ClassDB::bind_method(D_METHOD("get_last_error"),&MathdotLocomotion3D::get_last_error);
 ClassDB::bind_method(D_METHOD("is_configured"),&MathdotLocomotion3D::is_configured);
 ClassDB::bind_method(D_METHOD("is_transitioning"),&MathdotLocomotion3D::is_transitioning);
 ClassDB::bind_method(D_METHOD("get_channel_count"),&MathdotLocomotion3D::get_channel_count);
 ClassDB::bind_method(D_METHOD("configure_gait","bones"),&MathdotLocomotion3D::configure_gait);
 ClassDB::bind_method(D_METHOD("set_gait_motion","world_velocity","nominal_speed","left_contact","right_contact"),&MathdotLocomotion3D::set_gait_motion);
 ClassDB::bind_method(D_METHOD("set_leg_poles","left","right"),&MathdotLocomotion3D::set_leg_poles);
 ClassDB::bind_method(D_METHOD("set_gait_enabled","enabled"),&MathdotLocomotion3D::set_gait_enabled);
 ClassDB::bind_method(D_METHOD("is_gait_enabled"),&MathdotLocomotion3D::is_gait_enabled);
 ClassDB::bind_method(D_METHOD("reset_gait"),&MathdotLocomotion3D::reset_gait);
 ClassDB::bind_method(D_METHOD("get_stride_scale"),&MathdotLocomotion3D::get_stride_scale);
 ClassDB::bind_method(D_METHOD("get_playback_rate"),&MathdotLocomotion3D::get_playback_rate);
 ClassDB::bind_method(D_METHOD("get_gait_speed_limited"),&MathdotLocomotion3D::get_gait_speed_limited);
 ClassDB::bind_method(D_METHOD("get_direction_weights"),&MathdotLocomotion3D::get_direction_weights);
 ClassDB::bind_method(D_METHOD("get_pelvis_yaw"),&MathdotLocomotion3D::get_pelvis_yaw);
 ClassDB::bind_method(D_METHOD("get_locked_mask"),&MathdotLocomotion3D::get_locked_mask);
 ClassDB::bind_method(D_METHOD("get_unreachable_mask"),&MathdotLocomotion3D::get_unreachable_mask);
 ClassDB::bind_method(D_METHOD("get_lock_target","side"),&MathdotLocomotion3D::get_lock_target);
 ClassDB::bind_method(D_METHOD("get_gait_error"),&MathdotLocomotion3D::get_gait_error);
 ClassDB::bind_method(D_METHOD("set_path_enabled","enabled"),&MathdotLocomotion3D::set_path_enabled);
 ClassDB::bind_method(D_METHOD("is_path_enabled"),&MathdotLocomotion3D::is_path_enabled);
 ClassDB::bind_method(D_METHOD("reset_path"),&MathdotLocomotion3D::reset_path);
 ClassDB::bind_method(D_METHOD("set_path_phase_hints","left_free","right_free","left_land","right_land"),&MathdotLocomotion3D::set_path_phase_hints,DEFVAL(0.0),DEFVAL(0.5));
 ClassDB::bind_method(D_METHOD("set_path_motion","game_position","world_velocity","world_intent","world_facing","delta","available_clips","braking"),&MathdotLocomotion3D::set_path_motion,DEFVAL(0),DEFVAL(8.0));
 ClassDB::bind_method(D_METHOD("set_stop_clip_sample","progress","authored_end_offset"),&MathdotLocomotion3D::set_stop_clip_sample);
 ClassDB::bind_method(D_METHOD("get_path_clip"),&MathdotLocomotion3D::get_path_clip);
 ClassDB::bind_method(D_METHOD("get_path_revision"),&MathdotLocomotion3D::get_path_revision);
 ClassDB::bind_method(D_METHOD("get_path_mode"),&MathdotLocomotion3D::get_path_mode);
 ClassDB::bind_method(D_METHOD("get_path_phase"),&MathdotLocomotion3D::get_path_phase);
 ClassDB::bind_method(D_METHOD("is_special_path_clip"),&MathdotLocomotion3D::is_special_path_clip);
 ClassDB::bind_method(D_METHOD("get_path_step_foot"),&MathdotLocomotion3D::get_path_step_foot);
 ClassDB::bind_method(D_METHOD("get_path_step_serial"),&MathdotLocomotion3D::get_path_step_serial);
 ClassDB::bind_method(D_METHOD("get_path_step_progress"),&MathdotLocomotion3D::get_path_step_progress);
 ClassDB::bind_method(D_METHOD("get_path_step_duration"),&MathdotLocomotion3D::get_path_step_duration);
 ClassDB::bind_method(D_METHOD("get_path_step_target"),&MathdotLocomotion3D::get_path_step_target);
 ClassDB::bind_method(D_METHOD("get_predicted_stop"),&MathdotLocomotion3D::get_predicted_stop);
 ClassDB::bind_method(D_METHOD("get_stop_duration"),&MathdotLocomotion3D::get_stop_duration);
 ClassDB::bind_method(D_METHOD("get_stop_progress"),&MathdotLocomotion3D::get_stop_progress);
 ClassDB::bind_method(D_METHOD("get_stop_prediction_error"),&MathdotLocomotion3D::get_stop_prediction_error);
 ClassDB::bind_method(D_METHOD("get_path_error"),&MathdotLocomotion3D::get_path_error);
 ClassDB::bind_method(D_METHOD("set_motion_table","table"),&MathdotLocomotion3D::set_motion_table);
 ClassDB::bind_method(D_METHOD("set_motion_matching_enabled","enabled"),&MathdotLocomotion3D::set_motion_matching_enabled);
 ClassDB::bind_method(D_METHOD("is_motion_matching_enabled"),&MathdotLocomotion3D::is_motion_matching_enabled);
 ClassDB::bind_method(D_METHOD("is_motion_match_pending"),&MathdotLocomotion3D::is_motion_match_pending);
 ClassDB::bind_method(D_METHOD("invalidate_motion_match"),&MathdotLocomotion3D::invalidate_motion_match);
 ClassDB::bind_method(D_METHOD("build_motion_query","actual_velocity","future_world_offsets"),&MathdotLocomotion3D::build_motion_query);
 ClassDB::bind_method(D_METHOD("can_keep_motion_contacts","world_velocity","remaining_seconds","margin"),&MathdotLocomotion3D::can_keep_motion_contacts,DEFVAL(0.03));
 ClassDB::bind_method(D_METHOD("request_motion_match","query","weights","current_clip","now","generation","interruptible","clip_finished","max_cost","required_contacts"),&MathdotLocomotion3D::request_motion_match,DEFVAL(true),DEFVAL(false),DEFVAL(64.0),DEFVAL(-1));
 ClassDB::bind_method(D_METHOD("poll_motion_match","now","generation","current_clip","current_clip_time","interruptible","clip_finished"),&MathdotLocomotion3D::poll_motion_match,DEFVAL(true),DEFVAL(false));
 ClassDB::bind_method(D_METHOD("get_motion_match_error"),&MathdotLocomotion3D::get_motion_match_error);
}
bool MathdotLocomotion3D::fail(const String &p_message){last_error=p_message;return false;}
void MathdotLocomotion3D::invalidate(){matching_enabled=false;invalidate_motion_match();channels.clear();incoming.clear();outgoing.clear();gait_configured=false;gait_enabled=false;path_enabled=false;reset_path();reset_gait();}
void MathdotLocomotion3D::_skeleton_changed(Skeleton3D *,Skeleton3D *){invalidate();}
void MathdotLocomotion3D::_set_active(bool p_active){if(!p_active){invalidate_motion_match();reset_history();reset_gait();reset_path();}}
bool MathdotLocomotion3D::configure(const PackedStringArray &p_bones){
 Skeleton3D *sk=get_skeleton();
 if(!sk||p_bones.size()<1||p_bones.size()>256)return fail("Attach to a Skeleton3D and choose 1–256 visual bones.");
 std::vector<Channel> next;next.reserve(p_bones.size());
 for(int i=0;i<p_bones.size();++i){
  int b=sk->find_bone(p_bones[i]);
  if(b<0||!sk->is_bone_enabled(b))return fail("Invalid or disabled bone: "+p_bones[i]);
  for(const auto &ch:next)if(ch.bone==b)return fail("Duplicate bone: "+p_bones[i]);
  next.push_back(Channel{b,sk->get_bone_parent(b),{}});
 }
 channels.swap(next);incoming.resize(channels.size());outgoing.resize(channels.size());
 layout_version=sk->get_version();last_error="";return true;
}
void MathdotLocomotion3D::reset_history(){for(auto &ch:channels)ch.state.reset();invalidate_motion_match();}
bool MathdotLocomotion3D::is_transitioning() const {for(const auto &ch:channels)if(ch.state.stage)return true;return false;}
bool MathdotLocomotion3D::begin_transition(double p_seconds){
 if(channels.empty()||!active||!Math::is_equal_approx(influence,real_t(1.0))||p_seconds<.04||p_seconds>2||!std::isfinite(p_seconds))return fail("Require configured, active, influence 1 and duration .04–2s.");
 for(const auto &ch:channels)if(ch.state.samples<2)return fail("Two positive-delta visual history samples needed before switching.");
 for(auto &ch:channels)ch.state.request(p_seconds);
 last_error="";return true;
}
void MathdotLocomotion3D::_process_modification(double p_delta){
 Skeleton3D *sk=get_skeleton();if(channels.empty()||!sk)return;
 if(sk->get_version()!=layout_version){invalidate();fail("Skeleton layout changed; configure again.");return;}
 if(!Math::is_equal_approx(influence,real_t(1.0))){reset_history();fail("Inertialization requires influence 1.");return;}
 if(!std::isfinite(p_delta)||p_delta<0||p_delta>.25){reset_history();reset_gait();fail("Delta invalid or above .25s; history reset.");return;}
 const bool stop_corrected=path_enabled&&gait_enabled&&path_plan.mode==md_loco::PATH_STOP&&stop_sample_set&&p_delta>0;
 // Zero delta often occurs during editor/property updates. Do not consume transitions or history.
 for(size_t i=0;i<channels.size();++i){
  auto &ch=channels[i];
  if(ch.bone>=sk->get_bone_count()||sk->get_bone_parent(ch.bone)!=ch.parent||!sk->is_bone_enabled(ch.bone)){
   invalidate();fail("Bone layout or enabled state changed; configure again.");return;
  }
  Vector3 s=sk->get_bone_pose_scale(ch.bone);
  if(!s.is_finite()||s.x<1e-6||s.y<1e-6||s.z<1e-6){reset_history();fail("Unsupported nonpositive/tiny pose scale.");return;}
  Pose p{cv(sk->get_bone_pose_position(ch.bone)),{std::log(s.x),std::log(s.y),std::log(s.z)},cq(sk->get_bone_pose_rotation(ch.bone))};
  if(stop_corrected&&ch.bone==pelvis)p.p=p.p-cv(stop_end_offset)*md_loco::smooth(stop_sample_progress);
  if(!md_loco::valid(p)){reset_history();fail("Invalid or extreme incoming pose.");return;}
  incoming[i]=p;
 }
 bool write=stop_corrected;
 bool pelvis_in_history=false;
 for(size_t i=0;i<channels.size();++i){
  auto &st=channels[i].state;
  pelvis_in_history|=channels[i].bone==pelvis;
  bool transitioning=st.stage!=0;
  if(p_delta==0){outgoing[i]=transitioning&&st.samples>0?st.last:incoming[i];}
  else outgoing[i]=st.sample(incoming[i],p_delta);
  write|=transitioning;
  if(!md_loco::valid(outgoing[i])){reset_history();fail("Extreme correction refused; history reset.");return;}
 }
 if(write)for(size_t i=0;i<channels.size();++i){
  int b=channels[i].bone;auto &p=outgoing[i];
  sk->set_bone_pose_position(b,gv(p.p));
  sk->set_bone_pose_rotation(b,gq(p.q));
  sk->set_bone_pose_scale(b,Vector3(std::exp(p.logscale.x),std::exp(p.logscale.y),std::exp(p.logscale.z)));
 }
 if(stop_corrected&&!pelvis_in_history)sk->set_bone_pose_position(pelvis,sk->get_bone_pose_position(pelvis)-stop_end_offset*md_loco::smooth(stop_sample_progress));
 last_error="";
 if(gait_enabled&&gait_configured&&p_delta>0)process_gait(sk,p_delta);
 if(matching_enabled&&gait_enabled&&gait_configured&&p_delta>0)cache_motion_pose(sk,p_delta);
}


// Part 2: visual planar gait adaptation; no ground collision or movement controller integration.
static Quaternion orthogonal_rotation(const Basis &p_basis){return p_basis.orthonormalized().get_rotation_quaternion();}
static bool uniform_positive(const Vector3 &v){
 return v.is_finite()&&v.x>1e-5&&std::abs(v.x-v.y)<=v.x*1e-4&&std::abs(v.x-v.z)<=v.x*1e-4;
}
void MathdotLocomotion3D::clear_gait_contacts(){
 for(auto &leg:legs){leg.contact=false;leg.locked=false;leg.releasing=false;leg.release_elapsed=0;leg.displayed=false;}
 unreachable_mask=0;
}
void MathdotLocomotion3D::reset_gait(){clear_gait_contacts();current_yaw=0;gait_moving=false;gait_stride={};gait_error="";}
void MathdotLocomotion3D::set_gait_enabled(bool p_enabled){
 if(p_enabled&&!gait_configured){gait_error="Configure gait first.";return;}
 gait_enabled=p_enabled;reset_gait();if(!p_enabled){matching_enabled=false;invalidate_motion_match();}if(!p_enabled){path_enabled=false;reset_path();}
}
bool MathdotLocomotion3D::configure_gait(const PackedStringArray &p_bones){
 Skeleton3D *sk=get_skeleton();
 if(!sk||channels.empty()||p_bones.size()!=8){gait_error="Require configured visual node and pelvis, spine, left thigh/shin/foot, right thigh/shin/foot.";return false;}
 std::array<int,8> indices;
 for(int i=0;i<8;++i){indices[i]=sk->find_bone(p_bones[i]);if(indices[i]<0||!sk->is_bone_enabled(indices[i])){gait_error="Invalid gait bone.";return false;}for(int j=0;j<i;++j)if(indices[i]==indices[j]){gait_error="Duplicate gait bone.";return false;}}
 if(sk->get_bone_parent(indices[1])!=indices[0]||sk->get_bone_parent(indices[2])!=indices[0]||sk->get_bone_parent(indices[3])!=indices[2]||sk->get_bone_parent(indices[4])!=indices[3]||sk->get_bone_parent(indices[5])!=indices[0]||sk->get_bone_parent(indices[6])!=indices[5]||sk->get_bone_parent(indices[7])!=indices[6]){
  gait_error="Require direct pelvis/spine and direct two-segment leg chains.";return false;
 }
 pelvis=indices[0];spine=indices[1];
 for(int i=0;i<2;++i){legs[i].hip=indices[2+3*i];legs[i].knee=indices[3+3*i];legs[i].foot=indices[4+3*i];}
 gait_configured=true;gait_enabled=true;reset_gait();reset_path();return true;
}
bool MathdotLocomotion3D::set_leg_poles(const Vector3 &p_left,const Vector3 &p_right){
 if(!p_left.is_finite()||!p_right.is_finite()||p_left.length()<1e-5||p_right.length()<1e-5){gait_error="Invalid leg pole.";return false;}
 legs[0].pole=p_left.normalized();legs[1].pole=p_right.normalized();gait_error="";return true;
}
bool MathdotLocomotion3D::set_gait_motion(const Vector3 &p_world_velocity,double p_nominal_speed,bool p_left_contact,bool p_right_contact){
 Skeleton3D *sk=get_skeleton();
 if(!sk||!gait_configured||!gait_enabled||!p_world_velocity.is_finite()||!std::isfinite(p_nominal_speed)||p_nominal_speed<0||p_nominal_speed>20||p_world_velocity.length()>50||std::abs(sk->get_global_transform().basis.determinant())<1e-8){
  gait_error="Gait disabled or invalid movement/skeleton transform.";return false;
 }
 Vector3 world=p_world_velocity;world.y=0;
 Vector3 local=sk->get_global_transform().basis.inverse().xform(world);local.y=0;
 if(local.length()>1e-6)motion_direction=local.normalized();
 gait_moving=world.length()>.015;gait_stride=md_loco::stride(world.length(),p_nominal_speed);
 legs[0].contact=p_left_contact;legs[1].contact=p_right_contact;
 gait_error="";return true;
}
Vector3 MathdotLocomotion3D::get_direction_weights() const{return gv(md_loco::direction_weights(cv(motion_direction)));}
int MathdotLocomotion3D::get_locked_mask() const{return (legs[0].locked?1:0)|(legs[1].locked?2:0);}
Vector3 MathdotLocomotion3D::get_lock_target(int p_side) const{return p_side>=0&&p_side<2?legs[p_side].lock_world:Vector3();}
bool MathdotLocomotion3D::solve_leg_pose(Skeleton3D *p_sk,Leg &p_leg,const Vector3 &p_target,const Quaternion &p_rotation,bool &r_feasible){
 Transform3D parent=p_sk->get_bone_global_pose(pelvis);
 Vector3 hip_scale=p_sk->get_bone_pose_scale(p_leg.hip),knee_scale=p_sk->get_bone_pose_scale(p_leg.knee);
 if(!uniform_positive(hip_scale)||!uniform_positive(knee_scale)||std::abs(parent.basis.determinant())<1e-8)return false;
 Vector3 hip=p_sk->get_bone_pose_position(p_leg.hip);
 Vector3 thigh=p_sk->get_bone_pose_position(p_leg.knee);
 Vector3 shin=p_sk->get_bone_pose_position(p_leg.foot);
 Quaternion old_hip=p_sk->get_bone_pose_rotation(p_leg.hip);
 Quaternion old_knee=p_sk->get_bone_pose_rotation(p_leg.knee);
 Vector3 current=hip+old_hip.xform(thigh*hip_scale.x);
 Vector3 target=parent.affine_inverse().xform(p_target);
 double l1=thigh.length()*hip_scale.x,l2=shin.length()*hip_scale.x*knee_scale.x;
 auto result=md_loco::solve_leg(cv(hip),cv(current),cv(target),cv(p_leg.pole),l1,l2);
 if(!result.valid)return false;
 Quaternion hip_new=(Quaternion((current-hip).normalized(),(gv(result.knee)-hip).normalized())*old_hip).normalized();
 // Desired lower segment is expressed in new thigh coordinates.
 Vector3 lower=hip_new.inverse().xform(gv(result.foot-result.knee));
 Quaternion knee_new=(Quaternion(old_knee.xform(shin).normalized(),lower.normalized())*old_knee).normalized();
 p_sk->set_bone_pose_rotation(p_leg.hip,hip_new);
 p_sk->set_bone_pose_rotation(p_leg.knee,knee_new);
 Quaternion knee_global=orthogonal_rotation(p_sk->get_bone_global_pose(p_leg.knee).basis);
 p_sk->set_bone_pose_rotation(p_leg.foot,(knee_global.inverse()*p_rotation).normalized());
 r_feasible=result.feasible;
 return true;
}
void MathdotLocomotion3D::process_gait(Skeleton3D *p_sk,double p_delta){
 if(pelvis<0||spine<0||pelvis>=p_sk->get_bone_count()||spine>=p_sk->get_bone_count()||p_sk->get_bone_parent(spine)!=pelvis){gait_error="Gait layout changed.";gait_enabled=false;clear_gait_contacts();return;}
 for(const auto &leg:legs)if(p_sk->get_bone_parent(leg.hip)!=pelvis||p_sk->get_bone_parent(leg.knee)!=leg.hip||p_sk->get_bone_parent(leg.foot)!=leg.knee||!p_sk->is_bone_enabled(leg.hip)||!p_sk->is_bone_enabled(leg.knee)||!p_sk->is_bone_enabled(leg.foot)){
  gait_error="Gait chain changed.";gait_enabled=false;clear_gait_contacts();return;
 }
 Transform3D world=p_sk->get_global_transform();
 if(!world.is_finite()||world.basis.determinant()<1e-8){gait_error="Unsupported singular or reflected skeleton transform.";return;}
 for(const auto &leg:legs)if(!uniform_positive(p_sk->get_bone_pose_scale(leg.hip))||!uniform_positive(p_sk->get_bone_pose_scale(leg.knee))){
  gait_error="Gait requires positive uniform thigh/shin pose scale.";return;
 }
 const Quaternion world_q=orthogonal_rotation(world.basis);
 // Stop cancellation was applied before inertialization so corrected history survives exit.
 // Game-owned actor yaw may snap (e.g. input turn). Preserve displayed heading
 // initially, then allow a bounded visual turn while the feet take steps.
 if(path_enabled){
  const Vector3 forward=world_q.xform(Vector3(0,0,-1));
  const double heading=std::atan2(forward.x,forward.z);
  const double delta=path_heading_sampled?std::remainder(heading-path_heading_previous,2*md_loco::PI):0;
  if(std::abs(delta)>.25)path_heading_offset=std::remainder(path_heading_offset-delta,2*md_loco::PI);
  else path_heading_offset-=std::clamp(path_heading_offset,-6*p_delta,6*p_delta);
  path_heading_sampled=true;path_heading_previous=heading;
  int root_parent=p_sk->get_bone_parent(pelvis);
  Quaternion root_parent_q=root_parent<0?Quaternion():orthogonal_rotation(p_sk->get_bone_global_pose(root_parent).basis);
  Quaternion correction(Vector3(0,1,0),path_heading_offset);
  p_sk->set_bone_pose_rotation(pelvis,(root_parent_q.inverse()*correction*root_parent_q*p_sk->get_bone_pose_rotation(pelvis)).normalized());
 }
 double wanted=gait_moving?md_loco::pelvis_yaw(cv(motion_direction)):0;
 current_yaw+= (wanted-current_yaw)*(1-std::exp(-10*p_delta));
 Quaternion yaw=Quaternion(Vector3(0,1,0),current_yaw);
 Transform3D pelvis_pose=p_sk->get_bone_global_pose(pelvis);
 Quaternion spine_q=orthogonal_rotation(p_sk->get_bone_global_pose(spine).basis);
 std::array<Vector3,2> planned;
 std::array<Quaternion,2> planned_q;
 for(int i=0;i<2;++i){
  Transform3D f=p_sk->get_bone_global_pose(legs[i].foot);
  Vector3 neutral=pelvis_pose.origin+p_sk->get_bone_global_rest(legs[i].foot).origin-p_sk->get_bone_global_rest(pelvis).origin;
  double longitudinal=neutral.z-f.origin.z;
  planned[i]=Vector3(f.origin.x,f.origin.y,neutral.z)+motion_direction*(longitudinal*gait_stride.length);
  planned_q[i]=(yaw*orthogonal_rotation(f.basis)).normalized();
 }
 int parent=p_sk->get_bone_parent(pelvis);
 Quaternion parent_q=parent<0?Quaternion():orthogonal_rotation(p_sk->get_bone_global_pose(parent).basis);
 Quaternion original=p_sk->get_bone_pose_rotation(pelvis);
 p_sk->set_bone_pose_rotation(pelvis,(parent_q.inverse()*yaw*parent_q*original).normalized());
 Quaternion after_pelvis=orthogonal_rotation(p_sk->get_bone_global_pose(pelvis).basis);
 p_sk->set_bone_pose_rotation(spine,(after_pelvis.inverse()*spine_q).normalized());
 bool stepping=path_enabled&&get_path_step_foot()>=0;
 int free_side=stepping?path_plan.free_side:-1;
 double step_progress=stepping?path_plan.progress():0;
 if(stepping&&path_seen_step!=path_plan.step_serial){
  auto &sleg=legs[free_side];
  Transform3D f=p_sk->get_bone_global_pose(sleg.foot);
  Vector3 neutral=pelvis_pose.origin+p_sk->get_bone_global_rest(sleg.foot).origin-p_sk->get_bone_global_rest(pelvis).origin;
  neutral.y=f.origin.y;
  path_start=sleg.locked?sleg.lock_world:(sleg.displayed?sleg.last_world:world.xform(f.origin));
  path_goal=world.xform(neutral);
  if(path_plan.mode==md_loco::PATH_START)path_goal+=gv(path_plan.step_direction)*std::min(.95,md_loco::planar(cv(path_intent)).len()*path_plan.duration+std::clamp(md_loco::planar(cv(path_intent)).len()*.22,.12,.36));
  if(path_plan.mode==md_loco::PATH_STOP)path_goal+=gv(md_loco::planar(path_plan.stop_target-cv(path_position)));
  path_goal.y=path_start.y;
  path_start_rotation=sleg.locked?sleg.lock_rotation:(sleg.displayed?sleg.last_rotation:(world_q*orthogonal_rotation(f.basis)).normalized());
  path_goal_rotation=(world_q*planned_q[free_side]).normalized();
  path_seen_step=path_plan.step_serial;path_swing_initialized=true;
 }
 if(!stepping)path_swing_initialized=false;
 // Preserve reachable support during a redirected start using a bounded cosmetic
 // pelvis translation. No target is moved, and large impossible requests remain
 // explicit. Apply in skeleton space, respecting the pelvis parent basis.
 Vector3 support_goal;
 if(path_enabled&&path_plan.mode==md_loco::PATH_START){
  auto &support=legs[1-free_side];
  if(support.locked||support.displayed){
   Transform3D pp=p_sk->get_bone_global_pose(pelvis);
   Vector3 target=world.affine_inverse().xform(support.locked?support.lock_world:support.last_world);
   Vector3 diff=pp.affine_inverse().xform(target)-p_sk->get_bone_pose_position(support.hip);
   double reach=p_sk->get_bone_pose_position(support.knee).length()*p_sk->get_bone_pose_scale(support.hip).x+p_sk->get_bone_pose_position(support.foot).length()*p_sk->get_bone_pose_scale(support.hip).x*p_sk->get_bone_pose_scale(support.knee).x;
   double d=diff.length();
   if(d>reach-.04&&d>1e-6)support_goal=pp.basis.xform(diff.normalized()*std::clamp(d-reach+.04,0.,.08)).limit_length(.08);
  }
 }
 path_support_offset=path_support_offset.move_toward(support_goal,1.6*p_delta);
 if(path_enabled&&path_support_offset.length_squared()>1e-12){
  int pp=p_sk->get_bone_parent(pelvis);
  Vector3 local_offset=pp<0?path_support_offset:p_sk->get_bone_global_pose(pp).basis.inverse().xform(path_support_offset);
  p_sk->set_bone_pose_position(pelvis,p_sk->get_bone_pose_position(pelvis)+local_offset);
 }
 unreachable_mask=0;
 for(int i=0;i<2;++i){
  auto &leg=legs[i];
  Vector3 target_world=world.xform(planned[i]);
  Quaternion desired=planned_q[i];
  bool contact=leg.contact;
  bool planned_swing=stepping&&i==free_side;
  if(stepping)contact=!planned_swing||step_progress>=1;
  if(planned_swing){
   double w=md_loco::smooth(step_progress);
   target_world=path_start.lerp(path_goal,w)+Vector3(0,std::sin(md_loco::PI*step_progress)*.12,0);
   desired=(world_q.inverse()*path_start_rotation.slerp(path_goal_rotation,w)).normalized();
   path_last=target_world;
   if(!contact){leg.locked=false;leg.releasing=false;}
  }
  if(contact&&!leg.locked){
   leg.locked=true;leg.releasing=false;
   leg.lock_world=stepping&&!planned_swing&&leg.displayed?leg.last_world:target_world;
   leg.lock_rotation=stepping&&!planned_swing&&leg.displayed?leg.last_rotation:(world_q*desired).normalized();
  }
  if(!contact&&leg.locked){
   leg.locked=false;leg.releasing=!planned_swing;leg.release_world=leg.lock_world;leg.release_elapsed=0;
  }
  if(leg.locked){target_world=leg.lock_world;desired=(world_q.inverse()*leg.lock_rotation).normalized();}
  else if(leg.releasing){
   leg.release_elapsed+=p_delta;
   double s=std::clamp(leg.release_elapsed/(path_enabled?.14:.08),0.0,1.0);double w=s*s*(3-2*s);
   target_world=leg.release_world.lerp(target_world,w);
   desired=(world_q.inverse()*leg.lock_rotation).slerp(desired,w).normalized();
   if(s>=1)leg.releasing=false;
  }
  bool feasible=false;
  if(!solve_leg_pose(p_sk,leg,world.affine_inverse().xform(target_world),desired,feasible)||(!feasible&&leg.locked))unreachable_mask|=1<<i;
  Transform3D displayed=p_sk->get_bone_global_pose(leg.foot);
  leg.last_world=world.xform(displayed.origin);leg.last_rotation=(world_q*orthogonal_rotation(displayed.basis)).normalized();leg.displayed=true;
  if(planned_swing)path_last=leg.last_world;
 }
 gait_error=unreachable_mask?"One or more legs could not reach their retained contact target.":String();
}


void MathdotLocomotion3D::set_path_enabled(bool p_enabled){
 if(p_enabled&&(!gait_configured||!gait_enabled)){path_error="Configure and enable gait before path planning.";return;}
 path_enabled=p_enabled;reset_path();
}
void MathdotLocomotion3D::reset_path(){
 invalidate_motion_match();
 double l=path_plan.phase_l,r=path_plan.phase_r,ll=path_plan.land_l,rr=path_plan.land_r;path_plan=md_loco::PathPlan{};path_plan.phase_l=l;path_plan.phase_r=r;path_plan.land_l=ll;path_plan.land_r=rr;
 path_seen_step=-1;path_swing_initialized=false;path_heading_sampled=false;path_heading_offset=0;path_support_offset=Vector3();stop_sample_set=false;path_error="";
}
bool MathdotLocomotion3D::set_path_phase_hints(double p_left_free,double p_right_free,double p_left_land,double p_right_land){
 if(!std::isfinite(p_left_free)||!std::isfinite(p_right_free)||p_left_free<0||p_left_free>=1||p_right_free<0||p_right_free>=1||!std::isfinite(p_left_land)||!std::isfinite(p_right_land)||p_left_land<0||p_left_land>=1||p_right_land<0||p_right_land>=1){path_error="Phase hints must be in [0,1).";return false;}
 path_plan.phase_l=p_left_free;path_plan.phase_r=p_right_free;path_plan.land_l=p_left_land;path_plan.land_r=p_right_land;return true;
}
bool MathdotLocomotion3D::set_path_motion(const Vector3 &p_game_position,const Vector3 &p_world_velocity,const Vector3 &p_world_intent,const Vector3 &p_world_facing,double p_delta,int p_available_clips,double p_braking){
 if(!path_enabled||!gait_enabled||!path_plan.update(cv(p_game_position),cv(p_world_velocity),cv(p_world_intent),cv(p_world_facing),p_delta,get_locked_mask(),p_available_clips,p_braking)){
  path_error="Path planner disabled or invalid motion/availability/braking/delta.";return false;
 }
 path_position=p_game_position;path_velocity=p_world_velocity;path_intent=p_world_intent;
 stop_sample_set=false;path_error="";return true;
}
bool MathdotLocomotion3D::set_stop_clip_sample(double p_progress,const Vector3 &p_authored_end_offset){
 if(!path_enabled||path_plan.mode!=md_loco::PATH_STOP||!std::isfinite(p_progress)||p_progress<0||p_progress>1||!p_authored_end_offset.is_finite()||p_authored_end_offset.length()>1.0){
  path_error="Only an active stop accepts clip progress and a bounded local end offset.";return false;
 }
 stop_sample_progress=p_progress;stop_end_offset=Vector3(p_authored_end_offset.x,0,p_authored_end_offset.z);stop_sample_set=true;return true;
}
String MathdotLocomotion3D::get_path_clip() const{
 static const char *names[]={"idle","walk","run","sprint","start_l","start_r","stop_l","stop_r","turn_l","turn_r"};return String(names[path_plan.clip]);
}
Vector3 MathdotLocomotion3D::get_predicted_stop() const{return gv(path_plan.stop_target);}
double MathdotLocomotion3D::get_stop_prediction_error() const{return path_plan.has_stop?md_loco::planar(cv(path_position)-path_plan.stop_target).len():0;}


MathdotLocomotion3D::~MathdotLocomotion3D(){
 // The worker owns immutable numeric data; only destruction may wait for a bounded in-flight job.
 if(match_task!=WorkerThreadPool::INVALID_TASK_ID&&WorkerThreadPool::get_singleton())WorkerThreadPool::get_singleton()->wait_for_task_completion(match_task);
}
void MathdotLocomotion3D::run_match(void *p_data){
 auto *w=static_cast<MatchWork*>(p_data);
 w->result=w->index->search(w->query,w->weights,w->required_contacts);
}
void MathdotLocomotion3D::invalidate_motion_match(){++match_epoch;match_samples=0;last_match_row=-1;last_match_switch=-1e10;}
void MathdotLocomotion3D::set_motion_table(const Ref<MathdotMotionMatchTable> &p_table){
 motion_table=p_table;matching_enabled=false;invalidate_motion_match();match_error="";
}
void MathdotLocomotion3D::set_motion_matching_enabled(bool p_enabled){
 if(p_enabled&&(motion_table.is_null()||!motion_table->get_index()||!gait_configured||!gait_enabled)){match_error="Configure a shared table and enable gait first.";return;}
 matching_enabled=p_enabled;invalidate_motion_match();match_error="";
}
bool MathdotLocomotion3D::can_match_clip(const String &p_clip,bool p_interruptible,bool p_finished) const{
 return p_interruptible&&(p_finished||motion_table.is_null()||!motion_table->is_protected_clip(p_clip));
}
void MathdotLocomotion3D::cache_motion_pose(Skeleton3D *p_sk,double p_delta){
 if(p_delta<=1e-6||pelvis<0||pelvis>=p_sk->get_bone_count()||legs[0].foot<0||legs[1].foot<0||legs[0].foot>=p_sk->get_bone_count()||legs[1].foot>=p_sk->get_bone_count())return;
 Vector3 hip=p_sk->get_bone_global_pose(pelvis).origin;
 std::array<Vector3,3> positions={hip-p_sk->get_bone_global_rest(pelvis).origin,p_sk->get_bone_global_pose(legs[0].foot).origin-hip,p_sk->get_bone_global_pose(legs[1].foot).origin-hip};
 for(int i=0;i<3;++i){
  if(!positions[i].is_finite()){match_samples=0;return;}
  for(int d=0;d<3;++d){
   int j=i*3+d;double x=positions[i][d];
   match_pose[9+j]=match_samples?(x-match_pose[j])/p_delta:0;
   match_pose[j]=x;
  }
 }
 match_samples=std::min(2,match_samples+1);
}
PackedFloat32Array MathdotLocomotion3D::build_motion_query(const Vector3 &p_actual_velocity,const PackedVector3Array &p_future_world_offsets) const{
 PackedFloat32Array empty;
 Skeleton3D *sk=get_skeleton();
 if(!matching_enabled||match_samples<2||!sk||!p_actual_velocity.is_finite()||p_future_world_offsets.size()!=3||std::abs(sk->get_global_transform().basis.determinant())<1e-8)return empty;
 auto f=match_pose;
 Basis inverse=sk->get_global_transform().basis.inverse();
 Vector3 root_rate=inverse.xform(p_actual_velocity);
 f[9]+=root_rate.x;f[10]+=root_rate.y;f[11]+=root_rate.z;
 for(int i=0;i<3;++i){
  if(!p_future_world_offsets[i].is_finite())return empty;
  Vector3 v=inverse.xform(p_future_world_offsets[i]);f[18+2*i]=v.x;f[19+2*i]=v.z;
 }
 PackedFloat32Array out;out.resize(md_motion::DIM);
 for(int j=0;j<md_motion::DIM;++j){if(!std::isfinite(f[j])||std::abs(f[j])>1e4)return empty;out.set(j,float(f[j]));}
 return out;
}
bool MathdotLocomotion3D::request_motion_match(const PackedFloat32Array &p_query,const Vector3 &p_weights,const String &p_current_clip,double p_now,int64_t p_generation,bool p_interruptible,bool p_clip_finished,double p_max_cost,int p_required_contacts){
 if(!matching_enabled||!gait_enabled||motion_table.is_null()||!motion_table->get_index()||(path_enabled&&path_plan.mode!=md_loco::PATH_CRUISE)){match_error="Motion matching disabled or fallback path action active.";return false;}
 if(!can_match_clip(p_current_clip,p_interruptible,p_clip_finished)){++match_epoch;match_error="Current clip is protected until completion.";return false;}
 if(is_motion_match_pending()){match_error="Previous worker request pending; poll first.";return false;}
 if(p_query.size()!=md_motion::DIM||!p_weights.is_finite()||!std::isfinite(p_now)||p_now<0||!std::isfinite(p_max_cost)||p_max_cost<0||p_max_cost>1e12||p_required_contacts< -1||p_required_contacts>3){match_error="Invalid query/time/maximum cost.";return false;}
 md_motion::Feature q;for(int d=0;d<md_motion::DIM;++d){double x=p_query[d];if(!std::isfinite(x)||std::abs(x)>1e4){match_error="Invalid feature.";return false;}q[d]=x;}
 md_motion::GroupWeights weights={double(p_weights.x),double(p_weights.y),double(p_weights.z)};
 if(!md_motion::Index::valid_weights(weights)){match_error="Weights must lie in [0,100].";return false;}
 WorkerThreadPool *pool=WorkerThreadPool::get_singleton();if(!pool){match_error="Worker pool unavailable.";return false;}
 match_work.index=motion_table->get_index();match_work.query=q;match_work.weights=weights;match_work.required_contacts=p_required_contacts;
 request_epoch=match_epoch;request_generation=p_generation;request_clip=p_current_clip;request_now=p_now;request_max_cost=p_max_cost;
 request_path_revision=path_plan.revision;match_path_enabled=path_enabled;
 match_task=pool->add_native_task(&MathdotLocomotion3D::run_match,&match_work,false,"Mathdot motion matching");
 if(!is_motion_match_pending()){match_work.index.reset();match_error="Worker request failed.";return false;}
 match_error="";return true;
}
Dictionary MathdotLocomotion3D::poll_motion_match(double p_now,int64_t p_generation,const String &p_current_clip,double p_current_clip_time,bool p_interruptible,bool p_clip_finished){
 Dictionary result;
 result["status"]="idle";
 if(!is_motion_match_pending())return result;
 WorkerThreadPool *pool=WorkerThreadPool::get_singleton();
 if(!pool||!pool->is_task_completed(match_task)){result["status"]="pending";return result;}
 pool->wait_for_task_completion(match_task);match_task=WorkerThreadPool::INVALID_TASK_ID;
 md_motion::Result found=match_work.result;match_work.index.reset();
 result["nodes"]=found.nodes;result["rows"]=found.rows;
 if(!matching_enabled||!gait_enabled||motion_table.is_null()||request_epoch!=match_epoch||request_generation!=p_generation||request_clip!=p_current_clip||(match_work.required_contacts>=0&&get_locked_mask()!=match_work.required_contacts)||!std::isfinite(p_now)||p_now<request_now||p_now-request_now>.25||!std::isfinite(p_current_clip_time)||p_current_clip_time<0||match_path_enabled!=path_enabled||(path_enabled&&(path_plan.mode!=md_loco::PATH_CRUISE||path_plan.revision!=request_path_revision))){
  result["status"]="stale";match_error="Search result out of date.";return result;
 }
 if(!can_match_clip(p_current_clip,p_interruptible,p_clip_finished)){result["status"]="protected";match_error="Clip became protected.";return result;}
 result["age"]=p_now-request_now;
 if(found.row<0){result["status"]="no_match";match_error="No eligible row.";return result;}
 result["row"]=found.row;result["cost"]=found.cost;
 if(found.cost>request_max_cost){result["status"]="infeasible";match_error="Best row exceeds configured cost threshold.";return result;}
 String selected=motion_table->get_clip(found.row);double target_time=motion_table->get_time(found.row),duration=motion_table->get_duration(found.row);
 result["clip"]=selected;result["time"]=target_time;
 double delta=std::abs(target_time-p_current_clip_time);
 if((motion_table->get_flags(found.row)&4)&&duration>0){delta=std::fmod(delta,duration);delta=std::min(delta,duration-delta);}
 if(selected==p_current_clip&&(delta<=.08||last_match_row==found.row)){result["status"]="continue";match_error="";return result;}
 if(p_now-last_match_switch<.12){result["status"]="cooldown";match_error="";return result;}
 last_match_switch=p_now;last_match_row=found.row;
 result["status"]="switch";match_error="";return result;
}


bool MathdotLocomotion3D::can_keep_motion_contacts(const Vector3 &p_world_velocity,const PackedFloat32Array &p_remaining_seconds,double p_margin) const{
 Skeleton3D *sk=get_skeleton();
 if(!gait_enabled||!gait_configured||!sk||p_remaining_seconds.size()!=2||!p_world_velocity.is_finite()||!std::isfinite(p_margin)||p_margin<0||p_margin>.15)return false;
 Transform3D parent=sk->get_global_transform()*sk->get_bone_global_pose(pelvis);
 if(std::abs(parent.basis.determinant())<1e-8)return false;
 Transform3D inverse=parent.affine_inverse();
 for(int i=0;i<2;++i){
  const Leg &leg=legs[i];if(!leg.locked)continue;
  double t=p_remaining_seconds[i];if(!std::isfinite(t)||t<0||t>2)return false;
  Vector3 hs=sk->get_bone_pose_scale(leg.hip),ks=sk->get_bone_pose_scale(leg.knee);
  if(!uniform_positive(hs)||!uniform_positive(ks))return false;
  double limit=sk->get_bone_pose_position(leg.knee).length()*hs.x+sk->get_bone_pose_position(leg.foot).length()*hs.x*ks.x-p_margin;
  Vector3 origin=sk->get_bone_pose_position(leg.hip);
  Vector3 a=inverse.xform(leg.lock_world)-origin,b=inverse.xform(leg.lock_world-p_world_velocity*t)-origin;
  if(std::max(a.length(),b.length())>limit)return false;
 }
 return true;
}

