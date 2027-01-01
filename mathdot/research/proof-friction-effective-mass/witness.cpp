#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <random>
#include <vector>
#include <type_traits>
using namespace std;
template<class T> struct V {T x,y,z;};
template<class T> V<T> add(V<T>a,V<T>b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
template<class T> V<T> sub(V<T>a,V<T>b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
template<class T> V<T> mul(V<T>a,T t){return{a.x*t,a.y*t,a.z*t};}
template<class T> V<T> cross(V<T>a,V<T>b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
template<class T> T dot(V<T>a,V<T>b){return a.x*b.x+a.y*b.y+a.z*b.z;}
template<class T> T len(V<T>a){return sqrt(dot(a,a));}
template<class T> V<T> norm(V<T>a){T l=len(a);return l==T(0)?V<T>{}:V<T>{a.x/l,a.y/l,a.z/l};}
template<class T> struct M {V<T> row[3];};
template<class T> V<T> xf(const M<T>&m,V<T>a){return{dot(m.row[0],a),dot(m.row[1],a),dot(m.row[2],a)};}
template<class T> V<T> col(const M<T>&m,int i){if(i==0)return{m.row[0].x,m.row[1].x,m.row[2].x};if(i==1)return{m.row[0].y,m.row[1].y,m.row[2].y};return{m.row[0].z,m.row[1].z,m.row[2].z};}
template<class T> M<T> transpose(const M<T>&m){return{{col(m,0),col(m,1),col(m,2)}};}
template<class T> M<T> mm(const M<T>&a,const M<T>&b){M<T> o;for(int i=0;i<3;i++)o.row[i]={dot(a.row[i],col(b,0)),dot(a.row[i],col(b,1)),dot(a.row[i],col(b,2))};return o;}
template<class T,class U> V<T> cv(V<U>a){return{T(a.x),T(a.y),T(a.z)};}
template<class T,class U> M<T> cm(const M<U>&m){return{{cv<T>(m.row[0]),cv<T>(m.row[1]),cv<T>(m.row[2])}};}
struct C {V<float> a,b;M<float> A,B;float ma,mb;bool soft;int kind;};
float source(const C&c,V<float>tv){
 V<float> ta=xf(c.A,cross(c.a,tv));
 if(c.soft)return (c.ma+c.mb)+dot(tv,cross(ta,c.a));
 V<float> tb=xf(c.B,cross(c.b,tv));
 return (c.ma+c.mb)+dot(tv,add(cross(ta,c.a),cross(tb,c.b)));
}
float triple(const C&c,V<float>tv){
 V<float> q=cross(c.a,tv);float a=dot(q,xf(c.A,q));
 if(c.soft)return (c.ma+c.mb)+a;
 V<float> r=cross(c.b,tv);float b=dot(r,xf(c.B,r));
 return (c.ma+c.mb)+(a+b);
}
long double reference(const C&c,V<float>tv){
 auto a=cv<long double>(c.a),b=cv<long double>(c.b),t=cv<long double>(tv);
 auto q=cross(a,t),r=cross(b,t);
 long double z=dot(q,xf(cm<long double>(c.A),q));
 if(!c.soft)z+=dot(r,xf(cm<long double>(c.B),r));
 return (long double)c.ma+(long double)c.mb+z;
}
template<class T> struct Q {T xx,yy,zz,xy,xz,yz;};
Q<double> one_quad(V<float> r,const M<float>&J){
 V<double> s=cv<double>(r);auto I=cm<double>(J);
 V<double> a=cross(s,{1.,0.,0.}),b=cross(s,{0.,1.,0.}),c=cross(s,{0.,0.,1.});
 V<double> ia=xf(I,a),ib=xf(I,b),ic=xf(I,c);
 // Symmetrized value preserves exact real quadratic even for a slightly asymmetric stored tensor.
 return{dot(a,ia),dot(b,ib),dot(c,ic),.5*(dot(a,ib)+dot(b,ia)),.5*(dot(a,ic)+dot(c,ia)),.5*(dot(b,ic)+dot(c,ib))};
}
template<class T> Q<T> cache(const C&c){
 auto a=one_quad(c.a,c.A);
 if(!c.soft){auto b=one_quad(c.b,c.B);a={a.xx+b.xx,a.yy+b.yy,a.zz+b.zz,a.xy+b.xy,a.xz+b.xz,a.yz+b.yz};}
 return{T(a.xx),T(a.yy),T(a.zz),T(a.xy),T(a.xz),T(a.yz)};
}
template<class T> float cached(const C&c,const Q<T>&q,V<float>v){
 T x=v.x,y=v.y,z=v.z;
 T d=x*(q.xx*x+q.xy*y+q.xz*z)+y*(q.xy*x+q.yy*y+q.yz*z)+z*(q.xz*x+q.yz*y+q.zz*z);
 // Keep the source scalar inverse mass separately; do not replace with tv squared norm.
 return float(T(c.ma)+T(c.mb)+d);
}
uint32_t bits(float x){uint32_t a;memcpy(&a,&x,4);return a;}
bool samev(V<float>a,V<float>b){return bits(a.x)==bits(b.x)&&bits(a.y)==bits(b.y)&&bits(a.z)==bits(b.z);}
bool sameM(const M<float>&a,const M<float>&b){for(int i=0;i<3;i++)if(!samev(a.row[i],b.row[i]))return false;return true;}
bool sameC(const C&a,const C&b){return samev(a.a,b.a)&&samev(a.b,b.b)&&sameM(a.A,b.A)&&sameM(a.B,b.B)&&bits(a.ma)==bits(b.ma)&&bits(a.mb)==bits(b.mb)&&a.soft==b.soft;}
mt19937 rng(4291821);
float unif(float a=-1.f,float b=1.f){uniform_real_distribution<float> u(a,b);return u(rng);}
float logu(float a,float b){return powf(10.f,unif(a,b));}
V<float> randv(float scale=1){return{unif()*scale,unif()*scale,unif()*scale};}
V<float> unit(){for(;;){auto a=randv();if(dot(a,a)>.001f)return norm(a);}}
M<float> rotation(){
 auto x=unit();auto q=unit();auto y=norm(cross(q,x));if(len(y)<.5f)return rotation();
 auto z=norm(cross(x,y));return transpose(M<float>{{x,y,z}});
}
M<float> inertia(M<float> R,V<float> d){
 M<float> D{{{d.x,0,0},{0,d.y,0},{0,0,d.z}}};
 return mm(mm(R,D),transpose(R));
}
M<float> zeroM{};
struct F {C c;V<float> tv;M<float> rot;V<float> eig;};
F generate(int kind){
 C c{};c.kind=kind;c.a=randv(2);c.b=randv(2);c.ma=logu(-1,1);c.mb=logu(-1,1);
 M<float> R=rotation();V<float>d={logu(-1,1),logu(-1,1),logu(-1,1)};
 c.A=inertia(R,d);c.B=inertia(rotation(),{logu(-1,1),logu(-1,1),logu(-1,1)});
 auto t=unit();
 if(kind==1){c.B=zeroM;c.mb=0;}
 if(kind==2){c.B=zeroM;c.soft=true;c.b={};}
 if(kind==3){d={logu(-3,-2),logu(-1,1),logu(2,3)};c.A=inertia(R,d);c.B=inertia(rotation(),{logu(-3,-2),logu(-1,1),logu(2,3)});c.ma=logu(-2,0);c.mb=logu(-2,0);}
 if(kind==4){auto perp=norm(cross(t,unit()));c.a=add(mul(t,logu(-1,3)),mul(perp,logu(-7,-3)));c.B=zeroM;c.mb=0;c.ma=logu(-8,-3);}
 if(kind==5){d={logu(-8,-5),logu(-1,1),logu(5,8)};c.A=inertia(R,d);c.B=zeroM;c.mb=0;c.ma=logu(-8,-5);auto q=col(R,0);t=norm(cross(q,unit()));c.a=cross(t,q);c.a=add(c.a,mul(t,unif(-1,1)));}
 if(kind==6){t=mul(t,unif(.25,2));}
 if(kind==7){c.a={};c.b={};}
 if(kind==8){c.A.row[0].x=-logu(-1,2);c.A.row[0].y=unif(-20,20);c.ma=logu(-3,-1);c.B=zeroM;c.mb=0;}
 return{c,t,R,d};
}
struct Stat {uint64_t n=0,nonposRef=0,nonfinite=0,signBad[4]{},bad[4]{},better=0,worse=0,bitdiff=0;long double maxrel[4]{},sqrel[4]{};};
void assess(Stat&s,const C&c,V<float>tv){
 long double ref=reference(c,tv);float out[4]={source(c,tv),triple(c,tv),cached(c,cache<float>(c),tv),cached(c,cache<double>(c),tv)};
 s.n++;if(ref<=0)s.nonposRef++;
 long double denom=max(abs(ref),1e-30L);long double er[4]{};
 for(int k=0;k<4;k++){if(!isfinite(out[k]))s.nonfinite++;if((out[k]>0)!=(ref>0))s.signBad[k]++;
  er[k]=abs((long double)out[k]-ref)/denom;if(er[k]>1e-5L)s.bad[k]++;
  s.maxrel[k]=max(s.maxrel[k],er[k]);s.sqrel[k]+=er[k]*er[k];}
 if(er[1]+1e-15L<er[0])s.better++;if(er[1]>er[0]+1e-15L)s.worse++;if(bits(out[0])!=bits(out[1]))s.bitdiff++;
}
void hexv(V<float>a){printf("%a %a %a ",double(a.x),double(a.y),double(a.z));}
void exact_case(const C&c,V<float>tv){
 printf("DYADIC %d %a %a ",c.soft?1:0,double(c.ma),double(c.mb));hexv(c.a);hexv(c.b);hexv(tv);for(auto r:c.A.row)hexv(r);for(auto r:c.B.row)hexv(r);printf("%a %a %a %a %.21Lg\n",double(source(c,tv)),double(triple(c,tv)),double(cached(c,cache<float>(c),tv)),double(cached(c,cache<double>(c),tv)),reference(c,tv));
}
using Clock=chrono::steady_clock;volatile double sink=0.;
template<int Mode> double timing(const vector<C>&cs,const vector<V<float>>&vs,int K,int stride,int kind){
 auto start=Clock::now();double sum=0;
 for(size_t i=0;i<cs.size();i++){
  const C&c=cs[i];
  if constexpr(Mode==0){for(int j=0;j<K;j++)sum+=source(c,vs[i*stride+j]);}
  if constexpr(Mode==1){for(int j=0;j<K;j++)sum+=triple(c,vs[i*stride+j]);}
  if constexpr(Mode==2){auto q=cache<float>(c);for(int j=0;j<K;j++)sum+=cached(c,q,vs[i*stride+j]);}
  if constexpr(Mode==3){auto q=cache<double>(c);for(int j=0;j<K;j++)sum+=cached(c,q,vs[i*stride+j]);}
 }
 sink=sum;return chrono::duration<double,milli>(Clock::now()-start).count();
}
template<class T> struct Vel{V<T> la,lb,wa,wb,acc;};
template<class T> V<T> rel(const Vel<T>&v,V<T>a,V<T>b){return sub(add(v.lb,cross(v.wb,b)),add(v.la,cross(v.wa,a)));}
template<class T> void apply(Vel<T>&v,V<T> a,V<T>b,const M<T>&A,const M<T>&B,T ma,T mb,V<T>j){
 v.la=sub(v.la,mul(j,ma));v.lb=add(v.lb,mul(j,mb));
 v.wa=sub(v.wa,xf(A,cross(a,j)));v.wb=add(v.wb,xf(B,cross(b,j)));
}
template<class T> V<T> tangent(V<T> dv,V<T> n){return sub(dv,mul(n,dot(n,dv)));}
long double work_delta(const C&c,V<float>dv,V<float>j){
 auto a=cv<long double>(c.a),b=cv<long double>(c.b),q=cv<long double>(j),v=cv<long double>(dv);
 auto k=add(mul(q,(long double)c.ma+c.mb),add(cross(xf(cm<long double>(c.A),cross(a,q)),a),cross(xf(cm<long double>(c.B),cross(b,q)),b)));
 return dot(q,v)+.5L*dot(q,k);
}
struct Sim {double tangent_final,acc_final;int bad=0,work_positive=0,overshoot=0;double max_positive=0;};
template<int Mode> Sim simulate(C c,Vel<float> v,V<float>n,float jtMax,int iterations){
 auto qf=cache<float>(c);auto qd=cache<double>(c);Sim s{};
 for(int it=0;it<iterations;it++){
  V<float>dv=rel(v,c.a,c.b);auto tv=tangent(dv,n);float speed=len(tv);if(!(speed>0.0001f))break;tv={tv.x/speed,tv.y/speed,tv.z/speed};
  float den=Mode==0?source(c,tv):Mode==1?triple(c,tv):Mode==2?cached(c,qf,tv):cached(c,qd,tv);
  if(!(den>0)||!isfinite(den)){s.bad++;break;}
  auto j=mul(tv,-speed/den);auto old=v.acc;v.acc=add(v.acc,j);float fi=len(v.acc);
  if(fi>1e-5f&&fi>jtMax)v.acc=mul(v.acc,jtMax/fi);
  j=sub(v.acc,old);if(len(v.acc)>jtMax+max(1e-5f,1e-5f*jtMax))s.overshoot++;
  long double dE=work_delta(c,dv,j);if(dE>1e-6L){s.work_positive++;s.max_positive=max(s.max_positive,double(dE));}
  apply(v,c.a,c.b,c.A,c.B,c.ma,c.mb,j);
 }
 s.tangent_final=len(tangent(rel(v,c.a,c.b),n));s.acc_final=len(v.acc);
 return s;
}
Sim ideal_sim(C c,Vel<float> v0,V<float> n0,float cap,int iterations){
 using T=long double;Vel<T> v{cv<T>(v0.la),cv<T>(v0.lb),cv<T>(v0.wa),cv<T>(v0.wb),cv<T>(v0.acc)};
 auto a=cv<T>(c.a),b=cv<T>(c.b),n=cv<T>(n0);auto A=cm<T>(c.A),B=cm<T>(c.B);T ma=c.ma,mb=c.mb;Sim s{};
 for(int it=0;it<iterations;it++){
  auto dv=rel(v,a,b);auto tv=tangent(dv,n);T speed=len(tv);if(!(speed>0.0001L))break;tv={tv.x/speed,tv.y/speed,tv.z/speed};
  auto qa=cross(a,tv),qb=cross(b,tv);T den=ma+mb+dot(qa,xf(A,qa))+(c.soft?T(0):dot(qb,xf(B,qb)));
  if(!(den>0)){s.bad++;break;}auto j=mul(tv,-speed/den),old=v.acc;v.acc=add(v.acc,j);T fi=len(v.acc);
  if(fi>1e-5L&&fi>cap)v.acc=mul(v.acc,T(cap)/fi);
  j=sub(v.acc,old);apply(v,a,b,A,B,ma,mb,j);
 }
 s.tangent_final=double(len(tangent(rel(v,a,b),n)));s.acc_final=double(len(v.acc));return s;
}
int main(){
 const char* names[]={"ordinary","staticB","soft","anisotropic","near_parallel","extreme_factor_null","nonunit","zero_offset","invalid_matrix"};
 for(int k=0;k<9;k++){
  Stat s{};int samples=0;
  for(int i=0;i<16000;i++){auto f=generate(k);assess(s,f.c,f.tv);
   if(k>=4&&samples<24){auto ref=reference(f.c,f.tv);float a=source(f.c,f.tv),b=triple(f.c,f.tv),q=cached(f.c,cache<float>(f.c),f.tv);
    if((a>0)!=(ref>0)||(b>0)!=(ref>0)||(q>0)!=(ref>0)||ref<=0||i%97==0){exact_case(f.c,f.tv);samples++;}}
  }
  printf("ACC %s n%llu ref_nonpos%llu bitdiff%llu triple_better%llu worse%llu nonfinite%llu |",names[k],(unsigned long long)s.n,(unsigned long long)s.nonposRef,(unsigned long long)s.bitdiff,(unsigned long long)s.better,(unsigned long long)s.worse,(unsigned long long)s.nonfinite);
  for(int j=0;j<4;j++)printf(" %llu/%llu/%.6Lg/%.6Lg",(unsigned long long)s.signBad[j],(unsigned long long)s.bad[j],sqrt(s.sqrel[j]/s.n),s.maxrel[j]);
  puts("");
 }
 for(int kind:{0,1,2}){
  double sum[4]{},sumacc[4]{},maxe[4]{},maxacc[4]{};int bad[4]{},work[4]{},over[4]{};double maxwork[4]{};
  for(int i=0;i<2000;i++){
   auto f=generate(kind);auto n=unit();Vel<float>v{randv(2),randv(2),randv(1),randv(1),{}};
   if(f.c.soft)v.wb={};
   float cap=logu(-2,2);auto r=ideal_sim(f.c,v,n,cap,8);
   Sim s[4]={simulate<0>(f.c,v,n,cap,8),simulate<1>(f.c,v,n,cap,8),simulate<2>(f.c,v,n,cap,8),simulate<3>(f.c,v,n,cap,8)};
   for(int k=0;k<4;k++){double e=abs(s[k].tangent_final-r.tangent_final),a=abs(s[k].acc_final-r.acc_final);
    sum[k]+=e*e;sumacc[k]+=a*a;maxe[k]=max(maxe[k],e);maxacc[k]=max(maxacc[k],a);bad[k]+=s[k].bad;work[k]+=s[k].work_positive;over[k]+=s[k].overshoot;maxwork[k]=max(maxwork[k],s[k].max_positive);}
  }
  printf("SIM %s 2000x8 |",names[kind]);
  for(int k=0;k<4;k++)printf(" %.6g/%.6g/%.6g/%.6g/%d/%d/%d/%.6g",sqrt(sum[k]/2000),maxe[k],sqrt(sumacc[k]/2000),maxacc[k],bad[k],work[k],over[k],maxwork[k]);puts("");
 }
 // Stale cache negative controls: per-contact values can change; exact bitwise identity required or proven revision.
 int stale=0,guard_fail=0;for(int i=0;i<2000;i++){auto f=generate(i%3);auto old=f.c;auto q=cache<float>(old);f.c.a.x+=.1f;
  float bad=cached(f.c,q,f.tv),good=cached(f.c,cache<float>(f.c),f.tv);if(abs(bad-good)>1e-5f*max(abs(good),1e-20f))stale++;
  if(sameC(f.c,old))guard_fail++;}
 printf("STALE changed=%d/2000 identity_guard_fail=%d\n",stale,guard_fail);
 // Nonfinite/invalid results are not a proposed optimization scope. Show returned classifications.
 auto f=generate(0);f.c.A.row[0].x=INFINITY;printf("NONFINITE inf source=%a triple=%a\n",double(source(f.c,f.tv)),double(triple(f.c,f.tv)));f.c.A.row[0].x=NAN;printf("NONFINITE nan source=%a triple=%a\n",double(source(f.c,f.tv)),double(triple(f.c,f.tv)));
 for(int kind:{0,1,2}){
  vector<C>cs;vector<V<float>>vs;const int n=10000,S=32;
  for(int i=0;i<n;i++){auto f=generate(kind);cs.push_back(f.c);for(int j=0;j<S;j++)vs.push_back(unit());}
  for(int K:{1,2,4,8,16,32}){vector<double> v[4];for(int rep=0;rep<5;rep++)for(int j=0;j<4;j++){switch((rep+j)%4){case 0:v[0].push_back(timing<0>(cs,vs,K,S,kind));break;case 1:v[1].push_back(timing<1>(cs,vs,K,S,kind));break;case 2:v[2].push_back(timing<2>(cs,vs,K,S,kind));break;case 3:v[3].push_back(timing<3>(cs,vs,K,S,kind));break;}}
   for(auto&t:v)sort(t.begin(),t.end());printf("TIME %s K%d %.6f %.6f %.6f %.6f\n",names[kind],K,v[0][2],v[1][2],v[2][2],v[3][2]);}
 }
}
