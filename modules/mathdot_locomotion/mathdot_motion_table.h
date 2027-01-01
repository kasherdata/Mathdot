// SPDX-License-Identifier: MIT
#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/variant.h"
#include "motion_core.h"
#include <memory>

class MathdotMotionMatchTable : public RefCounted {
 GDCLASS(MathdotMotionMatchTable, RefCounted);
 std::shared_ptr<const md_motion::Index> index;
 PackedStringArray clips;
 PackedFloat32Array times,durations;
 PackedByteArray flags;
 std::vector<String> protected_clips;
 String last_error;
protected:
 static void _bind_methods();
public:
 bool configure(const PackedFloat32Array &p_features,const PackedFloat32Array &p_scales,const PackedStringArray &p_clips,const PackedFloat32Array &p_times,const PackedFloat32Array &p_durations,const PackedByteArray &p_flags);
 int get_row_count() const{return clips.size();}
 int get_eligible_count() const{return index?int(index->eligible_count()):0;}
 String get_clip(int p_row)const{return p_row>=0&&p_row<clips.size()?clips[p_row]:String();}
 double get_time(int p_row)const{return p_row>=0&&p_row<times.size()?times[p_row]:0;}
 double get_duration(int p_row)const{return p_row>=0&&p_row<durations.size()?durations[p_row]:0;}
 int get_flags(int p_row)const{return p_row>=0&&p_row<flags.size()?flags[p_row]:0;}
 bool is_protected_clip(const String &p_clip)const;
 String get_last_error()const{return last_error;}
 std::shared_ptr<const md_motion::Index> get_index()const{return index;}
};

