// Exact integer planar coverage certificate + actual vendored simplifier, synthetic shadow maps.
// Not a native renderer or production code.
#include "meshoptimizer.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <iomanip>
#include <map>
#include <set>
#include <vector>
#include <limits>
#include <numeric>
struct P {int64_t x,y,z;bool operator==(const P&o)const{return x==o.x&&y==o.y&&z==o.z;}};
P sub(P a,P b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
P cross3(P a,P b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
int64_t dot(P a,P b){return a.x*b.x+a.y*b.y+a.z*b.z;}
int64_t orient(P a,P b,P c){return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);}
struct V {float p[3],n[3],color[3];};
struct Mesh {std::vector<P>p;std::vector<V>v;std::vector<unsigned>i;int N;};
constexpr double PI=3.14159265358979323846;
Mesh make(int N,int shape,int style){Mesh m;m.N=N;for(int y=0;y<=N;y++)for(int x=0;x<=N;x++){
 int z=style==2 ? (x+2*y)/1:0; // exact affine integer plane, scaled below.
 double u=double(x)/N,v=double(y)/N;
 double nx=style==1?.35*std::sin(7*PI*u)*std::cos(3*PI*v):0,ny=style==1?.3*std::cos(3*PI*u)*std::sin(5*PI*v):0,nz=std::sqrt(1-nx*nx-ny*ny);
 m.p.push_back({x,y,z});m.v.push_back({{float(2*u-1),float(2*v-1),float(double(z)/N*.25)},{float(nx),float(ny),float(nz)},{float(.5+.4*std::sin(6*PI*u)),float(.5+.4*std::cos(5*PI*v)),float(.5+.4*std::sin(3*PI*(u+v)))}});
 }
 auto included=[&](unsigned i){auto p=m.p[i];if(shape==1)return p.x+p.y<=N;if(shape==2)return p.x+p.y>=N/2&&p.x+p.y<=N+N/2;return true;};
 for(int y=0;y<N;y++)for(int x=0;x<N;x++){unsigned a=y*(N+1)+x,b=a+1,c=a+N+1,d=c+1; // diagonal b--c matches convex clipped lines.
 if(shape==3&&x>=N/3&&x<2*N/3&&y>=N/3&&y<2*N/3)continue; // hole
 if(shape==4&&x>=N/2&&y>=N/2)continue; // concave notch
 for(auto t:{std::array<unsigned,3>{a,b,c},std::array<unsigned,3>{b,d,c}})if(included(t[0])&&included(t[1])&&included(t[2]))m.i.insert(m.i.end(),t.begin(),t.end());
 }return m;}
struct Cert{bool ok=false;std::vector<unsigned>hull;int64_t area=0;};
std::vector<unsigned> hull(const Mesh&m,std::vector<unsigned>v){std::sort(v.begin(),v.end(),[&](auto a,auto b){const auto&x=m.p[a];const auto&y=m.p[b];return std::array<int64_t,2>{x.x,x.y}<std::array<int64_t,2>{y.x,y.y};});v.erase(std::unique(v.begin(),v.end(),[&](auto a,auto b){return m.p[a].x==m.p[b].x&&m.p[a].y==m.p[b].y;}),v.end());std::vector<unsigned>h;if(v.size()<3)return h;
 for(auto i:v){while(h.size()>=2&&orient(m.p[h[h.size()-2]],m.p[h.back()],m.p[i])<=0)h.pop_back();h.push_back(i);}size_t L=h.size();for(size_t k=v.size()-1;k>0;k--){auto i=v[k-1];while(h.size()>L&&orient(m.p[h[h.size()-2]],m.p[h.back()],m.p[i])<=0)h.pop_back();h.push_back(i);}h.pop_back();return h;}
Cert certify(const Mesh&m,const std::vector<unsigned>&idx){Cert r;if(idx.size()<3||idx.size()%3||idx.size()>100000)return r;std::set<unsigned>verts;std::map<std::pair<unsigned,unsigned>,std::pair<int,int>>edge; // count, directed sign
 P plane{0,0,0},origin{};bool first=true;
 for(size_t k=0;k<idx.size();k+=3){for(int j=0;j<3;j++)if(idx[k+j]>=m.p.size())return r;unsigned a=idx[k],b=idx[k+1],c=idx[k+2];int64_t o=orient(m.p[a],m.p[b],m.p[c]);if(o<=0)return r;r.area+=o;for(auto z:{a,b,c})verts.insert(z);
 if(first){plane=cross3(sub(m.p[b],m.p[a]),sub(m.p[c],m.p[a]));origin=m.p[a];first=false;}
 for(auto z:{a,b,c})if(dot(plane,sub(m.p[z],origin))!=0)return r;
 for(auto ab:{std::pair<unsigned,unsigned>{a,b},{b,c},{c,a}}){auto x=std::minmax(ab.first,ab.second);auto&e=edge[{x.first,x.second}];e.first++;e.second+=ab.first<ab.second?1:-1;if(e.first>2)return r;}
 }
 // Strict unique projected positions (already position-deduplicated shadow mesh in this fixture).
 std::set<std::pair<int64_t,int64_t>> projected;for(auto v:verts)if(!projected.insert({m.p[v].x,m.p[v].y}).second)return r;
 std::map<unsigned,unsigned>next,prev;for(auto [e,val]:edge){auto[a,b]=e;auto[n,s]=val;if(n==2){if(s!=0)return r;}else{if(std::abs(s)!=1)return r;if(s<0)std::swap(a,b);if(next.count(a)||prev.count(b))return r;next[a]=b;prev[b]=a;}}
 if(next.size()<3||next.size()!=prev.size())return r;std::vector<unsigned>cycle;unsigned start=next.begin()->first,p=start;do{if(cycle.size()>=next.size()||!next.count(p))return r;cycle.push_back(p);p=next[p];}while(p!=start);if(cycle.size()!=next.size())return r;
 auto H=hull(m,std::vector<unsigned>(verts.begin(),verts.end()));if(H.size()<3)return r;std::vector<unsigned>K;for(size_t j=0;j<cycle.size();j++){P a=m.p[cycle[(j+cycle.size()-1)%cycle.size()]],b=m.p[cycle[j]],c=m.p[cycle[(j+1)%cycle.size()]];auto o=orient(a,b,c);if(o<0)return r;if(o>0)K.push_back(cycle[j]);else if(dot(sub(b,a),sub(c,b))<=0)return r;}
 if(K.size()!=H.size())return r;auto it=std::find(K.begin(),K.end(),H[0]);if(it==K.end())return r;std::rotate(K.begin(),it,K.end());if(K!=H)return r;
 int64_t A=0;for(size_t j=0;j<H.size();j++){P a=m.p[H[j]],b=m.p[H[(j+1)%H.size()]];A+=a.x*b.y-a.y*b.x;}if(A!=r.area)return r;
 r.ok=true;r.hull=H;return r;}
std::vector<unsigned> fan(const Cert&c){std::vector<unsigned>v;for(size_t i=1;i+1<c.hull.size();i++)v.insert(v.end(),{c.hull[0],c.hull[i],c.hull[i+1]});return v;}
size_t uniq(const std::vector<unsigned>&idx){return std::set<unsigned>(idx.begin(),idx.end()).size();}
std::vector<std::vector<unsigned>> godot(const Mesh&m,int style){std::vector<float>a(m.v.size()*6);std::array<float,6>w{1,1,1,0,0,0};if(style==1)w[3]=w[4]=w[5]=1;for(size_t j=0;j<m.v.size();j++)for(int k=0;k<3;k++){a[j*6+k]=m.v[j].n[k];a[j*6+k+3]=m.v[j].color[k];}
 std::vector<std::vector<unsigned>> L{m.i};auto cur=m.i;float er=0;bool prune=true;while(cur.size()>24){std::vector<unsigned>v(cur.size());size_t target=std::max<size_t>((cur.size()/6)*3,12);float step=0;size_t n=meshopt_simplifyWithAttributes(v.data(),cur.data(),cur.size(),m.v[0].p,m.v.size(),sizeof(V),a.data(),6*sizeof(float),w.data(),6,nullptr,target,1,meshopt_SimplifySparse|meshopt_SimplifyLockBorder|(prune?meshopt_SimplifyPrune:0),&step);if(!n&&prune){prune=false;continue;}er=std::max(er*1.5f,step);if(!n||n>=cur.size()*.75||er>1)break;v.resize(n);L.push_back(v);cur=v;}return L;}
std::vector<unsigned> strong(const Mesh&m,const std::vector<unsigned>&idx,const Cert&c,float lim,unsigned opts){std::vector<unsigned char>lock(m.v.size());for(auto i:c.hull)lock[i]=meshopt_SimplifyVertex_Lock;std::vector<unsigned>v(idx.size());float error=0;size_t n=meshopt_simplifyWithAttributes(v.data(),idx.data(),idx.size(),m.v[0].p,m.v.size(),sizeof(V),nullptr,0,nullptr,0,lock.data(),(c.hull.size()-2)*3,lim,opts,&error);v.resize(n);return v;}

int main(){std::cout<<"N,shape,style,lod,old_tri,min_tri,target_error,opts,new_tri,cert\n";for(int N:{8,16,32,64})for(int shape=0;shape<3;shape++)for(int style=0;style<3;style++){auto m=make(N,shape,style);auto L=godot(m,style);for(size_t l=0;l<L.size();l++){auto&old=L[l];auto c=certify(m,old);if(!c.ok)continue;for(float lim:{1e-5f,1e-3f,1e-1f,1.f})for(unsigned opts:{0u,unsigned(meshopt_SimplifySparse),unsigned(meshopt_SimplifySparse|meshopt_SimplifyPermissive)}){auto s=strong(m,old,c,lim,opts);auto t=certify(m,s);bool cert=t.ok&&t.hull==c.hull&&t.area==c.area;std::cout<<N<<","<<shape<<","<<style<<","<<l<<","<<old.size()/3<<","<<c.hull.size()-2<<","<<lim<<","<<opts<<","<<s.size()/3<<","<<cert<<"\n";}}}}
