#include <array>
#include <bit>
#include <cmath>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#include <map>
#include <algorithm>
using I=int64_t;
template<class T>using V=std::array<T,3>;
template<class T>struct Plane{V<T> n;T d;};
template<class T>V<T> cross(V<T>a,V<T>b){return{a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
template<class T>T dot(V<T>a,V<T>b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
template<class T>V<T> num(V<T>a,V<T>b,V<T>c,T x,T y,T z){return{a[0]*x+b[0]*y+c[0]*z,a[1]*x+b[1]*y+c[1]*z,a[2]*x+b[2]*y+c[2]*z};}
struct Out{int status;V<float>x;};
struct Set{std::string fam;std::vector<Plane<I>>p;std::vector<Out>ref;};
template<class T>std::vector<Plane<T>> convert(const Set&s){std::vector<Plane<T>> p;for(auto&v:s.p){if constexpr(std::is_same_v<T,I>)p.push_back(v);else p.push_back({{T(v.n[0])/1024,T(v.n[1])/1024,T(v.n[2])/1024},T(v.d)/1024});}return p;}
template<class T>std::vector<V<T>> cache(const std::vector<Plane<T>>&p){int n=p.size();std::vector<V<T>> c(n*n);for(int i=0;i<n;i++)for(int j=0;j<n;j++)c[i*n+j]=cross(p[i].n,p[j].n);return c;}
template<class T,bool Cached,bool Recip>std::vector<Out> floating(const Set&s){
 auto p=convert<T>(s);auto n=int(p.size());std::vector<V<T>> c;if constexpr(Cached)c=cache(p);std::vector<Out> res;
 auto get=[&](int i,int j){if constexpr(Cached)return c[i*n+j];else return cross(p[i].n,p[j].n);};
 const T eps=T(float(1e-5));
 for(int i=n-1;i>=0;i--)for(int j=i-1;j>=0;j--)for(int k=j-1;k>=0;k--){
 T D=dot(get(i,j),p[k].n);if(std::abs(D)<eps){res.push_back({0,{}});continue;}
 auto x=num(get(j,k),get(k,i),get(i,j),p[i].d,p[j].d,p[k].d);
 if constexpr(Recip){T r=T(1)/D;for(auto&v:x)v*=r;}else for(auto&v:x)v/=D;
 bool ok=true;for(int l=0;l<n;l++)if(l!=i&&l!=j&&l!=k&&dot(p[l].n,x)-p[l].d>eps){ok=false;break;}
 res.push_back({ok?2:1,{float(x[0]),float(x[1]),float(x[2])}});
 }return res;
}
std::vector<Out> exact_grid(const Set&s){
 auto&p=s.p;auto n=int(p.size());auto c=cache(p);std::vector<Out> res;
 for(int i=n-1;i>=0;i--)for(int j=i-1;j>=0;j--)for(int k=j-1;k>=0;k--){
 I D=dot(c[i*n+j],p[k].n),ad=std::abs(D);if(ad*256<2748779){res.push_back({0,{}});continue;}
 auto x=num(c[j*n+k],c[k*n+i],c[i*n+j],p[i].d,p[j].d,p[k].d);I qmax=(2748779*ad)>>28;
 bool ok=true;for(int l=0;l<n;l++)if(l!=i&&l!=j&&l!=k){I q=dot(p[l].n,x)-p[l].d*D;if((D>0?q:-q)>qmax){ok=false;break;}}
 if(ok)res.push_back({2,{float(double(x[0])/D),float(double(x[1])/D),float(double(x[2])/D)}});else res.push_back({1,{}});
 }return res;
}
int main(){
 std::ifstream f("planes.txt"),o("oracle.txt");std::vector<Set> sets;Set s;int n;while(f>>s.fam>>n){s.p.resize(n);for(auto&r:s.p)f>>r.n[0]>>r.n[1]>>r.n[2]>>r.d;
 s.ref.resize(n*(n-1)*(n-2)/6);for(auto&r:s.ref){uint32_t a,b,c;o>>r.status>>a>>b>>c;r.x={std::bit_cast<float>(a),std::bit_cast<float>(b),std::bit_cast<float>(c)};}sets.push_back(s);}
 using F=std::vector<Out>(*)(const Set&);std::array<std::pair<const char*,F>,4> funcs={{{"f32_engine",floating<float,false,false>},{"f64_cached_recip",floating<double,true,true>},{"f64_cached_div",floating<double,true,false>},{"exact_grid",exact_grid}}};
 for(auto[name,fn]:funcs){std::map<std::string,std::array<int,7>> stats;for(auto&s:sets){auto out=fn(s);auto&c=stats[s.fam];for(size_t j=0;j<out.size();j++){auto a=out[j],b=s.ref[j];c[0]++;c[1]+=b.status==0;c[2]+=b.status==2;c[3]+=a.status!=b.status;if(a.status==2&&b.status!=2)c[4]++;if(a.status!=2&&b.status==2)c[5]++;if(a.status==2&&b.status==2){bool diff=false;for(int l=0;l<3;l++)diff|=(a.x[l]!=b.x[l]);c[6]+=diff;}}}for(auto[fam,c]:stats){std::cout<<"stats "<<name<<" "<<fam;for(auto v:c)std::cout<<" "<<v;std::cout<<"\n";}}
 volatile uint64_t sink=0;for(int rep=0;rep<7;rep++)for(int k=0;k<4;k++){auto[name,fn]=funcs[(rep+k)%4];uint64_t cs=0;auto t=std::chrono::steady_clock::now();for(int r=0;r<8;r++)for(auto&s:sets){auto out=fn(s);for(auto&v:out)cs+=v.status;}sink=sink+cs;std::cout<<"timing "<<name<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()<<"\n";}std::cout<<"sink "<<sink<<"\n";
}
