// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/skeleton_modifier_3d.h"
#include "inertial_core.h"
#include <vector>

class MathdotLocomotion3D : public SkeletonModifier3D {
 GDCLASS(MathdotLocomotion3D, SkeletonModifier3D);
 struct Channel { int bone=-1,parent=-1; md_loco::State state; };
 std::vector<Channel> channels;
 std::vector<md_loco::Pose> incoming, outgoing;
 uint64_t layout_version=0;
 String last_error;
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
 bool has_process() const override{return !channels.empty();}
};

