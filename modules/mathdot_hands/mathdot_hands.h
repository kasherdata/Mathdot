// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/skeleton_modifier_3d.h"
#include "core/variant/dictionary.h"
#include "core/object/ref_counted.h"
#include <array>
class MathdotHandGeometry: public RefCounted {
 GDCLASS(MathdotHandGeometry,RefCounted);
protected: static void _bind_methods();
public:
 Dictionary fit_finger(const PackedVector3Array &triangles,Vector3 base,Vector3 forward,Vector3 curl,Vector3 lengths,double radius=0.0045,Vector3 limits=Vector3(1.48,1.83,1.31))const;
 Dictionary seat_point(const PackedVector3Array &triangles,Vector3 world_probe,double search_radius=0.25)const;
};
class MathdotHands3D: public SkeletonModifier3D {
 GDCLASS(MathdotHands3D,SkeletonModifier3D);
 struct Digit {std::array<int,3> bone{{-1,-1,-1}};std::array<Vector3,3> axis;Vector3 angle;bool configured=false;};
 struct Arm{std::array<int,3> bone{{-1,-1,-1}};Vector3 pole;Transform3D target;bool configured=false,requested=false;std::array<Digit,5> digits;};
 std::array<Arm,2> arms;double pose_blend=1;String last_error;int unreachable_mask=0;NodePath left_target,right_target;uint64_t version=0;
 bool fail(String s){last_error=s;return false;}
protected:
 static void _bind_methods();void _process_modification(double p_delta) override;void _skeleton_changed(Skeleton3D*,Skeleton3D*) override;void _set_active(bool p_active) override;
public:
 bool configure_arm(int side,const PackedStringArray&bones,Vector3 pole);
 bool configure_digit(int side,int finger,const PackedStringArray&bones,const PackedVector3Array&axes,Vector3 angles);
 bool set_grip_target(int side,Transform3D target);void clear_grip(int side);
 void set_pose_blend(double value);double get_pose_blend()const{return pose_blend;}
 void set_left_target(NodePath p){left_target=p;}NodePath get_left_target()const{return left_target;}
 void set_right_target(NodePath p){right_target=p;}NodePath get_right_target()const{return right_target;}
 String get_last_error()const{return last_error;}int get_unreachable_mask()const{return unreachable_mask;}
};
