#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <iomanip>
#include <algorithm>
#include <vector>
#include <chrono>
struct RNG{uint32_t x;double next(){x^=x<<13;x^=x>>17;x^=x<<5;return (double(x)+.5)/4294967296.;}double gauss(){return std::sqrt(-2*std::log(next()))*std::cos(6.283185307179586*next());}};
template<class T>struct Cov{T x,y,a,b,c;};template<class T>struct Root{T x,y,r,s,t;};
template<class T>Cov<T> merge_cov(std::array<Cov<T>,4> v){
 Cov<T> z{};for(auto q:v){z.x+=q.x*T(.25);z.y+=q.y*T(.25);}
 for(auto q:v){T x=q.x-z.x,y=q.y-z.y;z.a+=(q.a+x*x)*T(.25);z.b+=(q.b+x*y)*T(.25);z.c+=(q.c+y*y)*T(.25);}return z;
}
template<class T>void row(Root<T>& z,T x,T y){
 T r=std::hypot(z.r,x);if(r==0){z.t=std::hypot(z.t,y);return;}
 T c=z.r/r,s=x/r,old=z.s;z.r=r;z.s=c*old+s*y;z.t=std::hypot(z.t,-s*old+c*y);
}
template<class T>Root<T> merge_root(std::array<Root<T>,4> v){
 Root<T> z{};for(auto q:v){z.x+=q.x*T(.25);z.y+=q.y*T(.25);}
 for(auto q:v){row(z,q.r*T(.5),q.s*T(.5));row(z,T(0),q.t*T(.5));row(z,(q.x-z.x)*T(.5),(q.y-z.y)*T(.5));}return z;
}
float h(float x){return float((_Float16)x);}
Cov<float> qcov(Cov<float> z,bool mean){if(mean){z.x=h(z.x);z.y=h(z.y);}z.a=h(z.a);z.b=h(z.b);z.c=h(z.c);return z;}
Root<float> qroot(Root<float> z,bool mean){if(mean){z.x=h(z.x);z.y=h(z.y);}z.r=h(z.r);z.s=h(z.s);z.t=h(z.t);return z;}
struct Metric{long double sum=0,max=0,logSum=0,densityAbs=0,densityMax=0,rankMax=0;long long n=0,negative=0,zero=0,rankNoise=0,densityN=0,densityInvalid=0;};
void score(Metric& s,long double det,long double trace,long double truthDet,long double truthTrace){
 // lambda_min = det/lambda_max, stable for PSD.
 if(det<0)s.negative++;
 if(det<=0)s.zero++;
 if(truthDet<=0){if(det>1e-20L*truthTrace*truthTrace)s.rankNoise++;if(truthTrace>0)s.rankMax=std::max(s.rankMax,std::max(0.L,det)/(truthTrace*truthTrace));return;}
 long double truthMax=(truthTrace+std::sqrt(std::max(0.L,truthTrace*truthTrace-4*truthDet)))/2;
 long double ev=truthDet/truthMax;
 long double max=(trace+std::sqrt(std::max(0.L,trace*trace-4*det)))/2;
 long double est=det>0&&max>0?det/max:0;long double e=std::abs(est-ev)/ev;
 s.sum+=e;s.max=std::max(s.max,e);s.logSum+=std::abs(std::log(std::max(est/ev,1e-30L)));s.n++;
}
template<class T> long double logpdf(Cov<T> c,long double x,long double y){
 long double d=(long double)c.a*c.c-(long double)c.b*c.b;if(d<=0)return INFINITY;
 x-=c.x;y-=c.y;long double m=((long double)c.c*x*x-2*(long double)c.b*x*y+(long double)c.a*y*y)/d;
 if(m<0||!std::isfinite(m)){return INFINITY;} return -.5L*(std::log(d)+m);
}
template<class T> long double logpdf(Root<T> c,long double x,long double y){
 if(c.r<=0||c.t<=0)return INFINITY;
 x-=c.x;y-=c.y;long double u=x/c.r,v=(y-(long double)c.s*u)/c.t;
 return -std::log((long double)c.r*c.t)-.5L*(u*u+v*v);
}
template<class T>void density(Metric& m,T a,Cov<long double> r,long double det){
 if(det<=0)return;
 long double tr=r.a+r.c,l=(tr+std::sqrt(std::max(0.L,tr*tr-4*det)))/2,small=det/l,theta=.5L*std::atan2(2*r.b,r.a-r.c);
 long double co=std::cos(theta),si=std::sin(theta),x=r.x+.5L*std::sqrt(l)*co-std::sqrt(small)*si,y=r.y+.5L*std::sqrt(l)*si+std::sqrt(small)*co;
 long double p=logpdf(a,x,y),q=logpdf(r,x,y);if(!std::isfinite(p)||!std::isfinite(q)){m.densityInvalid++;return;}
 long double e=std::abs(p-q);m.densityN++;m.densityAbs+=e;m.densityMax=std::max(m.densityMax,e);
}
long double det(Cov<float> c){return (long double)c.a*c.c-(long double)c.b*c.b;}
long double det(Root<float> c){return (long double)c.r*c.r*(long double)c.t*c.t;}
long double trace(Cov<float> c){return (long double)c.a+c.c;}
long double trace(Root<float> c){return (long double)c.r*c.r+(long double)c.s*c.s+(long double)c.t*c.t;}
Cov<long double> reference(const std::vector<std::array<float,2>>& a,int side,int x,int y,int width){
 Cov<long double> z{};int n=width*width;for(int j=y;j<y+width;j++)for(int i=x;i<x+width;i++){auto v=a[j*side+i];z.x+=v[0];z.y+=v[1];}z.x/=n;z.y/=n;
 for(int j=y;j<y+width;j++){for(int i=x;i<x+width;i++){auto v=a[j*side+i];long double u=v[0]-z.x,w=v[1]-z.y;z.a+=u*u;z.b+=u*w;z.c+=w*w;}}z.a/=n;z.b/=n;z.c/=n;return z;
}
template<class T>std::array<T,4> get(const std::vector<T>& v,int side,int x,int y){int i=2*x+2*y*side;return{v[i],v[i+1],v[i+side],v[i+side+1]};}
void show(Metric m){std::cout<<"{\"n\":"<<m.n<<",\"mean_relative_minor_error\":"<<(m.n?m.sum/m.n:0)<<",\"max_relative_minor_error\":"<<m.max<<",\"mean_log_error\":"<<(m.n?m.logSum/m.n:0)<<",\"negative\":"<<m.negative<<",\"zero\":"<<m.zero<<",\"rank_noise\":"<<m.rankNoise<<",\"rank_max_det_over_trace_sq\":"<<m.rankMax<<",\"density_n\":"<<m.densityN<<",\"density_invalid\":"<<m.densityInvalid<<",\"density_log_mae\":"<<(m.densityN?m.densityAbs/m.densityN:0)<<",\"density_log_max\":"<<m.densityMax<<"}";}
int main(){
 std::cout<<std::setprecision(12)<<"{\"rows\":[";
 bool first=true;
 for(int fam=0;fam<6;fam++){
  // 0 isotropic, 1 modest anisotropy, 2 strong, 3 extreme, 4 exact rank-one, 5 large offset strong.
  double ratio=fam==0?1:fam==1?.1:fam==2?.01:fam==3?.0001:fam==4?0:.01;
  std::array<Metric,9> m{};
  for(int seed=1;seed<=16;seed++){
   int side=32;RNG r{uint32_t(seed*1399+fam*17)};double angle=6.283185307179586*r.next(),co=std::cos(angle),si=std::sin(angle),mx=fam==5?1000:.2,my=fam==5?-1000:-.1;
   std::vector<std::array<float,2>> a;std::vector<Cov<float>> c,ch,cm;std::vector<Root<float>> q,qh,qm;std::vector<Cov<double>> cd;
   for(int i=0;i<side*side;i++){
    double u=.1*r.gauss(),v=.1*ratio*r.gauss();float x=float(mx+co*u-si*v),y=float(my+si*u+co*v);
    if(fam==4){x=float(u);y=2*x;}
    a.push_back({x,y});Cov<float> b{x,y,0,0,0};Root<float> z{x,y,0,0,0};c.push_back(b);ch.push_back(b);cm.push_back(qcov(b,true));q.push_back(z);qh.push_back(z);qm.push_back(qroot(z,true));cd.push_back({x,y,0,0,0});
   }
   for(int width=2,cur=side;cur>=2;width*=2){
    int ns=cur/2;decltype(c) c2,ch2,cm2;decltype(q) q2,qh2,qm2;decltype(cd) cd2;
    for(int y=0;y<ns;y++)for(int x=0;x<ns;x++){
     auto a0=merge_cov(get(c,cur,x,y));auto a1=qcov(merge_cov(get(ch,cur,x,y)),false);auto a2=qcov(merge_cov(get(cm,cur,x,y)),true);
     auto b0=merge_root(get(q,cur,x,y));auto b1=qroot(merge_root(get(qh,cur,x,y)),false);auto b2=qroot(merge_root(get(qm,cur,x,y)),true);auto d=merge_cov(get(cd,cur,x,y));
     c2.push_back(a0);ch2.push_back(a1);cm2.push_back(a2);q2.push_back(b0);qh2.push_back(b1);qm2.push_back(b2);cd2.push_back(d);
     auto ref=reference(a,side,x*width,y*width,width);long double dt=ref.a*ref.c-ref.b*ref.b,tr=ref.a+ref.c;if(fam==4)dt=0;
     // F32 covariance determinant computed using FP64 from the stored components: stronger than naive F32 determinant.
     score(m[0],det(a0),trace(a0),dt,tr);score(m[1],det(b0),trace(b0),dt,tr);
     score(m[2],det(a1),trace(a1),dt,tr);score(m[3],det(b1),trace(b1),dt,tr);
     score(m[4],det(a2),trace(a2),dt,tr);score(m[5],det(b2),trace(b2),dt,tr);
     score(m[6],(long double)d.a*d.c-(long double)d.b*d.b,(long double)d.a+d.c,dt,tr);
     density(m[0],a0,ref,dt);density(m[1],b0,ref,dt);density(m[2],a1,ref,dt);density(m[3],b1,ref,dt);density(m[4],a2,ref,dt);density(m[5],b2,ref,dt);density(m[6],d,ref,dt);
     Cov<float> finalc{float(d.x),float(d.y),h(float(d.a)),h(float(d.b)),h(float(d.c))};double rr=std::sqrt(std::max(0.,d.a)),ss=rr>0?d.b/rr:0,tt=std::sqrt(std::max(0.,d.c-ss*ss));Root<float> finalr{float(d.x),float(d.y),h(float(rr)),h(float(ss)),h(float(tt))};
     score(m[7],det(finalc),trace(finalc),dt,tr);score(m[8],det(finalr),trace(finalr),dt,tr);density(m[7],finalc,ref,dt);density(m[8],finalr,ref,dt);
    }
    c.swap(c2);ch.swap(ch2);cm.swap(cm2);q.swap(q2);qh.swap(qh2);qm.swap(qm2);cd.swap(cd2);cur=ns;
   }
  }
  if(!first){std::cout<<",";}first=false;std::cout<<"{\"family\":"<<fam<<",\"cov32\":";show(m[0]);std::cout<<",\"root32\":";show(m[1]);std::cout<<",\"cov16\":";show(m[2]);std::cout<<",\"root16\":";show(m[3]);std::cout<<",\"allcov16\":";show(m[4]);std::cout<<",\"allroot16\":";show(m[5]);std::cout<<",\"cov64\":";show(m[6]);std::cout<<",\"finalcov16\":";show(m[7]);std::cout<<",\"finalroot16\":";show(m[8]);std::cout<<"}";
 }
 std::cout<<"],\"timing\":[";
 std::vector<std::array<Cov<float>,4>> A;std::vector<std::array<Root<float>,4>> B;RNG rr{517};
 for(int i=0;i<30000;i++){std::array<Cov<float>,4>a;std::array<Root<float>,4>b;for(int j=0;j<4;j++){float x=rr.next()*.2,y=rr.next()*.2,r=.01+rr.next()*.1,s=rr.next()*.1,t=.001+rr.next()*.05;b[j]={x,y,r,s,t};a[j]={x,y,r*r,r*s,s*s+t*t};}A.push_back(a);B.push_back(b);}
 first=true;double checksum=0;
 for(auto order:std::array<std::array<int,2>,3>{{{{0,1}},{{1,0}},{{0,1}}}})for(int m:order){auto t=std::chrono::steady_clock::now();double sum=0;
  for(int rep=0;rep<4;rep++)for(size_t i=0;i<A.size();i++){if(m==0){auto z=merge_cov(A[i]);sum+=z.a+z.b+z.c;}else{auto z=merge_root(B[i]);sum+=z.r+z.s+z.t;}}
  double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();checksum+=sum;
  if(!first){std::cout<<",";}first=false;std::cout<<"{\"method\":"<<m<<",\"ms\":"<<ms<<"}";
 }std::cout<<"],\"checksum\":"<<checksum<<"}\n";
}
