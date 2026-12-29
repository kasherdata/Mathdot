// Original synthetic material-aware LOD witness, links exact vendored meshoptimizer.
// No engine patch or external assets.
#include "meshoptimizer.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>
#include <vector>
constexpr double PI=3.14159265358979323846;
struct V{double x,y,z;};
V norm(V a){double d=std::sqrt(a.x*a.x+a.y*a.y+a.z*a.z);return {a.x/d,a.y/d,a.z/d};}
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
struct Vertex{float p[3],n[3],u,v;};
struct Mesh{std::vector<Vertex>v;std::vector<unsigned>i;};
Mesh make(int geom,int warp,int seed){Mesh m;int S=33;double phase=0.37*seed;
 for(int j=0;j<S;j++)for(int i=0;i<S;i++){double u=double(i)/(S-1),v=double(j)/(S-1),x=2*u-1,y=2*v-1,z=0,dx=0,dy=0;
 if(geom==1){z=.2*(1-x*x-y*y);dx=-.4*x;dy=-.4*y;}
 if(geom==2){z=.17*std::sin(PI*x*1.1+phase)*std::cos(PI*y*1.2);dx=.17*PI*1.1*std::cos(PI*x*1.1+phase)*std::cos(PI*y*1.2);dy=-.17*PI*1.2*std::sin(PI*x*1.1+phase)*std::sin(PI*y*1.2);}
 if(geom==3){z=.06*std::sin(3*PI*x+phase)*std::cos(2*PI*y);dx=.18*PI*std::cos(3*PI*x+phase)*std::cos(2*PI*y);dy=-.12*PI*std::sin(3*PI*x+phase)*std::sin(2*PI*y);}
 V n=norm({-dx,-dy,1});double U=u,W=v;
 if(warp==1){U+=.11*std::sin(PI*u)*std::sin(2*PI*v+phase);W+=.09*std::sin(PI*v)*std::sin(2*PI*u+phase);}
 if(warp==2){U+=.065*std::sin(PI*u)*std::sin(4*PI*v+phase);W+=.065*std::sin(PI*v)*std::sin(4*PI*u-phase);}
 if(warp==3){U+=.085*std::sin(PI*u)*std::sin(3*PI*v+phase);W+=.095*std::sin(PI*v)*std::sin(2*PI*u-phase);}
 m.v.push_back({{float(x),float(y),float(z)},{float(n.x),float(n.y),float(n.z)},float(U),float(W)});
 }
 for(int j=0;j<S-1;j++)for(int i=0;i<S-1;i++){unsigned a=j*S+i,b=a+1,c=a+S,d=c+1;if((i+j+seed)&1){m.i.insert(m.i.end(),{a,b,c,b,d,c});}else{m.i.insert(m.i.end(),{a,b,d,a,d,c});}}return m;}
struct Material{int kind;double freq;double au,av;};
Material mat(int kind, int seed=0){if(kind<3){double angle=.31*seed+1.17*kind,freq=3+((seed*7+kind*3)%11);return{kind,freq,std::cos(angle),std::sin(angle)};}if(kind==3)return{kind,6,1,0};return{kind,1,1,0};}
double tex(Material m,double u,double v){if(m.kind==3)return .5+.23*std::sin(2*PI*m.freq*u)+.23*std::sin(2*PI*m.freq*v);if(m.kind==4)return .5;return .5+.44*std::sin(2*PI*m.freq*(m.au*u+m.av*v));}
struct Lods{std::vector<std::vector<unsigned>>idx;std::vector<double>err;double ms;};
Lods simplify(const Mesh&m,Material M,int mode){
 // mode 0: actual Godot weights: normals + zero-weight unused colors; 1,2,3: isotropic UV weights 1,4,8; 4: authored material gradient with regularizer and comparable energy to isotropic UV4.
 double xx=0,xy=0,yy=0;for(int J=0;J<24;J++)for(int I=0;I<24;I++){double u=(I+.5)/24,v=(J+.5)/24,h=1e-5;double a=(tex(M,u+h,v)-tex(M,u-h,v))/(2*h),b=(tex(M,u,v+h)-tex(M,u,v-h))/(2*h);xx+=a*a;xy+=a*b;yy+=b*b;}double th=.5*std::atan2(2*xy,xx-yy),gx=std::cos(th),gy=std::sin(th);
 std::vector<float> att(m.v.size()*(mode?8:6));
 for(size_t j=0;j<m.v.size();j++){const Vertex&v=m.v[j];size_t a=j*(mode?8:6);for(int i=0;i<3;i++)att[a+i]=v.n[i];for(int i=3;i<6;i++)att[a+i]=0;
 if(mode){double x=v.u,y=v.v;if(mode==4&&M.kind<3){ // estimated covariance from actual procedural material samples, not analytic direction.
 x=std::sqrt(1.9)*(gx*v.u+gy*v.v);y=std::sqrt(.1)*(-gy*v.u+gx*v.v);}
 if(mode==4&&M.kind==4)x=y=0;
 att[a+6]=float(x);att[a+7]=float(y);}
 }
 float w=mode==1?1.f:mode==3?8.f:4.f;
 std::array<float,8> weights{1,1,1,0,0,0,w,w};Lods L;auto current=m.i;float cumulative=0,scale=meshopt_simplifyScale(m.v[0].p,m.v.size(),sizeof(Vertex));auto start=std::chrono::steady_clock::now();
 for(int stage=0;stage<3;stage++){unsigned target=std::max(12u,unsigned(current.size()/6)*3u);std::vector<unsigned>out(current.size());float step=0;size_t k=meshopt_simplifyWithAttributes(out.data(),current.data(),current.size(),m.v[0].p,m.v.size(),sizeof(Vertex),att.data(),sizeof(float)*(mode?8:6),weights.data(),mode?8:6,nullptr,target,1.f,meshopt_SimplifySparse|meshopt_SimplifyLockBorder|meshopt_SimplifyPrune,&step);out.resize(k);
 if(k==0||k>=current.size()*.75){L.idx.push_back(current);L.err.push_back(cumulative*scale);continue;}cumulative=std::max(cumulative*1.5f,step);if(cumulative>1){L.idx.push_back(current);L.err.push_back(cumulative*scale);continue;}L.idx.push_back(out);L.err.push_back(cumulative*scale);current=out;}
 L.ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();return L;
}
struct Pix{float z=-1e10f,u=0,v=0,tex=0,shade=0,spec=0;V n{0,0,0};bool hit=false;};
struct SV{double x,y,z,u,v;V n;};
struct Image{int N;std::vector<Pix>p;};
Image render(const Mesh&m,const std::vector<unsigned>&ind,Material M,double yaw,double pitch,int N){
 Image im{N,std::vector<Pix>(N*N)};double cy=std::cos(yaw),sy=std::sin(yaw),cp=std::cos(pitch),sp=std::sin(pitch);
 V camera{sy*cp,sp,cy*cp},light=norm({.25,.3,1}),half=norm({camera.x+light.x,camera.y+light.y,camera.z+light.z});
 std::vector<SV>v;v.reserve(m.v.size());
 for(const auto&a:m.v){double X=cy*a.p[0]-sy*a.p[2],zz=sy*a.p[0]+cy*a.p[2],Y=cp*a.p[1]-sp*zz,Z=sp*a.p[1]+cp*zz;
 v.push_back({(X/2.75+.5)*N,(Y/2.75+.5)*N,Z,a.u,a.v,{a.n[0],a.n[1],a.n[2]}});}
 for(size_t i=0;i<ind.size();i+=3){const SV&a=v[ind[i]],&b=v[ind[i+1]],&c=v[ind[i+2]];double den=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);if(std::abs(den)<1e-12)continue;
 int xmin=std::clamp(int(std::floor(std::min({a.x,b.x,c.x}))),0,N-1),xmax=std::clamp(int(std::ceil(std::max({a.x,b.x,c.x}))),0,N-1),ymin=std::clamp(int(std::floor(std::min({a.y,b.y,c.y}))),0,N-1),ymax=std::clamp(int(std::ceil(std::max({a.y,b.y,c.y}))),0,N-1);
 for(int y=ymin;y<=ymax;y++)for(int x=xmin;x<=xmax;x++){double p=x+.5,q=y+.5,A=((b.y-c.y)*(p-c.x)+(c.x-b.x)*(q-c.y))/den,B=((c.y-a.y)*(p-c.x)+(a.x-c.x)*(q-c.y))/den,C=1-A-B;if(A< -1e-10||B< -1e-10||C< -1e-10)continue;
 double z=A*a.z+B*b.z+C*c.z;Pix& d=im.p[y*N+x];if(z<=d.z)continue;V n=norm({A*a.n.x+B*b.n.x+C*c.n.x,A*a.n.y+B*b.n.y+C*c.n.y,A*a.n.z+B*b.n.z+C*c.n.z});
 double u=A*a.u+B*b.u+C*c.u,w=A*a.v+B*b.v+C*c.v,T=tex(M,u,w),spec=std::pow(std::max(0.,dot(n,half)),64),shade=std::clamp(T*(.25+.65*std::max(0.,dot(n,light)))+.22*spec,0.,1.);
 d={float(z),float(u),float(w),float(T),float(shade),float(spec),n,true};
 }}
 return im;
}
struct Metrics{double texture=0,screen=0,normal=0,spec=0,depth=0;uint64_t common=0,uni=0,mismatch=0,screenN=0;};
Metrics compare(const Image&A,const Image&B){Metrics r;int N=A.N;for(size_t i=0;i<A.p.size();i++){const Pix&a=A.p[i],&b=B.p[i];if(a.hit||b.hit)r.uni++;if(a.hit!=b.hit)r.mismatch++;if(a.hit&&b.hit){r.common++;r.texture+=(a.tex-b.tex)*(a.tex-b.tex);r.normal+=std::max(0.,2*(1-dot(a.n,b.n)));r.spec+=(a.spec-b.spec)*(a.spec-b.spec);r.depth+=(a.z-b.z)*(a.z-b.z);}}
 // 2x2 box filtered output pixels (synthetic sample-domain antialiasing).
 for(int y=0;y<N;y+=2)for(int x=0;x<N;x+=2){double a=0,b=0;for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++){const Pix&p=A.p[(y+dy)*N+x+dx],&q=B.p[(y+dy)*N+x+dx];a+=p.hit?p.shade:.04;b+=q.hit?q.shade:.04;}r.screen+=(a-b)*(a-b)/16;r.screenN++;}return r;}
void add(Metrics&a,const Metrics&b){a.texture+=b.texture;a.screen+=b.screen;a.normal+=b.normal;a.spec+=b.spec;a.depth+=b.depth;a.common+=b.common;a.uni+=b.uni;a.mismatch+=b.mismatch;a.screenN+=b.screenN;}

struct Direct{std::vector<unsigned> idx;float error;};
Direct direct(const Mesh&m,Material M,int mode,unsigned target){
 double xx=0,xy=0,yy=0;for(int J=0;J<24;J++)for(int I=0;I<24;I++){double u=(I+.5)/24,v=(J+.5)/24,h=1e-5;double a=(tex(M,u+h,v)-tex(M,u-h,v))/(2*h),b=(tex(M,u,v+h)-tex(M,u,v-h))/(2*h);xx+=a*a;xy+=a*b;yy+=b*b;}double th=.5*std::atan2(2*xy,xx-yy),gx=std::cos(th),gy=std::sin(th);
 std::vector<float>att(m.v.size()*(mode?8:6));for(size_t j=0;j<m.v.size();j++){const Vertex&v=m.v[j];size_t a=j*(mode?8:6);for(int i=0;i<3;i++)att[a+i]=v.n[i];if(mode){double x=v.u,y=v.v;if(mode==4){x=std::sqrt(1.9)*(gx*v.u+gy*v.v);y=std::sqrt(.1)*(-gy*v.u+gx*v.v);}att[a+6]=float(x);att[a+7]=float(y);}}
 float w=mode==1?1.f:mode==3?8.f:4.f;std::array<float,8>weights{1,1,1,0,0,0,w,w};Direct d{std::vector<unsigned>(m.i.size()),0};
 size_t n=meshopt_simplifyWithAttributes(d.idx.data(),m.i.data(),m.i.size(),m.v[0].p,m.v.size(),sizeof(Vertex),att.data(),sizeof(float)*(mode?8:6),weights.data(),mode?8:6,nullptr,target*3,1.f,meshopt_SimplifySparse|meshopt_SimplifyLockBorder|meshopt_SimplifyPrune,&d.error);d.idx.resize(n);d.error*=meshopt_simplifyScale(m.v[0].p,m.v.size(),sizeof(Vertex));return d;}
size_t unique_count(const Mesh&m,const std::vector<unsigned>&idx){std::vector<bool>seen(m.v.size());size_t n=0;for(auto i:idx)if(!seen[i]){seen[i]=true;n++;}return n;}
int main(){std::cout<<"warp,seed,material,mode,target,triangles,unique_vertices,lod_error,screen_rmse,texture_rmse,silhouette_mismatch,common_samples\n";std::cout<<std::setprecision(10);for(int warp=1;warp<=3;warp++)for(int seed=3;seed<=8;seed++){Mesh m=make(0,warp,seed);for(int material=0;material<3;material++){auto M=mat(material,seed);std::vector<std::array<double,2>>views{{0,0},{.55,.25},{1.0,-.3}};std::vector<Image>ref;for(auto v:views)ref.push_back(render(m,m.i,M,v[0],v[1],96));for(int mode=0;mode<5;mode++)for(unsigned target:{1024u,896u,768u,640u,512u,448u,384u,320u,256u,224u,192u,160u,128u}){auto d=direct(m,M,mode,target);Metrics q;for(size_t k=0;k<views.size();k++){auto v=views[k];add(q,compare(ref[k],render(m,d.idx,M,v[0],v[1],96)));}std::cout<<warp<<","<<seed<<","<<material<<","<<mode<<","<<target<<","<<d.idx.size()/3<<","<<unique_count(m,d.idx)<<","<<d.error<<","<<std::sqrt(q.screen/q.screenN)<<","<<std::sqrt(q.texture/q.common)<<","<<double(q.mismatch)/q.uni<<","<<q.common<<"\n";}}}}
