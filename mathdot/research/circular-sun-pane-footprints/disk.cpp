// Original CPU disk/convex polygon signed area and first moment; exact pane line arrangement.
#include <cmath>
#include <vector>
#include <array>
#include <algorithm>
struct V2{double x,y;};struct V3{double x,y,z;};
static V2 add(V2 a,V2 b){return {a.x+b.x,a.y+b.y};}static V2 sub(V2 a,V2 b){return {a.x-b.x,a.y-b.y};}static V2 mul(V2 a,double s){return {a.x*s,a.y*s};}
static double dot(V2 a,V2 b){return a.x*b.x+a.y*b.y;}static double cross(V2 a,V2 b){return a.x*b.y-a.y*b.x;}
static V3 add(V3 a,V3 b){return {a.x+b.x,a.y+b.y,a.z+b.z};}static V3 mul(V3 a,double s){return {a.x*s,a.y*s,a.z*s};}static double dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V3 cross(V3 a,V3 b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}static V3 norm(V3 a){return mul(a,1/std::sqrt(dot(a,a)));}
using Poly=std::vector<V2>;
struct Moment{double A=0;V2 M{0,0};};
static Moment disk(const Poly&p){
 Moment out;if(p.size()<3)return out;
 for(size_t i=0;i<p.size();i++){
  V2 a=p[i],b=p[(i+1)%p.size()],d=sub(b,a);
  double AA=dot(d,d),B=dot(a,d),C=dot(a,a)-1,det=B*B-AA*C;
  double roots[4]={0,1,0,0};int nn=2;
  if(AA>1e-28&&det>0){double sq=std::sqrt(det);for(double k:{(-B-sq)/AA,(-B+sq)/AA})if(k>0&&k<1)roots[nn++]=k;}
  std::sort(roots,roots+nn);
  for(int j=1;j<nn;j++){V2 x=add(a,mul(d,roots[j-1])),y=add(a,mul(d,roots[j])),m=mul(add(x,y),.5);
   if(dot(m,m)<1-1e-13 || (dot(m,m)<=1+1e-13 && dot(x,x)<=1+1e-13 && dot(y,y)<=1+1e-13)){double A=cross(x,y)/2;out.A+=A;out.M=add(out.M,mul(add(x,y),A/3));}
   else{double lx=std::sqrt(dot(x,x)),ly=std::sqrt(dot(y,y));if(lx<1e-15||ly<1e-15)continue;x=mul(x,1/lx);y=mul(y,1/ly);double th=std::atan2(cross(x,y),dot(x,y));out.A+=th/2;out.M=add(out.M,{(y.y-x.y)/3,(x.x-y.x)/3});}
  }
 }
 return out;
}
extern "C" void disk_moments(int n,const double *v,double *r){Poly p;for(int i=0;i<n;i++)p.push_back({v[2*i],v[2*i+1]});auto m=disk(p);r[0]=m.A;r[1]=m.M.x;r[2]=m.M.y;}
struct Line{double a,b,c;};
static double ev(Line l,V2 p){return l.a*p.x+l.b*p.y+l.c;}
static Poly clip(const Poly&p,Line l,double sign){Poly q;if(p.empty())return q;V2 a=p.back();double da=sign*ev(l,a);
 for(V2 b:p){double db=sign*ev(l,b);if((da>=0)!=(db>=0)){double t=da/(da-db);q.push_back(add(a,mul(sub(b,a),t)));}if(db>=0)q.push_back(b);a=b;da=db;}return q;}
struct Pane{double z;std::vector<double>x,y,t;int nx,ny;};static std::vector<Pane>P;
extern "C" void reset_panes(){P.clear();}
extern "C" void add_pane(double z,int nx,int ny,const double*x,const double*y,const double*t){Pane p;p.z=z;p.nx=nx;p.ny=ny;p.x.assign(x,x+nx);p.y.assign(y,y+ny);p.t.assign(t,t+3*(nx-1)*(ny-1));P.push_back(p);}
static int index(const std::vector<double>&a,double v){return int(std::upper_bound(a.begin(),a.end(),v)-a.begin())-1;}
static void color(V3 p,V3 d,bool block,double *T){
 T[0]=T[1]=T[2]=1;
 if(d.z<=0){T[0]=T[1]=T[2]=0;return;}
 for(size_t k=0;k<P.size();k++){const auto&a=P[k];double dz=a.z-p.z;if(dz<=1e-10)continue;
   double x=p.x+dz*d.x/d.z,y=p.y+dz*d.y/d.z;int i=index(a.x,x),j=index(a.y,y);
   if(i<0||i>=a.nx-1||j<0||j>=a.ny-1){if(k==0){T[0]=T[1]=T[2]=0;return;}continue;}
   for(int c=0;c<3;c++)T[c]*=a.t[3*(j*(a.nx-1)+i)+c];
 }
 if(block){double dz=2.65-p.z;if(dz>0){double x=p.x+dz*d.x/d.z,y=p.y+dz*d.y/d.z;if(x>-.6&&x<.9&&y>.2&&y<3.4)T[0]=T[1]=T[2]=0;}}
}
struct Frame{V3 s,u,v;double rad,om,scale;};
static Frame frame(double sx,double sy,double alpha){V3 s=norm({sx,sy,1}),u=norm(cross(s,{0,1,0})),v=cross(s,u);double r=std::tan(alpha),o=4*3.14159265358979323846*std::pow(std::sin(alpha/2),2);return {s,u,v,r,o,r*r/o};}
static V3 raw(const Frame&f,V2 z){return add(add(f.s,mul(f.u,f.rad*z.x)),mul(f.v,f.rad*z.y));}
static void sample(V3 p,V3 n,V3 d,bool block,double out[3]){double T[3];color(p,d,block,T);double w=std::max(0.,dot(n,d));for(int c=0;c<3;c++)out[c]=w*std::pow(T[c],1/std::max(1e-12,d.z));}
static Line boundary(V3 p,double z,int axis,double edge,const Frame&f){
 double d=z-p.z,k=(axis?p.y:p.x)-edge;
 return {f.rad*(k*f.u.z+d*(axis?f.u.y:f.u.x)),f.rad*(k*f.v.z+d*(axis?f.v.y:f.v.x)),k*f.s.z+d*(axis?f.s.y:f.s.x)};
}
static double radical(unsigned n){double x=0,w=.5;while(n){x+=w*(n&1);n>>=1;w*=.5;}return x;}
static void sampled(V3 p,V3 n,const Frame&f,int ns,double rot,bool block,double *out){
 out[0]=out[1]=out[2]=0;if(ns==1){sample(p,n,f.s,block,out);return;}double one=2*std::pow(std::sin(std::atan(f.rad)/2),2);
 for(int j=0;j<ns;j++){double cos=1-one*((j+.5)/ns),s=std::sqrt(std::max(0.,1-cos*cos)),phi=6.283185307179586*std::fmod(radical(j)+rot,1.);V3 d=add(mul(f.s,cos),add(mul(f.u,s*std::cos(phi)),mul(f.v,s*std::sin(phi))));double C[3];sample(p,n,d,block,C);for(int k=0;k<3;k++)out[k]+=C[k]/ns;}
}
extern "C" void render(int count,const double*PP,const double*NN,double sx,double sy,double alpha,int ns,double rot,int blocker,const double*match,double*out,double*stats,double*bounds){
 Frame f=frame(sx,sy,alpha);std::vector<V3> sample_dirs;if(ns>0){if(ns==1)sample_dirs.push_back(f.s);else{double one=2*std::pow(std::sin(alpha/2),2);for(int j=0;j<ns;j++){double co=1-one*((j+.5)/ns),ss=std::sqrt(std::max(0.,1-co*co)),phi=6.283185307179586*std::fmod(radical(j)+rot,1.);sample_dirs.push_back(add(mul(f.s,co),add(mul(f.u,ss*std::cos(phi)),mul(f.v,ss*std::sin(phi)))));}}}
 #pragma omp parallel for schedule(dynamic,16)
 for(int i=0;i<count;i++){
  V3 p={PP[3*i],PP[3*i+1],PP[3*i+2]},n={NN[3*i],NN[3*i+1],NN[3*i+2]};double *o=out+3*i,*st=stats+4*i,*bo=bounds+3*i;o[0]=o[1]=o[2]=0;bo[0]=bo[1]=bo[2]=0;
  if(ns!=0){if(ns>0){for(auto d:sample_dirs){double C[3];sample(p,n,d,blocker,C);for(int k=0;k<3;k++)o[k]+=C[k]/ns;}st[0]=ns;}else{int k=std::max(1,int(match[i]));sampled(p,n,f,k,rot,blocker,o);st[0]=k;}continue;}
  double kap=f.s.z-f.rad*std::hypot(f.u.z,f.v.z);if(kap<=1e-4){st[3]=1;sampled(p,n,f,4096,rot,blocker,o);continue;}
  std::vector<Line> lines;
  auto push=[&](Line l){double h=std::hypot(l.a,l.b);if(h>1e-15&&std::abs(l.c)<h+1e-12)lines.push_back(l);};
  for(auto &a:P){if(a.z<=p.z+1e-10)continue;
#ifdef FAST
    double dz=a.z-p.z;
    auto range=[&](const std::vector<double>& edges,int axis){double ss=axis?f.s.y:f.s.x,uu=axis?f.u.y:f.u.x,vv=axis?f.v.y:f.v.x,pp=axis?p.y:p.x;
       double center=pp+dz*ss/f.s.z,reach=dz*f.rad*std::hypot(uu*f.s.z-ss*f.u.z,vv*f.s.z-ss*f.v.z)/(f.s.z*kap);
       auto j=std::lower_bound(edges.begin(),edges.end(),center-reach-1e-9);
       for(;j!=edges.end()&&*j<=center+reach+1e-9;j++)push(boundary(p,a.z,axis,*j,f));};
    range(a.x,0);range(a.y,1);
#else
    for(double x:a.x)push(boundary(p,a.z,0,x,f));for(double y:a.y)push(boundary(p,a.z,1,y,f));
#endif
  }
  if(blocker&&p.z<2.65){for(double x:{-.6,.9})push(boundary(p,2.65,0,x,f));for(double y:{.2,3.4})push(boundary(p,2.65,1,y,f));}
  push({f.rad*dot(n,f.u),f.rad*dot(n,f.v),dot(n,f.s)});
  std::vector<Poly> polys={Poly{{-1,-1},{1,-1},{1,1},{-1,1}}};
  bool fail=false;for(auto l:lines){std::vector<Poly> next;for(auto &x:polys){for(double sg:{1.,-1.}){Poly y=clip(x,l,sg);if(y.size()>=3){
#ifdef FAST
        next.push_back(y);
#else
        auto m=disk(y);if(m.A>1e-13)next.push_back(y);
#endif
      }}}polys=std::move(next);if(polys.size()>256){fail=true;break;}}
  double sum=0;int nc=0;double hmax=std::sqrt(1+f.rad*f.rad),r=f.rad;
  double q1=r*r/kap+hmax*r/(kap*kap),q2=r*r/kap+2*r*r*r/(kap*kap)+2*hmax*r*r/(kap*kap*kap);
  double B0=hmax,B1=r+4*hmax*r*r,B2=8*r*r*r+hmax*(20*std::pow(r,4)+4*r*r);
  if(!fail)for(auto &x:polys){
#ifdef FAST
    auto m=lines.empty()?Moment{3.14159265358979323846,{0.,0.}}:disk(x);
#else
    auto m=disk(x);
#endif
    if(m.A<=1e-13)continue;sum+=m.A;V2 c=mul(m.M,1/m.A);
   if(dot(c,c)>1+1e-8){fail=true;break;}
   bool inside=true;for(size_t j=0;j<x.size();j++)if(cross(sub(x[(j+1)%x.size()],x[j]),sub(c,x[j]))< -1e-9)inside=false;
   if(!inside){fail=true;break;}V3 U=raw(f,c),d=norm(U);double T[3];color(p,d,blocker,T);double hu=std::sqrt(dot(U,U)),val=std::max(0.,dot(n,d))/(hu*hu*hu);
   for(int k=0;k<3;k++){double t=std::pow(T[k],1/d.z);o[k]+=m.A*f.scale*val*t;
    if(T[k]>0&&dot(n,U)>0){double tau=-std::log(T[k]),qmin=1/(f.s.z+r*std::hypot(f.u.z,f.v.z));double Tmax=std::pow(T[k],qmin);double H=Tmax*(B2+2*B1*tau*q1+B0*(tau*q2+tau*tau*q1*q1));
     bo[k]+=.5*m.A*f.scale*H*std::max(0.,1-dot(c,c));}}
   nc++;
  }
  if(std::abs(sum-3.14159265358979323846)>1e-8||fail){st[3]=1;sampled(p,n,f,4096,rot,blocker,o);bo[0]=bo[1]=bo[2]=1;}
  for(int k=0;k<3;k++)bo[k]+=std::abs(3.14159265358979323846-sum)*f.scale+1e-10;
  st[0]=nc;st[1]=lines.size();st[2]=sum;
 }
}
