#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <deque>
#include <limits>
#include <string>
#include <vector>
namespace md_dress {
struct Prop { std::string id, kind; double w=0,h=0,d=0; int triangles=0; bool front_positive=false; };
struct Place { int prop=-1; double x=0,y=0,z=0; int rotation=0; bool locked=false; int support=-1; };
struct Door { double x=0,z=0; };
struct Room { double width=8,depth=7; int budget=20000; double clearance=.35,step=.15; std::vector<Door> doors, low_spots, shade_spots; };
struct Rule { std::string kind; int count=1; std::string anchor="floor"; };
struct Box { double x0,x1,y0,y1,z0,z1; };
inline bool finite(double x){return std::isfinite(x);}
inline Box box(const Prop &p,const Place &q){double w=(q.rotation%2)?p.d:p.w,d=(q.rotation%2)?p.w:p.d;return {q.x-w/2,q.x+w/2,q.y,q.y+p.h,q.z-d/2,q.z+d/2};}
inline bool intersects(const Box&a,const Box&b,double e=1e-7){return a.x0<b.x1-e&&a.x1>b.x0+e&&a.y0<b.y1-e&&a.y1>b.y0+e&&a.z0<b.z1-e&&a.z1>b.z0+e;}
struct RNG { uint64_t s; uint64_t next(){s+=0x9e3779b97f4a7c15ULL;uint64_t t=s;t=(t^(t>>30))*0xbf58476d1ce4e5b9ULL;t=(t^(t>>27))*0x94d049bb133111ebULL;return t^(t>>31);} double unit(){return (next()>>11)*0x1.0p-53;} };
inline bool path(const Room&r,const std::vector<Prop>&p,const std::vector<Place>&q){
 int nx=int(std::floor(r.width/r.step)),nz=int(std::floor(r.depth/r.step));if(nx<3||nz<3||nx*nz>30000||r.doors.empty())return false;
 double dx=r.width/nx,dz=r.depth/nz;
 std::vector<uint8_t> free(nx*nz,1);std::vector<Box> obstacles;
 for(auto &v:q){Box b=box(p[v.prop],v);if(b.y0<1.8&&b.y1>.025)obstacles.push_back(b);}
 for(int j=0;j<nz;j++)for(int i=0;i<nx;i++){double x=(i+.5)*dx,z=(j+.5)*dz;bool ok=x>=r.clearance&&z>=r.clearance&&x<=r.width-r.clearance&&z<=r.depth-r.clearance;
 for(auto &b:obstacles){if(x>b.x0-r.clearance-dx*.5&&x<b.x1+r.clearance+dx*.5&&z>b.z0-r.clearance-dz*.5&&z<b.z1+r.clearance+dz*.5){ok=false;break;}}free[j*nx+i]=ok;}
 auto cell=[&](double x,double z){int i=std::clamp(int(x/dx),0,nx-1),j=std::clamp(int(z/dz),0,nz-1);return j*nx+i;};
 int origin=cell(r.width/2,r.depth/2);if(!free[origin])return false;
 std::deque<int> todo{origin};free[origin]=2;
 while(!todo.empty()){int k=todo.front();todo.pop_front();int x=k%nx,z=k/nx;for(int n:{k-1,k+1,k-nx,k+nx}){if(n<0||n>=nx*nz||std::abs(n%nx-x)+std::abs(n/nx-z)!=1||free[n]!=1)continue;free[n]=2;todo.push_back(n);}}
 for(auto &d:r.doors){double x=std::clamp(d.x,r.clearance+dx,r.width-r.clearance-dx),z=std::clamp(d.z,r.clearance+dz,r.depth-r.clearance-dz);if(free[cell(x,z)]!=2)return false;Box corridor{std::min(x,d.x)-r.clearance,std::max(x,d.x)+r.clearance,0,1.8,std::min(z,d.z)-r.clearance,std::max(z,d.z)+r.clearance};for(auto &b:obstacles)if(intersects(corridor,b))return false;}return true;
}
inline bool valid(const Room&r,const std::vector<Prop>&props,const std::vector<Place>&q,bool nav=true){
 int64_t cost=0;
 for(size_t i=0;i<q.size();i++){auto&a=q[i];if(a.prop<0||a.prop>=int(props.size())||!finite(a.x)||!finite(a.y)||!finite(a.z)||a.rotation<0||a.rotation>3)return false;
 auto b=box(props[a.prop],a);if(b.x0<-1e-6||b.z0<-1e-6||b.x1>r.width+1e-6||b.z1>r.depth+1e-6||b.y0<-1e-6)return false;
 cost+=props[a.prop].triangles;if(cost>r.budget)return false;
 if(a.support>=0){if(a.support>=int(i))return false;auto s=box(props[q[a.support].prop],q[a.support]);if(std::abs(b.y0-s.y1)>1e-6||b.x0<s.x0||b.x1>s.x1||b.z0<s.z0||b.z1>s.z1)return false;}else if(std::abs(a.y)>1e-6)return false;
 for(size_t j=0;j<i;j++){auto other=box(props[q[j].prop],q[j]);if(intersects(b,other))return false;if(props[a.prop].kind=="table"&&props[q[j].prop].kind=="table"){auto spread=b;spread.x0-=.55;spread.x1+=.55;spread.z0-=.55;spread.z1+=.55;if(intersects(spread,other))return false;}}}
 return !nav||path(r,props,q);
}
inline std::vector<Rule> preset(const std::string&s){
 if(s=="bedroom")return {{"bed",1,"wall"},{"cabinet",2,"wall"},{"table",1,"wall"},{"chair",1,"seat"},{"cup",1,"top"},{"rug",1,"floor"}};
 if(s=="kitchen")return {{"counter",2,"wall"},{"cabinet",1,"wall"},{"table",1,"floor"},{"chair",2,"seat"},{"cup",4,"top"},{"pot",3,"top"}};
 if(s=="tavern")return {{"counter",1,"wall"},{"table",3,"floor"},{"chair",6,"seat"},{"cup",8,"top"},{"crate",1,"wall"}};
 if(s=="storeroom")return {{"cabinet",2,"wall"},{"crate",8,"wall"},{"barrel",4,"wall"},{"table",1,"floor"},{"pot",2,"top"}};
 if(s=="study")return {{"cabinet",2,"wall"},{"table",1,"floor"},{"chair",2,"seat"},{"book",5,"top"},{"cup",1,"top"}};
 if(s=="outside")return {{"counter",1,"wall"},{"crate",3,"wall"},{"tool",3,"top"},{"pebble",7,"wall"},{"leaf",7,"wall"},{"straw",3,"wall"},{"puddle",1,"low"},{"moss",5,"shade"}};
 return {};
}
inline bool inputs(const Room&r,const std::vector<Prop>&p,const std::vector<Rule>&rules){
 if(!finite(r.width)||!finite(r.depth)||!finite(r.step)||!finite(r.clearance)||r.width<2||r.depth<2||r.width>40||r.depth>40||r.step<.1||r.step>.5||r.clearance<.15||r.clearance>1||r.budget<0||r.doors.empty()||r.doors.size()>32||p.size()>256||rules.size()>64)return false;
 if(r.width/r.step*r.depth/r.step>30000)return false;
 for(const auto *list:{&r.doors,&r.low_spots,&r.shade_spots})for(auto &d:*list)if(!finite(d.x)||!finite(d.z)||d.x<0||d.z<0||d.x>r.width||d.z>r.depth)return false;
 for(auto &a:p)if(!finite(a.w)||!finite(a.h)||!finite(a.d)||a.w<=0||a.h<=0||a.d<=0||a.triangles<0)return false;
 for(auto &a:rules)if(a.count<0||a.count>32||(a.anchor!="wall"&&a.anchor!="floor"&&a.anchor!="seat"&&a.anchor!="top"&&a.anchor!="low"&&a.anchor!="shade"))return false;
 return true;
}
struct Result { bool ok=false; std::vector<Place> places; std::vector<std::string> missing; int triangles=0; };
inline Result generate(const Room&r,const std::vector<Prop>&p,const std::vector<Rule>&rules,uint64_t seed,std::vector<Place> locked={}){
 Result out;if(rules.empty()||!inputs(r,p,rules)||locked.size()>128||!valid(r,p,locked))return out;for(auto &a:locked)a.locked=true;
 out.places=locked;RNG g{seed};
 auto candidate=[&](Place v){if(out.places.size()>=128)return false;out.places.push_back(v);if(valid(r,p,out.places))return true;out.places.pop_back();return false;};
 for(auto&rule:rules){std::vector<int> ids;for(int k=0;k<int(p.size());k++)if(p[k].kind==rule.kind)ids.push_back(k);
 int already=0;for(auto &v:locked)if(p[v.prop].kind==rule.kind)already++;
 for(int n=already;n<rule.count;n++){bool ok=false;for(int tries=0;tries<96&&!ids.empty()&&!ok;tries++){int id=ids[g.next()%ids.size()];auto&a=p[id];Place v;v.prop=id;v.rotation=g.next()%4;
 double w=(v.rotation%2)?a.d:a.w,d=(v.rotation%2)?a.w:a.d;
 if(rule.anchor=="wall"){int side=g.next()%4;v.rotation=side;w=(side%2)?a.d:a.w;d=(side%2)?a.w:a.d;v.x=w/2+g.unit()*std::max(0.,r.width-w);v.z=d/2+g.unit()*std::max(0.,r.depth-d);if(side==0)v.z=d/2+.035;else if(side==1)v.x=w/2+.035;else if(side==2)v.z=r.depth-d/2-.035;else v.x=r.width-w/2-.035;if(!a.front_positive)v.rotation=(v.rotation+2)%4;}
 else if(rule.anchor=="floor"){v.x=w/2+.08+g.unit()*std::max(0.,r.width-w-.16);v.z=d/2+.08+g.unit()*std::max(0.,r.depth-d-.16);}
 else if(rule.anchor=="low"||rule.anchor=="shade"){const auto &spots=rule.anchor=="low"?r.low_spots:r.shade_spots;if(spots.empty())continue;auto spot=spots[g.next()%spots.size()];double jitter=rule.anchor=="shade"?.25:.08;v.x=spot.x+(g.unit()-.5)*jitter;v.z=spot.z+(g.unit()-.5)*jitter;}
 else {std::vector<int> anchors;for(int k=0;k<int(out.places.size());k++){auto &b=p[out.places[k].prop];if(b.kind=="table"||(rule.anchor=="top"&&b.kind=="counter"))anchors.push_back(k);}if(anchors.empty())continue;int t=anchors[g.next()%anchors.size()];
 if(tries<60){int best=1000;std::vector<int> equal;for(int k:anchors){int cnt=0;auto anchor_box=box(p[out.places[k].prop],out.places[k]);for(const auto &old:out.places){if(p[old.prop].kind!=rule.kind)continue;if(rule.anchor=="top"&&old.support==k)cnt++;else if(rule.anchor=="seat"&&old.y==0&&old.x>=anchor_box.x0-.55&&old.x<=anchor_box.x1+.55&&old.z>=anchor_box.z0-.55&&old.z<=anchor_box.z1+.55)cnt++;}if(cnt<best){equal.clear();best=cnt;}if(cnt==best)equal.push_back(k);}t=equal[g.next()%equal.size()];}
 auto b=box(p[out.places[t].prop],out.places[t]);if(rule.anchor=="top"){v.y=b.y1;v.support=t;v.x=b.x0+w/2+g.unit()*std::max(0.,b.x1-b.x0-w);v.z=b.z0+d/2+g.unit()*std::max(0.,b.z1-b.z0-d);}
 else {int side=g.next()%4;v.rotation=(side+2)%4;if(a.front_positive)v.rotation=(v.rotation+2)%4;w=(v.rotation%2)?a.d:a.w;d=(v.rotation%2)?a.w:a.d;v.x=(b.x0+b.x1)/2;v.z=(b.z0+b.z1)/2;if(side==0)v.z=b.z0-d/2-.05;else if(side==1)v.x=b.x0-w/2-.05;else if(side==2)v.z=b.z1+d/2+.05;else v.x=b.x1+w/2+.05;}}
 ok=candidate(v);}
 if(!ok)out.missing.push_back(rule.kind);
 }}
 out.ok=valid(r,p,out.places);for(auto &v:out.places)out.triangles+=p[v.prop].triangles;return out;
}
}
