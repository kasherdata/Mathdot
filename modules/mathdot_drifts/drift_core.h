#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <vector>
namespace md_drift {
inline bool finite(double v){return std::isfinite(v);}
struct V3{double x,y,z;};
struct Triangle{V3 a,b,c;};
struct Cell {double base=0,catchment=1;bool present=false,exposed=false;};
struct Grid{int nx=0,nz=0;double dx=.25;std::vector<Cell> c;bool valid()const{
 if(nx<1||nz<1||nx>128||nz>128||!finite(dx)||dx<.08||dx>4||c.size()!=size_t(nx*nz))return false;
 for(auto&a:c){if(!finite(a.base)||!finite(a.catchment)||a.catchment<0||a.catchment>3||(!a.present&&a.exposed))return false;}return true;}};
inline bool inside(const Grid&g,int x,int z){return x>=0&&x<g.nx&&z>=0&&z<g.nz;}
inline int id(const Grid&g,int x,int z){return z*g.nx+x;}
struct Bake {bool ok=false;Grid grid;int disabled=0,covered=0;};
inline Bake bake(int nx,int nz,double dx,double lower,double upper,const std::vector<Triangle>& tris){
 Bake out;out.grid={nx,nz,dx,{}};auto &g=out.grid;if(nx<1||nz<1||nx>128||nz>128||!finite(dx)||dx<.08||dx>4||!finite(lower)||!finite(upper)||lower>upper||tris.size()>250000)return out;
 g.c.resize(nx*nz);std::vector<double> high(nx*nz,-1e100);
 std::vector<double> support(nx*nz,-1e100);
 uint64_t queries=0;
 for(auto&t:tris){
  for(auto v:{t.a,t.b,t.c})if(!finite(v.x)||!finite(v.y)||!finite(v.z)||std::abs(v.x)>1e6||std::abs(v.y)>1e6||std::abs(v.z)>1e6)return out;
  double ux=t.b.x-t.a.x,uz=t.b.z-t.a.z,uy=t.b.y-t.a.y,vx=t.c.x-t.a.x,vz=t.c.z-t.a.z,vy=t.c.y-t.a.y,det=ux*vz-uz*vx;
  if(std::abs(det)<1e-12)continue;
  double cross_x=uy*vz-uz*vy,cross_z=ux*vy-uy*vx;
  bool walkable=std::abs(det)/std::sqrt(det*det+cross_x*cross_x+cross_z*cross_z)>=.24;
  int i0=std::max(0,int(std::floor(std::min({t.a.x,t.b.x,t.c.x})/dx))),i1=std::min(nx-1,int(std::floor(std::max({t.a.x,t.b.x,t.c.x})/dx)));
  int j0=std::max(0,int(std::floor(std::min({t.a.z,t.b.z,t.c.z})/dx))),j1=std::min(nz-1,int(std::floor(std::max({t.a.z,t.b.z,t.c.z})/dx)));
  if(i1<i0||j1<j0)continue;
  queries+=uint64_t(i1-i0+1)*(j1-j0+1);if(queries>30000000)return out;
  for(int j=j0;j<=j1;j++)for(int i=i0;i<=i1;i++){
   double px=(i+.5)*dx-t.a.x,pz=(j+.5)*dx-t.a.z,b=(px*vz-pz*vx)/det,c=(ux*pz-uz*px)/det;
   if(b>=-1e-9&&c>=-1e-9&&b+c<=1+1e-9){double y=t.a.y+b*uy+c*vy;int k=id(g,i,j);high[k]=std::max(high[k],y);
    if(walkable&&y>=lower&&y<=upper)support[k]=std::max(support[k],y);}
  }
 }
 for(int k=0;k<nx*nz;k++){if(support[k]<=-1e99){out.disabled++;continue;}g.c[k].base=support[k];g.c[k].present=true;g.c[k].exposed=high[k]<=support[k]+.015;if(!g.c[k].exposed)out.covered++;}
 out.ok=g.valid();return out;
}
struct Params {double dt=.1,precip=.0,melt=.0,blow=.0,wind_x=0,wind_z=0,slide=2,repose=.65,wind_move=.2,max_depth=.65;};
struct Stamp{double x=0,z=0,radius=.25,amount=.12,dir_x=0,dir_z=0,aspect=1;};
struct Result {bool ok=false;std::vector<double> depth;double before=0,after=0,accepted=0,not_deposited=0,melted=0,blown=0,displaced=0,remainder=0,error=0;int rejected_stamps=0;};
inline double sum(const std::vector<double>&d){double s=0;for(double v:d)s+=v;return s;}
inline Result evolve(const Grid&g,const std::vector<double>&old,const Params&p,const std::vector<Stamp>&stamps){
 Result r;if(!g.valid()||old.size()!=g.c.size()||stamps.size()>64)return r;
 for(double a:{p.dt,p.precip,p.melt,p.blow,p.wind_x,p.wind_z,p.slide,p.repose,p.wind_move,p.max_depth})if(!finite(a))return r;
 if(p.dt<0||p.dt>.25||p.precip<0||p.precip>1||p.melt<0||p.melt>1||p.blow<0||p.blow>20||std::abs(p.wind_x)>30||std::abs(p.wind_z)>30||p.slide<0||p.slide>20||p.repose<0||p.repose>3||p.wind_move<0||p.wind_move>1||p.max_depth<.01||p.max_depth>2)return r;
 for(size_t i=0;i<old.size();i++)if(!finite(old[i])||old[i]<0||old[i]>p.max_depth+1e-9||(!g.c[i].exposed&&old[i]!=0))return r;
 for(auto&s:stamps){for(double a:{s.x,s.z,s.radius,s.amount,s.dir_x,s.dir_z,s.aspect})if(!finite(a))return r;if(s.radius<=0||s.radius>2||s.amount<0||s.amount>2||std::abs(s.x)>1e6||std::abs(s.z)>1e6||std::abs(s.dir_x)>1e3||std::abs(s.dir_z)>1e3||s.aspect<1||s.aspect>2.5)return r;}
 r.depth=old;r.before=sum(old);auto&d=r.depth;
 for(size_t k=0;k<d.size();k++)if(g.c[k].exposed){
  double requested=p.precip*p.dt*g.c[k].catchment;
  double accepted=std::min(requested,std::max(0.,p.max_depth-d[k]));d[k]+=accepted;r.accepted+=accepted;r.not_deposited+=requested-accepted;
  double melt=std::min(d[k],p.melt*p.dt);d[k]-=melt;r.melted+=melt;
  double blow=d[k]*(1-std::exp(-p.blow*p.dt));d[k]-=blow;r.blown+=blow;
 }
 // Stamps displace material into a nearby annulus; preserve residual at donor if no receiving capacity.
 for(auto&s:stamps){
  std::vector<std::pair<int,double>> donors,receivers;
  int i0=std::clamp(int(std::floor((s.x-s.radius*s.aspect-2*g.dx)/g.dx)),0,g.nx-1),i1=std::clamp(int(std::floor((s.x+s.radius*s.aspect+2*g.dx)/g.dx)),0,g.nx-1);
  int j0=std::clamp(int(std::floor((s.z-s.radius*s.aspect-2*g.dx)/g.dx)),0,g.nz-1),j1=std::clamp(int(std::floor((s.z+s.radius*s.aspect+2*g.dx)/g.dx)),0,g.nz-1);
  double removed=0,weight=0,dir=std::hypot(s.dir_x,s.dir_z);double ux=dir>1e-9?s.dir_x/dir:1.,uz=dir>1e-9?s.dir_z/dir:0.;
  for(int z=j0;z<=j1;z++)for(int x=i0;x<=i1;x++){int k=id(g,x,z);if(!g.c[k].exposed)continue;double vx=(x+.5)*g.dx-s.x,vz=(z+.5)*g.dx-s.z,radial=std::hypot(vx,vz),dist=std::hypot((vx*ux+vz*uz)/s.aspect,-vx*uz+vz*ux);
   // Only redistribute on same approximate support height as exposed center.
   int cx=int(std::floor(s.x/g.dx)),cz=int(std::floor(s.z/g.dx));if(!inside(g,cx,cz)||!g.c[id(g,cx,cz)].exposed||std::abs(g.c[k].base-g.c[id(g,cx,cz)].base)>.2)continue;
   if(dist<s.radius){double q=std::clamp((dist/s.radius-.35)/.65,0.,1.);double cut=std::min(d[k],s.amount*(1-q*q*(3-2*q)));if(cut>0){donors.emplace_back(k,cut);d[k]-=cut;removed+=cut;}}
   else if(dist<s.radius+2*g.dx&&d[k]<p.max_depth){double w=(1-(dist-s.radius)/(2*g.dx))*(dir>1e-9?std::max(.15,1+.7*(vx*s.dir_x+vz*s.dir_z)/(radial*dir)):1.);receivers.emplace_back(k,w);weight+=w;}
  }
  if(removed==0){r.rejected_stamps++;continue;}
  double deposited=0;
  for(auto&v:receivers){double add=std::min(p.max_depth-d[v.first],removed*v.second/weight);d[v.first]+=add;deposited+=add;}
  double residual=std::max(0.,removed-deposited);for(auto&v:donors)d[v.first]+=residual*v.second/removed;
  r.displaced+=deposited;r.remainder+=residual;
 }
 // Two-phase flux. Each donor normalized by available depth; receiver scaled by its old free capacity.
 std::vector<std::array<double,4>> flux(d.size());std::vector<double> incoming(d.size(),0),factor(d.size(),1);
 const int ox[4]={1,-1,0,0},oz[4]={0,0,1,-1};
 for(int z=0;z<g.nz;z++)for(int x=0;x<g.nx;x++){
  int k=id(g,x,z);if(!g.c[k].exposed||d[k]<=0)continue;double total=0;
  for(int q=0;q<4;q++){int ex=x+ox[q],ez=z+oz[q];if(!inside(g,ex,ez))continue;int j=id(g,ex,ez);if(!g.c[j].exposed)continue;
   double diff=g.c[k].base+d[k]-g.c[j].base-d[j];
   // Advection uphill only for small potential differences; no roof climb.
   double wind=std::max(0.,p.wind_x*ox[q]+p.wind_z*oz[q]);
   double proposed=p.dt*(p.slide*std::max(0.,diff-p.repose*g.dx)+p.wind_move*wind*d[k]/g.dx*(diff>=-.15?1.:0.));
   flux[k][q]=proposed;total+=proposed;
  }
  double scale=total>0?std::min(1.,std::min(.7*d[k],.20*p.dt)/total):0;
  for(int q=0;q<4;q++)if(flux[k][q]>0){flux[k][q]*=scale;incoming[id(g,x+ox[q],z+oz[q])]+=flux[k][q];}
 }
 for(size_t k=0;k<d.size();k++)if(incoming[k]>0)factor[k]=std::min(1.,std::min(std::max(0.,p.max_depth-d[k]),.20*p.dt)/incoming[k]);
 for(int z=0;z<g.nz;z++)for(int x=0;x<g.nx;x++){int k=id(g,x,z);for(int q=0;q<4;q++)if(flux[k][q]>0){int j=id(g,x+ox[q],z+oz[q]);double f=flux[k][q]*factor[j];d[k]-=f;d[j]+=f;}}
 for(size_t k=0;k<d.size();k++)if(!finite(d[k])||d[k]<-1e-9||d[k]>p.max_depth+1e-9||(!g.c[k].exposed&&d[k]!=0))return r;
 r.after=sum(d);r.error=(r.after-r.before-r.accepted+r.melted+r.blown)*g.dx*g.dx;r.before*=g.dx*g.dx;r.after*=g.dx*g.dx;r.accepted*=g.dx*g.dx;r.not_deposited*=g.dx*g.dx;r.melted*=g.dx*g.dx;r.blown*=g.dx*g.dx;r.displaced*=g.dx*g.dx;r.remainder*=g.dx*g.dx;r.ok=true;return r;
}
inline double corner_depth(const Grid&g,const std::vector<double>&d,int cx,int cz,int vx,int vz){
 double s=0,n=0;int k=id(g,cx,cz);for(int z=vz-1;z<=vz;z++)for(int x=vx-1;x<=vx;x++)if(inside(g,x,z)){int j=id(g,x,z);if(g.c[j].present&&!g.c[j].exposed&&std::abs(g.c[j].base-g.c[k].base)<.002)return 0;if(g.c[j].exposed&&std::abs(g.c[j].base-g.c[k].base)<.002){s+=d[j];n++;}}return n?s/n:0;
}
}
