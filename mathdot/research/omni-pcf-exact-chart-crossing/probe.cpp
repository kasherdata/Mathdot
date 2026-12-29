#include <cmath>
#include <algorithm>
#include <iostream>
#include <random>
#include <array>
#include <cassert>
#include <iomanip>
using std::clamp;
constexpr double PI=3.14159265358979323846;
struct V2 {double x,y; V2 operator*(double s)const{return{x*s,y*s};}};
struct V3 {double x,y,z;};
double dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V3 ray(V2 p,int sign){double s=p.x*p.x+p.y*p.y;return{2*p.x/(1+s),2*p.y/(1+s),sign*(1-s)/(1+s)};}
V2 project(V3 v){double d=1+std::abs(v.z);return{v.x/d,v.y/d};}
V3 sphere(double theta,double z){double r=std::sqrt(1-z*z);return{std::cos(theta)*r,std::sin(theta)*r,z};}
double err(V2 a,V2 b){return std::hypot(a.x-b.x,a.y-b.y);}
struct Occluder{V3 axis;double threshold; double visibility(V3 d)const{return dot(axis,d)>threshold?0:1;}};
double pixel(const Occluder &oc,int sign,int N,int x,int y,int border){
 // Model cubemap-converted full-square chart, or direct clipped chart with boundary fill.
 x=clamp(x,0,N-1);y=clamp(y,0,N-1);
 V2 p{2*(x+0.5)/N-1,2*(y+0.5)/N-1};
 if(border&&p.x*p.x+p.y*p.y>1)return border==1?1:0;
 return oc.visibility(ray(p,sign));
}
double pcf(const Occluder&oc,int sign,int N,V2 p,int border){
 double x=(p.x*0.5+0.5)*N-0.5,y=(p.y*0.5+0.5)*N-0.5;
 int i=(int)std::floor(x),j=(int)std::floor(y);
 double a=x-i,b=y-j;
 return (1-b)*((1-a)*pixel(oc,sign,N,i,j,border)+a*pixel(oc,sign,N,i+1,j,border))
    + b*((1-a)*pixel(oc,sign,N,i,j+1,border)+a*pixel(oc,sign,N,i+1,j+1,border));
}
float fract(float x){return x-std::floor(x);}
float quick_hash(float x,float y,float taa){
 float q=taa*5.588238f;float d=(x+q)*0.06711056f+(y+q)*0.00583715f;
 return fract(52.9829189f*fract(d));
}
struct Sample{V2 orig,fix,ref;int s,rs;double radius;bool cross;};
Sample sample(float x,float y,int sign){
 float d2=x*x+y*y;
 bool flip=d2>1;
 double rd2=double(x)*x+double(y)*y;
 V3 exact_ray=ray({x,y},sign);
 Sample s{{x,y},{x,y},project(exact_ray),flip?-sign:sign,exact_ray.z>=0?1:-1,std::sqrt(rd2),flip};
 if(flip){float r=std::sqrt(d2);float scale=2.0f/r-1.0f;s.orig={float(x*scale),float(y*scale)};s.fix={float(x/d2),float(y/d2)};}
 if(std::abs(exact_ray.z)<1e-15)s.rs=s.s; // exact seam map can choose either
 return s;
}
struct Acc{
 uint64_t taps=0,cross=0,branchdiff=0,queries=0,win=0,tie=0,lose=0;
 double olduv=0,newuv=0,omax=0,nmax=0,oref=0,nref=0,omae=0,nmae=0,omse=0,nmse=0,omaxvis=0,nmaxvis=0;
 void addTap(const Sample& s,int N){
  taps++;if(s.cross){cross++;double old=err(s.orig,s.ref)*N/2,newv=err(s.fix,s.ref)*N/2;
   olduv+=old;newuv+=newv;omax=std::max(omax,old);nmax=std::max(nmax,newv);}
  branchdiff+=s.s!=s.rs;
 }
 void addQuery(double orig,double fix,double tex,double geom){
  queries++;
  oref+=std::abs(orig-tex);nref+=std::abs(fix-tex);
  double a=std::abs(orig-geom),b=std::abs(fix-geom);
  omae+=a;nmae+=b;omse+=a*a;nmse+=b*b;omaxvis=std::max(omaxvis,a);nmaxvis=std::max(nmaxvis,b);
  if(b<a-1e-9)win++;else if(b>a+1e-9)lose++;else tie++;
 }
};
int main(int argc,char**argv){
 std::mt19937 rng(argc>1?std::stoul(argv[1]):6532241);
 auto uni=[&](double a,double b){return std::uniform_real_distribution<double>(a,b)(rng);};
 std::cout<<std::setprecision(12);
 uint64_t tested=0,nonfinite=0;double maxerr=0,maxold=0;
 // Exact transition independent 3D inverse: wide radii, both hemispheres and azimuths.
 for(int k=0;k<100000;k++){
   double r=1+std::exp(uni(-16,std::log(8.0))),a=uni(-PI,PI);
   auto s=sample(float(r*std::cos(a)),float(r*std::sin(a)),k%2?1:-1);
   if(s.cross){tested++;maxerr=std::max(maxerr,err(s.fix,s.ref));maxold=std::max(maxold,err(s.orig,s.ref));
    nonfinite+=!std::isfinite(s.fix.x)||!std::isfinite(s.fix.y);}
 }
 // ULP-near seam branch: F32 d2 can round to 1 despite double-precision radial crossing.
 for(float y:{0.0f,1e-5f,1e-4f,2e-4f,3e-4f,5e-4f}){
   auto s=sample(1.0f,y,1);std::cout<<"seam_precision "<<y<<" float_flip "<<s.cross<<" true_flip "<<(s.rs<0)<<"\n";
 }
 // Unchanged no-cross result and constant-visibility chart controls.
 auto saved_rng=rng;uint64_t controls=0,control_errors=0;
 for(int n:{16,64,256})for(int k=0;k<2048;k++){
   double r=uni(0,1),a=uni(-PI,PI);auto t=sample(float(r*std::cos(a)),float(r*std::sin(a)),k%2?1:-1);
   controls++;if(!t.cross)control_errors+=err(t.orig,t.fix)!=0;
   for(double threshold:{-2.0,2.0}){
    Occluder oc{{1,0,0},threshold};controls++;control_errors+=std::abs(pcf(oc,t.s,n,t.orig,0)-pcf(oc,t.s,n,t.fix,0))>1e-12;
   }
 }
 std::cout<<"controls "<<controls<<" errors "<<control_errors<<"\n";assert(!control_errors);rng=saved_rng;
 std::cout<<"wide_cross "<<tested<<" old_max "<<maxold<<" new_max "<<maxerr<<" nonfinite "<<nonfinite<<"\n";
 // Actual source gets Vogel counts1/4/8/16/32; study low medium and ultra.
 // Each query consists of unchanged source chart offset/rotation and PCF comparisons.
 for(int N:{16,32,64,128,256,512,1024})
 for(int samples:{4,8,32})
 for(double blur:{1.0,4.0,8.0})
 for(int target:{0,1,2}) {
  int qradius=samples==32?4:2;
  std::array<V2,32> kernel;
  for(int i=0;i<samples;i++){
   float r=std::sqrt(float(i)+0.5f)/std::sqrt(float(samples));
   float theta=float(i)*2.4f;
   kernel[i]={float(std::cos(theta)*r),float(std::sin(theta)*r)};
  }
  Acc acc[3]; 
  double prevO[3]={},prevF[3]={},prevG=0;double tO[3]={},tF[3]={};uint64_t temporal=0;
  for(int scene=0;scene<128;scene++){
   double theta0=uni(-PI,PI),z0=uni(-0.25,0.25),rad=uni(0.06,0.65);
   Occluder oc{sphere(theta0,z0),std::cos(rad)};
   // Target 0 = penumbra near seam; 1 = away-seam generic control; 2 = broad untargeted.
   double az=theta0+(scene%2?1:-1)*rad+uni(-0.05,0.05);
   double z=target==0?uni(-0.04,0.04):target==1?(scene%2?1:-1)*uni(0.82,0.98):uni(-1,1);
   double sx=uni(0,1920),sy=uni(0,1080);
   for(int frame=0;frame<8;frame++){
    double rz=clamp(z+(frame-3.5)*(target==0?0.018:0.005),-0.9999,0.9999);
    V3 v=sphere(az+(frame-3.5)*0.0015,rz);int sign=rz>=0?1:-1;
    V2 base=project(v);float cx=float(base.x),cy=float(base.y);
    float s=float(2*blur*qradius/N/(1+std::abs(rz)));
    float angle=quick_hash(float(sx),float(sy),float(frame))*float(2*PI);
    float sn=std::sin(angle),cs=std::cos(angle);
    double O[3]={},F[3]={},R[3]={},G=0;
    for(int k=0;k<samples;k++){
     float dx=cs*float(kernel[k].x)+sn*float(kernel[k].y);
     float dy=-sn*float(kernel[k].x)+cs*float(kernel[k].y);
     float x=cx+s*dx,y=cy+s*dy;
     Sample tap=sample(x,y,sign);G+=oc.visibility(ray({x,y},sign));
     for(int border=0;border<3;border++){
      auto &a=acc[border];a.addTap(tap,N);
      O[border]+=pcf(oc,tap.s,N,tap.orig,border);
      F[border]+=pcf(oc,tap.s,N,tap.fix,border);
      R[border]+=pcf(oc,tap.rs,N,tap.ref,border);
     }
    }
    G/=samples;
    for(int border=0;border<3;border++){
     O[border]/=samples;F[border]/=samples;R[border]/=samples;
     acc[border].addQuery(O[border],F[border],R[border],G);
     if(frame){tO[border]+=std::abs((O[border]-prevO[border])-(G-prevG));tF[border]+=std::abs((F[border]-prevF[border])-(G-prevG));}
     prevO[border]=O[border];prevF[border]=F[border];
    }
    if(frame)temporal++;
    prevG=G;
   }
  }
  for(int border=0;border<3;border++){
   auto &a=acc[border];
   std::cout<<"row "<<N<<" "<<samples<<" "<<blur<<" "<<target<<" "<<border<<" "<<a.taps<<" "<<a.cross<<" "<<a.branchdiff<<" "<<a.queries<<" "<<a.olduv<<" "<<a.newuv<<" "<<a.omax<<" "<<a.nmax<<" "<<a.oref<<" "<<a.nref<<" "<<a.omae<<" "<<a.nmae<<" "<<a.omse<<" "<<a.nmse<<" "<<a.omaxvis<<" "<<a.nmaxvis<<" "<<a.win<<" "<<a.tie<<" "<<a.lose<<" "<<temporal<<" "<<tO[border]<<" "<<tF[border]<<"\n";
  }
 }
}
