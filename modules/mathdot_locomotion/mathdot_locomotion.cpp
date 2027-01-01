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
}
bool MathdotLocomotion3D::fail(const String &p_message){last_error=p_message;return false;}
void MathdotLocomotion3D::invalidate(){channels.clear();incoming.clear();outgoing.clear();}
void MathdotLocomotion3D::_skeleton_changed(Skeleton3D *,Skeleton3D *){invalidate();}
void MathdotLocomotion3D::_set_active(bool p_active){if(!p_active)reset_history();}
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
void MathdotLocomotion3D::reset_history(){for(auto &ch:channels)ch.state.reset();}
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
 if(!std::isfinite(p_delta)||p_delta<0||p_delta>.25){reset_history();fail("Delta invalid or above .25s; history reset.");return;}
 // Zero delta often occurs during editor/property updates. Do not consume transitions or history.
 for(size_t i=0;i<channels.size();++i){
  auto &ch=channels[i];
  if(ch.bone>=sk->get_bone_count()||sk->get_bone_parent(ch.bone)!=ch.parent||!sk->is_bone_enabled(ch.bone)){
   invalidate();fail("Bone layout or enabled state changed; configure again.");return;
  }
  Vector3 s=sk->get_bone_pose_scale(ch.bone);
  if(!s.is_finite()||s.x<1e-6||s.y<1e-6||s.z<1e-6){reset_history();fail("Unsupported nonpositive/tiny pose scale.");return;}
  Pose p{cv(sk->get_bone_pose_position(ch.bone)),{std::log(s.x),std::log(s.y),std::log(s.z)},cq(sk->get_bone_pose_rotation(ch.bone))};
  if(!md_loco::valid(p)){reset_history();fail("Invalid or extreme incoming pose.");return;}
  incoming[i]=p;
 }
 bool write=false;
 for(size_t i=0;i<channels.size();++i){
  auto &st=channels[i].state;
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
 last_error="";
}

