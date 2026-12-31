#include <array>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cmath>
#include <iostream>
#include <numeric>
#include <limits>
struct P{int x,y;};
using Tri=std::array<int,3>;
constexpr int D=16,S=65535;
int64_t area(P a,P b,P c){return int64_t(b.x-a.x)*(c.y-a.y)-int64_t(b.y-a.y)*(c.x-a.x);}
int64_t err(P a,P b){int64_t x=int64_t(a.x)*D-b.x,y=int64_t(a.y)*D-b.y;return x*x+y*y;}
bool valid_triangle(const std::vector<P>&p,const std::vector<P>&q,const Tri&t){int64_t a=area(p[t[0]],p[t[1]],p[t[2]]),b=area(q[t[0]],q[t[1]],q[t[2]])*D*D;if(!(a!=0&&b!=0&&((a>0)==(b>0))&&std::abs(b)*4>=std::abs(a)&&std::abs(b)<=std::abs(a)*4))return false;for(int i=0;i<3;i++){P x=p[t[i]],y=p[t[(i+1)%3]],u=q[t[i]],v=q[t[(i+1)%3]];int64_t dx=x.x-y.x,dy=x.y-y.y,ex=u.x-v.x,ey=u.y-v.y;int64_t pa=dx*dx+dy*dy,pb=(ex*ex+ey*ey)*D*D;if(pb*4<pa||pb>4*pa)return false;}return true;}
bool valid(const std::vector<P>&p,const std::vector<P>&q,const std::vector<Tri>&ts){for(auto&t:ts)if(!valid_triangle(p,q,t))return false;return true;}
int64_t score(const std::vector<P>&p,const std::vector<P>&q){int64_t s=0;for(size_t i=0;i<p.size();i++)s+=err(q[i],p[i]);return s;}
struct Sol{bool complete=true,found=false;int64_t best=INT64_MAX;uint64_t nodes=0;std::vector<P> q;};
struct Search{const std::vector<P>&p;const std::vector<Tri>&ts;std::vector<std::vector<P>> options;std::vector<int> order;std::vector<int64_t> tail;std::vector<P> q;std::vector<bool> assigned;Sol result;uint64_t budget;
 Search(const std::vector<P>&p_,const std::vector<Tri>&t,uint64_t b):p(p_),ts(t),budget(b){int n=p.size();options.resize(n);q.resize(n);assigned.resize(n,false);order.resize(n);tail.resize(n+1);std::iota(order.begin(),order.end(),0);std::vector<int> deg(n);for(auto&t:ts)for(int i:t)deg[i]++;std::stable_sort(order.begin(),order.end(),[&](int a,int b){return deg[a]>deg[b];});
 for(int i=0;i<n;i++){P f{p[i].x/D,p[i].y/D};int64_t maxe=err(f,p[i]);for(int x:{p[i].x/D,(p[i].x+D-1)/D})for(int y:{p[i].y/D,(p[i].y+D-1)/D}){P a{x,y};if(err(a,p[i])>maxe)continue;bool duplicate=false;for(P b:options[i])if(a.x==b.x&&a.y==b.y)duplicate=true;if(!duplicate)options[i].push_back(a);}std::stable_sort(options[i].begin(),options[i].end(),[&](P a,P b){return err(a,p[i])<err(b,p[i]);});}
 for(int k=n-1;k>=0;k--)tail[k]=tail[k+1]+err(options[order[k]][0],p[order[k]]);
 }
 void visit(int k,int64_t s){if(result.nodes>=budget){result.complete=false;return;}result.nodes++;if(s+tail[k]>=result.best)return;if(k==int(order.size())){result.found=true;result.best=s;result.q=q;return;}int i=order[k];for(P a:options[i]){q[i]=a;assigned[i]=true;bool ok=true;for(auto&t:ts)if(assigned[t[0]]&&assigned[t[1]]&&assigned[t[2]]&&!valid_triangle(p,q,t)){ok=false;break;}if(ok)visit(k+1,s+err(a,p[i]));assigned[i]=false;if(!result.complete)return;}}
 Sol run(){visit(0,0);return result;}
};
uint32_t state=0x41978acb;int rng(int a,int b){state^=state<<13;state^=state>>17;state^=state<<5;return a+int(state%uint32_t(b-a+1));}
void printp(const std::vector<P>&v){std::cout<<"[";for(size_t i=0;i<v.size();i++){if(i)std::cout<<",";std::cout<<"["<<v[i].x<<","<<v[i].y<<"]";}std::cout<<"]";}
int main(){std::cout<<"{\"rows\":[";bool first=true;int oracle_bad=0,code_bad=0;uint64_t nodes=0;
for(int family=0;family<5;family++)for(int k=0;k<240;k++){int n=6+rng(0,2),bx=rng(100,60000)*D,by=rng(100,60000)*D;std::vector<P> p;std::vector<Tri> ts;for(int i=0;i<n;i++){int x=0,y=0;if(family==0){x=(i%3)*D*8+rng(0,15);y=(i/3)*D*8+rng(0,15);}if(family==1){x=i*D*2+rng(0,15);y=(i%2)*rng(1,D/2)+rng(-3,3);}if(family==2){x=rng(0,D*2);y=rng(0,D*2);}if(family==3){x=i*D+rng(-4,4);y=(i%2)*D+rng(-6,6);}if(family==4){x=i*D*4+rng(-4,4);y=(i%2)*D*4+rng(-6,6);}p.push_back({bx+x,by+y});}
for(int i=0;i<n-2;i++){Tri t{i,i+1,i+2};if(area(p[i],p[i+1],p[i+2])!=0)ts.push_back(t);}if(ts.empty())continue;
std::vector<P> floor,nearest;for(P v:p){floor.push_back({v.x/D,v.y/D});nearest.push_back({(v.x+D/2)/D,(v.y+D/2)/D});}
Search solver(p,ts,100000);Sol s=solver.run();nodes+=s.nodes;if(s.found&&(!valid(p,s.q,ts)||score(p,s.q)!=s.best))code_bad++;
// Independent exhaustive reference on first 12 of each family, with no partial triangle pruning.
if(k<12){int64_t best=INT64_MAX;std::vector<P> q(n);uint64_t total=1;for(int i=0;i<n;i++)total*=solver.options[i].size();for(uint64_t m=0;m<total;m++){uint64_t a=m;for(int i=0;i<n;i++){auto&z=solver.options[i];q[i]=z[a%z.size()];a/=z.size();}if(valid(p,q,ts))best=std::min(best,score(p,q));}if(!s.complete||best!=s.best)oracle_bad++;}
if(!first)std::cout<<",";first=false;std::cout<<"{\"family\":"<<family<<",\"source\":";printp(p);std::cout<<",\"triangles\":[";for(size_t i=0;i<ts.size();i++){if(i)std::cout<<",";auto t=ts[i];std::cout<<"["<<t[0]<<","<<t[1]<<","<<t[2]<<"]";}std::cout<<"],\"floor\":";printp(floor);std::cout<<",\"nearest\":";printp(nearest);std::cout<<",\"chosen\":";printp(s.q);std::cout<<",\"floor_valid\":"<<(valid(p,floor,ts)?"true":"false")<<",\"nearest_valid\":"<<(valid(p,nearest,ts)?"true":"false")<<",\"found\":"<<(s.found?"true":"false")<<",\"complete\":"<<(s.complete?"true":"false")<<",\"floor_error\":"<<score(p,floor)<<",\"nearest_error\":"<<score(p,nearest)<<",\"chosen_error\":"<<(s.found?s.best:-1)<<",\"nodes\":"<<s.nodes<<"}";
}std::cout<<"],\"oracle_bad\":"<<oracle_bad<<",\"code_bad\":"<<code_bad<<",\"nodes\":"<<nodes<<"}\n";return oracle_bad||code_bad;}

