// SPDX-License-Identifier: MIT
#include "mathdot_overgrowth.h"
#include "overgrowth_core.h"
#include "core/object/class_db.h"
#include "core/variant/dictionary.h"
#include "core/variant/typed_array.h"
using namespace mathdot_overgrowth;
static Vec to_v(const Vector3 &p_v){return {p_v.x,p_v.y,p_v.z};}
static Vector3 from_v(Vec p_v){return Vector3(p_v.x,p_v.y,p_v.z);}
void MathdotOvergrowth::_bind_methods(){
 ClassDB::bind_method(D_METHOD("generate","triangles","start","normal","settings"),&MathdotOvergrowth::generate);
}
Dictionary MathdotOvergrowth::generate(const PackedVector3Array &p_triangles,const Vector3 &p_start,const Vector3 &p_normal,const Dictionary &p_settings) const {
 Dictionary ret;ret["ok"]=false;
 if(p_triangles.size()%3||p_triangles.size()<3||p_triangles.size()>750000){ret["error"]="Expected 1 to 250000 clockwise triangles";return ret;}
 std::vector<Tri> input;input.reserve(p_triangles.size()/3);
 for(int i=0;i<p_triangles.size();i+=3){
  Vec a=to_v(p_triangles[i]),b=to_v(p_triangles[i+1]),c=to_v(p_triangles[i+2]);
  if(!a.finite()||!b.finite()||!c.finite()||a.len()>512||b.len()>512||c.len()>512){ret["error"]="Nonfinite geometry or snapshot coordinates exceed 512m; select/recenter a smaller static subtree";return ret;}
  input.push_back(tri(a,b,c));
 }
 Settings s;s.length=p_settings.get("length",s.length);s.step=p_settings.get("step",s.step);s.radius=p_settings.get("radius",s.radius);s.upward=p_settings.get("upward",s.upward);s.branching=p_settings.get("branching",s.branching);s.age=p_settings.get("age",s.age);
 s.light=to_v(p_settings.get("light",from_v(s.light)));s.seed=uint32_t(int64_t(p_settings.get("seed",int64_t(s.seed))));s.budget=p_settings.get("budget",s.budget);s.roots=p_settings.get("roots",s.roots);
 Result result=grow(BVH(std::move(input)),to_v(p_start),to_v(p_normal),s);
 ret["error"]=String(result.error);if(result.error[0])return ret;
 Array paths;
 for(auto &stem:result.stems){Dictionary st;PackedVector3Array points,normals;points.resize(stem.p.size());normals.resize(stem.n.size());for(int i=0;i<int(stem.p.size());i++){points.set(i,from_v(stem.p[i]));normals.set(i,from_v(stem.n[i]));}st["points"]=points;st["normals"]=normals;st["radius"]=stem.radius;st["leaves"]=stem.leaves;st["attached"]=stem.attached;st["hanging"]=stem.hanging;paths.push_back(st);}
 ret["ok"]=true;ret["stems"]=paths;ret["triangles"]=result.triangles;ret["attached"]=result.attached;ret["hanging"]=result.hanging;ret["main_length"]=result.main_length;ret["total_length"]=result.total_length;ret["truncated"]=result.truncated;return ret;
}
