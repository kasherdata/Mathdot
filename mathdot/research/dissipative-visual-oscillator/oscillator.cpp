#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <vector>
template<class T> struct State {T x,y;};
template<class T> struct Coeff {T a,b,c;};
template<class T> T E(State<T> z){return (z.x*z.x+z.y*z.y)/T(2);}
template<class T> T F(T x,Coeff<T> k){return x*(k.a+x*x*(k.b+x*x*k.c));}
template<class T> State<T> rot(State<T> z,T h){T c=std::cos(h),s=std::sin(h);return {c*z.x+s*z.y,-s*z.x+c*z.y};}
template<class T> T damp13(T x,Coeff<T> k,T h){
 if(k.a==T(0))return x/std::sqrt(T(1)+T(2)*k.b*x*x*h);
 T e=std::exp(-k.a*h),d=-std::expm1(-T(2)*k.a*h);
 return x*e/std::sqrt(T(1)+k.b/k.a*x*x*d);
}
template<class T> T damp(T x,Coeff<T> k,T h){
 T u=damp13(x,k,h/T(2)),u2=u*u;
 u/=std::sqrt(std::sqrt(T(1)+T(4)*k.c*u2*u2*h));
 return damp13(u,k,h/T(2));
}
template<class T> State<T> linear(State<T> z,T a,T h){
 T b=a/T(2),d=b*b-T(1);
 if(d>T(1e-5)){
  T w=std::sqrt(d),slow=-T(1)/(b+w),fast=-b-w,es=std::exp(slow*h),ef=std::exp(fast*h),den=slow-fast;
  // -a-fast == slow by characteristic sum; avoid subtracting nearly equal large terms.
  T x=((es*slow-ef*fast)*z.x+(es-ef)*z.y)/den;
  T y=(-(es-ef)*z.x+(-es*fast+ef*slow)*z.y)/den;
  return {x,y};
 }
 T w=std::sqrt(std::abs(d)),e=std::exp(-b*h),c=d>T(0)?std::cosh(w*h):std::cos(w*h);
 T s=w==T(0)?h:d>T(0)?std::sinh(w*h)/w:std::sin(w*h)/w;
 return {e*(c*z.x+s*(-b*z.x+z.y)),e*(c*z.y+s*(-z.x+b*z.y))};
}
enum class Mode {RDR,DRD,NLN};
template<class T> bool eligible(State<T> z,Coeff<T> k,T h){
 return std::isfinite(z.x)&&std::isfinite(z.y)&&std::isfinite(k.a)&&std::isfinite(k.b)&&std::isfinite(k.c)&&std::isfinite(h)&&
 k.a>=0&&k.a<=2000&&k.b>=0&&k.b<=1000&&k.c>=0&&k.c<=1000&&h>0&&h<=T(.1)&&std::hypot(z.x,z.y)<=T(2.5)&&
 (k.a==0||k.a>=T(.0001)); // refuse tiny positive a, not guaranteed stable b/a in broader input domains
}
template<class T> Mode select(State<T> z,Coeff<T> k,T h){
 T a2=T(2)*E(z),n=h*(T(3)*k.b*a2+T(5)*k.c*a2*a2);
 return k.a*h>=T(1)?Mode::NLN:n>=T(.1)?Mode::DRD:Mode::RDR;
}
template<class T> State<T> advance(State<T> z,Coeff<T> k,T h,Mode m){
 if(m==Mode::RDR){z=rot(z,h/T(2));z.x=damp(z.x,k,h);return rot(z,h/T(2));}
 if(m==Mode::DRD){z.x=damp(z.x,k,h/T(2));z=rot(z,h);z.x=damp(z.x,k,h/T(2));return z;}
 Coeff<T> q{0,k.b,k.c};z.x=damp(z.x,q,h/T(2));z=linear(z,k.a,h);z.x=damp(z.x,q,h/T(2));return z;
}
template<class T> State<T> rhs(State<T> z,Coeff<T> k){return {z.y-F(z.x,k),-z.x};}
template<class T> State<T> add(State<T> a,State<T> b,T h){return {a.x+h*b.x,a.y+h*b.y};}
template<class T> State<T> rk4(State<T> z,Coeff<T> k,T h){auto a=rhs(z,k),b=rhs(add(z,a,h/T(2)),k),c=rhs(add(z,b,h/T(2)),k),d=rhs(add(z,c,h),k);return {z.x+h*(a.x+T(2)*b.x+T(2)*c.x+d.x)/T(6),z.y+h*(a.y+T(2)*b.y+T(2)*c.y+d.y)/T(6)};}
std::vector<State<long double>> ref(State<long double> z,Coeff<long double> k,int fps,long double tol){
 std::vector<State<long double>> out;long double t=0,h=.001L;int count=0;
 for(int frame=1;frame<=2*fps;frame++){long double end=(long double)frame/fps;
  while(t<end-1e-17L){h=std::min(h,end-t);if(h<1e-14L||++count>1000000)throw std::runtime_error("ref cap");
   auto a=rk4(z,k,h),b=rk4(rk4(z,k,h/2),k,h/2);long double e=std::hypot(a.x-b.x,a.y-b.y)/(tol*(1+std::hypot(b.x,b.y)));
   if(e<=1){z=b;t+=h;}h*=std::isfinite(e)?std::clamp(.9L*std::pow(std::max(e,1e-10L),-.2L),.1L,2.L):.1L;
  }out.push_back(z);
 }return out;
}
std::pair<State<double>,int> stage(State<double> z,Coeff<double> k,double g){
 double A=1+g*g,B=z.x+g*z.y,lo=std::min(0.,B/A),hi=std::max(0.,B/A),x=B/A;int i=0;
 for(;i<50;i++){double r=A*x+g*F(x,k)-B;if(std::abs(r)<=1e-14*(1+std::abs(B)))break;if(r<0)lo=x;else hi=x;
  double d=A+g*(k.a+3*k.b*x*x+5*k.c*x*x*x*x),n=x-r/d;x=n>lo&&n<hi?n:(lo+hi)/2;
 }if(i==50)throw std::runtime_error("Newton cap");return {{x,z.y-g*x},i+1};
}
State<double> sdirk(State<double> z,Coeff<double> k,double h){
 constexpr double gamma=1-0.707106781186547524400844362104849;auto a=stage(z,k,gamma*h).first;return stage(add(z,rhs(a,k),h*(1-gamma)),k,gamma*h).first;
}
struct RNG{uint32_t x;double next(){x^=x<<13;x^=x>>17;x^=x<<5;return double(x)/4294967296.;}};
struct Case{State<double> z;Coeff<double> k;};
Case make(int seed,int fam){RNG r{uint32_t(seed)};Coeff<double> k;
 if(fam==0)k={.02+.3*r.next(),.03+.3*r.next(),.01+.1*r.next()};
 else if(fam==1)k={.2+2*r.next(),2+10*r.next(),1+8*r.next()};
 else if(fam==2)k={100+800*r.next(),.02+.4*r.next(),.02+.4*r.next()};
 else if(fam==3)k={.2+2*r.next(),50+500*r.next(),30+300*r.next()};
 else k={std::pow(10.,2*r.next()),std::pow(10.,2*r.next()),std::pow(10.,2*r.next())};
 return {{.2+1.2*r.next(),(r.next()-.5)*2},k};
}
template<class T> State<T> castS(State<double> z){return {T(z.x),T(z.y)};}
template<class T> Coeff<T> castK(Coeff<double> k){return {T(k.a),T(k.b),T(k.c)};}
struct Stat{long double sum=0,max=0,rise=0;long long raw=0,material=0,n=0;void step(long double e,long double diff,long double tol){sum+=e*e;max=std::max(max,e);if(diff>0){raw++;rise=std::max(rise,diff);}if(diff>tol)material++;n++;}};
void show(Stat s){std::cout<<"{\"rmse\":"<<std::sqrt(s.sum/s.n)<<",\"max\":"<<s.max<<",\"raw_energy_rises\":"<<s.raw<<",\"material_energy_rises\":"<<s.material<<",\"max_energy_rise\":"<<s.rise<<",\"updates\":"<<s.n<<"}";}
int main(){
 std::cout<<std::setprecision(12);long double reference_delta=0,linear_delta=0;int refusals=0;
 for(auto c:std::array<Case,5>{{{{0,0},{-1,0,0}},{{3,0},{1,1,1}},{{0,0},{2001,0,0}},{{0,0},{.00001,1,1}},{{0,0},{NAN,0,0}}}})if(!eligible(c.z,c.k,1./60))refusals++;
 if(refusals!=5||eligible(State<double>{0,0},Coeff<double>{0,0,0},.11)||eligible(State<double>{0,0},Coeff<double>{0,0,0},std::numeric_limits<double>::quiet_NaN()))return 2;
 for(double a:{0.,1.,1.9999999,2.,2.0000001,3.,100.,1000.}){auto target=ref({.7L,-.4L},{a,0,0},30,1e-13L);State<double> z{.7,-.4};for(auto t:target){z=linear(z,a,1./30);linear_delta=std::max(linear_delta,std::hypot((long double)z.x-t.x,(long double)z.y-t.y));}}
 std::cout<<"{\"linear_reference_delta\":"<<linear_delta<<",\"refusals\":"<<refusals+2<<",\"rows\":[";
 bool first=true;
 for(int fam=0;fam<5;fam++)for(int fps:{60,30}){
  std::array<Stat,4> st{};int wins=0;
  for(int i=201;i<225;i++){auto c=make(i*3181,fam);if(!eligible(c.z,c.k,1./fps))return 3;
   auto k=castK<long double>(c.k);auto z=castS<long double>(c.z);auto target=ref(z,k,fps,1e-12L);
   if(i==201){auto tight=ref(z,k,fps,1e-14L);for(size_t j=0;j<tight.size();j++)reference_delta=std::max(reference_delta,std::hypot(tight[j].x-target[j].x,tight[j].y-target[j].y));}
   auto d=c.z,m=c.z,m4=c.z;auto f=castS<float>(c.z);auto fk=castK<float>(c.k);auto mode=select(c.z,c.k,1./fps);
   long double errD=0,errM4=0;
   for(auto goal:target){
    long double ep=E(d),fp=E(f),mp=E(m),m4p=E(m4);
    d=advance(d,c.k,1./fps,mode);f=advance(f,fk,1.f/fps,mode);m=sdirk(m,c.k,1./fps);for(int j=0;j<4;j++)m4=sdirk(m4,c.k,1./(fps*4));
    auto er=[&](auto a){return std::hypot((long double)a.x-goal.x,(long double)a.y-goal.y);};
    if(!std::isfinite(d.x)||!std::isfinite(d.y)||!std::isfinite(f.x)||!std::isfinite(f.y)||!std::isfinite(m.x)||!std::isfinite(m.y)||!std::isfinite(m4.x)||!std::isfinite(m4.y))return 4;
    st[0].step(er(d),E(d)-ep,1e-12L);st[1].step(er(f),E(f)-fp,2e-6L);st[2].step(er(m),E(m)-mp,1e-12L);st[3].step(er(m4),E(m4)-m4p,1e-12L);
    errD+=er(d)*er(d);errM4+=er(m4)*er(m4);
   }wins+=errD<errM4;
  }
  if(st[0].material||st[1].material)return 5;
  // Scope-specific quality gate from earlier hosted stiff fixtures; broad controls remain reported.
  if(fam==2&&(st[0].max>.001L||st[1].max>.001L))return 6;
  if(fam==3&&(st[0].max>.01L||st[1].max>.01L))return 7;
  if(!first){std::cout<<",";} first=false;std::cout<<"{\"family\":"<<fam<<",\"fps\":"<<fps<<",\"wins_four\":"<<wins<<",\"double\":";show(st[0]);std::cout<<",\"float\":";show(st[1]);std::cout<<",\"sdirk\":";show(st[2]);std::cout<<",\"sdirk4\":";show(st[3]);std::cout<<"}";
 }
 if(reference_delta>1e-9L||linear_delta>1e-9L)return 8;
 std::cout<<"],\"reference_delta\":"<<reference_delta<<",\"timing\":[";
 std::vector<Case> cases;std::vector<Mode> modes;for(int i=0;i<1000;i++){cases.push_back(make(1009+i*733,i%5));modes.push_back(select(cases.back().z,cases.back().k,1./60));}
 double checksum=0;first=true;
 for(auto order:std::array<std::array<int,3>,3>{{{{0,1,2}},{{2,1,0}},{{1,0,2}}}})for(int m:order){
  std::vector<State<double>> state;for(auto c:cases)state.push_back(c.z);auto t=std::chrono::steady_clock::now();
  for(int j=0;j<120;j++)for(size_t i=0;i<cases.size();i++){
   if(m==0)state[i]=advance(state[i],cases[i].k,1./60,modes[i]);else for(int q=0;q<(m==2?4:1);q++)state[i]=sdirk(state[i],cases[i].k,1./(60*(m==2?4:1)));
  }
  double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();for(auto z:state)checksum+=z.x+z.y;
  if(!first){std::cout<<",";} first=false;std::cout<<"{\"method\":"<<m<<",\"ms\":"<<ms<<"}";
 }std::cout<<"],\"checksum\":"<<checksum<<"}\n";
}
