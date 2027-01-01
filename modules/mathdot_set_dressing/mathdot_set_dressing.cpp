#include "mathdot_set_dressing.h"
#include "dressing_core.h"
#include "core/object/class_db.h"
using namespace md_dress;
void MathdotSetDressing::_bind_methods(){ClassDB::bind_method(D_METHOD("bake","room","catalog","rules","seed","locked"),&MathdotSetDressing::bake);}
Dictionary MathdotSetDressing::bake(const Dictionary &rm,const Array &catalog,const Array &rule_array,int64_t seed,const Array &locks)const{
 if(catalog.size()>256||rule_array.size()>64||locks.size()>128){Dictionary out;out["ok"]=false;out["error"]="Catalog, rules or locked item limit exceeded";return out;}
 Room room;room.width=rm.get("width",8.);room.depth=rm.get("depth",7.);room.budget=rm.get("budget",20000);room.clearance=rm.get("clearance",.35);room.step=rm.get("step",.15);
 Array doors=rm.get("doors",Array());for(int i=0;i<doors.size();i++){Vector2 d=doors[i];room.doors.push_back({d.x,d.y});}
 Array lows=rm.get("low_spots",Array()), shades=rm.get("shade_spots",Array());for(int i=0;i<lows.size();i++){Vector2 d=lows[i];room.low_spots.push_back({d.x,d.y});}for(int i=0;i<shades.size();i++){Vector2 d=shades[i];room.shade_spots.push_back({d.x,d.y});}
 if(doors.size()>32||lows.size()>64||shades.size()>64){Dictionary out;out["ok"]=false;out["error"]="Door or annotation limit exceeded";return out;}
 std::vector<Prop> p;for(int i=0;i<catalog.size();i++){Dictionary d=catalog[i];String id=d.get("id",""),kind=d.get("kind","");Vector3 size=d.get("size",Vector3());p.push_back({id.utf8().get_data(),kind.utf8().get_data(),size.x,size.y,size.z,int(d.get("triangles",0)),bool(d.get("front_positive",false))});}
 std::vector<Rule> rules;for(int i=0;i<rule_array.size();i++){Dictionary d=rule_array[i];String kind=d.get("kind",""),anchor=d.get("anchor","floor");rules.push_back({kind.utf8().get_data(),int(d.get("count",1)),anchor.utf8().get_data()});}
 if(rules.empty()){String preset_name=rm.get("purpose","bedroom");rules=preset(preset_name.utf8().get_data());}
 std::vector<Place> locked;for(int i=0;i<locks.size();i++){Dictionary d=locks[i];Vector3 pos=d.get("position",Vector3());locked.push_back({int(d.get("prop",-1)),pos.x,pos.y,pos.z,int(d.get("rotation",0)),true,int(d.get("support",-1))});}
 Result result=generate(room,p,rules,uint64_t(seed),locked);Dictionary out;out["ok"]=result.ok;out["triangles"]=result.triangles;Array placements,missing;
 for(auto &v:result.places){Dictionary d;d["prop"]=v.prop;d["position"]=Vector3(v.x,v.y,v.z);d["rotation"]=v.rotation;d["locked"]=v.locked;d["support"]=v.support;placements.push_back(d);}
 for(auto &s:result.missing){missing.push_back(String(s.c_str()));}out["placements"]=placements;out["missing"]=missing;return out;
}
