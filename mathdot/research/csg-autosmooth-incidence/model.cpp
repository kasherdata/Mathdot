#include <array>
#include <vector>
#include <map>
#include <unordered_map>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <chrono>
#include <random>
#include <cassert>
using namespace std;
struct V { float x,y,z; bool operator==(const V&r)const{return x==r.x&&y==r.y&&z==r.z;} V operator+(V r)const{return {x+r.x,y+r.y,z+r.z};} V operator-(V r)const{return {x-r.x,y-r.y,z-r.z};} V cross(V r)const{return {y*r.z-z*r.y,z*r.x-x*r.z,x*r.y-y*r.x};} float dot(V r)const{return x*r.x+y*r.y+z*r.z;} V unit()const{float s=sqrtf(dot(*this));return s==0?V{}:V{x/s,y/s,z/s};} };
struct H{size_t operator()(V a)const{size_t h=17;for(float f:{a.x,a.y,a.z})h=h*1315423911u+hash<float>{}(f);return h;}};
struct F{array<V,3> p;V n;};
using Mesh=vector<F>;
F face(V a,V b,V c){return {{a,b,c},(c-a).cross(b-a).unit()};}
struct Out{vector<V> n;uint64_t dots=0,positions=0;};
Out old(const Mesh&m,float t){Out r;r.n.reserve(m.size()*3);for(auto f:m)for(int k=0;k<3;k++)r.n.push_back(f.n);for(unsigned i=0;i<m.size();i++)for(int k=0;k<3;k++){unsigned x=i*3+k;for(unsigned j=i+1;j<m.size();j++){r.dots++;if(m[i].n.dot(m[j].n)>t){for(int h=0;h<3;h++){r.positions++;if(m[i].p[k]==m[j].p[h]){r.n[x]=r.n[x]+m[j].n;r.n[j*3+h]=r.n[j*3+h]+m[i].n;break;}}}}r.n[x]=r.n[x].unit();}return r;}
template<class Groups> Out groups(const Mesh&m,float t,Groups&g){Out r;r.n.resize(m.size()*3); for(unsigned i=0;i<m.size();i++)for(int k=0;k<3;k++)g[m[i].p[k]].push_back(i*3+k);for(auto&entry:g){auto&v=entry.second;for(unsigned x:v){unsigned i=x/3;V a=m[i].n;for(unsigned y:v){unsigned j=y/3;if(i==j)continue;r.dots++;if(m[i].n.dot(m[j].n)>t)a=a+m[j].n;}r.n[x]=a.unit();}}return r;}
Out pairgroup(const Mesh&m,float t){Out r;r.n.reserve(m.size()*3);for(auto f:m)for(int k=0;k<3;k++)r.n.push_back(f.n);unordered_map<V,vector<unsigned>,H>g;g.reserve(m.size()*2);for(unsigned i=0;i<m.size();i++)for(int k=0;k<3;k++)g[m[i].p[k]].push_back(i*3+k);for(auto&entry:g){auto&v=entry.second;for(size_t a=0;a<v.size();a++){unsigned x=v[a],i=x/3;for(size_t b=a+1;b<v.size();b++){unsigned y=v[b],j=y/3;if(i==j)continue;r.dots++;if(m[i].n.dot(m[j].n)>t){r.n[x]=r.n[x]+m[j].n;r.n[y]=r.n[y]+m[i].n;}}r.n[x]=r.n[x].unit();}}return r;}
struct L{bool operator()(V a,V b)const{if(a.x!=b.x)return a.x<b.x;if(a.y!=b.y)return a.y<b.y;return a.z<b.z;}};
Out hashgroup(const Mesh&m,float t){unordered_map<V,vector<unsigned>,H>g;g.reserve(m.size()*2);return groups(m,t,g);}
Out sortgroup(const Mesh&m,float t){map<V,vector<unsigned>,L>g;return groups(m,t,g);}
bool eq(const Out&a,const Out&b){return a.n.size()==b.n.size()&&!memcmp(a.n.data(),b.n.data(),a.n.size()*sizeof(V));}
Mesh grid(int n,bool separated){Mesh m;auto v=[](int i,int j){return V{float(i),float(j),.2f*sinf(i*.34f)*cosf(j*.41f)};};for(int i=0;i<n;i++)for(int j=0;j<n;j++){auto a=v(i,j),b=v(i+1,j),c=v(i+1,j+1),d=v(i,j+1);if(separated){float z=float(m.size())*3;a.z=b.z=c.z=z;d.z=z+1;}m.push_back(face(a,b,c));m.push_back(face(a,c,d));}return m;}
Mesh fan(int n){Mesh m;for(int i=0;i<n;i++){float a=i*6.2831853f/n,b=(i+1)*6.2831853f/n;m.push_back(face({}, {cosf(a),sinf(a),.2f*sinf(3*a)}, {cosf(b),sinf(b),.2f*sinf(3*b)}));}return m;}
Mesh overlap(int n){Mesh m;for(int i=0;i<n;i++)m.push_back(face({0,0,0},{1,0,0},{0,1,0}));return m;}
template<class Func> double bench(Func f,int repeats){vector<double>dt;for(int i=0;i<repeats;i++){auto s=chrono::steady_clock::now();auto x=f();auto e=chrono::steady_clock::now();volatile float keep=x.n[x.n.size()/2].x; (void)keep;dt.push_back(chrono::duration<double,milli>(e-s).count());}sort(dt.begin(),dt.end());return dt[dt.size()/2];}
int main(){mt19937 rng(91);for(auto family:{"grid","separated","fan","overlap"})for(int size:{4,12,24,40}){Mesh m=string(family)=="grid"?grid(size,false):string(family)=="separated"?grid(size,true):string(family)=="fan"?fan(2*size*size):overlap(2*size*size);shuffle(m.begin(),m.end(),rng);for(float deg:{0.2f,30.f,179.9f}){float t=cosf(deg*3.141592653589793f/180);auto a=old(m,t),b=hashgroup(m,t),c=sortgroup(m,t),d=pairgroup(m,t);assert(eq(a,b)&&eq(a,c)&&eq(a,d));double o=bench([&]{return old(m,t);},3),h=bench([&]{return hashgroup(m,t);},3),s=bench([&]{return sortgroup(m,t);},3),p=bench([&]{return pairgroup(m,t);},3);printf("%s %zu %.1f %llu %llu %llu %.6f %.6f %.6f %.6f %llu\n",family,m.size(),deg,(unsigned long long)a.dots,(unsigned long long)a.positions,(unsigned long long)b.dots,o,h,s,p,(unsigned long long)d.dots);}}}
