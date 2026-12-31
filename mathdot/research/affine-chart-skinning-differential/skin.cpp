#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <vector>
#include <algorithm>
template<class T> struct V{T x,y,z; V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};} V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};} V operator*(T s)const{return{x*s,y*s,z*s};}};
template<class T> T dot(V<T>a,V<T>b){return a.x*b.x+a.y*b.y+a.z*b.z;}
template<class T> V<T> cross(V<T>a,V<T>b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
template<class T> T len(V<T>a){return std::sqrt(dot(a,a));}
template<class T> V<T> unit(V<T>a){return a*(T(1)/len(a));}
template<class T> bool finite(V<T> a){return std::isfinite(a.x)&&std::isfinite(a.y)&&std::isfinite(a.z);}
template<class T> struct Bone{V<T> p,u,v,n;T a,b,c;};
template<class T> struct Eval{V<T> p,du,dv,n;bool valid;};
template<class T> Eval<T> result(V<T> p,V<T> du,V<T> dv){auto n=cross(du,dv);T l=len(n);bool good=finite(p)&&finite(du)&&finite(dv)&&std::isfinite(l)&&l>T(.05);return{p,du,dv,good?n*(T(1)/l):V<T>{},good};}
// Strong direct analytic chain-rule baseline. Both methods receive already transformed chart basis.
template<class T> Eval<T> direct(const std::vector<Bone<T>>& b,T x,T y){
 V<T> p{},du{},dv{};
 for(auto q:b){T w=q.a+q.b*x+q.c*y;V<T> f=q.p+q.u*x+q.v*y;p=p+f*w;du=du+q.u*w+f*q.b;dv=dv+q.v*w+f*q.c;}
 return result(p,du,dv);
}
template<class T> V<T> position(const std::vector<Bone<T>>& b,T x,T y){V<T> p{};for(auto q:b){T w=q.a+q.b*x+q.c*y;p=p+(q.p+q.u*x+q.v*y)*w;}return p;}
template<class T> V<T> ordinary(const std::vector<Bone<T>>& b,T x,T y){V<T> n{};for(auto q:b)n=n+q.n*(q.a+q.b*x+q.c*y);return len(n)>T(.05)?unit(n):V<T>{};}
template<class T> struct Poly{V<T> p,a,b,aa,ab,bb;};
template<class T> Poly<T> prepare(const std::vector<Bone<T>>& b){
 Poly<T> c{};for(auto q:b){c.p=c.p+q.p*q.a;c.a=c.a+q.u*q.a+q.p*q.b;c.b=c.b+q.v*q.a+q.p*q.c;c.aa=c.aa+q.u*q.b;c.ab=c.ab+q.v*q.b+q.u*q.c;c.bb=c.bb+q.v*q.c;}return c;
}
template<class T> Eval<T> eval(const Poly<T>& c,T x,T y){
 V<T> p=c.p+c.a*x+c.b*y+c.aa*(x*x)+c.ab*(x*y)+c.bb*(y*y),a=c.a+c.aa*(T(2)*x)+c.ab*y,b=c.b+c.bb*(T(2)*y)+c.ab*x;
 return result(p,a,b);
}
template<class T> bool eligible(const std::vector<Bone<T>>& b){
 if(b.empty()||b.size()>8)return false;
 T a=0,gx=0,gy=0;
 for(auto q:b){
  if(!finite(q.p)||!finite(q.u)||!finite(q.v)||!finite(q.n)||!std::isfinite(q.a)||!std::isfinite(q.b)||!std::isfinite(q.c)||
    q.a<std::abs(q.b)+std::abs(q.c)||q.a>1||len(q.p)>100||len(q.u)>10||len(q.v)>10)return false;
  a+=q.a;gx+=q.b;gy+=q.c;
 }
 T tol=std::is_same<T,float>::value?T(2e-6):T(1e-12);
 return std::abs(a-T(1))<=tol&&std::abs(gx)<=tol&&std::abs(gy)<=tol;
}
struct RNG{uint32_t x;double next(){x^=x<<13;x^=x>>17;x^=x<<5;return double(x)/4294967296.;}};
V<double> rotate(V<double> p,double a,double b){double c=std::cos(a),s=std::sin(a),C=std::cos(b),S=std::sin(b);V<double> q{c*p.x+s*p.z,p.y,-s*p.x+c*p.z};return{C*q.x-S*q.y,S*q.x+C*q.y,q.z};}
std::vector<Bone<double>> make(uint32_t seed,int n,int fam){
 RNG r{seed};std::vector<Bone<double>> out;double bx=0,by=0;
 for(int i=0;i<n;i++){double g=(fam==0?0:.4)*(r.next()-.5)/n,h=(fam==0?0:.4)*(r.next()-.5)/n;
  double a=fam==0?.2:fam==3?(i%2?3.141592653589793:0):(.5-r.next())*(fam==1?1.5:2.8),b=fam==0?.1:(.5-r.next())*.8;
  V<double> p{.4*(r.next()-.5),.4*(r.next()-.5),(.5-r.next())*(fam==2?4:.4)};
  if(fam==0){p={.1,.2,.3};} if(fam==3){p={0,0,0};}
  out.push_back({p,rotate({1,0,0},a,b),rotate({0,1,0},a,b),rotate({0,0,1},a,b),1./n,g,h});bx+=g;by+=h;
 }
 for(auto &q:out){q.b-=bx/n;q.c-=by/n;}return out;
}
template<class T> V<T> cast(V<double> a){return{T(a.x),T(a.y),T(a.z)};}
template<class T> std::vector<Bone<T>> cast(const std::vector<Bone<double>>& b){std::vector<Bone<T>> a;for(auto q:b)a.push_back({cast<T>(q.p),cast<T>(q.u),cast<T>(q.v),cast<T>(q.n),T(q.a),T(q.b),T(q.c)});return a;}
int main(){std::cout<<std::setprecision(12);long long refuse=0,checked=0,degenerate=0,gateMismatch=0;double maxP=0,maxN=0,maxFD=0,maxFP=0,maxFN=0;
 auto bad=make(13,4,1);bad[0].b=2;if(!eligible(bad))refuse++;bad=make(13,4,1);bad[0].a=0;if(!eligible(bad))refuse++;bad=make(13,4,1);bad[0].p.x=NAN;if(!eligible(bad))refuse++;
 if(refuse!=3)return 2;
 std::cout<<"{\"rows\":[";
 bool first=true;
 for(int fam=0;fam<4;fam++)for(int n:{4,8}){
  double oldSq=0,newSq=0;long long accepted=0,refused=0;
  for(int seed=1;seed<=40;seed++){
   auto b=make(seed*971+fam*73,n,fam);auto bf=cast<float>(b);if(!eligible(b)||!eligible(bf))return 3;auto c=prepare(b);auto cf=prepare(bf);RNG r{uint32_t(seed*1789)};
   for(int i=0;i<64;i++){double x=2*r.next()-1,y=2*r.next()-1;auto a=direct(b,x,y),d=eval(c,x,y);auto f=eval(cf,float(x),float(y));
    maxP=std::max(maxP,len(a.p-d.p));maxFP=std::max(maxFP,len(a.p-cast<double>({f.p.x,f.p.y,f.p.z})));checked++;
    if(a.valid!=d.valid)gateMismatch++;
    if(!a.valid||!d.valid){refused++;degenerate++;continue;}
    if(!f.valid){gateMismatch++;continue;}
    accepted++;maxN=std::max(maxN,len(a.n-d.n));maxFN=std::max(maxFN,len(a.n-V<double>{f.n.x,f.n.y,f.n.z}));
    double h=1e-5;auto dx=(position(b,x+h,y)-position(b,x-h,y))*(.5/h),dy=(position(b,x,y+h)-position(b,x,y-h))*(.5/h);
    auto fd=unit(cross(dx,dy));auto o=ordinary(b,x,y);double e1=len(o-fd),e2=len(d.n-fd);oldSq+=e1*e1;newSq+=e2*e2;maxFD=std::max(maxFD,e2);
   }
  }
  if(!first){std::cout<<",";}first=false;std::cout<<"{\"family\":"<<fam<<",\"bones\":"<<n<<",\"accepted\":"<<accepted<<",\"refused_normal\":"<<refused<<",\"ordinary_normal_rmse\":"<<(accepted?std::sqrt(oldSq/accepted):0)<<",\"polynomial_normal_rmse\":"<<(accepted?std::sqrt(newSq/accepted):0)<<"}";
 }
 if(gateMismatch||maxP>1e-12||maxN>1e-12||maxFD>1e-8||maxFP>1e-5||maxFN>1e-4)return 4;
 std::cout<<"],\"mesh_comparison\":[";
 first=true;
 for(int fam:{1,2})for(int n:{4,16,64}){double ep=0,eo=0;long long cnt=0;for(int seed=1;seed<=10;seed++){auto b=make(seed*3119,4,fam);auto c=prepare(b);double h=2./n;for(int iy=0;iy<n;iy++)for(int ix=0;ix<n;ix++){double x=-1+ix*h,y=-1+iy*h;auto q0=position(b,x,y),q1=position(b,x+h,y),q2=position(b,x,y+h),g=cross(q1-q0,q2-q0);if(len(g)<1e-12)continue;g=unit(g);auto a=eval(c,x+h/3,y+h/3);if(!a.valid)continue;auto o=ordinary(b,x+h/3,y+h/3);ep+=dot(a.n-g,a.n-g);eo+=dot(o-g,o-g);cnt++;}}if(!first){std::cout<<",";}first=false;std::cout<<"{\"family\":"<<fam<<",\"resolution\":"<<n<<",\"triangles\":"<<cnt<<",\"analytic_vs_triangle_rmse\":"<<std::sqrt(ep/cnt)<<",\"ordinary_vs_triangle_rmse\":"<<std::sqrt(eo/cnt)<<"}";}
 std::cout<<"],\"checks\":"<<checked<<",\"input_refusals\":"<<refuse<<",\"degenerate_refusals\":"<<degenerate<<",\"gate_mismatch\":"<<gateMismatch<<",\"max_position_double\":"<<maxP<<",\"max_normal_double\":"<<maxN<<",\"max_normal_fd\":"<<maxFD<<",\"max_position_float\":"<<maxFP<<",\"max_normal_float\":"<<maxFN<<",\"timings\":[";
 first=true;double checksum=0;
 for(int n:{4,8})for(int points:{3,16,64,256}){
  std::vector<std::vector<Bone<double>>> B;std::vector<std::array<double,2>> X;RNG rng{9711};for(int i=0;i<400;i++)B.push_back(make(i*173+11,n,1+i%2));for(int i=0;i<points;i++)X.push_back({2*rng.next()-1,2*rng.next()-1});
  for(auto order:std::array<std::array<int,3>,3>{{{{0,1,2}},{{2,1,0}},{{1,0,2}}}})for(int m:order){
   auto t=std::chrono::steady_clock::now();double sum=0;
   for(int rep=0;rep<10;rep++)for(auto &b:B){
    Poly<double> p{};if(m==1)p=prepare(b);
    for(auto x:X){if(m==2){auto q=position(b,x[0],x[1]);auto n=ordinary(b,x[0],x[1]);sum+=q.x+n.z;}else{auto v=m==0?direct(b,x[0],x[1]):eval(p,x[0],x[1]);sum+=v.p.x+v.n.z;}}
   }
   double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();checksum+=sum;
   if(!first){std::cout<<",";}first=false;std::cout<<"{\"bones\":"<<n<<",\"points\":"<<points<<",\"method\":"<<m<<",\"ms\":"<<ms<<"}";
  }
 }
 std::cout<<"],\"checksum\":"<<checksum<<"}\n";
}
