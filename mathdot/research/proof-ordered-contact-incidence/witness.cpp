#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <random>
#include <vector>
#include <set>
#include <cstdlib>
using namespace std;
using Clock=chrono::steady_clock;
struct V {float x,y,z;};
V sub(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
V add(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
V scale(V a,float s){return {a.x*s,a.y*s,a.z*s};}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
V norm(V a){if(!isfinite(a.x)||!isfinite(a.y)||!isfinite(a.z))return {};float l=sqrtf(dot(a,a));if(l==0)return {};return {a.x/l,a.y/l,a.z/l};}
struct Face{V normal;vector<int> v;};
struct Edge{int a,b;};
struct Mesh{vector<V> v;vector<Face> f;vector<Edge> e;uint64_t revision=1;};
struct CSR{vector<int> off,id;};
struct Cache{CSR f,e;uint64_t revision=0;const Mesh* owner=nullptr;bool valid=false;};
bool make_csr(const Mesh&m,Cache&c){
 c={};c.owner=&m;c.revision=m.revision;size_t n=m.v.size();if(!n||n>100000)return false;
 vector<vector<int>> fs(n),es(n);
 for(int i=0;i<(int)m.f.size();i++){
   for(int j:m.f[i].v){if(j<0||(size_t)j>=n)return false;if(fs[j].empty()||fs[j].back()!=i)fs[j].push_back(i);}
 }
 for(int i=0;i<(int)m.e.size();i++){auto a=m.e[i].a,b=m.e[i].b;if(a<0||b<0||(size_t)a>=n||(size_t)b>=n)return false;es[a].push_back(i);if(b!=a)es[b].push_back(i);}
 auto flat=[](const auto&rows,CSR&r){r.off.push_back(0);for(auto&row:rows){r.id.insert(r.id.end(),row.begin(),row.end());r.off.push_back(int(r.id.size()));}};
 flat(fs,c.f);flat(es,c.e);c.valid=true;return true;
}
struct R {int type,feature,vtx,count; bool operator==(const R&o)const{return type==o.type&&feature==o.feature&&vtx==o.vtx&&count==o.count;}};
struct Stat{uint64_t faces=0,edges=0,normal=0,vertex=0;};
bool incident(const Face&f,int v){return find(f.v.begin(),f.v.end(),v)!=f.v.end();}
constexpr double face=0.9998,edge=sqrt(1.0-0.99999998*0.99999998);
template<int Mode,bool Count=false> R query(const Mesh&m,const Cache&c,V n,int cap,Stat* s=nullptr){
 int v=0;float maxv=0;
 for(int i=0;i<(int)m.v.size();i++){if constexpr(Count)s->vertex++;float d=dot(n,m.v[i]);if(i==0||d>maxv){v=i;maxv=d;}}
 const bool cached=Mode==3&&c.valid&&c.owner==&m&&c.revision==m.revision;
 if(cached){
   for(int j=c.f.off[v];j<c.f.off[v+1];j++){int i=c.f.id[j];if constexpr(Count)s->faces++;if(dot(m.f[i].normal,n)>face)return {2,i,v,min(cap,(int)m.f[i].v.size())};}
   for(int j=c.e.off[v];j<c.e.off[v+1];j++){int i=c.e.id[j];if constexpr(Count){s->edges++;s->normal++;}auto e=m.e[i];float d=abs(dot(norm(sub(m.v[e.a],m.v[e.b])),n));if(d<edge)return{1,i,v,2};}
 }else{
   for(int i=0;i<(int)m.f.size();i++){if constexpr(Count)s->faces++;auto&f=m.f[i];
      if constexpr(Mode>=2){if(!incident(f,v))continue;if(dot(f.normal,n)>face)return{2,i,v,min(cap,(int)f.v.size())};}
      else if(dot(f.normal,n)>face&&incident(f,v))return{2,i,v,min(cap,(int)f.v.size())};
   }
   for(int i=0;i<(int)m.e.size();i++){if constexpr(Count)s->edges++;auto e=m.e[i];
      if constexpr(Mode>=1){if(e.a!=v&&e.b!=v)continue;}
      if constexpr(Count)s->normal++;
      float d=abs(dot(norm(sub(m.v[e.a],m.v[e.b])),n));if(d<edge&&(e.a==v||e.b==v))return{1,i,v,2};
   }
 }
 return{0,v,v,1};
}
Mesh gen(int N,bool prism,mt19937&rng){
 Mesh m;
 for(int i=0;i<N;i++){float a=6.2831853071795864769*i/N;m.v.push_back({cosf(a),sinf(a),prism?-0.5f:0.f});}
 if(prism){for(int i=0;i<N;i++){V p=m.v[i];p.z=.5;m.v.push_back(p);}vector<int> bot,top;for(int i=0;i<N;i++){bot.push_back(N-1-i);top.push_back(N+i);}m.f.push_back({{0,0,-1},bot});m.f.push_back({{0,0,1},top});}
 else {m.v.push_back({0,0,-1});m.v.push_back({0,0,1});}
 auto f=[&](vector<int> ids){V normal=norm(cross(sub(m.v[ids[1]],m.v[ids[0]]),sub(m.v[ids[2]],m.v[ids[0]])));m.f.push_back({normal,ids});};
 for(int i=0;i<N;i++){int j=(i+1)%N;if(prism)f({i,j,j+N,i+N});else{f({i,j,N+1});f({j,i,N});}}
 set<pair<int,int>> ee;for(auto&f:m.f)for(size_t i=0;i<f.v.size();i++){int a=f.v[i],b=f.v[(i+1)%f.v.size()];if(a>b)swap(a,b);ee.emplace(a,b);}
 for(auto e:ee)m.e.push_back({e.first,e.second});
 vector<int> perm(m.v.size());for(int i=0;i<(int)perm.size();i++)perm[i]=i;shuffle(perm.begin(),perm.end(),rng);vector<int> inv(perm.size());auto old=m.v;for(int i=0;i<(int)perm.size();i++){m.v[i]=old[perm[i]];inv[perm[i]]=i;}
 for(auto&f:m.f)for(auto&i:f.v)i=inv[i];for(auto&e:m.e){e.a=inv[e.a];e.b=inv[e.b];}
 shuffle(m.f.begin(),m.f.end(),rng);shuffle(m.e.begin(),m.e.end(),rng);return m;
}
volatile uint64_t sink=0;
template<int M> double timing(const Mesh&m,const Cache&c,const vector<V>&qs,int cap){
 auto begin=Clock::now();uint64_t sum=0;for(auto n:qs){auto r=query<M>(m,c,n,cap);sum+=r.type*3+r.feature+r.vtx+r.count;}sink=sum;return chrono::duration<double,milli>(Clock::now()-begin).count();
}
int main(){
 mt19937 rng(418102);uniform_real_distribution<float> u(-1,1);int fails=0;
 for(bool prism:{true,false})for(int N:{4,8,16,32,64,128,256,512}){
   auto m=gen(N,prism,rng);Cache c;
   double setup=0;for(int k=0;k<12;k++){auto t=Clock::now();if(!make_csr(m,c))return 2;setup+=chrono::duration<double,micro>(Clock::now()-t).count()/12;}
   vector<V> qs;for(int j=0;j<16000;j++){V d=norm({u(rng),u(rng),u(rng)});if(j%8==0)d=m.f[j%m.f.size()].normal;if(j%8==1)d=norm(add(m.f[j%m.f.size()].normal,scale(d,.00015f)));if(j%8==2){auto e=m.e[j%m.e.size()];d=norm(cross(sub(m.v[e.a],m.v[e.b]),d));}if(j%8==3)d={0,0,float(j%2?1:-1)};if(j%8==4)d={0,0,0};qs.push_back(d);}
   Stat s[4];int types[3]={};
   for(auto n:qs){auto a=query<0,true>(m,c,n,4,&s[0]);auto b=query<1,true>(m,c,n,4,&s[1]);auto d=query<2,true>(m,c,n,4,&s[2]);auto e=query<3,true>(m,c,n,4,&s[3]);if(!(a==b&&a==d&&a==e))fails++;types[a.type]++;}
   vector<double> ts[4];for(int rep=0;rep<5;rep++){for(int z=0;z<4;z++){int k=(rep+z)%4;switch(k){case 0:ts[k].push_back(timing<0>(m,c,qs,4));break;case 1:ts[k].push_back(timing<1>(m,c,qs,4));break;case 2:ts[k].push_back(timing<2>(m,c,qs,4));break;case 3:ts[k].push_back(timing<3>(m,c,qs,4));break;}}}
   for(auto&t:ts)sort(t.begin(),t.end());
   size_t bytes=4*(c.f.off.size()+c.f.id.size()+c.e.off.size()+c.e.id.size());
   printf("%s %d %zu %zu %zu %zu %.2f %d %d %d |",prism?"prism":"bipyramid",N,m.v.size(),m.f.size(),m.e.size(),bytes,setup,types[0],types[1],types[2]);
   for(int k=0;k<4;k++)printf(" %.3f/%llu/%llu/%llu",ts[k][2],(unsigned long long)s[k].faces,(unsigned long long)s[k].edges,(unsigned long long)s[k].normal);puts("");
   // Uniform unit normal, actual valid direction control: avoid mixed synthetic zero vectors.
   vector<V> uniform;for(int j=0;j<16000;j++)uniform.push_back(norm({u(rng),u(rng),u(rng)}));
   for(auto n:uniform)if(!(query<0>(m,c,n,16)==query<1>(m,c,n,16)&&query<0>(m,c,n,16)==query<3>(m,c,n,16)))fails++;
   vector<double> us[3];for(int rep=0;rep<3;rep++){for(int j=0;j<3;j++){int k=(rep+j)%3;if(k==0)us[k].push_back(timing<0>(m,c,uniform,16));else if(k==1)us[k].push_back(timing<1>(m,c,uniform,16));else us[k].push_back(timing<3>(m,c,uniform,16));}}
   for(auto&t:us)sort(t.begin(),t.end());printf("  uniform %.3f %.3f %.3f\\n",us[0][1],us[1][1],us[2][1]);
   // Mutated/reordered data invalidates cache; Mode3 refuses stale and falls to direct mode2.
   reverse(m.f.begin(),m.f.end());m.revision++;for(int j=0;j<16;j++)if(!(query<0>(m,c,qs[j],4)==query<3>(m,c,qs[j],4)))fails++;
 }
 // Degenerate but index-valid duplicate face entries and self-edge preserve order; malformed index refuses cache.
 auto m=gen(4,true,rng);m.f.back().v.push_back(m.f.back().v[0]);m.e.insert(m.e.begin(),{0,0});Cache c;if(!make_csr(m,c))fails++;for(int j=0;j<1000;j++){auto d=norm({u(rng),u(rng),u(rng)});if(!(query<0>(m,c,d,4)==query<3>(m,c,d,4)))fails++;}
 // Source result-only nonfinite controls; normalization warnings/fenv not represented.
 auto badnorm=norm({1,0,0});
 for(V d:vector<V>{{NAN,0,1},{INFINITY,1,0},badnorm})if(!(query<0>(m,c,d,4)==query<1>(m,c,d,4)))fails++;
 auto nonfinite=m;nonfinite.v[0].x=INFINITY;if(!(query<0>(nonfinite,c,badnorm,4)==query<1>(nonfinite,c,badnorm,4)))fails++;
 // Directed boundary controls at near-equality thresholds, varied output capacity, exact vertex ties.
 auto threshold=gen(8,true,rng);Cache tc;if(!make_csr(threshold,tc))fails++;
 for(int j=0;j<2000;j++){
   auto f=threshold.f[j%threshold.f.size()].normal;
   V tangent=norm(cross(f,V{u(rng),u(rng),u(rng)}));
   float k=float(face)+(j%5-2)*1e-7f;
   V d=add(scale(f,k),scale(tangent,sqrtf(max(0.f,1-k*k))));
   if(j%2){auto e=threshold.e[j%threshold.e.size()];V along=norm(sub(threshold.v[e.a],threshold.v[e.b]));V orth=norm(cross(along,V{u(rng),u(rng),u(rng)}));float a=float(edge)+(j%7-3)*1e-8f;d=add(scale(along,a),scale(orth,sqrtf(1-a*a)));}
   int cap=2+j%15;auto a=query<0>(threshold,tc,d,cap);if(!(a==query<1>(threshold,tc,d,cap)&&a==query<3>(threshold,tc,d,cap)))fails++;
 }
 auto malformed=m;malformed.e.push_back({0,99999});if(make_csr(malformed,c)||c.valid)fails++;
 auto empty=m;empty.v.clear();if(make_csr(empty,c)||c.valid)fails++;
 printf("failures=%d (256000 mixed + 256000 uniform queries, 256 stale checks, 1000 degenerate checks, 4 nonfinite result-only controls, 2000 directed near-threshold controls, 2 invalid controls)\n",fails);return fails?1:0;
}
