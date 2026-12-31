#include <vector>
#include <cmath>
#include <chrono>
#include <iostream>
#include <fstream>
#include <cstring>
#include <algorithm>
#include <sstream>
#include <cstdint>
#include <limits>
using std::vector;
using real_t=float;
#define MAX(a,b) ((a)>(b)?(a):(b))
namespace Math{constexpr double PI=3.1415926535897932384626433833,TAU=6.2831853071795864769252867666; using std::sin; using std::cos;}
struct Vector2{float x,y;};
struct Vector3{float x,y,z;
Vector3 normalized()const{if(!std::isfinite(x)||!std::isfinite(y)||!std::isfinite(z))return{0,0,0};float x2=x*x,y2=y*y,z2=z*z;float l=x2+y2+z2;if(l==0)return{0,0,0};l=std::sqrt(l);return{x/l,y/l,z/l};}};
struct Mesh{vector<Vector3> v,n;vector<float> t;vector<Vector2> uv,uv2;vector<int> idx;};
#include "bodies.inc"
struct Case{int rad,rings,cap1,cap2,uv2;float tr,br,h,pad;Mesh native;};
template<class T> void rd(std::ifstream&f,vector<T>&v,int n){v.resize(n);f.read((char*)v.data(),n*sizeof(T));}
template<class T> long diff(const vector<T>&a,const vector<T>&b){if(a.size()!=b.size())throw 1;long n=0;for(size_t i=0;i<a.size();i++)n+=memcmp(&a[i],&b[i],sizeof(T))!=0;return n;}
template<int mode> Mesh run(const Case &c){return cylinder<mode>(c.tr,c.br,c.h,c.rad,c.rings,c.cap1,c.cap2,c.uv2,c.pad);}
long checksum=0;
int main(int argc,char**argv){
std::ifstream f(argv[1],std::ios::binary);std::string line;vector<Case> cs;
long nd[6]={},cd[6]={},ed[6]={},total=0; int native_cases=0;
double normerr=0;
while(std::getline(f,line)){Case c;int vc,nc,tc,uc,u2c,ic;std::istringstream s(line);s>>c.rad>>c.rings>>c.cap1>>c.cap2>>c.uv2>>vc>>nc>>tc>>uc>>u2c>>ic;
f.read((char*)&c.tr,4);f.read((char*)&c.br,4);f.read((char*)&c.h,4);f.read((char*)&c.pad,4);
rd(f,c.native.v,vc);rd(f,c.native.n,nc);rd(f,c.native.t,tc);rd(f,c.native.uv,uc);rd(f,c.native.uv2,u2c);rd(f,c.native.idx,ic);
auto a=run<0>(c);
#define CHECK_NATIVE(field,j) nd[j]+=diff(c.native.field,a.field);
CHECK_NATIVE(v,0);CHECK_NATIVE(n,1);CHECK_NATIVE(t,2);CHECK_NATIVE(uv,3);CHECK_NATIVE(uv2,4);CHECK_NATIVE(idx,5);
#undef CHECK_NATIVE
for(size_t i=0;i<a.n.size()&&i<c.native.n.size();i++){auto x=a.n[i],y=c.native.n[i];normerr=std::max(normerr,double(std::max({std::abs(x.x-y.x),std::abs(x.y-y.y),std::abs(x.z-y.z)})));}
native_cases++;c.native={};cs.push_back(c);}
if(!native_cases){std::cerr<<"native file missing\n";return 2;}
std::cout<<"native cases "<<native_cases<<" raw source differences ";for(auto d:nd)std::cout<<d<<" ";std::cout<<"max normal component "<<normerr<<"\n";
for(int k=0;k<64;k++){Case c=cs[k%cs.size()];c.rad=4+k%9;c.rings=k%7; switch(k%8){case 0:c.h=0;break;case 1:c.h=std::numeric_limits<float>::denorm_min();break;case 2:c.tr=0;break;case 3:c.br=-c.tr;break;case 4:c.h=-c.h;break;case 5:c.tr=std::numeric_limits<float>::max();break;case 6:c.br=std::numeric_limits<float>::infinity();break;case 7:c.h=std::numeric_limits<float>::quiet_NaN();break;}cs.push_back(c);}
for(auto &c:cs){auto a=run<0>(c),b=run<1>(c),e=run<2>(c);
#define CHECK(field,j) cd[j]+=diff(a.field,b.field);ed[j]+=diff(a.field,e.field);
CHECK(v,0);CHECK(n,1);CHECK(t,2);CHECK(uv,3);CHECK(uv2,4);CHECK(idx,5);
#undef CHECK
total+=a.v.size();}
std::cout<<"all tests "<<cs.size()<<" vertices "<<total<<"\nangle-only differences ";for(auto d:cd)std::cout<<d<<" ";std::cout<<"\nangle+normal differences ";for(auto d:ed)std::cout<<d<<" ";std::cout<<"\n";
using Clock=std::chrono::steady_clock;
for(int grp=0;grp<5;grp++)for(int rep=0;rep<5;rep++)for(int ix=0;ix<3;ix++){
int mode=(rep%2?2-ix:ix);auto start=Clock::now();long builds=0,verts=0;
for(int it=0;it<16;it++)for(int k=0;k<native_cases;k++){auto &c=cs[k];if(grp==0&&c.rad>16)continue;if(grp==1&&(c.rad<32||c.rad>64))continue;if(grp==2&&c.rad<127)continue;if(grp==3&&c.rings!=0)continue;if(grp==4&&c.rings<16)continue;
auto m=mode==0?run<0>(c):mode==1?run<1>(c):run<2>(c);checksum+=m.idx.back()+m.t.size()+int(m.v[m.v.size()/2].x*1000);builds++;verts+=m.v.size();}
std::cout<<"group "<<grp<<" rep "<<rep<<" mode "<<mode<<" builds "<<builds<<" vertices "<<verts<<" ms "<<std::chrono::duration<double,std::milli>(Clock::now()-start).count()<<"\n";}
std::cout<<"checksum "<<checksum<<"\n";
return 0;}
