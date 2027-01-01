#include "mathdot_drift_field.h"
#include "drift_core.h"
#include "core/object/class_db.h"
using namespace md_drift;
void MathdotDriftField::_bind_methods(){
 ClassDB::bind_method(D_METHOD("bake","nx","nz","spacing","minimum_y","maximum_y","triangles"),&MathdotDriftField::bake);
 ClassDB::bind_method(D_METHOD("update_field","grid","depth","params","commands"),&MathdotDriftField::update_field);
}
Dictionary MathdotDriftField::bake(int nx,int nz,double spacing,double minimum_y,double maximum_y,const PackedVector3Array &triangles)const{
 Dictionary o;o["ok"]=false;if(triangles.size()%3||triangles.size()>750000)return o;
 std::vector<Triangle> tr;tr.reserve(triangles.size()/3);for(int i=0;i<triangles.size();i+=3){Vector3 a=triangles[i],b=triangles[i+1],c=triangles[i+2];tr.push_back({{a.x,a.y,a.z},{b.x,b.y,b.z},{c.x,c.y,c.z}});}
 auto b=md_drift::bake(nx,nz,spacing,minimum_y,maximum_y,tr);if(!b.ok)return o;
 PackedFloat64Array base,catchment;PackedByteArray present,exposed;base.resize(nx*nz);catchment.resize(nx*nz);present.resize(nx*nz);exposed.resize(nx*nz);
 for(int k=0;k<nx*nz;k++){auto &v=b.grid.c[k];base.set(k,v.base);catchment.set(k,v.catchment);present.set(k,v.present);exposed.set(k,v.exposed);}
 o["ok"]=true;o["nx"]=nx;o["nz"]=nz;o["spacing"]=spacing;o["base"]=base;o["catchment"]=catchment;o["present"]=present;o["exposed"]=exposed;o["covered"]=b.covered;o["disabled"]=b.disabled;return o;
}
Dictionary MathdotDriftField::update_field(const Dictionary &grid,const PackedFloat64Array &depth,const Dictionary &params,const Array &commands)const{
 Dictionary o;o["ok"]=false;Grid g;g.nx=grid.get("nx",0);g.nz=grid.get("nz",0);g.dx=grid.get("spacing",.25);
 if(g.nx<1||g.nz<1||g.nx>128||g.nz>128||commands.size()>64){return o;}int n=g.nx*g.nz;
 PackedFloat64Array base=grid.get("base",PackedFloat64Array()),catchment=grid.get("catchment",PackedFloat64Array());PackedByteArray present=grid.get("present",PackedByteArray()),exposed=grid.get("exposed",PackedByteArray());
 if(base.size()!=n||catchment.size()!=n||present.size()!=n||exposed.size()!=n||depth.size()!=n)return o;
 std::vector<double> d(n);g.c.resize(n);for(int i=0;i<n;i++){g.c[i]={base[i],catchment[i],present[i]!=0,exposed[i]!=0};d[i]=depth[i];}
 Params p;p.dt=params.get("dt",.1);p.precip=params.get("precip",0.);p.melt=params.get("melt",0.);p.blow=params.get("blow",0.);p.wind_x=params.get("wind_x",0.);p.wind_z=params.get("wind_z",0.);p.slide=params.get("slide",2.);p.repose=params.get("repose",.65);p.wind_move=params.get("wind_move",.2);p.max_depth=params.get("max_depth",.65);
 std::vector<Stamp> s;for(int i=0;i<commands.size();i++){Dictionary cmd=commands[i];Vector2 pos=cmd.get("position",Vector2()),dir=cmd.get("direction",Vector2());s.push_back({pos.x,pos.y,double(cmd.get("radius",.25)),double(cmd.get("amount",.12)),dir.x,dir.y,double(cmd.get("aspect",1.0))});}
 auto r=evolve(g,d,p,s);if(!r.ok)return o;PackedFloat64Array result;result.resize(n);for(int k=0;k<n;k++)result.set(k,r.depth[k]);o["ok"]=true;o["depth"]=result;
 o["before"]=r.before;o["after"]=r.after;o["accepted"]=r.accepted;o["not_deposited"]=r.not_deposited;o["melted"]=r.melted;o["blown"]=r.blown;o["displaced"]=r.displaced;o["remainder"]=r.remainder;o["error"]=r.error;o["rejected_stamps"]=r.rejected_stamps;return o;
}
