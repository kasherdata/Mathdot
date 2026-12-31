// Original CPU thin-pane homogeneous single-scattering line integral.
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>
#include <cstddef>
struct Pane{double z; std::vector<double>x,y,t;int nx,ny;};
static std::vector<Pane>P;
extern "C" void reset_panes(){P.clear();}
extern "C" void add_pane(double z,int nx,int ny,const double *x,const double*y,const double*t){
 Pane p; p.z=z;p.nx=nx;p.ny=ny;p.x.assign(x,x+nx);p.y.assign(y,y+ny);p.t.assign(t,t+3*(nx-1)*(ny-1));P.push_back(std::move(p));
}
struct Source{double s,t,q,dx,dy,dz;std::vector<std::vector<double>> transformed;};
static inline int index(const std::vector<double>& a,double v){return int(std::upper_bound(a.begin(),a.end(),v)-a.begin())-1;}
static inline double hg(double g,double mu){return (1-g*g)/(4*3.141592653589793*std::pow(1+g*g-2*g*mu,1.5));}
static inline void transfer(const Source &src,const double *O,const double*D,double l,int kind,bool block,double out[3]){
 out[0]=out[1]=out[2]=1;
 const double z=O[2]+l*D[2],x=O[0]+l*D[0],y=O[1]+l*D[1];
 if(kind==3){out[0]=out[1]=out[2]=.22;return;}
 for(size_t p=0;p<P.size();p++){
   const auto &a=P[p];double dz=a.z-z;if(dz<=1e-12)continue;
   double px=x+dz*src.s,py=y+dz*src.t;int i=index(a.x,px),j=index(a.y,py);
   if(i<0||i>=a.nx-1||j<0||j>=a.ny-1){if(p==0){out[0]=out[1]=out[2]=0;return;}continue;}
   const auto &m=src.transformed[p];size_t k=3*(j*(a.nx-1)+i);
   if(kind==2){if(p==0&&m[k]==0&&m[k+1]==0&&m[k+2]==0){out[0]=out[1]=out[2]=0;return;}}
   else for(int c=0;c<3;c++)out[c]*=m[k+c];
 }
 if(block){double dz=2.65-z;if(dz>0&&x+dz*src.s>-.6&&x+dz*src.s<.9&&y+dz*src.t>.2&&y+dz*src.t<3.4)out[0]=out[1]=out[2]=0;}
}
static inline void cuts(std::vector<double>&v,double a,double b,const std::vector<double>&C,double L){
 if(std::abs(b)<1e-13)return;
 double lo=std::min(a,a+b*L),hi=std::max(a,a+b*L);
 auto i=std::upper_bound(C.begin(),C.end(),lo);
 for(;i!=C.end()&&*i<hi;i++){double x=(*i-a)/b;if(x>0&&x<L)v.push_back(x);}
}
static inline double integrated(double E0,double slope,double a,double b){
 // E0=σt*(4-Oz)*q, slope=σt*(1-Dz*q).
 const double d=b-a,k=std::abs(slope),low=std::min(E0+slope*a,E0+slope*b);
 if(k*d<1e-8)return std::exp(-low)*d*(1-.5*k*d+(k*d)*(k*d)/6.);
 return std::exp(-low)*(-std::expm1(-k*d))/k;
}
extern "C" void render(int count,const double *O,const double *D,const double*dist,const double*N,int res,int steps,int kind,double st,double ss,double g,double cs,double ct,double hs,double ht,int block,double*out,double*surf,double*work){
 std::vector<Source>S;S.reserve(res*res);
 for(int j=0;j<res;j++)for(int i=0;i<res;i++){
  Source s;s.s=cs+hs*(2*(i+.5)/res-1);s.t=ct+ht*(2*(j+.5)/res-1);s.q=std::sqrt(1+s.s*s.s+s.t*s.t);s.dx=s.s/s.q;s.dy=s.t/s.q;s.dz=1/s.q;
  for(auto &p:P){std::vector<double>a;for(auto t:p.t)a.push_back(std::pow(t,s.q));s.transformed.push_back(std::move(a));}S.push_back(std::move(s));
 }
 #pragma omp parallel for schedule(dynamic,16)
 for(int i=0;i<count;i++){
  const double *d=D+3*i,*n=N+3*i;double L=dist[i],a[3]={},b[3]={};double cnt=0;
  std::vector<double> C;C.reserve(128);
  for(auto &s:S){
   double mu=(d[0]*s.dx+d[1]*s.dy+d[2]*s.dz),ph=hg(g,std::clamp(mu,-1.,1.));
   double E0=st*(4-O[2])*s.q,k=st*(1-d[2]*s.q),V[3];
   // Endpoint direct surface irradiance, physical same medium before camera attenuation.
   transfer(s,O,d,L,0,block,V);double lightpath=std::max(0.,4-O[2]-L*d[2])*s.q;
   double surfaceW=std::max(0.,n[0]*s.dx+n[1]*s.dy+n[2]*s.dz)*std::exp(-st*lightpath);
   for(int c=0;c<3;c++)b[c]+=surfaceW*V[c];
   if(steps>0){
    for(int j=0;j<steps;j++){double l=(j+.5)*L/steps;transfer(s,O,d,l,kind,block,V);double w=std::exp(-E0-k*l)*L/steps*ph*ss;for(int c=0;c<3;c++)a[c]+=w*V[c];cnt++;}
   }else{
    C.clear();C.push_back(0);C.push_back(L);
    if(kind!=3){
     for(auto &p:P){
      double ax=O[0]+(p.z-O[2])*s.s,bx=d[0]-d[2]*s.s,ay=O[1]+(p.z-O[2])*s.t,by=d[1]-d[2]*s.t;
      cuts(C,ax,bx,p.x,L);cuts(C,ay,by,p.y,L);
      if(std::abs(d[2])>1e-13){double x=(p.z-O[2])/d[2];if(x>0&&x<L)C.push_back(x);}
     }
     if(block){static const std::vector<double>X={-.6,.9},Y={.2,3.4};cuts(C,O[0]+(2.65-O[2])*s.s,d[0]-d[2]*s.s,X,L);cuts(C,O[1]+(2.65-O[2])*s.t,d[1]-d[2]*s.t,Y,L);if(std::abs(d[2])>1e-13){double x=(2.65-O[2])/d[2];if(x>0&&x<L)C.push_back(x);}}
    }
    std::sort(C.begin(),C.end());C.erase(std::unique(C.begin(),C.end()),C.end());
    for(size_t j=1;j<C.size();j++){double l=(C[j]+C[j-1])*.5;transfer(s,O,d,l,kind,block,V);double w=integrated(E0,k,C[j-1],C[j])*ph*ss;for(int c=0;c<3;c++)a[c]+=w*V[c];cnt++;}
   }
  }
  for(int c=0;c<3;c++){out[3*i+c]=a[c]/S.size();surf[3*i+c]=b[c]/S.size();}work[i]=cnt;
 }
}
