#include <vector>
#include <cmath>
#include <chrono>
#include <iostream>
#include <fstream>
#include <cstring>
#include <algorithm>
#include <sstream>
#include <cstdint>
using std::vector;
namespace Math{constexpr double PI=3.1415926535897932384626433833,TAU=6.2831853071795864769252867666; using std::sin; using std::cos;}
struct Vector2{float x,y;};
struct Vector3{float x,y,z;
Vector3 operator*(float s)const{return{x*s,y*s,z*s};}
Vector3 operator+(const Vector3 &b)const{return{x+b.x,y+b.y,z+b.z};}
Vector3 normalized()const{if(!std::isfinite(x)||!std::isfinite(y)||!std::isfinite(z))return{0,0,0};float l=x*x+y*y+z*z;if(l==0)return{0,0,0};l=std::sqrt(l);return{x/l,y/l,z/l};}};
struct Mesh{vector<Vector3> v,n;vector<float> t;vector<Vector2> uv,uv2;vector<int> idx;};
#include "bodies.inc"
struct Case{int k,rad,rings,vc,nc,tc,uc,u2c,ic,uv2,hemi;float r,h,pad;Mesh native;};
template<class T> void rd(std::ifstream&f,vector<T>&v,int n){v.resize(n);f.read((char*)v.data(),n*sizeof(T));}
template<class T> int diff(const vector<T>&a,const vector<T>&b){if(a.size()!=b.size())return -1;int n=0;for(size_t i=0;i<a.size();i++)n+=memcmp(&a[i],&b[i],sizeof(T))!=0;return n;}
template<int mode> Mesh run(Case c){return c.k%2?Capsule<mode>(c.r,c.h,c.rad,c.rings,c.uv2,c.pad):Sphere<mode>(c.r,c.h,c.rad,c.rings,c.hemi,c.uv2,c.pad);}
long checksum=0;
int main(int argc,char**argv){
std::ifstream f(argv[1],std::ios::binary);std::string line;vector<Case> cs;
long nd[6]={},cd[6]={},rdif[6]={},total=0;double normerr=0;
while(std::getline(f,line)){Case c;std::istringstream s(line);s>>c.k>>c.rad>>c.rings>>c.vc>>c.nc>>c.tc>>c.uc>>c.u2c>>c.ic>>c.uv2>>c.hemi;
f.read((char*)&c.r,4);f.read((char*)&c.h,4);f.read((char*)&c.pad,4);
rd(f,c.native.v,c.vc);rd(f,c.native.n,c.nc);rd(f,c.native.t,c.tc);rd(f,c.native.uv,c.uc);rd(f,c.native.uv2,c.u2c);rd(f,c.native.idx,c.ic);
auto a=run<0>(c),b=run<1>(c),z=run<2>(c);
#define CHECK(field,j) nd[j]+=diff(c.native.field,a.field);cd[j]+=diff(a.field,b.field);rdif[j]+=diff(a.field,z.field);
CHECK(v,0);CHECK(n,1);CHECK(t,2);CHECK(uv,3);CHECK(uv2,4);CHECK(idx,5);
#undef CHECK
for(size_t i=0;i<a.n.size()&&i<c.native.n.size();i++){auto x=a.n[i],y=c.native.n[i];normerr=std::max(normerr,double(std::max({std::abs(x.x-y.x),std::abs(x.y-y.y),std::abs(x.z-y.z)})));}
total+=a.v.size();c.native={};cs.push_back(c);}
std::cout<<"cases "<<cs.size()<<" vertices "<<total<<" native differences ";for(auto d:nd)std::cout<<d<<" ";std::cout<<" max normal component "<<normerr<<"\ncache differences ";for(auto d:cd)std::cout<<d<<" ";std::cout<<" trig zero control ";for(auto d:rdif)std::cout<<d<<" ";std::cout<<"\n";
using Clock=std::chrono::steady_clock;
for(int grp=0;grp<4;grp++){for(int rep=0;rep<6;rep++){for(int ix=0;ix<3;ix++){int mode=(rep%2?2-ix:ix);auto start=Clock::now();long builds=0,verts=0;for(int it=0;it<24;it++)for(auto &c:cs){if(grp==0&&c.rad>16)continue;if(grp==1&&(c.rad<32||c.rad>64))continue;if(grp==2&&c.rad<127)continue;if(grp==3&&!(c.rad==64&&c.rings>=16))continue;
auto m=mode==0?run<0>(c):mode==1?run<1>(c):run<2>(c);checksum+=m.idx.back()+m.t.size()+int(m.v[m.v.size()/2].x*1000);builds++;verts+=m.v.size();}
std::cout<<"group "<<grp<<" rep "<<rep<<" mode "<<mode<<" builds "<<builds<<" vertices "<<verts<<" ms "<<std::chrono::duration<double,std::milli>(Clock::now()-start).count()<<"\n";}}}
std::cout<<"checksum "<<checksum<<"\n";
}
