// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/skeleton_modifier_3d.h"
#include "scene/3d/mesh_instance_3d.h"
#include "face_core.h"
#include <vector>
class MathdotLivingFace3D:public SkeletonModifier3D{
 GDCLASS(MathdotLivingFace3D,SkeletonModifier3D);
 struct Map{ObjectID object;ObjectID resource;std::array<int,md_face::COUNT> idx;std::array<float,md_face::COUNT> original;};
 std::vector<Map> meshes;
 std::vector<md_face::Cue> cues;
 md_face::Driver driver;
 md_face::Audio audio{};
 double speech_time=0,emotion_strength=0,yaw=0,pitch=0;
 int emotion_id=0,seed=1,mode=0;
 bool simple=false,forward_positive=false;
 String last_error;
 PackedStringArray fallback_names;
 int jaw=-1,eye_l=-1,eye_r=-1,head=-1;
 Vector3 jaw_axis=Vector3(1,0,0);
 uint64_t layout=0;
 protected:
 static void _bind_methods();
 void _process_modification(double p_delta) override;
 void _set_active(bool p_active) override;
 void restore_values();
 void _notification(int p_what);
 public:
 MathdotLivingFace3D(){driver.reset(1);}
 bool has_process() const override {return true;}
 bool bind_meshes(const TypedArray<NodePath>& paths,const Dictionary &mapping);
 bool configure_bones(const PackedStringArray& names,const Vector3& axis);
 bool set_cues(const Array& rows);
 void clear_cues(){cues.clear();mode=0;}
 bool set_speech_time(double t);
 bool feed_pcm(const PackedFloat32Array& pcm);
 bool set_audio_features(double energy,double texture);
 bool set_emotion(int id,double strength);
 bool set_gaze_angles(double y,double p);
 void set_seed(int s){seed=s;driver.reset(uint32_t(s));}
 int get_seed()const{return seed;}
 void set_simple(bool s){if(simple!=s){restore_values();simple=s;}}
 bool is_simple()const{return simple;}
 void set_forward_positive(bool s){forward_positive=s;}
 bool is_forward_positive()const{return forward_positive;}
 PackedFloat32Array get_coefficients()const;
 static PackedStringArray coefficient_names();
 String get_last_error()const{return last_error;}
 double get_breath()const{return driver.breathe;}
 Vector2 get_head_angles()const{return Vector2(driver.head_x,driver.head_y+driver.stress_nod);}
 void restore_meshes();
};
