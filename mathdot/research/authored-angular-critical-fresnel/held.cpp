#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>
#include <chrono>
using namespace std;
template<class T>using A=array<T,4>;
template<class T>A<T> add(A<T>a,A<T>b){for(int j=0;j<4;j++)a[j]+=b[j];return a;}
template<class T>A<T> scale(A<T>a,T s){for(auto&v:a)v*=s;return a;}
template<class T>T err(A<T>a,A<T>b){T m=0;for(int i=0;i<4;i++)m=max(m,abs(a[i]-b[i]));return m;}
template<class T>struct Rule{vector<T>x,w;Rule(int n){x.resize(n);w.resize(n);for(int i=0;i<(n+1)/2;i++){T z=cos(T(3.1415926535897932384626433832795029L)*(i+T(.75))/(n+T(.5))),p=0,dp=0;for(int k=0;k<32;k++){T a=1,b=z;for(int j=2;j<=n;j++){T c=((2*j-1)*z*b-(j-1)*a)/j;a=b;b=c;}p=b;dp=n*(z*b-a)/(z*z-1);T zz=z-p/dp;if(abs(zz-z)<=T(4)*numeric_limits<T>::epsilon()){z=zz;break;}z=zz;}T a=1,b=z;for(int j=2;j<=n;j++){T c=((2*j-1)*z*b-(j-1)*a)/j;a=b;b=c;}dp=n*(z*b-a)/(z*z-1);x[i]=-z;x[n-1-i]=z;w[i]=w[n-1-i]=2/((1-z*z)*dp*dp);}}};
template<class T,class F>A<T> gauss(T a,T b,const Rule<T>&r,F f,int&cnt){A<T> v{};if(!(b>a))return v;T mid=(a+b)/2,half=(b-a)/2;for(size_t i=0;i<r.x.size();i++){v=add(v,scale(f(mid+half*r.x[i]),r.w[i]));cnt++;}return scale(v,half);}
template<class T,class F>A<T> adaptive(T a,T b,const Rule<T>&r4,const Rule<T>&r8,F f,T tol,int&cnt,int depth,int&cap){auto x=gauss(a,b,r4,f,cnt),y=gauss(a,b,r8,f,cnt);if(err(x,y)<tol)return y;if(depth==0){cap++;return y;}T m=(a+b)/2;return add(adaptive(a,m,r4,r8,f,tol/2,cnt,depth-1,cap),adaptive(m,b,r4,r8,f,tol/2,cnt,depth-1,cap));}
struct Q{double eta,l,h;int k;};
template<class T>T critical(T eta){return sqrt((eta-1)*(eta+1))/eta;}
template<class T>struct I{T eta,l,h,c,lo,width;I(Q q):eta(q.eta),l(q.l),h(q.h),c(critical(eta)),lo(max(c,l)),width(h-l){}
 A<T> energy(T mu,T mt,T jac,bool reference=false){T x=eta*mu,y=mt,a=mu,b=eta*mt;T S,P;if(reference){T rs=(x-y)/(x+y),rp=(a-b)/(a+b);S=1-rs*rs;P=1-rp*rp;}else{S=4*x*y/((x+y)*(x+y));P=4*a*b/((a+b)*(a+b));}T k=jac/width,kf=k*2*mu/(l+h);return {S*k,P*k,S*kf,P*kf};}
 A<T> mu(T u){return energy(u,eta*sqrt(max(T(0),(u-c)*(u+c))),1);}
 A<T> z(T x){T u=c+x*x,mt=eta*x*sqrt(2*c+x*x);return energy(u,mt,2*x);}
 A<T> nu(T n){T u=sqrt(c*c+(n/eta)*(n/eta));return energy(u,n,n/(eta*eta*u),true);}
 pair<T,T> zrange(){return{sqrt(max(T(0),lo-c)),sqrt(max(T(0),h-c))};}
 pair<T,T> nurange(){return{eta*sqrt(max(T(0),(lo-c)*(lo+c))),eta*sqrt(max(T(0),(h-c)*(h+c)))};}
};
struct Eval{A<double> t;int count,cap;};
Eval eval(Q q,int mode,const Rule<double>&r4,const Rule<double>&r8,const Rule<double>&r16){I<double>i(q);if(!(i.h>i.lo))return{{},0,0};int n=0,cap=0;auto f=[&](double x){return i.mu(x);};auto z=[&](double x){return i.z(x);};auto [a,b]=i.zrange();A<double>y;
if(mode==0)y=gauss(i.lo,i.h,r4,f,n);else if(mode==1)y=gauss(i.lo,i.h,r8,f,n);else if(mode==2)y=gauss(i.lo,i.h,r16,f,n);else if(mode==3)y=gauss(a,b,r4,z,n);else if(mode==4)y=gauss(a,b,r8,z,n);else if(mode==5)y=gauss(a,b,r16,z,n);else if(mode==6)y=adaptive(i.lo,i.h,r4,r8,f,2e-7,n,20,cap);else if(mode==7)y=adaptive(a,b,r4,r8,z,2e-7,n,20,cap);else{auto [c,d]=i.nurange();auto nu=[&](double v){double mu=sqrt(i.c*i.c+(v/i.eta)*(v/i.eta));return i.energy(mu,v,v/(i.eta*i.eta*mu));};if(mode==8)y=gauss(c,d,r4,nu,n);else if(mode==9)y=gauss(c,d,r8,nu,n);else if(mode==10)y=gauss(c,d,r16,nu,n);else y=adaptive(c,d,r4,r8,nu,2e-7,n,20,cap);}return{y,n,cap};}
Eval float_z8(Q q,const Rule<double>&r8){float eta=float(q.eta),l=float(q.l),h=float(q.h);if(!(h>l&&eta>1))return{{NAN,NAN,NAN,NAN},0,1};double cd=critical(double(eta));float ch=float(cd),cl=float(cd-ch);auto delta=[&](float m){return (m-ch)-cl;};float dl=delta(l),dh=delta(h);if(!(dh>0))return{{},0,0};float zl=sqrt(max(0.f,dl)),zh=sqrt(dh);float width=h-l;float span=dl<=0?zh:width/(zh+zl);if(!(span>0))return{{NAN,NAN,NAN,NAN},0,1};float half=span*.5f;array<float,4> sum{};for(size_t j=0;j<r8.x.size();j++){float z=zl+half*(1+float(r8.x[j])),mu=ch+(cl+z*z),mt=eta*z*sqrt(2*ch+2*cl+z*z),x=eta*mu,y=mt,a=mu,b=eta*mt,S=4*x*y/((x+y)*(x+y)),P=4*a*b/((a+b)*(a+b));float k=(2*z*half/width)*float(r8.w[j]),kf=k*(2*mu/(l+h));sum[0]+=S*k;sum[1]+=P*k;sum[2]+=S*kf;sum[3]+=P*kf;}return{{sum[0],sum[1],sum[2],sum[3]},8,0};}
pair<A<long double>,long double> reference(Q q,const Rule<long double>&r8,const Rule<long double>&r16){I<long double>i(q);if(!(i.h>i.lo))return{{},0};int n=0,cap=0;auto [a,b]=i.nurange();auto ny=adaptive(a,b,r8,r16,[&](long double x){return i.nu(x);},1e-13L,n,22,cap);auto [c,d]=i.zrange();auto zy=adaptive(c,d,r8,r16,[&](long double x){return i.z(x);},1e-13L,n,22,cap);return{ny,err(ny,zy)};}
int main(){Rule<double> r4(4),r8(8),r16(16);Rule<long double>L8(8),L16(16);mt19937_64 g(633947);uniform_real_distribution<double>U(0,1);vector<Q> all;
for(int k=0;k<10;k++)for(int j=0;j<800;j++){double eta=(k==5||k==8||k==9)?1+pow(10.,-6+5*U(g)):1.02+2.98*U(g);double c=critical(eta),w=pow(10.,-6+5*U(g));double l,h;if(k==0){l=c-w*U(g);h=l+w;}else if(k==1){l=c;h=c+w;}else if(k==2){l=c+w*U(g);h=l+w;}else if(k==3){l=c+(.05+.5*U(g))*(1-c);h=l+w;}else if(k==4){l=0;h=1;}else if(k==5){l=c-w*.5;h=c+w*.5;}else if(k==6){l=c-w;h=c-w*.25;}else if(k==8){l=0;h=1;}else if(k==9){l=c;h=min(1.,c+(1-c)*U(g));}else{l=max(0.,c-.1);h=1;}l=max(0.,l);h=min(1.,h);if(!(h>l))continue;eta=float(eta);l=float(l);h=float(h);if(h>l&&eta>1)all.push_back({eta,l,h,k});}
printf("profile,n,ref_disagree,ref_max,method,max_error,rms_error,above_1e-5,above_1e-6,mean_nodes,max_nodes,caps,energy_bad\n");
for(int k=0;k<10;k++){vector<pair<Q,A<double>>> refs;long double ermax=0;int refbad=0;for(auto q:all)if(q.k==k){auto [a,e]=reference(q,L8,L16);ermax=max(ermax,e);refbad+=e>2e-8;A<double>r;for(int j=0;j<4;j++)r[j]=a[j];refs.push_back({q,r});}
for(int m=0;m<13;m++){double mx=0,sq=0;long long nodes=0;int cap=0,maxnodes=0,bad=0,b1=0,b2=0;for(auto [q,r]:refs){auto e=m==12?float_z8(q,r8):eval(q,m,r4,r8,r16);double z=err(e.t,r);mx=max(mx,z);sq+=z*z;nodes+=e.count;maxnodes=max(maxnodes,e.count);cap+=e.cap;b1+=z>1e-5;b2+=z>1e-6;for(auto t:e.t)bad+=!(t>=-1e-12&&t<=1+1e-12);}printf("%d,%zu,%d,%.5Lg,%d,%.9g,%.9g,%d,%d,%.4f,%d,%d,%d\n",k,refs.size(),refbad,ermax,m,mx,sqrt(sq/refs.size()),b1,b2,double(nodes)/refs.size(),maxnodes,cap,bad);}}
int naive_fail=0,stable_fail=0,double_fail=0,split_fail=0;double en=0,es=0,ed=0,esp=0;for(int i=0;i<100000;i++){float eta=float(1.000001+3*U(g));float c=float(critical((double)eta));for(int j=0;j<(i%9)-4;j++)c=nextafterf(c,INFINITY);for(int j=0;j<4-(i%9);j++)c=nextafterf(c,0);float naive=1-eta*eta*(1-c*c),b=sqrt((eta-1)*(eta+1)),a=eta*c,stab=(a-b)*(a+b);double aa=double(eta)*c,bb=sqrt((double(eta)-1)*(double(eta)+1)),dbl=(aa-bb)*(aa+bb);double exactc=critical(double(eta));float ch=float(exactc),cl=float(exactc-ch),ds=(c-ch)-cl;float split=eta*eta*ds*((c+ch)+cl);long double ref=1-(long double)eta*eta*(1-(long double)c*c);
naive_fail+=(naive>0)!=(ref>0);stable_fail+=(stab>0)!=(ref>0);double_fail+=(dbl>0)!=(ref>0);split_fail+=(split>0)!=(ref>0);
auto norm=[](long double k){return sqrtl(max(0.L,k));};en=max(en,double(abs(norm(naive)-norm(ref))));es=max(es,double(abs(norm(stab)-norm(ref))));ed=max(ed,double(abs(norm(dbl)-norm(ref))));esp=max(esp,double(abs(norm(split)-norm(ref))));}
printf("point100k false_TIR_or_transmit naive %d stable %d fp64 %d split %d max_cost_error %.9g %.9g %.9g %.9g\n",naive_fail,stable_fail,double_fail,split_fail,en,es,ed,esp);
volatile double sink=0;for(int m=0;m<8;m++){auto start=chrono::steady_clock::now();for(int i=0;i<10;i++)for(auto q:all){auto e=eval(q,m,r4,r8,r16);sink+=e.t[0];}printf("timing_mode%d %.3fms\n",m,chrono::duration<double,milli>(chrono::steady_clock::now()-start).count());}fprintf(stderr,"sink=%g\n",sink);}
