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

// Conservative real-stored-tensor guard for optional F64 quadratic; research only.
struct IV {double l,h;};
double dn(double x){return nextafter(x,-INFINITY);}double up(double x){return nextafter(x,INFINITY);}
IV iv(double x){return{x,x};}
IV ia(IV a,IV b){return{dn(a.l+b.l),up(a.h+b.h)};}
IV isub(IV a,IV b){return{dn(a.l-b.h),up(a.h-b.l)};}
IV im(IV a,IV b){double q[]={a.l*b.l,a.l*b.h,a.h*b.l,a.h*b.h};return{dn(*min_element(q,q+4)),up(*max_element(q,q+4))};}
bool finitev(V<float> a){return isfinite(a.x)&&isfinite(a.y)&&isfinite(a.z);}
bool certified_spd_or_zero(const M<float>&m){
 double a[3][3]={{m.row[0].x,m.row[0].y,m.row[0].z},{m.row[1].x,m.row[1].y,m.row[1].z},{m.row[2].x,m.row[2].y,m.row[2].z}};
 double maxabs=0;for(int i=0;i<3;i++)for(int j=0;j<3;j++){if(!isfinite(a[i][j]))return false;maxabs=max(maxabs,abs(a[i][j]));}
 if(maxabs==0)return true; // static/linear rigid exact zero
 for(int i=0;i<3;i++)for(int j=i+1;j<3;j++)if(abs(a[i][j]-a[j][i])>16*numeric_limits<float>::epsilon()*maxabs)return false;
 IV s[3][3];for(int i=0;i<3;i++)for(int j=0;j<3;j++)s[i][j]=i==j?iv(a[i][i]):im(iv(.5),ia(iv(a[i][j]),iv(a[j][i])));
 IV d1=s[0][0],d2=isub(im(s[0][0],s[1][1]),im(s[0][1],s[0][1]));
 IV d3=isub(isub(isub(ia(im(im(s[0][0],s[1][1]),s[2][2]),im(iv(2),im(im(s[0][1],s[0][2]),s[1][2]))),im(s[0][0],im(s[1][2],s[1][2]))),im(s[1][1],im(s[0][2],s[0][2]))),im(s[2][2],im(s[0][1],s[0][1])));
 return d1.l>0&&d2.l>0&&d3.l>0; // Sylvester for exact symmetric part interval
}
double magnitude_bound(V<float> r,const M<float>&I){
 double l=abs(double(r.x))+abs(double(r.y))+abs(double(r.z)),s=0;
 for(auto row:I.row)s+=abs(double(row.x))+abs(double(row.y))+abs(double(row.z));
 return l*l*s;
}
struct GC{Q<double> q{};double e=0;bool valid=false;};
GC guard_prepare(const C&c){
 GC g;if(!finitev(c.a)||(!c.soft&&!finitev(c.b))||!isfinite(c.ma)||!isfinite(c.mb)||c.ma<0||c.mb<0||!certified_spd_or_zero(c.A)||(!c.soft&&!certified_spd_or_zero(c.B)))return g;
 g.q=cache<double>(c);
 // q_i=r×unit_axis exactly from stored float32 r; long expression paths <128 elementary
 // binary64 rounding steps, absolute path loads bounded by S * (sum|tv|)^2, |tv_i|<=2 gives <=36.
 // Nonnegative setup sum/mult operations normal and <=32 steps, factor4 safely inflates rounded load.
 const double u=ldexp(1.,-53),gamma=128*u/(1-128*u);
 double S=magnitude_bound(c.a,c.A)+(c.soft?0:magnitude_bound(c.b,c.B));
 double B=36*S+abs(double(c.ma))+abs(double(c.mb));
 g.e=up(4*gamma*B);
 g.valid=isfinite(g.e);return g;
}
double raw_cache(const C&c,const Q<double>&q,V<float>v){
 double x=v.x,y=v.y,z=v.z;
 return double(c.ma)+double(c.mb)+(x*(q.xx*x+q.xy*y+q.xz*z)+y*(q.xy*x+q.yy*y+q.yz*z)+z*(q.xz*x+q.yz*y+q.zz*z));
}
struct GRes{float value;bool admitted;double raw;};
GRes guard_eval(const C&c,const GC&g,V<float>tv){
 if(!g.valid||!finitev(tv)||max({abs(tv.x),abs(tv.y),abs(tv.z)})>2.f)return{source(c,tv),false,0};
 double q=raw_cache(c,g.q,tv);
 double lower=dn(q-g.e),allow=dn(dn(5e-7)*lower);
 if(!isfinite(q)||q< numeric_limits<float>::min()||q>numeric_limits<float>::max()||!(lower>0)||g.e>allow)return{source(c,tv),false,q};
 return{float(q),true,q};
}
long double factor_reference(const F&f){
 auto q=cross(cv<long double>(f.c.a),cv<long double>(f.tv));
 auto u=xf(transpose(cm<long double>(f.rot)),q);
 auto d=cv<long double>(f.eig);
 return (long double)f.c.ma+f.c.mb+d.x*u.x*u.x+d.y*u.y*u.y+d.z*u.z*u.z;
}
template<int Mode> double longtiming(const vector<C>&cs,const vector<V<float>>&vs,int K,int stride,int reps){
 auto start=Clock::now();double sum=0;
 for(int z=0;z<reps;z++)for(size_t i=0;i<cs.size();i++){
  const C&c=cs[i];
  if constexpr(Mode==0){for(int j=0;j<K;j++)sum+=source(c,vs[i*stride+j]);}
  if constexpr(Mode==1){for(int j=0;j<K;j++)sum+=triple(c,vs[i*stride+j]);}
  if constexpr(Mode==2){auto q=cache<double>(c);for(int j=0;j<K;j++)sum+=cached(c,q,vs[i*stride+j]);}
  if constexpr(Mode==3){auto q=guard_prepare(c);for(int j=0;j<K;j++)sum+=guard_eval(c,q,vs[i*stride+j]).value;}
 }
 sink=sum;return chrono::duration<double,milli>(Clock::now()-start).count();
}

struct FastGC{Q<double> q{};double minRaw=0;bool valid=false;};
FastGC prepare_shared(const C&c,bool certifiedBodyTensors){
 FastGC f;if(!certifiedBodyTensors||!finitev(c.a)||(!c.soft&&!finitev(c.b))||!isfinite(c.ma)||!isfinite(c.mb)||c.ma<0||c.mb<0)return f;
 f.q=cache<double>(c);
 const double u=ldexp(1.,-53),gamma=128*u/(1-128*u);
 double S=magnitude_bound(c.a,c.A)+(c.soft?0:magnitude_bound(c.b,c.B));
 double e=up(4*gamma*(36*S+abs(double(c.ma))+abs(double(c.mb))));
 // Precompute stricter cutoff; e/q <4e-7 => e/(q-e) + final float round <1e-6.
 f.minRaw=up(e/dn(4e-7));f.valid=isfinite(f.minRaw);return f;
}
GRes eval_shared(const C&c,const FastGC&f,V<float>tv){
 if(!f.valid||!finitev(tv)||max({abs(tv.x),abs(tv.y),abs(tv.z)})>2.f)return{source(c,tv),false,0};
 double q=raw_cache(c,f.q,tv);
 if(!isfinite(q)||q<numeric_limits<float>::min()||q>numeric_limits<float>::max()||!(q>f.minRaw))return{source(c,tv),false,q};
 return{float(q),true,q};
}
double shared_timing(const vector<C>&cs,const vector<V<float>>&vs,const vector<bool>&verified,int K,int stride,int reps){
 auto start=Clock::now();double sum=0;
 for(int z=0;z<reps;z++)for(size_t i=0;i<cs.size();i++){
  auto q=prepare_shared(cs[i],verified[i]);for(int j=0;j<K;j++)sum+=eval_shared(cs[i],q,vs[i*stride+j]).value;
 }
 sink=sum;return chrono::duration<double,milli>(Clock::now()-start).count();
}
int main(){
 const char* names[]={"ordinary","staticB","soft","anisotropic","near_parallel","extreme_factor_null","nonunit","zero_offset","invalid_matrix"};
 for(int k=0;k<9;k++){int a=0,b=0,err=0,fallback=0;long double mx=0;
  for(int i=0;i<16000;i++){auto f=generate(k);auto c=f.c;auto gc=prepare_shared(c,certified_spd_or_zero(c.A)&&(c.soft||certified_spd_or_zero(c.B)));auto rr=eval_shared(c,gc,f.tv);auto d=reference(c,f.tv);
   if(rr.admitted){a++;if(d<=0)b++;long double e=abs((long double)rr.value-d)/max(abs(d),1e-30L);mx=max(mx,e);if(e>1e-6L)err++;}
   else if(bits(rr.value)!=bits(source(c,f.tv)))fallback++;}
  printf("SHARED_GUARD %s admitted%d ref_nonpos%d bad%d maxrel%.12Lg fallbackdiff%d\n",names[k],a,b,err,mx,fallback);
 }
 for(int kind:{0,1,2}){vector<C>cs;vector<V<float>>vs;vector<bool> verified;const int n=12000,S=32;
  for(int i=0;i<n;i++){auto f=generate(kind);cs.push_back(f.c);verified.push_back(certified_spd_or_zero(f.c.A)&&(f.c.soft||certified_spd_or_zero(f.c.B)));for(int j=0;j<S;j++)vs.push_back(unit());}
  for(int K:{4,8,16,32}){const int reps=max(4,96/K);vector<double>t[4];
   for(int rep=0;rep<5;rep++)for(int j=0;j<4;j++)switch((rep+j)%4){case 0:t[0].push_back(longtiming<0>(cs,vs,K,S,reps));break;case 1:t[1].push_back(longtiming<1>(cs,vs,K,S,reps));break;case 2:t[2].push_back(longtiming<2>(cs,vs,K,S,reps));break;case 3:t[3].push_back(shared_timing(cs,vs,verified,K,S,reps));break;}
   for(auto&v:t)sort(v.begin(),v.end());printf("SHARED_TIME %s K%d reps%d |",names[kind],K,reps);for(auto&v:t)printf(" %.3f/%.3f/%.3f",v[0],v[2],v[4]);puts("");}
 }
}
