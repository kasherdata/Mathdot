// Independent finite capped adaptation of rank-directed star merges for triangle dual graphs.
// Lean corpus read only, not executed. Uses actual existing meshoptimizer as comparison.
#include "meshoptimizer.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <numeric>
#include <set>
#include <vector>
using P=std::array<float,3>;using T=std::array<unsigned,3>;using Cluster=std::vector<unsigned>;using Partition=std::vector<Cluster>;
constexpr int TV=64,TT=124;
struct Mesh{std::vector<P>v;std::vector<T>t;};
Mesh make(int type,int N){Mesh m;double pi=3.14159265358979323846;
 if(type==4){for(int i=0;i<N;i++)for(int j=0;j<N;j++){double a=2*pi*i/N,b=2*pi*j/N;float R=2+.6f*std::cos(b);m.v.push_back({float(R*std::cos(a)),float(R*std::sin(a)),float(.6*std::sin(b))});}for(int i=0;i<N;i++)for(int j=0;j<N;j++){unsigned a=i*N+j,b=i*N+(j+1)%N,c=((i+1)%N)*N+j,d=((i+1)%N)*N+(j+1)%N;m.t.push_back({a,b,c});m.t.push_back({b,d,c});}return m;}
 int blocks=type==3?4:1;for(int block=0;block<blocks;block++){unsigned o=m.v.size();for(int y=0;y<=N;y++)for(int x=0;x<=N;x++){double u=double(x)/N,v=double(y)/N,X=2*u-1,Y=2*v-1,Z=0;
 if(type==1)Z=.32*std::sin(5*pi*u)*std::cos(4*pi*v);
 if(type==2){X+=.012*std::sin(37*pi*u)*std::sin(pi*v);Y+=.015*std::sin(29*pi*v)*std::sin(pi*u);Z=.2*std::sin(2*pi*u)*std::sin(3*pi*v);}
 if(type==3){X+=2.3*(block%2);Y+=2.3*(block/2);Z=.25*std::sin(3*pi*u)*std::cos(2*pi*v)+.4*block;}
 m.v.push_back({float(X),float(Y),float(Z)});}
 for(int y=0;y<N;y++)for(int x=0;x<N;x++){unsigned a=o+y*(N+1)+x,b=a+1,c=a+N+1,d=c+1;if((x+y)&1){m.t.push_back({a,b,c});m.t.push_back({b,d,c});}else{m.t.push_back({a,b,d});m.t.push_back({a,d,c});}}
 }return m;}
std::vector<std::array<int,3>> adj(const Mesh&m){std::vector<std::array<int,3>>a(m.t.size(),{-1,-1,-1});std::map<std::pair<unsigned,unsigned>,std::vector<std::pair<unsigned,int>>>E;
 for(unsigned i=0;i<m.t.size();i++)for(int j=0;j<3;j++){unsigned x=m.t[i][j],y=m.t[i][(j+1)%3];E[std::minmax(x,y)].push_back({i,j});}
 for(auto&[k,v]:E){if(v.size()>2)return {};if(v.size()==2){a[v[0].first][v[0].second]=v[1].first;a[v[1].first][v[1].second]=v[0].first;}}return a;}
std::set<unsigned> vertices(const Mesh&m,const Cluster&c){std::set<unsigned>v;for(auto t:c)for(auto x:m.t[t])v.insert(x);return v;}
bool fits(const Mesh&m,const Cluster&a,const Cluster&b){if(a.size()+b.size()>TT)return false;auto v=vertices(m,a);for(auto t:b)for(auto x:m.t[t]){v.insert(x);if(v.size()>TV)return false;}return true;}
struct PartResult{Partition p;int rounds;};
PartResult star(const Mesh&m,const std::vector<std::array<int,3>>&A,int g,bool relaxed){Partition p;for(unsigned i=0;i<m.t.size();i++)p.push_back({i});int rounds=0;
 for(;rounds<24;rounds++){std::vector<int>owner(m.t.size());for(int i=0;i<int(p.size());i++)for(auto t:p[i])owner[t]=i;
 std::vector<std::map<int,int>>links(p.size());std::vector<int>mass(p.size());for(int i=0;i<int(p.size());i++){mass[i]=p[i].size();for(auto t:p[i])for(int q:A[t])if(q>=0&&owner[q]!=i){links[i][owner[q]]++;mass[i]+=g;}}
 std::vector<int>rank(p.size());std::iota(rank.begin(),rank.end(),0);std::sort(rank.begin(),rank.end(),[&](int a,int b){return mass[a]!=mass[b]?mass[a]>mass[b]:p[a][0]>p[b][0];});
 std::vector<int>order(p.size());for(int i=0;i<int(rank.size());i++)order[rank[i]]=i;
 std::vector<bool>center(p.size(),false);std::vector<int>target(p.size(),-1);
 for(int x:rank){int best=-1;for(auto [y,l]:links[x])if(center[y]&&(relaxed||mass[x]<=12*g*l)&&fits(m,p[x],p[y])&&(best<0||order[y]<order[best]))best=y;if(best<0){center[x]=true;target[x]=x;}else target[x]=best;}
 Partition next=p;int merges=0;
 // capacity gate: disjoint star center plus assigned children, admit in rank order; refused remain separate.
 for(int x:rank){int y=target[x];if(y!=x&&fits(m,next[y],p[x])){next[y].insert(next[y].end(),p[x].begin(),p[x].end());next[x].clear();merges++;}}
 if(!merges)break;next.erase(std::remove_if(next.begin(),next.end(),[](auto&x){return x.empty();}),next.end());p=std::move(next);}
 return{p,rounds};}
T canon(T t){if(t[1]<t[0]&&t[1]<t[2])return{t[1],t[2],t[0]};if(t[2]<t[0]&&t[2]<t[1])return{t[2],t[0],t[1]};return t;}
Partition meshopt(const Mesh&m,int mode){std::vector<unsigned>idx;std::map<T,unsigned>lookup;for(unsigned i=0;i<m.t.size();i++){idx.insert(idx.end(),m.t[i].begin(),m.t[i].end());lookup[canon(m.t[i])]=i;}
 size_t cap=meshopt_buildMeshletsBound(idx.size(),TV,mode==3?16:TT);std::vector<meshopt_Meshlet>ml(cap);std::vector<unsigned>v(cap*TV);std::vector<unsigned char>t(cap*(TT*3+4));
 size_t n=mode==3?meshopt_buildMeshletsSpatial(ml.data(),v.data(),t.data(),idx.data(),idx.size(),m.v[0].data(),m.v.size(),sizeof(P),TV,16,TT,.5f):meshopt_buildMeshlets(ml.data(),v.data(),t.data(),idx.data(),idx.size(),m.v[0].data(),m.v.size(),sizeof(P),TV,TT,mode==0?0.f:mode==1?.5f:1.f);
 Partition p;for(size_t i=0;i<n;i++){Cluster c;auto a=ml[i];for(unsigned j=0;j<a.triangle_count;j++){T q;for(int k=0;k<3;k++)q[k]=v[a.vertex_offset+t[a.triangle_offset+j*3+k]];auto it=lookup.find(canon(q));if(it==lookup.end())return {};c.push_back(it->second);}p.push_back(c);}return p;}
struct Box{P lo{1e9,1e9,1e9},hi{-1e9,-1e9,-1e9};void add(P v){for(int i=0;i<3;i++){lo[i]=std::min(lo[i],v[i]);hi[i]=std::max(hi[i],v[i]);}}};
struct R2{double x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;void add(double x,double y){x0=std::min(x0,x);x1=std::max(x1,x);y0=std::min(y0,y);y1=std::max(y1,y);}};
R2 project(Box b,double yaw,double pitch){R2 r;for(int k=0;k<8;k++){P p;for(int j=0;j<3;j++)p[j]=(k>>j)&1?b.hi[j]:b.lo[j];double x=std::cos(yaw)*p[0]-std::sin(yaw)*p[2],z=std::sin(yaw)*p[0]+std::cos(yaw)*p[2],y=std::cos(pitch)*p[1]-std::sin(pitch)*z;r.add(x,y);}return r;}
bool overlaps(R2 a,R2 b){return a.x0<=b.x1&&a.x1>=b.x0&&a.y0<=b.y1&&a.y1>=b.y0;}
struct Stats{int valid=1,clusters=0;uint64_t dupverts=0,cut=0,query_tri=0,query_vert=0,ref_tri=0,bad=0;double fill=0,mean_diag=0;};
Stats eval(const Mesh&m,const std::vector<std::array<int,3>>&A,const Partition&p){Stats s;s.clusters=p.size();std::vector<int>owner(m.t.size(),-1);std::vector<Box>boxes;std::vector<int>vcounts;Box scene;for(auto v:m.v)scene.add(v);
 for(int i=0;i<int(p.size());i++){auto&c=p[i];if(c.empty()||c.size()>TT){s.valid=0;return s;}auto v=vertices(m,c);if(v.size()>TV){s.valid=0;return s;}Box b;for(auto x:v)b.add(m.v[x]);boxes.push_back(b);vcounts.push_back(v.size());s.dupverts+=v.size();s.mean_diag+=std::hypot(b.hi[0]-b.lo[0],std::hypot(b.hi[1]-b.lo[1],b.hi[2]-b.lo[2]));for(auto t:c){if(t>=owner.size()||owner[t]>=0){s.valid=0;return s;}owner[t]=i;}}
 for(unsigned i=0;i<owner.size();i++){if(owner[i]<0){s.valid=0;return s;}for(auto q:A[i])if(q>=0&&owner[q]!=owner[i])s.cut++;}
 s.fill=double(m.t.size())/(p.size()*TT);s.mean_diag/=p.size();
 // Same conservative world-box projection for each cluster and for each individual triangle; not actual rasterization.
 std::vector<Box>triBoxes;for(auto t:m.t){Box b;for(auto x:t)b.add(m.v[x]);triBoxes.push_back(b);}
 for(auto view:{std::array<double,2>{0,0},{.6,.4},{1.1,-.25}}){auto W=project(scene,view[0],view[1]);std::vector<R2>c,r;for(auto b:boxes)c.push_back(project(b,view[0],view[1]));for(auto b:triBoxes)r.push_back(project(b,view[0],view[1]));for(double width:{.15,.35,.7})for(int x=0;x<7;x++)for(int y=0;y<7;y++){double X=W.x0+(x+.5)/7*(W.x1-W.x0),Y=W.y0+(y+.5)/7*(W.y1-W.y0);R2 q{X-(W.x1-W.x0)*width*.5,Y-(W.y1-W.y0)*width*.5,X+(W.x1-W.x0)*width*.5,Y+(W.y1-W.y0)*width*.5};
 std::vector<bool>use(p.size());for(unsigned i=0;i<p.size();i++)if(overlaps(c[i],q)){use[i]=true;s.query_tri+=p[i].size();s.query_vert+=vcounts[i];}for(unsigned i=0;i<r.size();i++)if(overlaps(r[i],q)){s.ref_tri++;if(!use[owner[i]])s.bad++;}}}
 return s;}
int main(){std::cout<<"type,N,mode,ntri,nvert,valid,clusters,dupverts,cut,fill,mean_diag,query_tri,query_vert,ref_tri,false_reject,rounds\n";std::cout<<std::setprecision(9);
 for(int type=0;type<5;type++)for(int N:{24,48}){auto m=make(type,N);auto a=adj(m);if(a.empty())return 2;for(int mode=0;mode<8;mode++){Partition p;int rounds=0;if(mode<4)p=meshopt(m,mode);else{auto z=star(m,a,mode==4?1:mode==5?4:16,mode==7);p=std::move(z.p);rounds=z.rounds;}auto s=eval(m,a,p);std::cout<<type<<","<<N<<","<<mode<<","<<m.t.size()<<","<<m.v.size()<<","<<s.valid<<","<<s.clusters<<","<<s.dupverts<<","<<s.cut<<","<<s.fill<<","<<s.mean_diag<<","<<s.query_tri<<","<<s.query_vert<<","<<s.ref_tri<<","<<s.bad<<","<<rounds<<"\n";}}
}
