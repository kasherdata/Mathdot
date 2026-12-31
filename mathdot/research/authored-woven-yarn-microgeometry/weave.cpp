#include <algorithm>
#include <array>
#include <vector>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <random>
using namespace std;
constexpr double PI=3.141592653589793, W=16., CROSS=.40, A=.135, EMBOSS=.055, ZMIN=-.26,ZMAX=.32;
struct V{double x,y,z;V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}V operator*(double s)const{return{x*s,y*s,z*s};}V operator/(double s)const{return{x/s,y/s,z/s};}};
static double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}static V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}static V norm(V a){double d=sqrt(dot(a,a));return d>1e-12?a/d:V{0,0,1};}
static V prod(V a,V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}static double clamp01(double x){return clamp(x,0.,1.);}static double lin(double v){return v<=.04045?v/12.92:pow((v+.055)/1.055,2.4);}
static V srgb(double r,double g,double b){return{lin(r),lin(g),lin(b)};}
struct Ray{V o,d;};struct Segment{double x0,x1,z0,m;double co[7]{},cm[7]{},zo[7]{},zm[7]{};};
struct Fiber{double off,rw,rz;};
struct Geom{vector<Segment> seg[2][16];vector<Fiber> fibers;int q;};
struct Hit{double t=1e100;V p{},n{},tangent{},color{};int family=-1,lane=-1,fiber=-1;bool ok=false;};
struct Stats{uint64_t rays=0,shadow_rays=0,hits=0,shadow_hits=0,ellipse_tests=0,height_samples=0;};
static Geom geoms[3];static bool init=false;static int mapN=0;
struct Top{float h,nx,ny,nz,tx,ty,tz,r,g,b,mask,family;};static vector<Top> top;static_assert(sizeof(Top)==12*sizeof(float));
static bool motif(int i,int j){
 double x=(i%8)-3.5,y=(j%8)-3.5;double d=abs(x)+abs(y);
 return (d<=3.1&&d>=1.1)||(abs(x)>=2.4&&abs(y)>=2.4);
}
static bool warp_top(int i,int j){bool satin=((i+2*j)%5)!=0;return motif(i,j)?!satin:satin;}
static double zcross(int f,int lane,int c){int i=f==0?c:lane,j=f==0?lane:c;bool over=f==0?warp_top(i,j):!warp_top(i,j);return (motif(i,j)?EMBOSS:0)+(over?A:-A);}
static double smooth(double x){x=clamp01(x);return x*x*x*(x*(x*6-15)+10);}
static void make(Geom &g,int nf,int q){
 g.q=q;
 if(nf==1)g.fibers.push_back({0,.385,.10});
 else if(nf==3)for(int k=0;k<3;k++){double o=(k-1)*.18;g.fibers.push_back({o,.205,.095*sqrt(max(.1,1-(o/.43)*(o/.43)))});}
 else{g.fibers.push_back({0,.145,.085});for(int k=0;k<6;k++)g.fibers.push_back({0,.145,.075});}
 for(int f=0;f<2;f++)for(int j=0;j<16;j++){
  auto &s=g.seg[f][j];
  auto at=[&](int k,double u){if(nf!=7)return array<double,2>{g.fibers[k].off,0};if(k==0)return array<double,2>{0,0};double th=2*PI*u/2.6+2*PI*(k-1)/6+j*.37+f*.81;return array<double,2>{.24*cos(th),.035*sin(th)};};
  auto add=[&](double x0,double x1,double z0,double z1){
   if(x1<=x0)return;int pieces=nf==7?max(1,(int)ceil((x1-x0)/.07)):1;
   for(int p=0;p<pieces;p++){
    double a=double(p)/pieces,b=double(p+1)/pieces;Segment v{x0+a*(x1-x0),x0+b*(x1-x0),z0+a*(z1-z0),(z1-z0)/(x1-x0)};double len=v.x1-v.x0;
    for(int k=0;k<nf;k++){auto c=at(k,v.x0),d=at(k,v.x1);v.co[k]=c[0];v.cm[k]=(d[0]-c[0])/len;v.zo[k]=c[1];v.zm[k]=(d[1]-c[1])/len;}
    s.push_back(v);
   }
  };
  for(int i=0;i<16;i++){double z0=zcross(f,j,i);double start=i==0?0:i+.5-CROSS,end=i==15?W:i+.5+CROSS;add(start,end,z0,z0);
   if(i<15){double next=i+1.5-CROSS,z1=zcross(f,j,i+1);for(int k=0;k<q;k++){double a=double(k)/q,b=double(k+1)/q;add(end+a*(next-end),end+b*(next-end),z0+(z1-z0)*smooth(a),z0+(z1-z0)*smooth(b));}}
  }
 }
}
static void setupgeom(){if(init)return;make(geoms[0],1,4);make(geoms[1],3,8);make(geoms[2],7,16);init=true;}
static bool clip(double o,double d,double lo,double hi,double &a,double &b){if(abs(d)<1e-14)return o>=lo&&o<=hi;double x=(lo-o)/d,y=(hi-o)/d;if(x>y)swap(x,y);a=max(a,x);b=min(b,y);return a<=b;}
static V yarncolor(int family,int lane,int fiber,double u,int nf){
 V b=family==0?srgb(.105,.285,.31):srgb(.87,.66,.29);
 double q=1+.025*sin(2*PI*u/3.7+lane*.8)+.035*sin((fiber+.5)*2.5+lane*.4);
 if(nf==1)q=1+.025*sin(2*PI*u/3.7+lane*.8);
 return b*q;
}
static Hit trace(const Geom &g,Ray r,double t0,double t1,Stats *st){
 Hit hit;double a=t0,b=t1;if(!clip(r.o.x,r.d.x,0,W,a,b)||!clip(r.o.y,r.d.y,0,W,a,b)||!clip(r.o.z,r.d.z,ZMIN,ZMAX,a,b))return hit;
 for(int f=0;f<2;f++){
  double oa=f==0?r.o.x:r.o.y,da=f==0?r.d.x:r.d.y,ob=f==0?r.o.y:r.o.x,db=f==0?r.d.y:r.d.x;
  double cb0=ob+db*a,cb1=ob+db*b;int v0=max(0,(int)ceil(min(cb0,cb1)-.385-.5)),v1=min(15,(int)floor(max(cb0,cb1)+.385-.5));
  for(int j=v0;j<=v1;j++){
   double aa=a,bb=min(b,hit.t),center=j+.5;if(!clip(ob,db,center-.385,center+.385,aa,bb))continue;
   double l0=oa+da*aa,l1=oa+da*bb,L=min(l0,l1),U=max(l0,l1);auto &segs=g.seg[f][j];
   auto it=lower_bound(segs.begin(),segs.end(),L,[](const Segment&s,double x){return s.x1<x;});
   for(;it!=segs.end()&&it->x0<=U;it++){
    auto &s=*it;double sa=aa,sb=min(bb,hit.t);if(!clip(oa,da,s.x0,s.x1,sa,sb))continue;
    for(int k=0;k<(int)g.fibers.size();k++){
     const auto &fi=g.fibers[k];double fa=sa,fb=sb,cm=s.cm[k],zm=s.m+s.zm[k];double co=ob-center-s.co[k]-cm*(oa-s.x0),cd=db-cm*da;if(!clip(co,cd,-fi.rw,fi.rw,fa,fb))continue;
     if(st)st->ellipse_tests++;
     // Stable local ray origin at clipped segment entry, then quadratic in nonnegative tau.
     double u=(co+cd*fa)/fi.rw,v=(r.o.z+r.d.z*fa-(s.z0+s.zo[k]+zm*(oa+da*fa-s.x0)))/fi.rz;
     double du=cd/fi.rw,dv=(r.d.z-zm*da)/fi.rz,Q=du*du+dv*dv,B=2*(u*du+v*dv),C=u*u+v*v-1,dt;
     if(C<=0)dt=0;else if(Q<1e-22)continue;else{double D=B*B-4*Q*C;if(D<0)continue;double sq=sqrt(max(0.,D));double root=-.5*(B+copysign(sq,B));double x=root/Q,y=abs(root)>1e-22?C/root:(-B+sq)/(2*Q);if(x>y)swap(x,y);if(y<0)continue;dt=max(0.,x);}
     double t=fa+dt;if(t>fb+1e-10||t>=hit.t)continue;
     V p=r.o+r.d*t;double along=f==0?p.x:p.y,across=f==0?p.y:p.x;double dz=p.z-(s.z0+s.zo[k]+zm*(along-s.x0));double localc=center+s.co[k]+cm*(along-s.x0);double gy=(across-localc)/(fi.rw*fi.rw),gz=dz/(fi.rz*fi.rz),ga=-zm*gz-cm*gy;
     V nn=f==0?V{ga,gy,gz}:V{gy,ga,gz};V tt=f==0?V{1,cm,zm}:V{cm,1,zm};
     if(abs(along)<1e-8&&dt==0)nn=f==0?V{-1,0,0}:V{0,-1,0};if(abs(along-W)<1e-8&&dt==0)nn=f==0?V{1,0,0}:V{0,1,0};
     hit={t,p,norm(nn),norm(tt),yarncolor(f,j,k,along,g.fibers.size()),f,j,k,true};
    }
   }
  }
 }
 return hit;
}
static bool inside(const Geom &g,V p){
 if(p.x<0||p.x>W||p.y<0||p.y>W||p.z<ZMIN||p.z>ZMAX)return false;
 for(int f=0;f<2;f++){double a=f==0?p.x:p.y,b=f==0?p.y:p.x;int j=min(15,max(0,(int)floor(b)));auto &s=g.seg[f][j];auto it=lower_bound(s.begin(),s.end(),a,[](const Segment&v,double x){return v.x1<x;});if(it==s.end())continue;for(int k=0;k<(int)g.fibers.size();k++){const auto &z=g.fibers[k];double t=a-it->x0;double y=(b-j-.5-it->co[k]-it->cm[k]*t)/z.rw,v=(p.z-it->z0-it->zo[k]-(it->m+it->zm[k])*t)/z.rz;if(y*y+v*v<=1)return true;}}
 return false;
}
extern "C" int setup(int m){
 setupgeom();if(m<128||m>2048)return -1;mapN=m;top.resize(size_t(m)*m);
 for(int y=0;y<m;y++)for(int x=0;x<m;x++){Ray r{{(x+.5)*W/m,(y+.5)*W/m,1},{0,0,-1}};Hit h=trace(geoms[2],r,0,2,nullptr);Top t={};if(h.ok)t={(float)h.p.z,(float)h.n.x,(float)h.n.y,(float)h.n.z,(float)h.tangent.x,(float)h.tangent.y,(float)h.tangent.z,(float)h.color.x,(float)h.color.y,(float)h.color.z,1.f,(float)h.family};top[size_t(y)*m+x]=t;}return 0;
}
extern "C" void copy_top(float *out){memcpy(out,top.data(),top.size()*sizeof(Top));}
static bool topSample(double x,double y,Top &o){
 o={};if(x<0||x>W||y<0||y>W)return false;double u=x*mapN/W-.5,v=y*mapN/W-.5;int i=int(floor(u)),j=int(floor(v));double fx=u-i,fy=v-j;const float *p[4];double ww[4]={(1-fx)*(1-fy),fx*(1-fy),(1-fx)*fy,fx*fy};p[0]=(float*)&top[size_t(clamp(j,0,mapN-1))*mapN+clamp(i,0,mapN-1)];p[1]=(float*)&top[size_t(clamp(j,0,mapN-1))*mapN+clamp(i+1,0,mapN-1)];p[2]=(float*)&top[size_t(clamp(j+1,0,mapN-1))*mapN+clamp(i,0,mapN-1)];p[3]=(float*)&top[size_t(clamp(j+1,0,mapN-1))*mapN+clamp(i+1,0,mapN-1)];
 float *q=(float*)&o;double cov=0;for(int k=0;k<4;k++){double w=ww[k]*p[k][10];cov+=w;for(int c=0;c<12;c++)q[c]+=float(w*p[k][c]);}if(cov<.5)return false;for(int c=0;c<12;c++)q[c]/=float(cov);o.mask=float(cov);return true;
}
static Hit fromTop(Ray r,double t,Top h,bool flat){
 V p=r.o+r.d*t,nn=flat?V{0,0,1}:norm({h.nx,h.ny,h.nz}),tt=norm({h.tx,h.ty,h.tz}),c={h.r,h.g,h.b};return{t,p,nn,tt,c,h.family>=.5?1:0,-1,-1,true};
}
static Hit plane(Ray r,bool flat){if(abs(r.d.z)<1e-12)return {};double t=(.08-r.o.z)/r.d.z;if(t<0)return{};V p=r.o+r.d*t;Top h;if(!topSample(p.x,p.y,h))return{};return fromTop(r,t,h,flat);}
static bool topInside(Ray r,double t,Top &h,Stats *st){if(st)st->height_samples++;V p=r.o+r.d*t;return topSample(p.x,p.y,h)&&p.z<=h.h;}
static Hit traceTop(Ray r,double t0,double t1,int steps,Stats *st){
 double a=t0,b=t1;if(!clip(r.o.x,r.d.x,0,W,a,b)||!clip(r.o.y,r.d.y,0,W,a,b)||!clip(r.o.z,r.d.z,ZMIN,ZMAX,a,b))return{};Top h;
 if(topInside(r,a,h,st))return fromTop(r,a,h,false);double last=a;
 for(int i=1;i<=steps;i++){double t=a+(b-a)*i/steps;if(topInside(r,t,h,st)){double l=last,u=t;Top tmp;for(int k=0;k<12;k++){double m=(l+u)*.5;if(topInside(r,m,tmp,st))u=m;else l=m;}if(topInside(r,u,h,st))return fromTop(r,u,h,false);if(topInside(r,t,h,st))return fromTop(r,t,h,false);return {};}last=t;}return{};
}
static V shade(Hit h,V Vv,int mode,double phase,Stats &st,int steps){
 V N=h.n;if(dot(N,Vv)<0)N=N*-1.;V T=h.tangent-N*dot(h.tangent,N);if(dot(T,T)<1e-8)T=cross(N,{0,1,0});T=norm(T);V B=norm(cross(N,T));double nv=max(1e-5,dot(N,Vv));double at=.14,ab=.36;V c=h.color*.20;
 V base=norm({-.37+phase*.025,.53-.02*phase,.75});const bool shadows=(mode==2||mode==4||mode==5||mode==6);
 for(int k=0;k<2;k++){
  double off=k==0?-.09:.09;V L=norm(base+V{off,-off*.4,-.02});double nl=max(0.,dot(N,L));if(nl<=0)continue;
  bool occ=false;if(shadows){st.shadow_rays++;Ray rr{h.p+N*.002+L*.004,L};Hit s=(mode==2?traceTop(rr,.006,10,max(160,steps/2),&st):trace(geoms[mode==4?0:mode==5?1:2],rr,.006,10,&st));occ=s.ok;if(occ)st.shadow_hits++;}
  if(occ)continue;
  V H=norm(L+Vv);double nh=max(0.,dot(N,H)),th=dot(T,H),bh=dot(B,H),vh=clamp01(dot(Vv,H));double D=1./(PI*at*ab*pow((th/at)*(th/at)+(bh/ab)*(bh/ab)+nh*nh,2));
  auto lam=[&](V a,double nz){double x=dot(T,a)*at,y=dot(B,a)*ab;return .5*(sqrt(1+(x*x+y*y)/max(1e-10,nz*nz))-1);};
  double G=1/(1+lam(Vv,nv)+lam(L,nl));double F=.04+.96*pow(1-vh,5),spec=F*D*G/(4*nv*max(1e-6,nl));
  // Same simple dielectric GGX for all variants. No measured fiber BRDF or subsurface transport.
  c=c+(h.color*(.96/PI)+V{spec,spec,spec})*(1.45*nl);
 }
 return c;
}
static Ray camera(int view,double phase,double u,double v){
 double elev=(view==0?65.:view==1?19.:view==2?12.:50.)*PI/180.,az=-.78;V Vv={cos(elev)*cos(az),cos(elev)*sin(az),sin(elev)};
 V right=norm(cross({0,0,1},Vv)),up=norm(cross(Vv,right));double sx=view==0?12.0:view==3?4.2:18.0,sy=view==0?11.0:view==3?3.8:(view==1?6.8:5.2);
 V c={W/2+phase*.025,W/2+phase*.018,.06};V p=c+Vv*24+right*((u-.5)*sx)+up*((.5-v)*sy);return{p,Vv*-1.};
}
extern "C" void render(int mode,int view,double phase,int width,int height,int aa,int steps,float *rgb,float *coverage,float* depth,Stats* st){
 *st={};setupgeom();for(int y=0;y<height;y++)for(int x=0;x<width;x++){
  V color{};double cv=0,dep=0;
  for(int j=0;j<aa;j++)for(int i=0;i<aa;i++){
   Ray r=camera(view,phase,(x+(i+.5)/aa)/width,(y+(j+.5)/aa)/height);st->rays++;Hit h;
   if(mode<2)h=plane(r,mode==0);else if(mode==2)h=traceTop(r,0,100,steps,st);else h=trace(geoms[mode<=4?0:mode==5?1:2],r,0,100,st);
   if(h.ok){st->hits++;cv++;dep+=h.t;color=color+shade(h,r.d*-1.,mode,phase,*st,steps);}
   else color=color+V{.032,.039,.048};
  }
  size_t k=size_t(y)*width+x;double m=1./(aa*aa);color=color*m;rgb[3*k]=float(color.x);rgb[3*k+1]=float(color.y);rgb[3*k+2]=float(color.z);coverage[k]=float(cv*m);depth[k]=cv?float(dep/cv):0;
 }
}
extern "C" void geomstats(uint64_t *a){
 setupgeom();for(int i=0;i<3;i++){uint64_t s=0;for(int f=0;f<2;f++)for(int j=0;j<16;j++)s+=geoms[i].seg[f][j].size();a[i*3]=s;a[i*3+1]=geoms[i].fibers.size();a[i*3+2]=s*geoms[i].fibers.size()*24;}
}
extern "C" void audit(int n,double*out){
 setupgeom();std::mt19937 rng(8127);uniform_real_distribution<double> U(0,1);double worst=0;int compared=0,analyticOnly=0,breach=0,topBoth=0,topDiff=0;double topWorst=0;
 for(int i=0;i<n;i++){
  Ray r=camera(i%3,0,U(rng),U(rng));Hit h=trace(geoms[2],r,0,100,nullptr);double a=0,b=100;bool box=clip(r.o.x,r.d.x,0,W,a,b)&&clip(r.o.y,r.d.y,0,W,a,b)&&clip(r.o.z,r.d.z,ZMIN,ZMAX,a,b);bool found=false;double t=0;
  if(box){double last=a;for(int j=0;j<=4096;j++){double z=a+(b-a)*j/4096;if(inside(geoms[2],r.o+r.d*z)){double lo=last,hi=z;for(int k=0;k<16;k++){double md=(lo+hi)*.5;if(inside(geoms[2],r.o+r.d*md))hi=md;else lo=md;}t=hi;found=true;break;}last=z;}}
  if(found&&h.ok){compared++;worst=max(worst,abs(t-h.t));if(abs(t-h.t)>1e-4)breach++;}else if(h.ok&&!found)analyticOnly++;else if(found&&!h.ok)breach++;
  if(mapN){Hit x=traceTop(r,0,100,384,nullptr),y=traceTop(r,0,100,768,nullptr);if(x.ok!=y.ok)topDiff++;else if(x.ok){topBoth++;topWorst=max(topWorst,abs(x.t-y.t));}}
 }
 out[0]=compared;out[1]=worst;out[2]=analyticOnly;out[3]=breach;out[4]=topBoth;out[5]=topDiff;out[6]=topWorst;
}
