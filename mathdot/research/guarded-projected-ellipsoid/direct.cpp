#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <limits>
#include <random>
#include <chrono>
#include <vector>
using namespace std;
template<class T>struct V{T x,y,z;V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}V operator*(T s)const{return{x*s,y*s,z*s};}};
template<class T>T dot(V<T>a,V<T>b){return a.x*b.x+a.y*b.y+a.z*b.z;}
template<class T>T norm(V<T>a){return sqrt(dot(a,a));}
template<class T>V<T> cross(V<T>a,V<T>b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
template<class T,class U>V<T> cast(V<U>a){return{T(a.x),T(a.y),T(a.z)};}
struct R{float c;V<float> v;};struct Obj{R x,y,w;int type;};
struct B{double l,h;};
template<class T>B direct(R A,R W){T a=A.c,b=W.c;auto u=cast<T>(A.v),v=cast<T>(W.v);T D=b*b-dot(v,v),K=a*b-dot(u,v),C=a*a-dot(u,u),disc=K*K-D*C;if(!(D>0&&disc>=0))return{NAN,NAN};T q=sqrt(disc);return{(K-q)/D,(K+q)/D};}
template<class T>B centered(R A,R W){T a=A.c,b=W.c;auto u=cast<T>(A.v),v=cast<T>(W.v);T r0=a/b,D=b*b-dot(v,v);auto z=u-v*r0;T c=dot(z,z),k=dot(z,v);if(!(D>0&&c>=0))return{NAN,NAN};if(c==0)return{r0,r0};T s=sqrt(k*k+D*c);T q=k>=0?-k-s:-k+s;if(q==0)return{NAN,NAN};T p=q/D,t=-c/q;return{r0+min(p,t),r0+max(p,t)};}
double dn(double x){return nextafter(x,-INFINITY);}double up(double x){return nextafter(x,INFINITY);}
struct I{double l,h;};I exact(double x){return{x,x};}I add(I a,I b){return{dn(a.l+b.l),up(a.h+b.h)};}I sub(I a,I b){return{dn(a.l-b.h),up(a.h-b.l)};}I mul(I a,I b){double x=a.l*b.l,y=a.l*b.h,z=a.h*b.l,t=a.h*b.h;return{dn(min({x,y,z,t})),up(max({x,y,z,t}))};}
I sq(I a){double hi=max(a.l*a.l,a.h*a.h);double lo=a.l<=0&&a.h>=0?0:min(a.l*a.l,a.h*a.h);return{max(0.,dn(lo)),up(hi)};}
I normI(I a,I b,I c){I s=add(add(sq(a),sq(b)),sq(c));return{dn(sqrt(max(0.,s.l))),up(sqrt(s.h))};}
bool nearok(R W){I n=normI(exact(W.v.x),exact(W.v.y),exact(W.v.z));return isfinite(n.h)&&dn(double(W.c)-n.h)>.1;}
bool proof(R A,R W,double t,bool upper){I p=exact(t);I c=sub(exact(A.c),mul(p,exact(W.c)));I x=sub(exact(A.v.x),mul(p,exact(W.v.x))),y=sub(exact(A.v.y),mul(p,exact(W.v.y))),z=sub(exact(A.v.z),mul(p,exact(W.v.z)));if(!upper)c={-c.h,-c.l};I sum=add(c,normI(x,y,z));return isfinite(sum.h)&&sum.h<=0;}
B guarded(R A,R W,int pixels){if(!nearok(W))return{NAN,NAN};auto b=centered<double>(A,W);double pad=.5/pixels;b.l=dn(b.l-pad);b.h=up(b.h+pad);if(!(b.l<=b.h&&proof(A,W,b.l,false)&&proof(A,W,b.h,true)))return{NAN,NAN};return b;}
B oracle(R A,R W){using T=long double;T a=A.c,b=W.c;auto u=cast<T>(A.v),v=cast<T>(W.v);T d=b-norm(v);if(!(d>0))return{NAN,NAN};T bound=(abs(a)+norm(u))/d+1;auto solve=[&](bool hi){T l=-bound,r=bound;for(int i=0;i<100;i++){T t=(l+r)/2;T f=a-t*b+(hi?1:-1)*norm(u-v*t);if(f>0)l=t;else r=t;}return (l+r)/2;};return{double(solve(false)),double(solve(true))};}
array<B,2> box(Obj o){array<B,2>b{{{INFINITY,-INFINITY},{INFINITY,-INFINITY}}};for(int k=0;k<8;k++){V<double>u{(k&1)?1.:-1.,(k&2)?1.:-1.,(k&4)?1.:-1.};double w=o.w.c+dot(cast<double>(o.w.v),u);if(w<=.1)return {{{-INFINITY,INFINITY},{-INFINITY,INFINITY}}};for(int i=0;i<2;i++){R a=i?o.y:o.x;double t=(a.c+dot(cast<double>(a.v),u))/w;b[i].l=min(b[i].l,t);b[i].h=max(b[i].h,t);}}return b;}
double area(B x,B y){return max(0.,min(1.,x.h)-max(-1.,x.l))*max(0.,min(1.,y.h)-max(-1.,y.l));}
bool goodR(R a){return isfinite(a.c)&&isfinite(a.v.x)&&isfinite(a.v.y)&&isfinite(a.v.z)&&max({abs(double(a.c)),abs(double(a.v.x)),abs(double(a.v.y)),abs(double(a.v.z))})<=0x1p40;}
bool nearfast(R W){if(!goodR(W))return false;auto v=cast<double>(W.v);double f=double(W.c)-norm(v)-.1;double S=abs(double(W.c))+abs(v.x)+abs(v.y)+abs(v.z)+.1;return f>64*0x1p-53*S;}
bool prooffast(R A,R W,double t,bool upper){if(!goodR(A)||!goodR(W)||!isfinite(t)||abs(t)>0x1p40||(t!=0&&abs(t)<0x1p-40))return false;auto a=cast<double>(A.v),b=cast<double>(W.v);double c=double(A.c)-t*W.c;auto v=a-b*t;double f=(upper?c:-c)+norm(v);double S=abs(double(A.c))+abs(t*W.c)+abs(a.x)+abs(a.y)+abs(a.z)+abs(t*b.x)+abs(t*b.y)+abs(t*b.z);return isfinite(f)&&f<=-64*0x1p-53*S;}
B fastguard(R A,R W,int px){if(!nearfast(W))return{NAN,NAN};auto b=centered<double>(A,W);double pad=.5/px;b.l-=pad;b.h+=pad;if(!(b.l<=b.h&&prooffast(A,W,b.l,false)&&prooffast(A,W,b.h,true)))return{NAN,NAN};return b;}
array<B,2> clipbox(Obj o){array<B,2>b{{{INFINITY,-INFINITY},{INFINITY,-INFINITY}}};array<V<double>,8> us;array<double,8> ws;
auto eval=[&](V<double> u,double w){for(int j=0;j<2;j++){R a=j?o.y:o.x;double t=(a.c+dot(cast<double>(a.v),u))/w;b[j].l=min(b[j].l,t);b[j].h=max(b[j].h,t);}};
for(int k=0;k<8;k++){us[k]={(k&1)?1.:-1.,(k&2)?1.:-1.,(k&4)?1.:-1.};ws[k]=o.w.c+dot(cast<double>(o.w.v),us[k]);if(ws[k]>=.1)eval(us[k],ws[k]);}
if(*min_element(ws.begin(),ws.end())>=.1)return b;for(int k=0;k<8;k++)for(int j=0;j<3;j++){int h=k^(1<<j);if(h<=k)continue;if((ws[k]<.1)==(ws[h]<.1))continue;double t=(.1-ws[k])/(ws[h]-ws[k]);eval(us[k]+(us[h]-us[k])*t,.1);}
return b;}
double pixarea(B x,B y,bool pad){auto width=[&](B b,int n){double p=pad?.25:0;double l=clamp(floor((b.l+1)*.5*n-p),0.,double(n)),h=clamp(ceil((b.h+1)*.5*n+p),0.,double(n));return max(0.,h-l);};return width(x,1920)*width(y,1080);}
array<B,2> sharedfast(Obj o){if(!nearfast(o.w))return {{{NAN,NAN},{NAN,NAN}}};double d0=o.w.c;auto v=cast<double>(o.w.v);double D=d0*d0-dot(v,v);array<B,2> b;
for(int i=0;i<2;i++){R a=i?o.y:o.x;double r0=a.c/d0;auto z=cast<double>(a.v)-v*r0;double C=dot(z,z),K=dot(z,v);B q{r0,r0};if(C>0){double h=sqrt(K*K+D*C),s=K>=0?-K-h:-K+h;if(s==0)return {{{NAN,NAN},{NAN,NAN}}};double x=s/D,y=-C/s;q={r0+min(x,y),r0+max(x,y)};}double pad=.5/(i?1080:1920);q.l-=pad;q.h+=pad;if(!(q.l<=q.h&&prooffast(a,o.w,q.l,false)&&prooffast(a,o.w,q.h,true)))return {{{NAN,NAN},{NAN,NAN}}};b[i]=q;}return b;}
array<B,2> directfast(Obj o){if(!nearfast(o.w))return {{{NAN,NAN},{NAN,NAN}}};array<B,2>b;for(int i=0;i<2;i++){R a=i?o.y:o.x;auto q=direct<double>(a,o.w);double pad=.5/(i?1080:1920);q.l-=pad;q.h+=pad;if(!(q.l<=q.h&&prooffast(a,o.w,q.l,false)&&prooffast(a,o.w,q.h,true)))return {{{NAN,NAN},{NAN,NAN}}};b[i]=q;}return b;}
int main(){mt19937_64 g(117253);uniform_real_distribution<double>u(0,1);auto r=[&](){return 2*u(g)-1;};auto vec=[&](){return V<double>{r(),r(),r()};};vector<Obj> all;
for(int k=0;k<8;k++)for(int i=0;i<4000;i++){auto q=vec();q=q*(1/norm(q));auto p=cross(q,vec());p=p*(1/norm(p));auto t=cross(q,p);double s=k==2?1e-5:k==3?1e-8:0.01+u(g)*2;auto A=q*s,B=p*(k==0?s:s*(.05+.95*u(g))),C=t*(k==0?s:s*(.05+.95*u(g)));if(k==1||k==6)B=B+A*.4;
V<double>b{A.z,B.z,C.z};double d=norm(b),w=k==4?d+.05:k==5?d+.1000001+u(g)*1e-6:k==7?d+(.12+u(g)*.5):d+1+u(g)*8;
double cx=r()*w*(k==6?5:0.8),cy=r()*w*.8;double sx=.5+u(g)*2,sy=.5+u(g)*2,ox=r()*.5,oy=r()*.5;
auto X=V<double>{A.x,B.x,C.x}*sx+b*ox,Y=V<double>{A.y,B.y,C.y}*sy+b*oy;all.push_back({{float(cx*sx+w*ox),cast<float>(X)},{float(cy*sy+w*oy),cast<float>(Y)},{float(w),cast<float>(b)},k});}
printf("type,n,eligible,refused,fast_reject,interval_disagree,oracle_fail,samplefail,box_ratio,exact_ratio,raw32max,center32max,raw64max,center64max\n");
for(int k=0;k<8;k++){int elig=0,ref=0,fastrej=0,interbad=0,of=0,samp=0,dcfail=0,dcdiff=0;double ca=0,ba=0,ea=0,er[4]={};
for(auto o:all)if(o.type==k){if(!nearok(o.w)){ref++;if(nearfast(o.w))interbad++;continue;}auto gg=sharedfast(o),dd=directfast(o);auto gx=gg[0],gy=gg[1];if(!isfinite(dd[0].l))dcfail++;else if(pixarea(dd[0],dd[1],false)!=pixarea(gx,gy,false))dcdiff++;if(!isfinite(gx.l)||!isfinite(gy.l)){ref++;fastrej++;continue;}elig++;interbad+=!(proof(o.x,o.w,gx.l,false)&&proof(o.x,o.w,gx.h,true)&&proof(o.y,o.w,gy.l,false)&&proof(o.y,o.w,gy.h,true));auto bx=oracle(o.x,o.w),by=oracle(o.y,o.w);of+=gx.l>bx.l||gx.h<bx.h||gy.l>by.l||gy.h<by.h;
for(auto a:{o.x,o.y}){auto rr=oracle(a,o.w);array<B,4> z={direct<float>(a,o.w),centered<float>(a,o.w),direct<double>(a,o.w),centered<double>(a,o.w)};for(int j=0;j<4;j++){auto b=z[j];if(isfinite(b.l))er[j]=max(er[j],max(abs(b.l-rr.l),abs(b.h-rr.h)));}}
auto b=clipbox(o);ca+=pixarea(gx,gy,false);ba+=pixarea(b[0],b[1],true);ea+=pixarea(bx,by,true);
for(int i=0;i<64;i++){auto v=vec();v=v*(1/norm(v));auto p=cast<float>(v);if(norm(p)>1.f)p=p*(1.f/norm(p));float d=o.w.c+dot(o.w.v,p);float x=(o.x.c+dot(o.x.v,p))/d,y=(o.y.c+dot(o.y.v,p))/d;samp+=x<gx.l||x>gx.h||y<gy.l||y>gy.h;}}
printf("%d,4000,%d,%d,%d,%d,%d,%d,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g\n",k,elig,ref,fastrej,interbad,of,samp,ba?ca/ba:0,ea?ca/ea:0,er[0],er[1],er[2],er[3]);printf("direct_cert_fail %d pixel_area_diff %d\n",dcfail,dcdiff);}
volatile double sink=0;for(int mode=0;mode<6;mode++){auto start=chrono::steady_clock::now();for(int j=0;j<20;j++)for(auto o:all){if(o.type==4)continue;array<B,2>b;if(mode==0)b=clipbox(o);else if(mode==1)b={direct<double>(o.x,o.w),direct<double>(o.y,o.w)};else if(mode==2)b={centered<double>(o.x,o.w),centered<double>(o.y,o.w)};else if(mode==3)b={guarded(o.x,o.w,1920),guarded(o.y,o.w,1080)};else if(mode==4)b=sharedfast(o);else b=directfast(o);sink+=isfinite(b[0].l)?b[0].l:0;sink+=isfinite(b[1].l)?b[1].l:0;}printf("timing_mode_%d %.3fms\n",mode,chrono::duration<double,milli>(chrono::steady_clock::now()-start).count());}fprintf(stderr,"sink=%g\n",sink);}
