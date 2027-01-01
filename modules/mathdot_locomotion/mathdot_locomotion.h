// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/skeleton_modifier_3d.h"
#include "inertial_core.h"
#include "gait_core.h"
#include "path_core.h"
#include "mathdot_motion_table.h"
#include "core/object/worker_thread_pool.h"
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
  bool contact=false, locked=false, releasing=false, displayed=false;
  Vector3 last_world; Quaternion last_rotation;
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
 bool gait_moving=false, path_heading_sampled=false;
 double path_heading_previous=0,path_heading_offset=0;
 Vector3 path_support_offset;
 String gait_error;
 md_loco::PathPlan path_plan;
 bool path_enabled=false;
 int path_seen_step=-1;
 Vector3 path_start, path_goal, path_last, path_position, path_velocity, path_intent, stop_end_offset;
 Quaternion path_start_rotation, path_goal_rotation;
 bool path_swing_initialized=false, stop_sample_set=false;
 double stop_sample_progress=0;
 String path_error;
 Ref<MathdotMotionMatchTable> motion_table;
 struct MatchWork {std::shared_ptr<const md_motion::Index> index;md_motion::Feature query{};md_motion::GroupWeights weights{};int required_contacts=-1;md_motion::Result result;} match_work;
 WorkerThreadPool::TaskID match_task=WorkerThreadPool::INVALID_TASK_ID;
 bool matching_enabled=false, match_path_enabled=false;
 uint64_t match_epoch=0, request_epoch=0;
 int64_t request_generation=0;
 int request_path_revision=0,last_match_row=-1,match_samples=0;
 double request_now=0,request_max_cost=64,last_match_switch=-1e10;
 String request_clip,match_error;
 md_motion::Feature match_pose{};
 static void run_match(void *p_data);
 void cache_motion_pose(Skeleton3D *p_sk,double p_delta);
 bool can_match_clip(const String &p_clip,bool p_interruptible,bool p_finished) const;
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
 void set_path_enabled(bool p_enabled);
 bool is_path_enabled() const{return path_enabled;}
 void reset_path();
 bool set_path_phase_hints(double p_left_free,double p_right_free,double p_left_land=0,double p_right_land=.5);
 bool set_path_motion(const Vector3 &p_game_position,const Vector3 &p_world_velocity,const Vector3 &p_world_intent,const Vector3 &p_world_facing,double p_delta,int p_available_clips=0,double p_braking=8.0);
 bool set_stop_clip_sample(double p_progress,const Vector3 &p_authored_end_offset);
 String get_path_clip() const;
 int get_path_revision() const{return path_plan.revision;}
 int get_path_mode() const{return path_plan.mode;}
 double get_path_phase() const{return path_plan.phase;}
 bool is_special_path_clip() const{return path_plan.special;}
 int get_path_step_foot() const{return path_plan.mode==md_loco::PATH_START||path_plan.mode==md_loco::PATH_TURN||path_plan.mode==md_loco::PATH_STOP?path_plan.free_side:-1;}
 int get_path_step_serial() const{return path_plan.step_serial;}
 double get_path_step_progress() const{return path_plan.progress();}
 double get_path_step_duration() const{return path_plan.duration;}
 Vector3 get_path_step_target() const{return path_goal;}
 Vector3 get_predicted_stop() const;
 double get_stop_duration() const{return path_plan.stop_duration;}
 double get_stop_progress() const{return path_plan.stop_progress();}
 double get_stop_prediction_error() const;
 String get_path_error() const{return path_error;}
 ~MathdotLocomotion3D();
 void set_motion_table(const Ref<MathdotMotionMatchTable> &p_table);
 void set_motion_matching_enabled(bool p_enabled);
 bool is_motion_matching_enabled() const{return matching_enabled;}
 bool is_motion_match_pending() const{return match_task!=WorkerThreadPool::INVALID_TASK_ID;}
 void invalidate_motion_match();
 PackedFloat32Array build_motion_query(const Vector3 &p_actual_velocity,const PackedVector3Array &p_future_world_offsets) const;
 bool can_keep_motion_contacts(const Vector3 &p_world_velocity,const PackedFloat32Array &p_remaining_seconds,double p_margin=.03) const;
 bool request_motion_match(const PackedFloat32Array &p_query,const Vector3 &p_weights,const String &p_current_clip,double p_now,int64_t p_generation,bool p_interruptible=true,bool p_clip_finished=false,double p_max_cost=64,int p_required_contacts=-1);
 Dictionary poll_motion_match(double p_now,int64_t p_generation,const String &p_current_clip,double p_current_clip_time,bool p_interruptible=true,bool p_clip_finished=false);
 String get_motion_match_error() const{return match_error;}
 bool has_process() const override{return !channels.empty();}
};

