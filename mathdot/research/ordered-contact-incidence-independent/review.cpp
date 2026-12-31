#include <algorithm>
#include <array>
#include <cassert>
#include <cfenv>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <random>
#include <type_traits>
#include <vector>
#pragma STDC FENV_ACCESS ON
template<class T> struct V{
 T x=0,y=0,z=0;
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 T dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 bool finite()const{return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z);}
 V normalized()const{if(!finite())return{};T l=x*x+y*y+z*z;if(l==0)return{};l=std::sqrt(l);return{x/l,y/l,z/l};}
};
template<class T> struct Face{V<T> n;std::vector<int>ids;};
struct Edge{int a,b;};
template<class T> struct Mesh{std::vector<V<T>> v;std::vector<Face<T>> f;std::vector<Edge>e;bool verified=true;};
template<class T> struct Query{int family;V<T> n;int cap;};
template<class T> struct R{int type=-1,feature=-1,count=0,vtx=-1;std::array<V<T>,16> out{};};
template<class T> bool same(const R<T>&a,const R<T>&b){
 if(a.type!=b.type||a.feature!=b.feature||a.count!=b.count||a.vtx!=b.vtx)return false;
 for(int k=0;k<a.count;k++) if(std::memcmp(&a.out[k],&b.out[k],sizeof(V<T>))!=0)return false;return true;
}
constexpr double EDGE=0.99999998;
const double LOWER=std::sqrt(1.0-EDGE*EDGE);
constexpr double FACE=0.9998;
struct Counts{uint64_t face=0,edge=0,norm=0;};
template<int Mode,class T,bool Count=false> [[gnu::noinline]] R<T> query(const Mesh<T>&m,V<T> n,int cap,Counts* c=nullptr){
 R<T> r;T max=0;int vtx=0;for(int i=0;i<(int)m.v.size();i++){T d=n.dot(m.v[i]);if(i==0||d>max){max=d;vtx=i;}}
 r.vtx=vtx;
 for(int i=0;i<(int)m.f.size();i++){
  if constexpr(Count)c->face++;
  auto &f=m.f[i];if(f.n.dot(n)>FACE){
    bool valid=false;for(int j:f.ids)if(j==vtx){valid=true;break;}
    if(!valid)continue;
    r.count=std::min(cap,(int)f.ids.size());r.type=2;r.feature=i;
    for(int j=0;j<r.count;j++)r.out[j]=m.v[f.ids[j]];
    return r;
  }
 }
 bool allow=true;
 if constexpr(Mode>=2)allow=m.verified;
 if constexpr(Mode==3)allow=allow&&n.finite()&&(n.x!=0||n.y!=0||n.z!=0);
 for(int i=0;i<(int)m.e.size();i++){
   if constexpr(Count)c->edge++;
   auto e=m.e[i];
   if constexpr(Mode>=1){if(allow&&e.a!=vtx&&e.b!=vtx)continue;}
   if constexpr(Count)c->norm++;
   T d=(m.v[e.a]-m.v[e.b]).normalized().dot(n);
   d=std::abs(d);
   if(d<LOWER&&(e.a==vtx||e.b==vtx)){
      r.type=1;r.feature=i;r.count=2;r.out[0]=m.v[e.a];r.out[1]=m.v[e.b];return r;
   }
 }
 r.type=0;r.feature=vtx;r.count=1;r.out[0]=m.v[vtx];return r;
}
template<class T> Mesh<T> tetra(){
 Mesh<T> m;
 m.v={{1,0,0},{1,1,0},{0,0,1},{0,1,-1}};
 // tetra faces oriented around convex shape; outward normals have x-components < FACE
 std::array<std::array<int,3>,4> ids={{{0,1,2},{0,3,1},{0,2,3},{1,3,2}}};
 for(auto a:ids){
    auto x=m.v[a[1]]-m.v[a[0]],y=m.v[a[2]]-m.v[a[0]];
    V<T> n={x.y*y.z-x.z*y.y,x.z*y.x-x.x*y.z,x.x*y.y-x.y*y.x};
    n=n.normalized();m.f.push_back({n,{a[0],a[2],a[1]}});
 }
 m.e={{2,3},{0,1},{0,2},{0,3},{1,2},{1,3}};
 return m;
}
template<class T> void fenv_test(){
 auto m=tetra<T>(); V<T> n={1,0,0};
 std::feclearexcept(FE_ALL_EXCEPT);auto a=query<0>(m,n,16);int fa=std::fetestexcept(FE_ALL_EXCEPT);
 std::feclearexcept(FE_ALL_EXCEPT);auto b=query<1>(m,n,16);int fb=std::fetestexcept(FE_ALL_EXCEPT);
 std::cout<<"fenv bits="<<8*sizeof(T)<<" same="<<same(a,b)<<" feature="<<a.feature<<" outtype="<<a.type<<" legacy_flags="<<fa<<" reorder_flags="<<fb<<" inexact_mask="<<FE_INEXACT<<"\n";
 // Same valid edge with threshold bracket; normal y component exact scalar in dot.
 int fails=0,below=0,above=0;
 T lo=(T)LOWER;
 for(int k=0;k<5;k++)lo=std::nextafter(lo,-std::numeric_limits<T>::infinity());
 for(int k=0;k<11;k++,lo=std::nextafter(lo,std::numeric_limits<T>::infinity())){
   for(int sign:{-1,1}){
     V<T>d={std::sqrt(T(1)-lo*lo),lo*T(sign),0};
     auto a=query<0>(m,d,16),b=query<1>(m,d,16);
     fails+=!same(a,b);
     if(std::abs(lo)<LOWER)below+=a.type==1&&a.feature==1;else above+=a.type==1&&a.feature==1;
   }
 }
 std::cout<<"edge_threshold bits="<<8*sizeof(T)<<" failures="<<fails<<" below_selected="<<below<<" at_or_above_selected="<<above<<"\n";
}
volatile uint64_t sink=0;
template<int Mode,class T> double timed(const std::vector<Mesh<T>>&ms,const std::vector<std::vector<Query<T>>>&qs,int fam){
 uint64_t c=0;auto start=std::chrono::steady_clock::now();
 for(size_t j=0;j<ms.size();j++)for(auto q:qs[j])if(q.family==fam||fam<0){auto r=query<Mode>(ms[j],q.n,q.cap);c+=uint64_t(r.count+r.vtx+r.feature+r.type);}
 sink=c;return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
}
template<class T> void run(const char*file){
 std::ifstream in(file);int M;in>>M;std::vector<Mesh<T>>ms(M);std::vector<std::vector<Query<T>>>qs(M);
 size_t fail=0,invalid=0,N=0;std::map<int,std::array<uint64_t,5>>types;std::map<int,std::array<Counts,2>>cnt;
 for(int i=0;i<M;i++){
   int nv,nf,ne,nq;in>>nv>>nf>>ne>>nq;auto&m=ms[i];m.v.resize(nv);m.f.resize(nf);m.e.resize(ne);qs[i].resize(nq);
   for(auto&v:m.v)in>>v.x>>v.y>>v.z;
   for(auto&f:m.f){int c;in>>f.n.x>>f.n.y>>f.n.z>>c;f.ids.resize(c);for(auto&id:f.ids)in>>id;}
   for(auto&e:m.e)in>>e.a>>e.b;
   for(auto&q:qs[i]){
     in>>q.family>>q.n.x>>q.n.y>>q.n.z>>q.cap;
     auto a=query<0,T,true>(m,q.n,q.cap,&cnt[q.family][0]);auto b=query<1,T,true>(m,q.n,q.cap,&cnt[q.family][1]);auto g=query<2>(m,q.n,q.cap);auto h=query<3>(m,q.n,q.cap);
     fail+=!(same(a,b)&&same(a,g)&&same(a,h));N++;types[q.family][a.type]++;
   }
   // invalid or nonfinite query result-only parity, no malformed index accesses.
   for(V<T>n:std::vector<V<T>>{{0,0,0},{std::numeric_limits<T>::quiet_NaN(),0,1},{std::numeric_limits<T>::infinity(),1,0}}){auto a=query<0>(m,n,16);fail+=!same(a,query<3>(m,n,16));invalid++;}
   // verification disabled after mutation, preserve legacy without relying on cached geometry.
   m.verified=false;
   for(int j=0;j<12;j++)fail+=!same(query<0>(m,qs[i][j].n,16),query<2>(m,qs[i][j].n,16));
   m.verified=true;
 }
 std::cout<<"precision="<<8*sizeof(T)<<" meshes="<<M<<" queries="<<N<<" failures="<<fail<<" invalid_controls="<<invalid<<"\n";
 for(auto &[fam,t]:types)std::cout<<"family="<<fam<<" points="<<t[0]<<" edges="<<t[1]<<" faces="<<t[2]<<" normalized_before="<<cnt[fam][0].norm<<" normalized_after="<<cnt[fam][1].norm<<"\n";
 if constexpr(std::is_same_v<T,float>){
 for(int fam:{0,1,2,3,4,-1}){
  std::array<std::vector<double>,4>times;
  for(int j=0;j<7;j++)for(int z=0;z<4;z++){
    int mode=(j+z)%4;switch(mode){
      case 0:times[0].push_back(timed<0>(ms,qs,fam));break;
      case 1:times[1].push_back(timed<1>(ms,qs,fam));break;
      case 2:times[2].push_back(timed<2>(ms,qs,fam));break;
      case 3:times[3].push_back(timed<3>(ms,qs,fam));break;
    }
  }
  for(auto&t:times)std::sort(t.begin(),t.end());
  std::cout<<"timing fam="<<fam<<" src="<<times[0][3]<<" plain="<<times[1][3]<<" verified="<<times[2][3]<<" normal_guard="<<times[3][3]<<"\n";
 }
 }
}
int main(int argc,char**argv){fenv_test<float>();fenv_test<double>();run<float>(argv[1]);run<double>(argv[1]);}
