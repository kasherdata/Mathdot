// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <vector>
namespace mathdot_overgrowth {
struct Vec {
 double x=0,y=0,z=0;
 Vec operator+(Vec b)const{return {x+b.x,y+b.y,z+b.z};}
 Vec operator-(Vec b)const{return {x-b.x,y-b.y,z-b.z};}
 Vec operator*(double s)const{return {x*s,y*s,z*s};}
 Vec operator/(double s)const{return *this*(1/s);}
 double dot(Vec b)const{return x*b.x+y*b.y+z*b.z;}
 Vec cross(Vec b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 double sq()const{return dot(*this);}
 double len()const{return std::sqrt(sq());}
 Vec unit()const{double l=len();return l>1e-12?*this/l:Vec{};}
 bool finite()const{return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z);}
 double axis(int i)const{return i==0?x:(i==1?y:z);}
};
inline Vec orth(Vec n){return n.cross(std::abs(n.y)<.8?Vec{0,1,0}:Vec{1,0,0}).unit();}
struct Tri {Vec a,b,c,n;};
inline Tri tri(Vec a,Vec b,Vec c){return {a,b,c,(c-a).cross(b-a).unit()};} // Godot clockwise.
inline Vec closest(Vec p,const Tri&t){
 Vec ab=t.b-t.a,ac=t.c-t.a,ap=p-t.a;double d1=ab.dot(ap),d2=ac.dot(ap);
 if(d1<=0&&d2<=0)return t.a;
 Vec bp=p-t.b;double d3=ab.dot(bp),d4=ac.dot(bp);
 if(d3>=0&&d4<=d3)return t.b;
 double vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0)return t.a+ab*(d1/(d1-d3));
 Vec cp=p-t.c;double d5=ab.dot(cp),d6=ac.dot(cp);
 if(d6>=0&&d5<=d6)return t.c;
 double vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0)return t.a+ac*(d2/(d2-d6));
 double va=d3*d6-d5*d4;if(va<=0&&d4-d3>=0&&d5-d6>=0)return t.b+(t.c-t.b)*((d4-d3)/(d4-d3+d5-d6));
 double s=va+vb+vc;return t.a+ab*(vb/s)+ac*(vc/s);
}
struct Box {
 Vec lo{1e100,1e100,1e100},hi{-1e100,-1e100,-1e100};
 void add(Vec p){lo={std::min(lo.x,p.x),std::min(lo.y,p.y),std::min(lo.z,p.z)};hi={std::max(hi.x,p.x),std::max(hi.y,p.y),std::max(hi.z,p.z)};}
 double dist(Vec p)const{double s=0;for(int i=0;i<3;i++){double v=p.axis(i),d=std::max({lo.axis(i)-v,0.0,v-hi.axis(i)});s+=d*d;}return s;}
};
struct Hit {Vec p,n; double sq=1e100;int id=-1;};
struct BVH {
 struct Node{Box box;int a=0,b=0,l=-1,r=-1;};
 std::vector<Tri> t;std::vector<int> ids;std::vector<Node> nodes;
 int build(int a,int b){
  int idx=int(nodes.size());nodes.push_back({});Box box,centers;
  for(int i=a;i<b;i++){auto &q=t[ids[i]];box.add(q.a);box.add(q.b);box.add(q.c);centers.add((q.a+q.b+q.c)/3);}
  nodes[idx].box=box;nodes[idx].a=a;nodes[idx].b=b;
  if(b-a>8){Vec span=centers.hi-centers.lo;int ax=span.y>span.x?1:0;if(span.z>span.axis(ax))ax=2;
   int mid=(a+b)/2;std::nth_element(ids.begin()+a,ids.begin()+mid,ids.begin()+b,[&](int i,int j){double u=(t[i].a+t[i].b+t[i].c).axis(ax),v=(t[j].a+t[j].b+t[j].c).axis(ax);return u==v?i<j:u<v;});
   int l=build(a,mid),r=build(mid,b);nodes[idx].l=l;nodes[idx].r=r;
  }return idx;
 }
 explicit BVH(std::vector<Tri> triangles):t(std::move(triangles)){for(int i=0;i<int(t.size());i++)if(t[i].n.sq()>.5)ids.push_back(i);if(!ids.empty())build(0,int(ids.size()));}
 void query(int i,Vec p,Hit&h)const{
  const auto &v=nodes[i];if(v.box.dist(p)>h.sq)return;
  if(v.l<0){for(int k=v.a;k<v.b;k++){int j=ids[k];Vec cp=closest(p,t[j]);double d=(cp-p).sq();if(d<h.sq||(d==h.sq&&(h.id<0||j<h.id)))h={cp,t[j].n,d,j};}return;}
  int l=v.l,r=v.r;if(nodes[l].box.dist(p)>nodes[r].box.dist(p))std::swap(l,r);query(l,p,h);query(r,p,h);
 }
 Hit nearest(Vec p)const{Hit h;if(!nodes.empty())query(0,p,h);return h;}
 // Lipschitz certificate: if midpoint clearance minus half segment length is >=r,
 // the ENTIRE centerline segment clears every input triangle. Subdivide otherwise.
 bool clear(Vec a,Vec b,double r,int depth=0)const{
  Vec m=(a+b)*.5;double d=std::sqrt(nearest(m).sq),half=(b-a).len()*.5;
  if(d-half>=r+0.0002)return true;
  if(d<r+0.0002||depth>=10)return false;
  return clear(a,m,r,depth+1)&&clear(m,b,r,depth+1);
 }
};
struct Random{uint32_t x;explicit Random(uint32_t s):x(s?s:0x6f32a27du){} double f(){x^=x<<13;x^=x>>17;x^=x<<5;return double(x)/4294967296.0;}};
struct Settings {double length=5,step=.12,radius=.018,upward=.85,branching=.55,age=.8;Vec light{.5,1,.3};uint32_t seed=3;int budget=6000;bool roots=false;};
struct Stem{std::vector<Vec> p,n;double radius=0;int leaves=0,attached=0,hanging=0;};
struct Result {std::vector<Stem> stems;int triangles=0,attached=0,hanging=0;double main_length=0,total_length=0;bool truncated=false;const char *error="";};
constexpr int SIDES=8, SEG_COST=2*SIDES, END_COST=2*(SIDES-2), LEAF_COST=4;
inline bool valid(const Settings&s){return std::isfinite(s.length)&&std::isfinite(s.step)&&std::isfinite(s.radius)&&std::isfinite(s.upward)&&std::isfinite(s.branching)&&std::isfinite(s.age)&&s.light.finite()&&s.length>=.2&&s.length<=20&&s.step>=.05&&s.step<=.4&&s.radius>=.004&&s.radius<=.09&&s.radius<s.step*.45&&s.upward>=0&&s.upward<=1&&s.branching>=0&&s.branching<=1&&s.age>=0&&s.age<=1&&s.budget>=64&&s.budget<=120000;}
inline Result grow(const BVH&mesh,Vec start,Vec authored_normal,Settings s){
 Result out;if(mesh.ids.empty()||!start.finite()||!authored_normal.finite()||!valid(s)){out.error="Invalid geometry or bounded settings";return out;}
 Hit first=mesh.nearest(start);if(first.sq>s.step*s.step*4){out.error="Start not on a nearby triangle";return out;}
 Vec n=first.n;if(authored_normal.sq()>.5&&n.dot(authored_normal)<0)n=n*-1;
 double offset=s.radius*1.8+.004;Vec p=first.p+n*offset;
 if(std::sqrt(mesh.nearest(p).sq)<s.radius+0.0002){out.error="Start is obstructed at selected thickness";return out;}
 Random rng(s.seed);Vec light=s.light.unit(),up{0,s.roots?-1.0:1.0,0};
 int remaining=s.budget;
 auto make=[&](Vec head,Vec normal,Vec d,double radius,double target,bool branch){
  Stem st;st.radius=radius;st.p.push_back(head);st.n.push_back(normal);double offset2=radius*1.8+.004;
  if(remaining<END_COST+SEG_COST){out.truncated=true;return st;}
  remaining-=END_COST;double length=0;bool attached=true;
  while(length+1e-8<target){
   bool leaf=!s.roots&&st.p.size()%2==0;int cost=SEG_COST+(leaf?LEAF_COST:0);
   if(remaining<cost){out.truncated=true;break;}
   Vec old=st.p.back(),oldn=st.n.back();
   double ds=std::min(s.step,target-length);if(ds<.003)break;
   Vec drive=up*s.upward+light*.16+d*.55;
   if(branch)drive=drive+d*.2;
   Vec tang=(drive-oldn*drive.dot(oldn)).unit();if(tang.sq()<.5)tang=orth(oldn);
   Vec cross=oldn.cross(tang).unit();double wobble=(rng.f()-.5)*.62;
   Vec preferred=(tang+cross*wobble).unit();
   double best=-1e100;Vec chosen{},cn{};bool supported=false;
   // Multiple projected ray probes permit side-face acquisition around convex edges.
   // Score actual motion and direction, refuse shortcuts through any triangle.
   constexpr double angles[]={0,.7,-.7,1.3,-1.3,2.0,-2.0};
   constexpr double lifts[]={0,-.85,.85,-1.65,1.65};
   for(double a:angles){
    Vec tdir=preferred*std::cos(a)+oldn.cross(preferred)*std::sin(a);
    for(double lift:lifts){
     Vec probe=old+tdir*ds+oldn*(lift*ds);
     Hit h=mesh.nearest(probe);if(h.sq>std::pow(ds*1.45+offset2,2))continue;
     Vec nn=h.n;
     // Keep authored winding at edges; prefer continuity on parallel sheets.
     if(nn.dot(oldn)<-.95)nn=nn*-1;
     auto consider=[&](Vec q,Vec new_n,double bonus){
      Vec delta=q-old;double l=delta.len();
      if(l<ds*.18||l>ds*1.85||l>target-length+.015||delta.dot(d)<-ds*.55)return;
      double score=delta.unit().dot(preferred)*1.6+delta.unit().dot(d)*.44+delta.unit().dot(up)*s.upward*.42-std::abs(l-ds)/ds*.6+new_n.dot(oldn)*.18+bonus;
      if(score>best&&mesh.clear(old,q,radius)){best=score;chosen=q;cn=new_n;supported=true;}
     };
     consider(h.p+nn*offset2,nn,0);
     double alignment=nn.dot(oldn);
     if(attached&&std::abs(alignment)<.92){
      // Intersect the two supporting planes, then place a waypoint on their
      // outward bisector. Admit only a point actually on the supplied mesh
      // and certify the connecting segment, not an infinite-plane shortcut.
      Hit oldh=mesh.nearest(old);Vec axis=oldn-nn*alignment;
      Vec edge=h.p-axis*((h.p-oldh.p).dot(oldn)/axis.sq());
      if(mesh.nearest(edge).sq<1e-8&&(edge-oldh.p).len()<ds*1.8){
       Vec q=edge+(oldn+nn).unit()*offset2;
       consider(q,nn,.65);
      }
     }
    }
   }
   // No progress on nearby surface: gravity bends a free end. Test the
   // actual segment against all surfaces; a safe off-wall path is allowed.
   if(!supported||best<.85||(!attached&&best<1.1)){
    Vec fall{0,-1,0};Vec free_dir=(d*(attached?.8:.45)+fall*(attached?.38:.85)+oldn*.16).unit();
    if(free_dir.sq()<.5)free_dir=fall;
    Vec q=old+free_dir*ds;
    if(mesh.clear(old,q,radius)){chosen=q;cn=oldn;supported=false;}
    else if(!supported){bool found=false;for(Vec alt:{oldn,(fall+oldn).unit(),orth(oldn),orth(oldn)*-1}){q=old+alt*ds;if(mesh.clear(old,q,radius)){chosen=q;cn=oldn;found=true;break;}}if(!found){out.truncated=true;break;}}
   }
   Vec delta=chosen-old;double l=delta.len();if(l<1e-6||l>target-length+.015){out.truncated=true;break;}
   d=delta.unit();st.p.push_back(chosen);st.n.push_back(cn);length+=l;remaining-=cost;st.leaves+=leaf?1:0;
   if(supported)st.attached++;else st.hanging++;attached=supported;
   if(st.p.size()>1000){out.truncated=true;break;}
  }
  if(st.p.size()<2){remaining+=END_COST;}
  else {out.total_length+=length;out.attached+=st.attached;out.hanging+=st.hanging;if(!branch)out.main_length=length;}
  return st;
 };
 Vec initial=(up-n*up.dot(n)).unit();if(initial.sq()<.5)initial=orth(n);
 Stem main=make(p,n,initial,s.radius,s.length,false);
 if(main.p.size()<2){out.error="No collision-certified stem could grow";return out;}
 out.stems.push_back(main);
 int count=std::min(10,int(s.branching*s.age*12));for(int k=0;k<count;k++){
  size_t idx=std::min(main.p.size()-2,std::max<size_t>(1,size_t((.15+.7*(k+.3)/(count+.3))*main.p.size())));
  Vec nn=main.n[idx],dir=(main.p[idx]-main.p[idx-1]).unit();
  Vec side=nn.cross(dir).unit()*((k%2)?-1:1);Vec desired=(dir*.25+side*.95).unit();
  double radius=std::max(.004,s.radius*(.42+.16*rng.f()));
  Stem b=make(main.p[idx],nn,desired,radius,s.length*(.10+.15*rng.f())*(.5+.5*s.age),true);
  if(b.p.size()>1)out.stems.push_back(std::move(b));
 }
 out.triangles=s.budget-remaining;return out;
}
}
