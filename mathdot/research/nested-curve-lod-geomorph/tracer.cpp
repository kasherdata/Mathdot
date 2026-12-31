#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <numeric>
#include <random>
#include <vector>
using namespace std;
constexpr double PI=3.141592653589793,ZMIN=-.02,ZMAX=.18;
struct V{double x,y,z;V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}V operator*(double s)const{return{x*s,y*s,z*s};}V operator/(double s)const{return{x/s,y/s,z/s};}double at(int i)const{return i==0?x:i==1?y:z;}};
static V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}static double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}static V norm(V a){double v=sqrt(dot(a,a));return v>1e-15?a/v:V{0,0,1};}static V prod(V a,V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static V mix(V a,V b,double t){return a*(1-t)+b*t;}static double sat(double x){return clamp(x,0.,1.);}static double sm(double x){x=sat(x);return x*x*(3-2*x);}static double lin(double x){return x<=.04045?x/12.92:pow((x+.055)/1.055,2.4);}static V srgb(double a,double b,double c){return{lin(a),lin(b),lin(c)};}
static V minv(V a,V b){return{min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}static V maxv(V a,V b){return{max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
struct Ray{V o,d;};struct Box{V lo{1e30,1e30,1e30},hi{-1e30,-1e30,-1e30};void add(V v){lo=minv(lo,v);hi=maxv(hi,v);}void add(Box b){add(b.lo);add(b.hi);}};
struct Tri{V p[3],n[3],center;Box box;int id;};
struct Node{Box box;int l=-1,r=-1,first=0,count=0;};
struct Mesh{vector<Tri> t;vector<int> ids;vector<Node> nodes;};
struct Hit{double t=1e100;V p{},n{},gn{};int id=-1;bool ok=false;};
struct Mat{V col;double rough,metal;int label;};
struct Surface{V p,n,gn,col;double rough,metal,t;int label;bool ok;};
struct Stats{uint64_t primary=0,shadow_rays=0,primary_hits=0,shadow_hits=0,node_tests=0,tri_tests=0,height_samples=0;};
static Mesh mesh[4];static int mapN=0;
struct Top{float h,nx,ny,nz,r,g,b,rough,metal,mask,label;};static_assert(sizeof(Top)==11*sizeof(float));static vector<Top> top;
static int build(Mesh&m,int lo,int hi){
 Node n;Box centroid;for(int i=lo;i<hi;i++){auto&t=m.t[m.ids[i]];n.box.add(t.box);centroid.add(t.center);}int k=m.nodes.size();m.nodes.push_back(n);if(hi-lo<=6){m.nodes[k].first=lo;m.nodes[k].count=hi-lo;return k;}
 V d=centroid.hi-centroid.lo;int axis=d.x>d.y?(d.x>d.z?0:2):(d.y>d.z?1:2),mid=(lo+hi)/2;nth_element(m.ids.begin()+lo,m.ids.begin()+mid,m.ids.begin()+hi,[&](int a,int b){return m.t[a].center.at(axis)<m.t[b].center.at(axis);});int l=build(m,lo,mid),r=build(m,mid,hi);m.nodes[k].l=l;m.nodes[k].r=r;return k;
}
extern "C" int set_mesh(int which,const float* data,const int*ids,int n){
 if(which<0||which>3||n<1||n>2000000)return -1;auto&m=mesh[which];m={};m.t.resize(n);m.ids.resize(n);iota(m.ids.begin(),m.ids.end(),0);
 for(int i=0;i<n;i++){Tri&t=m.t[i];for(int j=0;j<3;j++){const float *v=data+18*i+6*j;t.p[j]={v[0],v[1],v[2]};t.n[j]={v[3],v[4],v[5]}; /* Preserve raw interpolated normals; normalize once at actual hit. */t.box.add(t.p[j]);}t.center=(t.p[0]+t.p[1]+t.p[2])/3.;t.id=ids[i];}
 m.nodes.reserve(n*2);build(m,0,n);return m.nodes.size();
}
static bool clip(double o,double d,double lo,double hi,double &a,double&b){if(abs(d)<1e-15)return o>=lo&&o<=hi;double u=(lo-o)/d,v=(hi-o)/d;if(u>v)swap(u,v);a=max(a,u);b=min(b,v);return a<=b;}
static bool boxhit(Box b,Ray r,double t0,double t1,double &dist){for(int i=0;i<3;i++)if(!clip(r.o.at(i),r.d.at(i),b.lo.at(i)-1e-10,b.hi.at(i)+1e-10,t0,t1))return false;dist=t0;return true;}
static bool triHit(const Tri&t,Ray r,double t0,double t1,Hit&h,bool shadow){
 V e1=t.p[1]-t.p[0],e2=t.p[2]-t.p[0],p=cross(r.d,e2);double det=dot(e1,p);if(abs(det)<1e-14)return false;double inv=1/det;V s=r.o-t.p[0];double u=dot(s,p)*inv;if(u< -1e-12||u>1+1e-12)return false;V q=cross(s,e1);double v=dot(r.d,q)*inv;if(v< -1e-12||u+v>1+1e-12)return false;double z=dot(e2,q)*inv;if(z<t0||z>t1||z>=h.t)return false;
 h.t=z;h.ok=true;if(!shadow){h.p=r.o+r.d*z;h.gn=norm(cross(e1,e2));h.n=norm(t.n[0]*(1-u-v)+t.n[1]*u+t.n[2]*v);if(dot(h.n,h.gn)<0)h.n=h.n*-1;h.id=t.id;}return true;
}
static Hit trace(int which,Ray r,double t0,double t1,Stats *st=nullptr,bool shadow=false){
 Hit h;auto &m=mesh[which];int stack[128],sp=0;stack[sp++]=0;
 while(sp){int k=stack[--sp];auto&n=m.nodes[k];double v;if(st)st->node_tests++;if(!boxhit(n.box,r,t0,min(t1,h.t),v))continue;
  if(n.count){for(int i=0;i<n.count;i++){if(st)st->tri_tests++;if(triHit(m.t[m.ids[n.first+i]],r,t0,t1,h,shadow)&&shadow)return h;}}
  else{double l,r0;bool a=boxhit(m.nodes[n.l].box,r,t0,min(t1,h.t),l),b=boxhit(m.nodes[n.r].box,r,t0,min(t1,h.t),r0);if(a&&b){if(l<r0){stack[sp++]=n.r;stack[sp++]=n.l;}else{stack[sp++]=n.l;stack[sp++]=n.r;}}else if(a)stack[sp++]=n.l;else if(b)stack[sp++]=n.r;}
 }
 return h;
}
static uint32_t hsh(int x,int y,uint32_t s){uint32_t h=uint32_t(x)*0x9e3779b1u^uint32_t(y)*0x85ebca77u^s;h^=h>>16;h*=0x7feb352du;h^=h>>15;h*=0x846ca68bu;h^=h>>16;return h;}
static double noise(double x,double y,double f,uint32_t s){x*=f;y*=f;int i=int(floor(x)),j=int(floor(y));double u=sm(x-i),v=sm(y-j);auto z=[&](int a,int b){return double(hsh(a,b,s)&0xffffff)/16777215.;};return (1-v)*((1-u)*z(i,j)+u*z(i+1,j))+v*((1-u)*z(i,j+1)+u*z(i+1,j+1));}
static double weather(double x,double y){return .62*noise(x,y,2.3,791)+.25*noise(x,y,7,193)+.13*noise(x,y,21,911);}
static double field(double x,double y){
 double r=hypot(x,y),t=atan2(y,x),q=max(abs(x),abs(y));
 double f=min(abs(r-(.36+.12*cos(8*t))),abs(r-(.60+.045*cos(16*t))));
 f=min(f,min(abs(r-.16),abs(r-.202)));f=min(f,abs(q-(.80+.025*cos(25*(x+y)))));f=min(f,abs(q-.88));
 return min(f,max(abs(sin(24*t))*.052,abs(r-.705)-.012));
}
static Mat material(V p,int id){
 double a=noise(p.x,p.y,31,912),b=noise(p.x,p.y,127,311),f=field(p.x,p.y);
 if(f<.011)return {mix({.87,.58,.14},{.71,.37,.09},.27*a+.10*b),.19+.12*a,.96,1};
 if(f<.026)return {mix({.20,.16,.10},{.052,.058,.069},.38+.35*a),.42+.15*b,.88,2};
 return {mix({.106,.139,.177},{.057,.076,.102},.25*a+.15*b),.28+.14*a,.96,0};
}
static double bump(V p,int id){return .00008*(noise(p.x,p.y,180,66)-.5)+.00013*(noise(p.x,p.y,91,321)-.5);}
static Surface actual(Hit h){
 if(!h.ok)return {};Mat m=material(h.p,h.id);V n=h.n;if(abs(n.z)>.35){double s=.0007,gx=(bump(h.p+V{s,0,0},h.id)-bump(h.p-V{s,0,0},h.id))/(2*s),gy=(bump(h.p+V{0,s,0},h.id)-bump(h.p-V{0,s,0},h.id))/(2*s);V q=norm(n+V{-gx*abs(n.z),-gy*abs(n.z),0});if(dot(q,h.gn)>0)n=q;}
 return {h.p,n,h.gn,m.col,m.rough,m.metal,h.t,m.label,true};
}
extern "C" int make_top(int n){if(n<128||n>2048||mesh[2].nodes.empty())return -1;mapN=n;top.resize(size_t(n)*n);for(int j=0;j<n;j++)for(int i=0;i<n;i++){Ray r{{-1+(i+.5)*2/n,-1+(j+.5)*2/n,1},{0,0,-1}};Surface s=actual(trace(2,r,0,2));Top z={};if(s.ok)z={(float)s.p.z,(float)s.n.x,(float)s.n.y,(float)s.n.z,(float)s.col.x,(float)s.col.y,(float)s.col.z,(float)s.rough,(float)s.metal,1.f,(float)s.label};top[size_t(j)*n+i]=z;}return 0;}
extern "C" void copy_top(float*p){memcpy(p,top.data(),top.size()*sizeof(Top));}
static bool topSample(double x,double y,Top&o){
 o={};if(abs(x)>1||abs(y)>1)return false;double u=(x+1)*mapN*.5-.5,v=(y+1)*mapN*.5-.5;int i=floor(u),j=floor(v);double fx=u-i,fy=v-j,ws[4]={(1-fx)*(1-fy),fx*(1-fy),(1-fx)*fy,fx*fy};int ix[4]={i,i+1,i,i+1},iy[4]={j,j,j+1,j+1};float *q=(float*)&o;double cov=0,best=-1;int label=0;for(int k=0;k<4;k++){const Top&z=top[size_t(clamp(iy[k],0,mapN-1))*mapN+clamp(ix[k],0,mapN-1)];double w=ws[k]*z.mask;cov+=w;if(w>best){best=w;label=int(z.label);}const float*p=(const float*)&z;for(int c=0;c<9;c++)q[c]+=float(w*p[c]);}if(cov<.5)return false;for(int c=0;c<9;c++)q[c]/=float(cov);o.mask=cov;o.label=label;return true;
}
static Surface fromTop(Ray r,double t,Top h,V gn,bool flat){V p=r.o+r.d*t,n=flat?gn:norm({h.nx,h.ny,h.nz});return {p,n,gn,{h.r,h.g,h.b},h.rough,h.metal,t,int(h.label),true};}
static Surface macroSurface(Ray r,bool flat,Stats*st){Hit h=trace(0,r,0,100,st);if(!h.ok)return {};Top t;if(!topSample(h.p.x,h.p.y,t))return {};return fromTop(r,h.t,t,h.n,flat);}
static bool topInside(Ray r,double t,Top&h,Stats*st){if(st)st->height_samples++;V p=r.o+r.d*t;return topSample(p.x,p.y,h)&&p.z<=h.h;}
static Surface heightSurface(Ray r,double t0,double t1,int steps,Stats*st){
 double a=t0,b=t1;if(!clip(r.o.x,r.d.x,-1,1,a,b)||!clip(r.o.y,r.d.y,-1,1,a,b)||!clip(r.o.z,r.d.z,ZMIN,ZMAX,a,b))return{};Top h;
 if(topInside(r,a,h,st))return fromTop(r,a,h,{0,0,1},false);double last=a;
 for(int i=1;i<=steps;i++){double t=a+(b-a)*i/steps;if(topInside(r,t,h,st)){double l=last,u=t;Top tmp;for(int j=0;j<12;j++){double m=(l+u)*.5;if(topInside(r,m,tmp,st))u=m;else l=m;}if(topInside(r,u,h,st))return fromTop(r,u,h,{0,0,1},false);if(topInside(r,t,h,st))return fromTop(r,t,h,{0,0,1},false);return{};}last=t;}return{};
}
static V environment(V r,double rough,double phase){
 V k=norm({-.43+phase*.05,-.50,.78}),f=norm({.71,.38,.55});double a=.13+.48*rough,b=.24+.38*rough;
 double x=exp((dot(r,k)-1)/max(.01,a*a))*.16/(a*a),y=exp((dot(r,f)-1)/max(.01,b*b))*.13/(b*b);
 return V{.12,.145,.17}+V{1.1,.88,.68}*x+V{.45,.62,.94}*y;
}
static V shade(Surface h,V vv,int mode,double phase,int steps,Stats&st){
 V n=h.n,gn=h.gn;if(dot(n,vv)<0)n=n*-1;if(dot(gn,vv)<0)gn=gn*-1;double nv=max(1e-5,dot(n,vv)),rough=clamp(h.rough,.09,1.),a2=pow(rough,4);
 V F0=mix({.04,.04,.04},h.col,h.metal);double f=pow(1-nv,5);V Fenv=mix(F0,{1,1,1},f),R=n*(2*dot(n,vv))-vv;
 V c=h.col*(.16*(1-h.metal))+prod(Fenv,environment(R,rough,phase))*.57;
 V Lbase[2]={norm({-.43+.80*sin(phase),-.50,.28+.48*(.5+.5*cos(phase))}),norm({.72,.38+.02*phase,.55})};
 V Lcolor[2]={{2.9,2.5,2.05},{1.25,1.55,2.2}};
 bool shadow=(mode==2||mode==3||mode==5);
 for(int i=0;i<2;i++){
  V L=Lbase[i];double nl=max(0.,dot(n,L));if(nl<1e-7)continue;bool oc=false;
  if(shadow){st.shadow_rays++;Ray r{h.p+gn*.00055+L*.00045,L};oc=mode==2?heightSurface(r,.0004,10,max(160,steps/2),&st).ok:trace(mode==3?1:2,r,.0004,10,&st,true).ok;if(oc)st.shadow_hits++;}
  if(oc)continue;
  V H=norm(L+vv);double nh=max(0.,dot(n,H)),vh=sat(dot(vv,H));double D=a2/(PI*pow(max(1e-6,nh*nh*(a2-1)+1),2));
  double vis=.5/max(1e-6,nl*sqrt(nv*nv*(1-a2)+a2)+nv*sqrt(nl*nl*(1-a2)+a2));V F=mix(F0,{1,1,1},pow(1-vh,5));V kd=prod(V{1,1,1}-F,h.col)*((1-h.metal)/PI);
  c=c+prod(kd+F*(D*vis),Lcolor[i])*nl;
 }
 return c;
}
static double pitch=58,span=2.25,pan=.0,azim=-.85;
extern "C" void set_camera(double e,double sz,double u,double a){pitch=e;span=sz;pan=u;azim=a;}
static Ray camera(int view,double phase,double u,double v){
 double e=pitch*PI/180.,az=azim;V vv={cos(e)*cos(az),cos(e)*sin(az),sin(e)},right=norm(cross({0,0,1},vv)),up=norm(cross(vv,right));
 V c={pan,pan*.25,.065};return{c+vv*4+right*((u-.5)*span)+up*((.5-v)*span),vv*-1};
}
extern "C" void render(int mode,int view,double phase,int width,int height,int aa,int steps,float*rgb,float*coverage,float*depth,float*labels,Stats*st){
 *st={};for(int y=0;y<height;y++)for(int x=0;x<width;x++){V color{};double d=0,cv=0,lab[5]={};for(int j=0;j<aa;j++)for(int i=0;i<aa;i++){Ray r=camera(view,phase,(x+(i+.5)/aa)/width,(y+(j+.5)/aa)/height);st->primary++;Surface h;if(mode<2)h=macroSurface(r,mode==0,st);else if(mode==2)h=heightSurface(r,0,100,steps,st);else {h=actual(trace(mode==3?1:2,r,0,100,st));if(mode==3&&h.ok){Top z;if(topSample(h.p.x,h.p.y,z)){h.n=norm({z.nx,z.ny,z.nz});h.col={z.r,z.g,z.b};h.rough=z.rough;h.metal=z.metal;h.label=int(z.label);}}}if(h.ok){st->primary_hits++;cv++;d+=h.t;if(h.label>=0&&h.label<5)lab[h.label]++;color=color+shade(h,r.d*-1,mode,phase,steps,*st);}else color=color+V{.026,.031,.041};}size_t k=size_t(y)*width+x;double w=1./(aa*aa);color=color*w;rgb[k*3]=color.x;rgb[k*3+1]=color.y;rgb[k*3+2]=color.z;coverage[k]=cv*w;depth[k]=cv?d/cv:0;for(int i=0;i<5;i++)labels[k*5+i]=lab[i]*w;}
}
extern "C" void audit(int n,double*out){
 mt19937 rng(4127);uniform_real_distribution<double>U(0,1);int common=0,diff=0,topCommon=0,topDiff=0;double worst=0,topWorst=0;
 for(int i=0;i<n;i++){Ray r=camera(i%3,0,U(rng),U(rng));Hit a=trace(2,r,0,100),b;for(const Tri&t:mesh[2].t)triHit(t,r,0,100,b,false);if(a.ok!=b.ok)diff++;else if(a.ok){common++;worst=max(worst,abs(a.t-b.t));if(abs(a.t-b.t)>1e-10)diff++;}
 if(mapN){Surface h=heightSurface(r,0,100,384,nullptr),j=heightSurface(r,0,100,768,nullptr);if(h.ok!=j.ok)topDiff++;else if(h.ok){topCommon++;topWorst=max(topWorst,abs(h.t-j.t));}}}
 out[0]=common;out[1]=diff;out[2]=worst;out[3]=topCommon;out[4]=topDiff;out[5]=topWorst;
}
// Independent authored BTF capture: rays originate on an explicit base UV plane, not screenshot warp.
// Captures direct unit directional response only, finite modeled surface, no ambient/GI or exposure.
static V btf_color(double x,double y){
 double a=noise(x,y,5,441),b=noise(x,y,43,981),c=.5+.5*sin(39*(y+.13*sin(2.6*x)));
 return mix({.59,.34,.14},{.34,.17,.056},.42*a+.10*b+.16*c);
}
static double btf_rough(double x,double y){return .23+.16*noise(x,y,11,77)+.065*noise(x,y,61,14);}
static V btf_tangent(V n,double x){V a=norm({1,-.338*cos(2.6*x),0});return norm(a-n*dot(a,n));}
static V btf_brdf(V N,V Vv,V L,V col,double ax,double ay,V T){
 double nv=dot(N,Vv),nl=dot(N,L);if(nv<=0||nl<=0)return{0,0,0};
 V H=norm(Vv+L),B=cross(N,T);double nh=dot(N,H);if(nh<=0)return{0,0,0};
 double hx=dot(H,T)/ax,hy=dot(H,B)/ay,d=hx*hx+hy*hy+nh*nh;double D=1./(PI*ax*ay*d*d);
 auto ell=[&](V x){double u=ax*dot(x,T),v=ay*dot(x,B),w=dot(x,N);return sqrt(u*u+v*v+w*w);};
 double vis=.5/max(1e-8,nl*ell(Vv)+nv*ell(L));double f=pow(1-sat(dot(Vv,H)),5);V F=mix(col,{1,1,1},f);return F*(D*vis*nl);
}
extern "C" void btf_capture(const double* vv,const double* ll,int n,int aa,float*out,float*mask,Stats*st){
 *st={};V Vv={vv[0],vv[1],vv[2]},L={ll[0],ll[1],ll[2]};for(int y=0;y<n;y++)for(int x=0;x<n;x++){
  V c{};double cv=0;for(int j=0;j<aa;j++)for(int i=0;i<aa;i++){
   double u=-.65+1.3*(x+(i+.5)/aa)/n,v=-.65+1.3*(y+(j+.5)/aa)/n;V p={u,v,0};
   if(Vv.z<=0||L.z<=0)continue;st->primary++;Hit h=trace(2,{p+Vv*3,Vv*-1},0,6,st);
   if(!h.ok)continue;st->primary_hits++;cv++;
   V N=h.n;if(dot(h.gn,L)<=0||dot(h.gn,Vv)<=0)continue;
   st->shadow_rays++;Ray r={h.p+h.gn*2e-5+L*2e-5,L};if(trace(2,r,1e-5,4,st,true).ok){st->shadow_hits++;continue;}
   double rough=btf_rough(h.p.x,h.p.y),al=rough*rough;V T=btf_tangent(N,h.p.x);
   c=c+btf_brdf(N,Vv,L,btf_color(h.p.x,h.p.y),al,al,T);
  }
  size_t k=size_t(y)*n+x;c=c/double(aa*aa);out[k*3]=c.x;out[k*3+1]=c.y;out[k*3+2]=c.z;mask[k]=cv/(aa*aa);
 }
}
// Top geometry normal/material samples from *same* fine mesh, not renderer-fitted hidden data.
extern "C" void btf_maps(int n,int aa,float*out){
 for(int y=0;y<n;y++)for(int x=0;x<n;x++){
  V mean{},col{};double rr=0,xx=0,yy=0;int count=0;
  for(int j=0;j<aa;j++)for(int i=0;i<aa;i++){
   double u=-.65+1.3*(x+(i+.5)/aa)/n,v=-.65+1.3*(y+(j+.5)/aa)/n;
   Hit h=trace(2,{{u,v,1},{0,0,-1}},0,2);if(!h.ok)continue;mean=mean+h.n;col=col+btf_color(u,v);rr+=btf_rough(u,v);xx+=pow(h.n.x/max(.05,h.n.z),2);yy+=pow(h.n.y/max(.05,h.n.z),2);count++;
  }
  size_t k=(size_t(y)*n+x)*9;V N=norm(mean);out[k]=N.x;out[k+1]=N.y;out[k+2]=N.z;col=col/max(1,count);out[k+3]=col.x;out[k+4]=col.y;out[k+5]=col.z;out[k+6]=rr/max(1,count);out[k+7]=xx/max(1,count);out[k+8]=yy/max(1,count);
 }
}
// Original ornament capture and point-surface reference. No proprietary code.
struct OMat{V c;double rough,metal;};
static OMat ornmat(int id){int k=id%4;switch(k){case 0:return{{.82,.46,.10},.26,.98};case 1:return{{.48,.22,.045},.39,.94};case 2:return{{.035,.19,.24},.31,.65};default:return{{.19,.026,.047},.38,.68};}}
static void frame(V v,V &r,V&u){V ref=abs(v.z)>.97?V{0,1,0}:V{0,0,1};r=norm(cross(ref,v));u=norm(cross(v,r));}
static V shadeorn(Hit h,V Vv,V L,int meshid,bool shadow,Stats*st){
 OMat m=ornmat(h.id);V n=h.n;if(dot(n,Vv)<0)n=n*-1;double nv=max(1e-5,dot(n,Vv)),rough=m.rough,a2=pow(rough,4);V F0=mix({.04,.04,.04},m.c,m.metal);
 V R=n*(2*dot(n,Vv))-Vv;V Fenv=mix(F0,{1,1,1},pow(1-nv,5));
 V col=m.c*(.115*(1-m.metal))+prod(Fenv,environment(R,rough,.0))*.40;
 double nl=max(0.,dot(n,L));if(nl<1e-7)return col;bool oc=false;
 if(shadow){st->shadow_rays++;oc=trace(meshid,{h.p+h.gn*3e-5+L*2e-5,L},1e-5,5,st,true).ok;if(oc)st->shadow_hits++;}
 if(oc)return col;V H=norm(L+Vv);double nh=max(0.,dot(n,H)),vh=sat(dot(Vv,H)),D=a2/(PI*pow(max(1e-6,nh*nh*(a2-1)+1),2));double vis=.5/max(1e-6,nl*sqrt(nv*nv*(1-a2)+a2)+nv*sqrt(nl*nl*(1-a2)+a2));
 V F=mix(F0,{1,1,1},pow(1-vh,5));V kd=prod(V{1,1,1}-F,m.c)*((1-m.metal)/PI);
 return col+prod(kd+F*(D*vis),{2.9,2.6,2.25})*nl;
}
extern "C" void ornament_capture(const double*dir,int n,int layers,float*out){
 V Vv={dir[0],dir[1],dir[2]},r,u;frame(Vv,r,u);
 for(int y=0;y<n;y++)for(int x=0;x<n;x++){
  V p=r*(-1.15+2.3*(x+.5)/n)+u*(1.15-2.3*(y+.5)/n);Ray ray{p+Vv*3,Vv*-1};double t=0;
  for(int l=0;l<layers;l++){
   size_t k=((size_t(y)*n+x)*layers+l)*9;Hit h=trace(2,ray,t,6.);if(!h.ok){for(int c=0;c<9;c++)out[k+c]=0;out[k+8]=-1;continue;}
   OMat m=ornmat(h.id);out[k]=dot(h.p,Vv);out[k+1]=h.n.x;out[k+2]=h.n.y;out[k+3]=h.n.z;out[k+4]=m.c.x;out[k+5]=m.c.y;out[k+6]=m.c.z;out[k+7]=m.rough;out[k+8]=float(h.id);t=h.t+1e-5;
  }
 }
}
extern "C" void ornament_render(int meshid,const double*dir,const double*light,double dist,double fov,int n,int aa,int shadow,float*out,float*cov,float*dep,Stats*st){
 *st={};V Vv={dir[0],dir[1],dir[2]},L={light[0],light[1],light[2]},r,u;frame(Vv,r,u);double k=tan(fov*PI/360.);
 for(int y=0;y<n;y++)for(int x=0;x<n;x++){
  V col{};double c=0,d=0;
  for(int j=0;j<aa;j++)for(int i=0;i<aa;i++){
   V dv=norm(Vv*-1+r*((2*(x+(i+.5)/aa)/n-1)*k)+u*((1-2*(y+(j+.5)/aa)/n)*k));
   Ray ray{Vv*dist,dv};st->primary++;Hit h=trace(meshid,ray,0,100,st);
   if(h.ok){st->primary_hits++;c++;d+=dot(ray.o-h.p,Vv);col=col+shadeorn(h,dv*-1,L,meshid,shadow,st);}else col=col+V{.026,.031,.041};
  }
  size_t l=size_t(y)*n+x;col=col/double(aa*aa);out[l*3]=col.x;out[l*3+1]=col.y;out[l*3+2]=col.z;cov[l]=c/(aa*aa);dep[l]=c?d/c:0;
 }
}
