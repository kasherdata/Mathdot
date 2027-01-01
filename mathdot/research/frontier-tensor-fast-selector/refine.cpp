// Original fixed synthetic CPU workload and cheap locality selector.
// No actual renderer or GPU hardware prediction.
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <vector>
#include <array>
#include <stdexcept>
using Clock=std::chrono::steady_clock;using V=std::vector<uint32_t>;
constexpr int N=1024,T=16,G=N/T,K=G*G,P=N*N,L=3;
uint32_t rnd(uint32_t& s){s=1664525u*s+1013904223u;return s;}
int morton(int x,int y){int z=0;for(int i=0;i<6;i++)z|=((x>>i)&1)<<(2*i)|((y>>i)&1)<<(2*i+1);return z;}
struct Tile{int src,sk,dk,x,y,l;};using Mapping=std::vector<Tile>;
Mapping map(int f,int seed){Mapping m(K);uint32_t r=uint32_t(seed);for(int j=0;j<K;j++){int x=j%G,y=j/G,sx=x,sy=y,l=0;uint32_t q=rnd(r);switch(f){case 1:sx=(x+seed)%G;sy=(y+3+seed)%G;break;case 2:sx=(3*x+7*y+seed)%G;sy=(5*y+2*x+seed)%G;l=(x+y+seed)%L;break;case 3:sx=(q>>8)%G;sy=(q>>16)%G;l=(q>>24)%L;break;case 4:sx=(x%8+seed)%G;sy=(y%8+seed)%G;l=(x+y)%L;break;
// previously unseen mixed/adversarial families
case 5:if(x>=(seed%16+24)){sx=(q>>8)%G;sy=(q>>16)%G;l=(q>>24)%L;}break;
case 6:sx=(x+((q>>8)%7)+G-3)%G;sy=(y+((q>>17)%7)+G-3)%G;l=(q>>24)%L;break;
case 7:sx=(x%32+seed)%G;sy=(y%32+seed)%G;l=(x+y)%L;break;
// new heldout stress: transpose and layer-interleaved coherent blocks
case 8:sx=(y+seed)%G;sy=(x+seed)%G;break;
case 9:sx=(x+seed)%G;sy=(y+seed)%G;l=((x/4)+(y/4))%L;break;
}m[j]={l*P+sy*T*N+sx*T,l*K+morton(sx,sy),morton(x,y),sx,sy,l};}return m;}
std::vector<int> order(const Mapping& m,int kind){std::vector<int> o(K);std::iota(o.begin(),o.end(),0);auto src=[&](int a,int b){return m[a].sk==m[b].sk?m[a].dk<m[b].dk:m[a].sk<m[b].sk;};if(kind==0)return o;if(kind==2){std::sort(o.begin(),o.end(),src);return o;}std::sort(o.begin(),o.end(),[&](int a,int b){return m[a].dk<m[b].dk;});if(kind==3||kind==4){int n=kind==3?64:256;for(int i=0;i<K;i+=n)std::sort(o.begin()+i,o.begin()+i+n,src);}return o;}
void render(const V& in,V& out,const Mapping& m,const std::vector<int>& o){for(int j:o){int s=m[j].src,d=(j/G)*T*N+(j%G)*T;for(int y=0;y<T;y++)for(int x=0;x<T;x++){int c=s+y*N+x;uint32_t q=4*in[c]+in[c-(x>0)]+in[c+(x<T-1)]+in[c-(y>0?N:0)]+in[c+(y<T-1?N:0)];out[d+y*N+x]=q>>3;}}}
struct Features{int unique,near,total,coordUnique,near8;};
Features detect(const Mapping& m){std::array<uint64_t,(L*K+63)/64> bits{};std::array<uint64_t,K/64> coords{};int unique=0,near=0,total=0,coordUnique=0,near8=0;for(int j=0;j<K;j++){const auto& a=m[j];int id=a.l*K+a.y*G+a.x;auto mask=uint64_t(1)<<(id%64);if(!(bits[id/64]&mask)){bits[id/64]|=mask;unique++;}int xy=a.y*G+a.x;auto cm=uint64_t(1)<<(xy%64);if(!(coords[xy/64]&cm)){coords[xy/64]|=cm;coordUnique++;}}
// inspect 256 dispersed sites and their right/down neighbor, cheap bounded probe
for(int q=0;q<256;q++){int j=(q*157+13)%K;const auto& a=m[j];for(int d:{1,G}){if((d==1&&j%G==G-1)||(d==G&&j>=K-G))continue;const auto& b=m[j+d];int delta=std::abs(a.x-b.x)+std::abs(a.y-b.y);near+=(a.l==b.l&&delta<=3);near8+=delta<=8;total++;}}
return {unique,near,total,coordUnique,near8};}
int choose(Features f,bool v2=false){ // Explicit provisional geometry rule, no family label or timing oracle.
  // Small working-set reuse already helps. Coherent output traversal avoids the sorting overhead.
  return f.unique>=K/4 && f.near*4 < f.total && !(v2&&f.coordUnique>=K/2&&f.near8*4>=3*f.total) ? 2 : 0;
}
double ms(Clock::time_point a,Clock::time_point b){return std::chrono::duration<double,std::milli>(b-a).count();}
double median(std::vector<double> v){std::sort(v.begin(),v.end());return v[v.size()/2];}
int main(){std::cout<<"split,family,seed,method,selected,selected_v2,unique,near,total,coord_unique,near8,detect_ms,setup_ms,render_ms,total_ms,hash\n";volatile uint64_t sink=0;
for(int split=1;split<2;split++)for(int seed: {17,48,79,110}){int u=seed+split*4379;V input(3*P);uint32_t s=uint32_t(u);for(auto& v:input)v=rnd(s)>>16;for(int f=0;f<10;f++){auto m=map(f,u);V ref(P),out(P);render(input,ref,m,order(m,0));uint64_t hash=0;for(uint32_t v:ref)hash=hash*1099511628211ull+v;auto feat=detect(m);int selected=choose(feat),sel2=choose(feat,true);std::array<std::vector<double>,5> det,st,rt,tt;for(int repeat=0;repeat<7;repeat++){for(int k=0;k<5;k++){int method=(k+repeat+u+f)%5;auto a=Clock::now();int kind=method>=3?choose(detect(m),method==4):method;auto d=Clock::now();auto ord=order(m,kind);auto b=Clock::now();render(input,out,m,ord);auto warm=Clock::now();render(input,out,m,ord);auto end=Clock::now();if(out!=ref)throw std::runtime_error("mismatch");if(repeat>1){det[method].push_back(ms(a,d));st[method].push_back(ms(d,b));rt[method].push_back(ms(warm,end));tt[method].push_back(ms(a,b)+ms(warm,end));}sink+=out[(u+repeat)%P];}}for(int k=0;k<5;k++)std::cout<<split<<","<<f<<","<<u<<","<<k<<","<<selected<<","<<sel2<<","<<feat.unique<<","<<feat.near<<","<<feat.total<<","<<feat.coordUnique<<","<<feat.near8<<","<<median(det[k])<<","<<median(st[k])<<","<<median(rt[k])<<","<<median(tt[k])<<","<<hash<<"\n";}}
return sink==0;}
