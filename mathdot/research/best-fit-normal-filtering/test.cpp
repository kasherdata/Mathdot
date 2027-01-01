#include <cmath>
#include <cstdio>
#include <vector>
#include <array>
#include <random>
#include <algorithm>
#include <chrono>
#include <limits>
#include <cstdint>
struct V{double x,y,z;V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}V operator*(double s)const{return{x*s,y*s,z*s};}};
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
double norm(V a){return sqrt(dot(a,a));}
V unit(V a){return a*(1/norm(a));}
double angle(V a,V b){return atan2(norm(cross(a,b)),dot(a,b));}
double maxabs(V a){return std::max({fabs(a.x),fabs(a.y),fabs(a.z)});}
float qsource(float x){return std::round(std::clamp(x*.5f+.5f,0.f,1.f)*255.f)*(1.f/255.f)*2.f-1.f;}
double qstore(double x,bool even=false){double y=std::clamp(x*.5+.5,0.,1.)*255.;return (even?std::nearbyint(y):std::round(y))*(2./255.)-1.;}
double qout(float a,bool even=false){float enc=a*.5f+.5f;double q=std::clamp(double(enc),0.,1.)*255.;return (even?std::nearbyint(q):std::round(q))*(2./255.)-1.;}
V quant(V a,bool even=false){return{qout(float(a.x),even),qout(float(a.y),even),qout(float(a.z),even)};}
constexpr int N=1024,M=5;
struct LUT{
 std::array<std::vector<uint8_t>,M> t;
 void bake(){
  for(auto& a:t)a.resize(N*N);
  for(int j=0;j<N;j++)for(int i=0;i<N;i++){
   float u=float(i)/N+.5f/N,v=(float(j)/N+.5f/N)*u;
   V raw{u,v,1};double rr=norm(raw);std::array<double,M> best;best.fill(1e30);std::array<int,M> kbest{};
   for(int k=3;k<255;k+=2){
    float s=float(k)/255.f,px=u*s,py=v*s,pz=s;
    V q{qsource(px),qsource(py),qsource(pz)};
    float e=std::max({fabsf((float(q.x)-px)/s),fabsf((float(q.y)-py)/s),fabsf((float(q.z)-pz)/s)});
    // Compare angular objective on exact RGB8 UNORM decoded centers, no cancellation near optimum.
    V q2=quant(V{px,py,pz});double radi=norm(q2),a=dot(cross(raw,q2),cross(raw,q2))/(rr*rr*radi*radi);
    double err[M]={e,a,a,a,a};bool yes[M]={true,true,fabs(radi-1)<=.25,fabs(radi-1)<=.10,fabs(radi-1)<=.025};
    for(int l=0;l<M;l++)if(yes[l]&&err[l]<best[l]){best[l]=err[l];kbest[l]=k;}
   }
   for(int l=0;l<M;l++)t[l][j*N+i]=(uint8_t)kbest[l];
  }
 }
 V encode(V v,int scheme,bool even=false,bool axis_full=false)const{
  v=unit(v);v={float(v.x),float(v.y),float(v.z)};
  if(scheme==5)return quant(v,even);
  float m=float(maxabs(v)),x=fabsf(float(v.x)),y=fabsf(float(v.y)),z=fabsf(float(v.z)),a,b;
  if(z>=m){a=x/m;b=y/m;}else if(y>=m){a=x/m;b=z/m;}else{a=y/m;b=z/m;}
  if(a<b)std::swap(a,b);
  if(a==0&&axis_full)return quant(v,even);
  // Finite cardinal guard for the CPU reproduction: original y/x is NaN.
  float c=a>0?b/a:0;
  int i=std::clamp(int(a*N),0,N-1),j=std::clamp(int(c*N),0,N-1);
  float k=t[scheme][j*N+i]/255.f;
  if(k==0)return quant(v,even);
  return quant(V{float(v.x)/m*k,float(v.y)/m*k,float(v.z)/m*k},even);
 }
};
struct Stats{double ss=0,radss=0,mx=0,rmin=100,rmax=0;std::vector<double> e;void add(V a,V b){double x=angle(a,b),r=norm(a);e.push_back(x);ss+=x*x;mx=std::max(mx,x);rmin=std::min(rmin,r);rmax=std::max(rmax,r);radss+=(r-1)*(r-1);}void print(const char*name){auto v=e;std::sort(v.begin(),v.end());printf("%s n%zu rms%.9g p95%.9g p99%.9g max%.9g radius %.7g..%.7g radiusRMS%.9g\n",name,v.size(),sqrt(ss/v.size()),v[size_t(.95*v.size())],v[size_t(.99*v.size())],mx,rmin,rmax,sqrt(radss/v.size()));}};
const char*names[]={"source","angular","band25","band10","band025","unit"};
double rnd(std::mt19937_64&g,double a,double b){return std::uniform_real_distribution<double>(a,b)(g);}
V randnorm(std::mt19937_64&g){double z=rnd(g,-1,1),p=rnd(g,0,2*M_PI),r=sqrt(1-z*z);return{r*cos(p),r*sin(p),z};}
int main(){
 LUT lut;auto start=std::chrono::steady_clock::now();lut.bake();printf("bake CPU all5 %.3f s\n",std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count());
 for(int k=0;k<M;k++){int empty=std::count(lut.t[k].begin(),lut.t[k].end(),0);printf("LUT%d no valid candidate %d firstcell %d\n",k,empty,lut.t[k][0]);}
 std::mt19937_64 g(71933);
 for(int mode=0;mode<3;mode++){
  Stats st[6];
  for(int i=0;i<200000;i++){
   V v=randnorm(g);
   if(mode==1){double e=pow(10,rnd(g,-9,-1)),a=rnd(g,0,2*M_PI);v=unit(V{e*cos(a),e*sin(a),1});}
   if(mode==2){double a=rnd(g,.4,1),b=a+rnd(g,-1e-5,1e-5);v=unit(V{a,b,rnd(g,-.1,.1)});}
   for(int k=0;k<6;k++)st[k].add(lut.encode(v,k),v);
  }
  printf("point mode%d\n",mode);for(int k=0;k<6;k++)st[k].print(names[k]);
 }
 for(auto a:{V{1,0,0},V{-1,0,0},V{0,1,0},V{0,0,-1}}){
  V b=lut.encode(a,0),c=lut.encode(a,0,false,true),d=lut.encode(a,0,true,true);
  printf("axis %.0f %.0f %.0f original UV undefined, finite LUT0 scale%d error %.9g radius%.9g unit scale1 error%.9g RNE error%.9g\n",a.x,a.y,a.z,lut.t[0][0],angle(a,b),norm(b),angle(a,c),angle(a,d));
 }
return 0;
}
