// SPDX-License-Identifier: MIT
#include "mathdot_living_face.h"
#include "scene/3d/skeleton_3d.h"
#include "core/object/class_db.h"
#include "core/object/object.h"
#include <set>
void MathdotLivingFace3D::_bind_methods(){
 ClassDB::bind_method(D_METHOD("bind_meshes","paths","mapping"),&MathdotLivingFace3D::bind_meshes,DEFVAL(Dictionary()));
 ClassDB::bind_method(D_METHOD("configure_bones","names","jaw_axis"),&MathdotLivingFace3D::configure_bones,DEFVAL(Vector3(1,0,0)));
 ClassDB::bind_method(D_METHOD("set_cues","rows"),&MathdotLivingFace3D::set_cues);
 ClassDB::bind_method(D_METHOD("clear_cues"),&MathdotLivingFace3D::clear_cues);
 ClassDB::bind_method(D_METHOD("set_speech_time","seconds"),&MathdotLivingFace3D::set_speech_time);
 ClassDB::bind_method(D_METHOD("feed_pcm","samples"),&MathdotLivingFace3D::feed_pcm);
 ClassDB::bind_method(D_METHOD("set_audio_features","energy","texture"),&MathdotLivingFace3D::set_audio_features);
 ClassDB::bind_method(D_METHOD("set_emotion","id","strength"),&MathdotLivingFace3D::set_emotion);
 ClassDB::bind_method(D_METHOD("set_gaze_angles","yaw","pitch"),&MathdotLivingFace3D::set_gaze_angles);
 ClassDB::bind_method(D_METHOD("set_seed","value"),&MathdotLivingFace3D::set_seed);
 ClassDB::bind_method(D_METHOD("get_seed"),&MathdotLivingFace3D::get_seed);
 ClassDB::bind_method(D_METHOD("set_simple","value"),&MathdotLivingFace3D::set_simple);
 ClassDB::bind_method(D_METHOD("is_simple"),&MathdotLivingFace3D::is_simple);
 ClassDB::bind_method(D_METHOD("set_forward_positive","value"),&MathdotLivingFace3D::set_forward_positive);
 ClassDB::bind_method(D_METHOD("is_forward_positive"),&MathdotLivingFace3D::is_forward_positive);
 ClassDB::bind_method(D_METHOD("get_coefficients"),&MathdotLivingFace3D::get_coefficients);
 ClassDB::bind_static_method("MathdotLivingFace3D",D_METHOD("coefficient_names"),&MathdotLivingFace3D::coefficient_names);
 ClassDB::bind_method(D_METHOD("get_last_error"),&MathdotLivingFace3D::get_last_error);
 ClassDB::bind_method(D_METHOD("get_breath"),&MathdotLivingFace3D::get_breath);
 ClassDB::bind_method(D_METHOD("get_head_angles"),&MathdotLivingFace3D::get_head_angles);
 ClassDB::bind_method(D_METHOD("restore_meshes"),&MathdotLivingFace3D::restore_meshes);
 ADD_PROPERTY(PropertyInfo(Variant::INT,"seed"),"set_seed","get_seed");
 ADD_PROPERTY(PropertyInfo(Variant::BOOL,"simple"),"set_simple","is_simple");
 ADD_PROPERTY(PropertyInfo(Variant::BOOL,"forward_positive"),"set_forward_positive","is_forward_positive");
}
PackedStringArray MathdotLivingFace3D::coefficient_names(){PackedStringArray a;for(auto n:md_face::names)a.push_back(n);return a;}
PackedFloat32Array MathdotLivingFace3D::get_coefficients()const{PackedFloat32Array a;a.resize(md_face::COUNT);for(int i=0;i<md_face::COUNT;i++)a.set(i,float(driver.out[i]));return a;}
bool MathdotLivingFace3D::bind_meshes(const TypedArray<NodePath>& paths,const Dictionary &mapping){
 if(paths.size()>16){last_error="At most 16 meshes.";return false;}
 std::vector<Map> next;std::set<uint64_t> used;
 for(int p=0;p<paths.size();p++){
  MeshInstance3D *m=Object::cast_to<MeshInstance3D>(get_node_or_null(paths[p]));
  if(!m||!used.insert(uint64_t(m->get_instance_id())).second){last_error="Invalid or duplicate mesh path.";return false;}
  Map map;map.object=m->get_instance_id();map.idx.fill(-1);map.original.fill(0);std::set<int> indices;
  Ref<Mesh> mesh=m->get_mesh();
  if(mesh.is_null()){last_error="Mesh absent.";return false;}
  map.resource=mesh->get_instance_id();
  for(int i=0;i<md_face::COUNT;i++){
   String key=md_face::names[i];String dest=mapping.get(key,key);
   if(dest.is_empty())continue;
   int idx=m->find_blend_shape_by_name(dest);
   if(idx>=0){if(!indices.insert(idx).second){last_error="Mapping collision.";return false;}map.idx[i]=idx;map.original[i]=m->get_blend_shape_value(idx);}
  }
  next.push_back(map);
 }
 restore_meshes();meshes=std::move(next);
 // Restore first, then capture actual original values on rebind.
 for(auto &r:meshes){auto*m=Object::cast_to<MeshInstance3D>(ObjectDB::get_instance(r.object));for(int i=0;i<md_face::COUNT;i++)if(r.idx[i]>=0)r.original[i]=m->get_blend_shape_value(r.idx[i]);}
 last_error="";return true;
}
void MathdotLivingFace3D::restore_values(){for(auto&r:meshes){auto*m=Object::cast_to<MeshInstance3D>(ObjectDB::get_instance(r.object));if(!m||m->get_mesh().is_null()||m->get_mesh()->get_instance_id()!=r.resource)continue;for(int i=0;i<md_face::COUNT;i++)if(r.idx[i]>=0&&r.idx[i]<m->get_blend_shape_count())m->set_blend_shape_value(r.idx[i],r.original[i]);}}
void MathdotLivingFace3D::restore_meshes(){restore_values();meshes.clear();}
void MathdotLivingFace3D::_set_active(bool p_active){if(!p_active)restore_values();}
void MathdotLivingFace3D::_notification(int p_what){if(p_what==NOTIFICATION_EXIT_TREE)restore_meshes();}
bool MathdotLivingFace3D::configure_bones(const PackedStringArray& names,const Vector3& axis){auto *s=get_skeleton();if(!s||names.size()!=4||!axis.is_finite()||axis.length_squared()<.001){last_error="Expected jaw, left eye, right eye, head names (empty allowed) and jaw axis.";return false;}int a[4];std::set<int> used;for(int i=0;i<4;i++){a[i]=names[i].is_empty()?-1:s->find_bone(names[i]);if((a[i]<0&&!names[i].is_empty())||(a[i]>=0&&!used.insert(a[i]).second)){last_error="Invalid or duplicate bone.";return false;}}jaw=a[0];eye_l=a[1];eye_r=a[2];head=a[3];jaw_axis=axis.normalized();layout=s->get_version();last_error="";return true;}
bool MathdotLivingFace3D::set_cues(const Array& rows){if(rows.size()>120000){last_error="Cue budget exceeded.";return false;}std::vector<md_face::Cue> next;next.reserve(rows.size());double end=0;for(int i=0;i<rows.size();i++){if(rows[i].get_type()!=Variant::ARRAY){last_error="Cue must be Array.";return false;}Array row=rows[i];if(row.size()!=4){last_error="Cue must be [start,end,viseme,stress].";return false;}md_face::Cue c{double(row[0]),double(row[1]),int(row[2]),double(row[3])};if(!md_face::valid(c)||c.start<end){last_error="Cues must be finite, sorted and nonoverlapping.";return false;}end=c.end;next.push_back(c);}cues=std::move(next);mode=1;last_error="";return true;}
bool MathdotLivingFace3D::set_speech_time(double t){if(!std::isfinite(t)||t<0){last_error="Invalid time.";return false;}speech_time=t;mode=1;return true;}
bool MathdotLivingFace3D::feed_pcm(const PackedFloat32Array& pcm){if(pcm.size()<2||pcm.size()>4096){last_error="PCM window size 2..4096.";return false;}audio=md_face::features(pcm.ptr(),pcm.size());mode=2;return true;}
bool MathdotLivingFace3D::set_audio_features(double e,double t){if(!std::isfinite(e)||!std::isfinite(t)||e<0||e>1||t<0||t>1){last_error="Invalid audio features.";return false;}audio={e,t};mode=2;return true;}
bool MathdotLivingFace3D::set_emotion(int id,double s){if(id<0||id>=md_face::ECOUNT||!std::isfinite(s)||s<0||s>1){last_error="Invalid emotion.";return false;}emotion_id=id;emotion_strength=s;return true;}
bool MathdotLivingFace3D::set_gaze_angles(double y,double p){if(!std::isfinite(y)||!std::isfinite(p)){last_error="Invalid gaze.";return false;}yaw=y;pitch=p;return true;}
void MathdotLivingFace3D::_process_modification(double dt){
 auto*s=get_skeleton();if(!s||dt<=0)return;
 md_face::Speech speech;speech.w[md_face::REST]=1;
 if(mode==1)speech=md_face::sample(cues.data(),cues.size(),speech_time);
 else if(mode==2)speech=md_face::acoustic(audio);
 driver.step(dt,speech,emotion_id,emotion_strength,yaw,pitch);
 auto &out=driver.out;float w=get_influence();
 for(auto &r:meshes){auto*m=Object::cast_to<MeshInstance3D>(ObjectDB::get_instance(r.object));if(!m||m->get_mesh().is_null()||m->get_mesh()->get_instance_id()!=r.resource){last_error="Bound mesh resource changed; rebind explicitly.";continue;}for(int i=0;i<md_face::COUNT;i++){bool reduce=simple&&i!=md_face::JAW_OPEN&&i!=md_face::MOUTH_CLOSE&&i!=md_face::EYE_BLINK_L&&i!=md_face::EYE_BLINK_R;if(!reduce&&r.idx[i]>=0&&r.idx[i]<m->get_blend_shape_count())m->set_blend_shape_value(r.idx[i],Math::lerp(r.original[i],float(out[i]),w));}}
 if(layout!=s->get_version())return;
 double sign=forward_positive?-1.:1.;
 if(jaw>=0)s->set_bone_pose_rotation(jaw,s->get_bone_pose_rotation(jaw)*Quaternion(jaw_axis,sign*.32*out[md_face::JAW_OPEN]));
 if(!simple){
  if(head>=0)s->set_bone_pose_rotation(head,s->get_bone_pose_rotation(head)*Quaternion(Vector3(0,1,0),sign*driver.head_x)*Quaternion(Vector3(1,0,0),sign*(driver.head_y+driver.stress_nod)));
  for(int eye:{eye_l,eye_r})if(eye>=0)s->set_bone_pose_rotation(eye,s->get_bone_pose_rotation(eye)*Quaternion(Vector3(0,1,0),sign*(driver.eye_x-driver.head_x))*Quaternion(Vector3(1,0,0),sign*(driver.eye_y-driver.head_y)));
 }
}
