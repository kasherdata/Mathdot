#include "../outfit_core.h"
#include <fstream>
#include <iostream>
using namespace mathdot_outfit;
struct Reference { std::vector<V3> p; std::vector<std::array<double,3>> w; };
std::istream &operator>>(std::istream &in,V3 &v) { return in>>v.x>>v.y>>v.z; }
int main(int argc,char**argv) {
 if(argc!=2) return 2;
 std::ifstream in(argv[1]); int cases=0; in>>cases;
 if(cases!=18) return 2;
 int checks=0,failures=0; double maxp=0,maxw=0,maxrigid=0;
 auto ck=[&](bool ok,const char *msg){++checks;if(!ok){++failures;if(failures<25)std::cerr<<"FAIL "<<msg<<'\n';}};
 for(int c=0;c<cases;c++) {
  int width=0,n=0,nt=0;in>>width>>n>>nt;if((width!=4&&width!=8)||n!=16||nt!=16)return 2;
  Body s,t;s.positions.resize(n);t.positions.resize(n);t.weights.resize(n);
  for(int j=0;j<n;j++) {in>>s.positions[j]>>t.positions[j];for(int k=0;k<4;k++){int bone=0;double w=0;in>>bone>>w;t.weights[j].emplace_back(bone,w);}}
  for(int j=0;j<nt;j++) {Tri f{};int r=0;in>>f[0]>>f[1]>>f[2]>>r;s.faces.push_back(f);t.faces.push_back(f);s.regions.push_back(r);t.regions.push_back(r);}
  int ns=0;in>>ns;if(ns!=3)return 2;
  std::vector<Surface> g(ns);std::vector<Reference> ref(ns);
  for(int si=0;si<ns;si++) {
   int nv=0,nf=0;in>>nv>>nf;if(nv!=(si==0?18:4)||nf!=(si==0?16:2))return 2;
   g[si].positions.resize(nv);g[si].source_normals.resize(nv);g[si].uv.resize(nv);g[si].correspondence.resize(nv);ref[si].p.resize(nv);ref[si].w.resize(nv);
   for(int v=0;v<nv;v++) {
    auto &m=g[si].correspondence[v];
    in>>g[si].positions[v]>>g[si].source_normals[v]>>g[si].uv[v].x>>g[si].uv[v].y>>m.anchor.face>>m.anchor.bary>>m.anchor.offset>>m.anchor.region>>m.rigid_group>>ref[si].p[v]>>ref[si].w[v][0]>>ref[si].w[v][1]>>ref[si].w[v][2];
    m.anchor.offset=double(float(m.anchor.offset));
   }
   for(int j=0;j<nf;j++){Tri f{}; in>>f[0]>>f[1]>>f[2];g[si].faces.push_back(f);}
  }
  int ng=0;in>>ng;if(ng!=2)return 2;std::vector<RigidGroup> groups(ng);
  for(auto &gr:groups){in>>gr.anchor.face>>gr.anchor.bary>>gr.anchor.offset>>gr.anchor.region>>gr.body_bind;gr.anchor.offset=double(float(gr.anchor.offset));}
  if(!in)return 2;
  Options options;options.max_influences=width;options.target_bind_map={2,0,1};options.destination_bind_count=3;options.max_dropped_mass=.005;options.source_match_tolerance=.0003;options.max_rigid_radius=.3;
  auto r=fit(s,t,g,groups,options);ck(r.ok,"decoded ArrayMesh original fixture fits");if(!r.ok){std::cerr<<r.reason<<'\n';continue;}
  ck(r.rigid_vertices==8&&r.max_dropped_mass==0,"fit counters");
  for(int si=0;si<ns;si++)for(size_t j=0;j<g[si].positions.size();j++){
   const auto &d=r.surfaces[si];double pe=(d.positions[j]-ref[si].p[j]).norm();maxp=std::max(maxp,pe);ck(pe<5e-7,"decoded native reference position");
   double got[3]={};for(auto p:d.weights[j]){if(p.first<0||p.first>=3)return 2;got[p.first]+=p.second;}
   for(int k=0;k<3;k++){double we=std::abs(got[k]-ref[si].w[j][k]);maxw=std::max(maxw,we);ck(we<2e-7,"decoded native reference weight");}
   auto n=d.normals[j];auto tt=d.tangents[j];V3 tang={tt[0],tt[1],tt[2]};ck(std::abs(n.norm()-1)<1e-12&&std::abs(tang.norm()-1)<1e-12&&std::abs(n.dot(tang))<1e-12,"normal tangent orthonormal");
   if(si>0)for(size_t k=0;k<g[si].positions.size();k++){double error=std::abs((d.positions[j]-d.positions[k]).norm()-(g[si].positions[j]-g[si].positions[k]).norm());maxrigid=std::max(maxrigid,error);ck(error<1e-12,"rigid distance");}
  }
  ck((r.surfaces[0].positions[0]-r.surfaces[0].positions[16]).norm()==0&&(r.surfaces[0].positions[1]-r.surfaces[0].positions[17]).norm()==0,"exact duplicated UV seam");
 }
 std::cout<<"OUTFIT_ARRAYMESH_REPLAY cases="<<cases<<" checks="<<checks<<" failures="<<failures<<" max_position_error_m="<<maxp<<" max_weight_error="<<maxw<<" max_rigid_error_m="<<maxrigid<<'\n';
 return failures?1:0;
}
