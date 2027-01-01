// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/skeleton_modifier_3d.h"
#include "inertial_core.h"
#include "gait_core.h"
#include <array>
#include <vector>

class MathdotLocomotion3D : public SkeletonModifier3D {
 GDCLASS(MathdotLocomotion3D, SkeletonModifier3D);
 struct Channel { int bone=-1,parent=-1; md_loco::State state; };
 std::vector<Channel> channels;
 std::vector<md_loco::Pose> incoming, outgoing;
 uint64_t layout_version=0;
 String last_error;
 struct Leg {
  int hip=-1,knee=-1,foot=-1;
  bool contact=false, locked=false, releasing=false;
  Vector3 lock_world,release_world,pole=Vector3(0,0,-1);
  Quaternion lock_rotation;
  double release_elapsed=0;
 };
 std::array<Leg,2> legs;
 int pelvis=-1,spine=-1,unreachable_mask=0;
 bool gait_enabled=false,gait_configured=false;
 Vector3 motion_direction=Vector3(0,0,-1);
 md_loco::Stride gait_stride;
 double current_yaw=0;
 String gait_error;
 void process_gait(Skeleton3D *p_sk,double p_delta);
 bool solve_leg_pose(Skeleton3D *p_sk,Leg &p_leg,const Vector3 &p_target,const Quaternion &p_rotation,bool &r_feasible);
 void clear_gait_contacts();
 bool fail(const String &p_message);
 void invalidate();
protected:
 static void _bind_methods();
 void _skeleton_changed(Skeleton3D *p_old, Skeleton3D *p_new) override;
 void _set_active(bool p_active) override;
 void _process_modification(double p_delta) override;
public:
 bool configure(const PackedStringArray &p_bones);
 bool begin_transition(double p_seconds=0.22);
 void reset_history();
 String get_last_error() const {return last_error;}
 bool is_configured() const{return !channels.empty();}
 bool is_transitioning() const;
 int get_channel_count() const{return int(channels.size());}
 bool configure_gait(const PackedStringArray &p_bones);
 bool set_gait_motion(const Vector3 &p_world_velocity,double p_nominal_speed,bool p_left_contact,bool p_right_contact);
 bool set_leg_poles(const Vector3 &p_left,const Vector3 &p_right);
 void set_gait_enabled(bool p_enabled);
 bool is_gait_enabled() const{return gait_enabled;}
 void reset_gait();
 double get_stride_scale() const{return gait_stride.length;}
 double get_playback_rate() const{return gait_stride.rate;}
 bool get_gait_speed_limited() const{return gait_stride.limited;}
 Vector3 get_direction_weights() const;
 double get_pelvis_yaw() const{return current_yaw;}
 int get_locked_mask() const;
 int get_unreachable_mask() const{return unreachable_mask;}
 Vector3 get_lock_target(int p_side) const;
 String get_gait_error() const{return gait_error;}
 bool has_process() const override{return !channels.empty();}
};

