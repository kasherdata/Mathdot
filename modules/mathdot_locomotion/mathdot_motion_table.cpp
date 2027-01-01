// SPDX-License-Identifier: MIT
#include "mathdot_motion_table.h"
#include "core/object/class_db.h"
void MathdotMotionMatchTable::_bind_methods(){
 ClassDB::bind_method(D_METHOD("configure","features","scales","clips","times","durations","flags"),&MathdotMotionMatchTable::configure);
 ClassDB::bind_method(D_METHOD("get_row_count"),&MathdotMotionMatchTable::get_row_count);
 ClassDB::bind_method(D_METHOD("get_eligible_count"),&MathdotMotionMatchTable::get_eligible_count);
 ClassDB::bind_method(D_METHOD("get_clip","row"),&MathdotMotionMatchTable::get_clip);
 ClassDB::bind_method(D_METHOD("get_time","row"),&MathdotMotionMatchTable::get_time);
 ClassDB::bind_method(D_METHOD("get_duration","row"),&MathdotMotionMatchTable::get_duration);
 ClassDB::bind_method(D_METHOD("get_flags","row"),&MathdotMotionMatchTable::get_flags);
 ClassDB::bind_method(D_METHOD("is_protected_clip","clip"),&MathdotMotionMatchTable::is_protected_clip);
 ClassDB::bind_method(D_METHOD("get_last_error"),&MathdotMotionMatchTable::get_last_error);
}
bool MathdotMotionMatchTable::configure(const PackedFloat32Array &p_features,const PackedFloat32Array &p_scales,const PackedStringArray &p_clips,const PackedFloat32Array &p_times,const PackedFloat32Array &p_durations,const PackedByteArray &p_flags){
 int count=p_clips.size();
 if(index||count<1||count>md_motion::MAX_ROWS||p_features.size()!=count*md_motion::DIM||p_scales.size()!=md_motion::DIM||p_times.size()!=count||p_durations.size()!=count||p_flags.size()!=count){
  last_error="Table is immutable after configuration; require 1–32768 aligned rows and 24 features.";return false;
 }
 std::vector<md_motion::Feature> raw(count);
 std::vector<uint8_t> f(count);
 std::vector<String> protected_names;
 md_motion::Feature scale;
 for(int d=0;d<md_motion::DIM;++d)scale[d]=p_scales[d];
 for(int i=0;i<count;++i){
  if(p_clips[i].is_empty()||!std::isfinite(p_times[i])||!std::isfinite(p_durations[i])||p_durations[i]<=0||p_times[i]<0||p_times[i]>p_durations[i]+1e-5||p_flags[i]>63){
   last_error="Invalid row metadata.";return false;
  }
  for(int d=0;d<md_motion::DIM;++d)raw[i][d]=p_features[i*md_motion::DIM+d];
  f[i]=p_flags[i];
  if((f[i]&2)&&std::find(protected_names.begin(),protected_names.end(),p_clips[i])==protected_names.end())protected_names.push_back(p_clips[i]);
 }
 auto next=std::make_shared<md_motion::Index>();
 if(!next->build(raw,scale,f)){last_error="Malformed feature table or normalization.";return false;}
 index=next;clips=p_clips;times=p_times;durations=p_durations;flags=p_flags;protected_clips.swap(protected_names);last_error="";return true;
}
bool MathdotMotionMatchTable::is_protected_clip(const String &p_clip)const{return std::find(protected_clips.begin(),protected_clips.end(),p_clip)!=protected_clips.end();}

