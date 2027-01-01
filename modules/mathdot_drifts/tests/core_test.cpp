#include "../drift_core.h"
#include <cassert>
#include <chrono>
#include <fstream>
#include <iomanip>
#include <iostream>
using namespace md_drift;
struct Block{double x,y,z,w,h,d;const char*kind;};
std::vector<Block> square={{6,-.1,5,12,.2,10,"stone"},{2.4,0.55,8.7,4.2,1.1,1.4,"wall"},{2.4,1.38,8.7,4.8,.24,3.1,"roof"},{.5,.53,8.0,.25,1.06,.25,"post"},{4.3,.53,8.0,.25,1.06,.25,"post"},{8.5,.10,7.4,2,.20,1.2,"step"},{8.5,.28,8.0,2,.16,1.2,"step"},{8.5,.46,8.6,2,.16,1.2,"step"},{8.5,.70,9.2,1.6,.30,1.25,"step"},{8.5,1.12,9.2,.75,.55,.75,"statue"},{8.5,1.65,9.2,.48,.52,.36,"statue"},{8.5,2.08,9.2,.37,.34,.35,"statue"},{11.65,.5,2.6,.4,1.0,4.8,"wall"}};
std::vector<Triangle> make_triangles(){std::vector<Triangle> t;for(auto&b:square){double x=b.x-b.w/2,X=b.x+b.w/2,y=b.y+b.h/2,z=b.z-b.d/2,Z=b.z+b.d/2;t.push_back({{x,y,z},{X,y,z},{X,y,Z}});t.push_back({{x,y,z},{X,y,Z},{x,y,Z}});}return t;}
void array(std::ostream&o,const std::vector<double>&v){o<<"[";for(size_t i=0;i<v.size();i++){if(i)o<<",";o<<v[i];}o<<"]";}
void field(std::ostream&o,const Grid&g){o<<"{\"nx\":"<<g.nx<<",\"nz\":"<<g.nz<<",\"spacing\":"<<g.dx;for(auto name:{"base","present","exposed","catchment"}){o<<",\""<<name<<"\":[";for(size_t i=0;i<g.c.size();i++){if(i)o<<",";auto&c=g.c[i];std::string n=name;o<<(n=="base"?c.base:n=="present"?c.present:n=="exposed"?c.exposed:c.catchment);}o<<"]";}o<<"}";}
int main(int argc,char**argv){
 auto start=std::chrono::steady_clock::now();auto tri=make_triangles();
 auto a=bake(96,80,.125,-.01,.95,tri),b=bake(96,80,.125,1.1,3,tri);assert(a.ok&&b.ok&&a.covered>100);
 for(auto *g:{&a.grid,&b.grid})for(int z=0;z<g->nz;z++)for(int x=0;x<g->nx;x++){double X=(x+.5)*g->dx,Z=(z+.5)*g->dx;g->c[id(*g,x,z)].catchment=.90+.13*std::sin(X*1.4+Z*.45)+.12*std::sin(Z*1.7-X*.8);}
 int checks=0;double max_err=0,max_depth=0,max_step=0;std::vector<double> d1(7680,0),d2(7680,0);
 std::ofstream f;if(argc>1){f.open(argv[1]);f<<std::setprecision(7)<<"{\"boxes\":[";for(size_t i=0;i<square.size();i++){auto&v=square[i];if(i)f<<",";f<<"{\"position\":["<<v.x<<","<<v.y<<","<<v.z<<"],\"size\":["<<v.w<<","<<v.h<<","<<v.d<<"],\"kind\":\""<<v.kind<<"\"}";}f<<"],\"fields\":[";field(f,a.grid);f<<",";field(f,b.grid);f<<"],\"frames\":[";}
 int frames=0;auto frame=[&](int i){if(!f)return;if(frames++)f<<",";f<<"{\"tick\":"<<i<<",\"depth\":[";array(f,d1);f<<",";array(f,d2);f<<"]}";};frame(0);
 double accumulated=0,melted=0,blown=0,accepted=0,stamp_shift=0,step_shift=0,max_foot_cut=0;
 for(int tick=1;tick<=220;tick++){
  Params p;p.dt=.2;p.wind_x=3.;p.wind_z=.6;p.wind_move=.14;p.precip=tick<=52?.040:0;p.melt=tick>64?.065:0;p.blow=tick>80?.06:0;
  std::vector<Stamp> stamps;if(tick==54){for(int k=0;k<12;k++)stamps.push_back({1.1+k*.56,3.9+.30*(k%2),.155,.60,1,0,1.6});}if(tick==57)stamps.push_back({8.5,7.4,.55,.5,0,-1});
  auto x=evolve(a.grid,d1,p,stamps),y=evolve(b.grid,d2,p,{});assert(x.ok&&y.ok);checks+=2;
  for(int k=0;k<7680;k++){assert(x.depth[k]>=-1e-8&&x.depth[k]<=.65000001&&y.depth[k]>=-1e-8&&y.depth[k]<=.65000001);assert(a.grid.c[k].exposed||x.depth[k]==0);assert(b.grid.c[k].exposed||y.depth[k]==0);checks+=3;
   max_depth=std::max({max_depth,x.depth[k],y.depth[k]});if(tick!=54&&tick!=57)max_step=std::max({max_step,std::abs(x.depth[k]-d1[k]),std::abs(y.depth[k]-d2[k])});}
  if(tick==54){stamp_shift=x.displaced;for(int k=0;k<7680;k++)max_foot_cut=std::max(max_foot_cut,d1[k]-x.depth[k]);assert(stamp_shift>0&&max_foot_cut>.15);checks++;}if(tick==57){step_shift=x.displaced;assert(step_shift>0);checks++;}
  max_err=std::max({max_err,std::abs(x.error),std::abs(y.error)});assert(std::abs(x.error)<1e-8&&std::abs(y.error)<1e-8);checks+=2;
  accepted+=x.accepted+y.accepted;melted+=x.melted+y.melted;blown+=x.blown+y.blown;d1=x.depth;d2=y.depth;accumulated=x.after+y.after;
  if(tick%4==0||tick==53||tick==54||tick==57)frame(tick);
 }
 assert(accumulated<1e-7);assert(std::abs(accepted-melted-blown-accumulated)<1e-7);assert(max_depth>.55);checks+=3;
 if(f)f<<"]}";
 Grid g{128,128,.15,{}};g.c.resize(128*128,{0,1,true,true});std::vector<double>d(g.c.size(),.5);std::vector<Stamp> crowd;for(int i=0;i<50;i++)crowd.push_back({.8+(i%10)*1.7,.8+(i/10)*3.2,.27,.18,1,0});
 Params p;p.dt=.1;p.wind_x=1;p.precip=.001;auto t0=std::chrono::steady_clock::now();double max_crowd=0;for(int i=0;i<20;i++){auto c=evolve(g,d,p,crowd);assert(c.ok&&c.displaced>0);assert(std::abs(c.error)<1e-8);max_crowd=std::max(max_crowd,std::abs(c.error));d=c.depth;checks+=2;}
 double elapsed=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t0).count();
 assert(!evolve(g,d,p,std::vector<Stamp>(65)).ok);auto bad=d;bad[0]=-1;assert(!evolve(g,bad,p,{}).ok);assert(!bake(129,40,.25,0,1,tri).ok);checks+=3;
 std::cout<<checks<<" checks; ground covered "<<a.covered<<" roof exposed "<<(7680-b.disabled-b.covered)<<" max depth "<<max_depth<<" max volume residual "<<max_err<<"m3 accepted "<<accepted<<" melt "<<melted<<" blow "<<blown<<" final "<<accumulated<<"m3; largest non-impact tick thickness change "<<max_step<<"m; foot max depth decrease "<<max_foot_cut<<"m, shifted "<<stamp_shift<<"m3, step impulse shifted "<<step_shift<<"m3\n";
 std::cout<<"50 stamps x20 on 128x128, mean "<<elapsed/20<<"ms worker-only, max residual "<<max_crowd<<"m3; total "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()<<"ms\n";
}
