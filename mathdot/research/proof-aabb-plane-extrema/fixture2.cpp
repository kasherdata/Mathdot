#include <array>
#include <vector>
#include <cmath>
#include <cstdint>
#include <limits>
#include <iostream>
#include <iomanip>
#include <chrono>
#include <algorithm>
template<class T> struct V{T x[3];T &operator[](int i){return x[i];}T operator[](int i) const{return x[i];}};
template<class T> T dist(const V<T>&n,T d,const V<T>&p){return ((n[0]*p[0]+n[1]*p[1])+n[2]*p[2])-d;}
template<class T> struct C{V<T> p,s,n;T d;};
template<class T,bool Early> __attribute__((noinline)) bool legacy(const C<T>&c){
 const auto &p=c.p,&s=c.s;
 V<T> points[8]={{p[0],p[1],p[2]},{p[0],p[1],p[2]+s[2]},{p[0],p[1]+s[1],p[2]},{p[0],p[1]+s[1],p[2]+s[2]},{p[0]+s[0],p[1],p[2]},{p[0]+s[0],p[1],p[2]+s[2]},{p[0]+s[0],p[1]+s[1],p[2]},{p[0]+s[0],p[1]+s[1],p[2]+s[2]}};
 bool over=false,under=false;for(int i=0;i<8;i++){if(dist(c.n,c.d,points[i])>0)over=true;else under=true;if constexpr(Early){if(over&&under)return true;}}return over&&under;
}
template<class T> __attribute__((noinline)) bool candidate(const C<T>&c){
 V<T> end{},minimum{},maximum{};for(int i=0;i<3;i++){end[i]=c.p[i]+c.s[i];bool ascending=(c.n[i]>=0)==(end[i]>=c.p[i]);minimum[i]=ascending?c.p[i]:end[i];maximum[i]=ascending?end[i]:c.p[i];}
 T lo=dist(c.n,c.d,minimum),hi=dist(c.n,c.d,maximum);
 if(std::isfinite(lo)&&std::isfinite(hi))return lo<=0&&hi>0;
 return legacy<T,true>(c);
}
template<class T> __attribute__((noinline)) bool productCandidate(const C<T>&c){
 V<T> lo{},hi{};
 for(int i=0;i<3;i++){T a=c.n[i]*c.p[i],b=c.n[i]*(c.p[i]+c.s[i]);bool swap=a>b;lo[i]=swap?b:a;hi[i]=swap?a:b;}
 T l=((lo[0]+lo[1])+lo[2])-c.d,h=((hi[0]+hi[1])+hi[2])-c.d;
 if(std::isfinite(l)&&std::isfinite(h))return l<=0&&h>0;
 return legacy<T,true>(c);
}
uint32_t state=0x889123u;
double rng(){state=state*1664525u+1013904223u;return double(state>>8)/double(1u<<24);}
template<class T> C<T> testcase(int k){C<T> c{};for(int i=0;i<3;i++){c.p[i]=T((2*rng()-1)*1000);c.s[i]=T(rng()*50);c.n[i]=T(2*rng()-1);}c.d=T((2*rng()-1)*2000);
 if(k==1){V<T> q{};for(int i=0;i<3;i++)q[i]=c.p[i]+c.s[i]*T(rng());c.d=dist(c.n,T(0),q);}
 if(k==2)c.d=T(1e6);
 if(k==3){V<T> q{};for(int i=0;i<3;i++)q[i]=rng()<.5?c.p[i]:c.p[i]+c.s[i];c.d=dist(c.n,T(0),q);}
 if(k==4)for(int i=0;i<3;i++)if(rng()<.5)c.s[i]=-c.s[i];
 if(k==5){auto g=[](){int lo=std::numeric_limits<T>::min_exponent-std::numeric_limits<T>::digits,hi=std::numeric_limits<T>::max_exponent-2;int e=lo+int(rng()*(hi-lo+1));return T(std::ldexp((rng()<.5?-1.0:1.0)*rng(),e));};for(int i=0;i<3;i++){c.p[i]=g();c.s[i]=g();c.n[i]=g();}c.d=g();}
 if(k==6){auto g=[](){T a[]={T(0),T(-0.),std::numeric_limits<T>::quiet_NaN(),std::numeric_limits<T>::infinity(),-std::numeric_limits<T>::infinity(),T(1),T(-1)};return a[int(rng()*7)];};for(int i=0;i<3;i++){c.p[i]=g();c.s[i]=g();c.n[i]=g();}c.d=g();}
 if(k==7){T h=sizeof(T)==4?T(1e20):T(1e150);c.p={h,-h,T((2*rng()-1)*1000)};c.s={h*T(rng()*1e-5),h*T(rng()*1e-5),T((2*rng()-1)*10)};c.n={T(1),T(1),T(2*rng()-1)};c.d=T((2*rng()-1)*1000);}
 if(k==8){auto z=[](){return rng()<.5?T(0):T(-0.);};for(int i=0;i<3;i++)c.p[i]=c.s[i]=c.n[i]=z();c.d=z();}
 return c;}
volatile uint64_t sink=0;
template<class T> double bench(const std::vector<C<T>>&v,bool(*f)(const C<T>&)){auto a=std::chrono::steady_clock::now();uint64_t sum=0;for(int j=0;j<8;j++)for(auto&c:v)sum+=f(c);sink=sum;auto b=std::chrono::steady_clock::now();return std::chrono::duration<double,std::nano>(b-a).count()/(v.size()*8);}
template<class T> void run(){const char* names[]={"ordinary","cuts","misses","tangent","negativeSize","extreme","nanInf","cancel","zero","mixed"};for(int k=0;k<10;k++){std::vector<C<T>> v;v.reserve(40000);int n=60000,bad=0,be=0,bp=0;for(int i=0;i<n;i++){auto c=testcase<T>(k==9?i%5:k);bool a=legacy<T,false>(c),b=legacy<T,true>(c),cc=candidate<T>(c);bad+=a!=cc;be+=a!=b;bp+=a!=productCandidate<T>(c);v.push_back(c);}std::array<std::vector<double>,4> tt;bool(*f[])(const C<T>&)={legacy<T,false>,legacy<T,true>,candidate<T>,productCandidate<T>};for(int round=0;round<9;round++)for(int jj=0;jj<4;jj++){int j=(jj+round)%4;tt[j].push_back(bench(v,f[j]));}for(auto& t:tt)std::sort(t.begin(),t.end());std::cout<<sizeof(T)<<","<<names[k]<<","<<n<<","<<bad<<","<<be<<","<<bp<<","<<tt[0][4]<<","<<tt[1][4]<<","<<tt[2][4]<<","<<tt[3][4]<<","<<tt[0].front()<<","<<tt[0].back()<<","<<tt[1].front()<<","<<tt[1].back()<<","<<tt[2].front()<<","<<tt[2].back()<<","<<tt[3].front()<<","<<tt[3].back()<<"\n";}}
int main(){std::cout<<"bytes,category,n,mismatches,earlyMismatch,productMismatch,legacyNs,earlyNs,candidateNs,productNs,legacyMin,legacyMax,earlyMin,earlyMax,candidateMin,candidateMax,productMin,productMax\n";run<float>();run<double>();}
