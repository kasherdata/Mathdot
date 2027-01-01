#include "../outfit_core.h"
#include <cstdlib>
#include <iostream>
#include <limits>
#include <random>
using namespace mathdot_outfit;
static size_t checks=0, failures=0;
static void ck(bool v,const char *message) { ++checks; if(!v) { if(failures<40) std::cerr<<"FAIL "<<message<<'\n'; ++failures; } }
static bool near(V3 a,V3 b,double tol=1e-11) { return (a-b).norm()<=tol; }
static Anchor anchor(int f,V3 b,double h=.02,int r=0) { return {f,b,h,r}; }
static Body body() {
 Body b;
 b.positions={{-.3,0,0},{-.3,1,0},{.3,0,0},{.3,1,0}}; b.faces={{0,1,2},{2,1,3}}; b.regions={0,0};
 b.weights={{{0,.8},{1,.2},{0,0},{0,0}},{{1,.75},{2,.25},{0,0},{0,0}},{{0,.4},{2,.6},{0,0},{0,0}},{{1,.5},{2,.5},{0,0},{0,0}}};
 return b;
}
static Surface patch(const Body &src) {
 Surface g;
 g.faces=src.faces; g.uv={{0,0},{0,1},{1,0},{1,1}};
 g.source_normals.assign(4,{0,0,1});
 g.correspondence={{anchor(0,{1,0,0}),-1},{anchor(0,{0,1,0}),-1},{anchor(0,{0,0,1}),-1},{anchor(1,{0,0,1}),-1}};
 for(auto p:src.positions) g.positions.push_back(p+V3{0,0,.02});
 return g;
}
static RigidGroup badge_group() { return {anchor(0,{.25,.5,.25},.04),2}; }
static Surface badge(const Body &src,const RigidGroup &group) {
 (void)src;
 Surface g; V3 p={-.15,.5,.04};
 g.positions={p+V3{-.025,-.03,0},p+V3{-.025,.03,0},p+V3{.025,-.03,0},p+V3{.025,.03,0}};
 g.faces={{0,1,2},{2,1,3}}; g.uv={{0,0},{0,1},{1,0},{1,1}}; g.source_normals.assign(4,{0,0,1});
 g.correspondence.assign(4,{group.anchor,0}); return g;
}
static Options options(int k=4) { Options o; o.max_influences=k; o.destination_bind_count=5; o.target_bind_map={3,1,4}; return o; }
static V3 rot_y(V3 p,double a) { return {std::cos(a)*p.x+std::sin(a)*p.z,p.y,-std::sin(a)*p.x+std::cos(a)*p.z}; }
static V3 transform(V3 p,double w,double h,double angle,V3 tr) { return rot_y({p.x*w,p.y*h,p.z},angle)+tr; }
static void check_status(const Result &r,const char*msg) { ck(r.ok,msg); if(!r.ok) std::cerr<<r.reason<<'\n'; }
static void ordinary_baseline() {
 // Ordinary authored shape keys are exact for a known target: the new method does not beat them.
 // On this unambiguous plane, conventional nearest-face source projection and the authored anchor coincide.
 const Body s=body(); Surface g=patch(s); Body t=s; for(auto &p:t.positions) p=transform(p,1.2,.8,0,{0,0,0});
 auto r=fit(s,t,{g},{},options()); check_status(r,"ordinary control"); if(!r.ok) return;
 for(size_t i=0;i<g.positions.size();i++) {
  V3 authored=transform(g.positions[i],1.2,.8,0,{0,0,0});
  ck(near(authored,r.surfaces[0].positions[i]),"authored shape key endpoints exact");
  // Project each original vertex onto its unique closest planar source location (coincident triangle ties share point/weights).
  V3 closest={std::clamp(g.positions[i].x,-.3,.3),std::clamp(g.positions[i].y,0.,1.),0};
  V3 conventional=transform(closest,1.2,.8,0,{0,0,0})+V3{0,0,g.positions[i].z};
  ck(near(conventional,r.surfaces[0].positions[i]),"nearest-source planar baseline exact");
 }
}
static void valid_controls() {
 Body s=body(); Surface g=patch(s); RigidGroup group=badge_group(); Surface rigid=badge(s,group); Options o=options();
 std::mt19937_64 rng(20270101); std::uniform_real_distribution<double> a(-.7,.7),h(.8,1.2),p(-.2,.2);
 for(int i=0;i<600;++i) {
  double w=i<9?double(8+i/3*2)/10:h(rng), ht=i<9?double(8+i%3*2)/10:h(rng), angle=i<9?0:a(rng); V3 tr={p(rng),p(rng),p(rng)};
  Body t=s; for(auto &v:t.positions) v=transform(v,w,ht,angle,tr);
  auto r=fit(s,t,{g,rigid},{group},o); check_status(r,"valid scaled/rotated body"); if(!r.ok) continue;
  ck(r.rigid_vertices==4&&r.max_dropped_mass==0,"valid result counters");
  V3 z=rot_y({0,0,1},angle);
  for(int j=0;j<4;++j) {
   V3 expected=transform(s.positions[j],w,ht,angle,tr)+z*.02;
   const auto &f=r.surfaces[0]; ck(near(f.positions[j],expected),"independent flexible position");
   ck(near(f.normals[j],z),"outward normal follows target");
   const auto &tw=f.tangents[j]; V3 tangent={tw[0],tw[1],tw[2]};
   ck(near(tangent,rot_y({1,0,0},angle))&&std::abs(tangent.dot(f.normals[j]))<1e-11&&tw[3]==1,"tangent and handedness");
   double sum=0; for(auto v:f.weights[j]) { sum+=v.second; ck(v.first==1||v.first==3||v.first==4,"explicit destination bind map"); }
   ck(std::abs(sum-1)<1e-13&&f.weights[j].size()<=4,"weight normalization");
   for(int k=0;k<4;++k) ck(std::abs((r.surfaces[1].positions[j]-r.surfaces[1].positions[k]).norm()-(rigid.positions[j]-rigid.positions[k]).norm())<1e-12,"rigid pairwise distance under nonuniform scale");
   ck(r.surfaces[1].weights[j].size()==1&&r.surfaces[1].weights[j][0].first==4&&r.surfaces[1].weights[j][0].second==1,"rigid one target bind");
  }
 }
 // Distinct surface UV seams, exactly coincident positions and consistent anchors.
 Surface seam=g; seam.uv={{0,1},{0,2},{1,1},{1,2}};
 auto r=fit(s,s,{g,seam},{},o); check_status(r,"coincident consistent seam");
 if(r.ok) for(int j=0;j<4;++j) ck(near(r.surfaces[0].positions[j],r.surfaces[1].positions[j],0)&&near(r.surfaces[0].normals[j],r.surfaces[1].normals[j],0),"seam stays exactly closed; smooth normals");
 ck(g.positions[0].x==-.3&&g.positions[0].z==.02&&s.positions[0].z==0,"source immutable");
 // Triangle interior transfer, ties deterministically by bone ID, independent weight oracle.
 Surface q; q.faces={{0,1,2}}; q.uv={{0,0},{0,1},{1,0}}; q.source_normals.assign(3,{0,0,1});
 q.correspondence={{anchor(0,{.5,.25,.25}),-1},{anchor(0,{.25,.5,.25}),-1},{anchor(0,{.25,.25,.5}),-1}};
 for(auto c:q.correspondence) { auto b=c.anchor.bary; q.positions.push_back(s.positions[0]*b.x+s.positions[1]*b.y+s.positions[2]*b.z+V3{0,0,.02}); }
 r=fit(s,s,{q},{},o); check_status(r,"interior barycentric weights");
 if(r.ok) for(int j=0;j<3;j++) { V3 b=q.correspondence[j].anchor.bary; double expected[5]={0,b.x*.2+b.y*.75,0,b.x*.8+b.z*.4,b.y*.25+b.z*.6}; double actual[5]={}; for(auto v:r.surfaces[0].weights[j]) actual[v.first]=v.second; for(int k=0;k<5;k++) ck(std::abs(actual[k]-expected[k])<1e-12,"barycentric weight oracle"); }
 // Exact dropped mass guard: 5 destination influences, explicit threshold.
 Body t=s; t.weights[0]={{0,.5},{1,.5},{0,0},{0,0}}; t.weights[1]={{2,.5},{3,.5},{0,0},{0,0}}; t.weights[2]={{4,1},{0,0},{0,0},{0,0}};
 Options wide; wide.destination_bind_count=5; wide.target_bind_map={0,1,2,3,4}; wide.max_dropped_mass=.1;
 auto four=fit(s,t,{q},{},wide); ck(!four.ok,"top4 refuses actual >=.125 lost mass");
 wide.max_influences=8; auto eight=fit(s,t,{q},{},wide); check_status(eight,"top8 admits exact five influences");
 if(eight.ok) for(const auto &v:eight.surfaces[0].weights) ck(v.size()==5,"five kept weights");
 // Controlled top4 small mass: all q positions predominantly around bone0 with fifth <=.01.
 t.weights[0]={{0,.97},{1,.01},{2,.01},{3,.01}}; t.weights[1]={{0,.99},{4,.01},{0,0},{0,0}}; t.weights[2]={{0,1},{0,0},{0,0},{0,0}};
 wide.max_influences=4; wide.max_dropped_mass=.01; four=fit(s,t,{q},{},wide); check_status(four,"top4 admits bounded small discarded mass");
 if(four.ok) ck(std::abs(four.max_dropped_mass-.0025)<1e-12,"measured actual max dropped mass");
}
static void negatives() {
 const Body s=body(); const Surface g=patch(s); const Options o=options();
 auto reject=[&](const Result&r,const char*label){ck(!r.ok&&r.surfaces.empty(),label);};
 Body t=s; t.positions[0].x=std::numeric_limits<double>::quiet_NaN(); reject(fit(s,t,{g},{},o),"nonfinite body");
 t=s; t.faces[0]={1,0,2}; reject(fit(s,t,{g},{},o),"different index order");
 t=s; for(auto &x:t.positions)x.x=-x.x; reject(fit(s,t,{g},{},o),"inverted target frame");
 t=s; t.positions[1]=t.positions[0]; reject(fit(s,t,{g},{},o),"collapsed target frame");
 t=s; t.regions[0]=2; reject(fit(s,t,{g},{},o),"mismatched region");
 t=s; t.weights[0][0].second=-.2; reject(fit(s,t,{g},{},o),"negative target weight");
 t=s; t.weights[0][0].first=999; reject(fit(s,t,{g},{},o),"invalid source namespace");
 t=s; t.weights[0][0].second=.7; reject(fit(s,t,{g},{},o),"bad row sum");
 Options z=o; z.target_bind_map={1,1,4}; reject(fit(s,s,{g},{},z),"noninjective bind map");
 z=o; z.max_influences=6; reject(fit(s,s,{g},{},z),"invalid influence width");
 z=o; z.max_dropped_mass=1; reject(fit(s,s,{g},{},z),"invalid loss budget");
 Surface q=g; q.correspondence[0].anchor.bary={-.01,1,.01}; reject(fit(s,s,{q},{},o),"negative barycentric");
 q=g; q.correspondence[0].anchor.bary={.2,.2,.2}; reject(fit(s,s,{q},{},o),"sum mismatch");
 q=g; q.correspondence[0].anchor.face=20; reject(fit(s,s,{q},{},o),"bad face id");
 q=g; q.correspondence[0].anchor.region=1; reject(fit(s,s,{q},{},o),"bad semantic region");
 q=g; q.correspondence[0].anchor.offset=-.02; reject(fit(s,s,{q},{},o),"inside offset refused");
 q=g; q.positions[0].z+=.005; reject(fit(s,s,{q},{},o),"incorrect authored source reconstruction");
 q=g; q.uv[0]=q.uv[1]; reject(fit(s,s,{q},{},o),"degenerate tangent chart");
 q=g; q.faces[0]={0,0,1}; reject(fit(s,s,{q},{},o),"degenerate garment face");
 q=g; q.correspondence.pop_back(); reject(fit(s,s,{q},{},o),"missing vertex map");
 q=g; q.correspondence[0].rigid_group=0; reject(fit(s,s,{q},{},o),"missing rigid group");
 RigidGroup rg=badge_group(); Surface r=badge(s,rg); r.correspondence[0].rigid_group=-1; reject(fit(s,s,{r},{rg},o),"mixed rigid/flexible correspondence");
 r=badge(s,rg); r.positions[0].x+=1; reject(fit(s,s,{r},{rg},o),"rigid radius guard");
 reject(fit(s,s,{g},{rg},o),"unused rigid group");
 // Same exact source vertex, inconsistent explicit body anchor (still inside source tolerance), would split after scaling.
 q=g; q.correspondence[0].anchor.bary={.9999,.0001,0}; q.correspondence[0].anchor.offset=.02;
 z=o; z.source_match_tolerance=.0002; t=s; t.positions[1].y=1.3; reject(fit(s,t,{g,q},{},z),"authored seam split refusal");
}
int main(){ordinary_baseline();valid_controls();negatives();std::cout<<"OUTFIT_CORE checks="<<checks<<" failures="<<failures<<" seeded_scaled_rotated=600\n";return failures?1:0;}
