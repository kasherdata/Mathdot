// Original fixed synthetic image tile gather, CPU only.
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <vector>
#include <array>
#include <stdexcept>
using Clock=std::chrono::steady_clock; using V=std::vector<uint32_t>;
constexpr int N=1024,T=16,G=N/T,K=G*G,P=N*N,L=3;
uint32_t rnd(uint32_t& s){s=1664525u*s+1013904223u;return s;}
int morton(int x,int y){int z=0;for(int i=0;i<6;i++)z|=((x>>i)&1)<<(2*i)|((y>>i)&1)<<(2*i+1);return z;}
struct Tile {int src,sk,dk;};
using Mapping=std::vector<Tile>;
Mapping map(int f,int seed){Mapping m(K);uint32_t r=uint32_t(seed);for(int j=0;j<K;j++){int x=j%G,y=j/G,sx=x,sy=y,l=0;switch(f){case 1:sx=(x+seed)%G;sy=(y+3+seed)%G;break;case 2:sx=(3*x+7*y+seed)%G;sy=(5*y+2*x+seed)%G;l=(x+y+seed)%L;break;case 3:{uint32_t q=rnd(r);sx=(q>>8)%G;sy=(q>>16)%G;l=(q>>24)%L;break;}case 4:sx=(x%8+seed)%G;sy=(y%8+seed)%G;l=(x+y)%L;break;}m[j]={l*P+sy*T*N+sx*T,l*K+morton(sx,sy),morton(x,y)};}return m;}
std::vector<int> order(const Mapping& m,int kind){std::vector<int> o(K);std::iota(o.begin(),o.end(),0);auto src=[&](int a,int b){return m[a].sk==m[b].sk?m[a].dk<m[b].dk:m[a].sk<m[b].sk;};if(kind==0)return o;if(kind==2){std::sort(o.begin(),o.end(),src);return o;}std::sort(o.begin(),o.end(),[&](int a,int b){return m[a].dk<m[b].dk;});if(kind==3||kind==4){int n=kind==3?64:256;for(int i=0;i<K;i+=n)std::sort(o.begin()+i,o.begin()+i+n,src);}return o;}
void render(const V& in,V& out,const Mapping& m,const std::vector<int>& o){for(int j:o){int s=m[j].src,d=(j/G)*T*N+(j%G)*T;for(int y=0;y<T;y++)for(int x=0;x<T;x++){int c=s+y*N+x;uint32_t q=4*in[c]+in[c-(x>0)]+in[c+(x<T-1)]+in[c-(y>0?N:0)]+in[c+(y<T-1?N:0)];out[d+y*N+x]=q>>3;}}}
double ms(Clock::time_point a,Clock::time_point b){return std::chrono::duration<double,std::milli>(b-a).count();}
double median(std::vector<double> v){std::sort(v.begin(),v.end());return v[v.size()/2];}
int main(){std::cout<<"family,seed,kind,setup_ms,warm_render_ms,total_ms,hash\n";volatile uint64_t sink=0;for(int seed:{17,48,79,110}){V input(3*P);uint32_t s=uint32_t(seed);for(auto& v:input)v=rnd(s)>>16;for(int f=0;f<5;f++){auto m=map(f,seed);V ref(P),out(P);render(input,ref,m,order(m,0));uint64_t hash=0;for(uint32_t v:ref)hash=hash*1099511628211ull+v;std::array<std::vector<double>,5> st,rt,tot;for(int repeat=0;repeat<7;repeat++){for(int k=0;k<5;k++){int kind=(k+repeat+seed+f)%5;auto a=Clock::now();auto ord=order(m,kind);auto b=Clock::now();render(input,out,m,ord);auto warm=Clock::now();render(input,out,m,ord);auto end=Clock::now();if(out!=ref)throw std::runtime_error("output mismatch");if(repeat>1){st[kind].push_back(ms(a,b));rt[kind].push_back(ms(warm,end));tot[kind].push_back(ms(a,b)+ms(warm,end));}sink+=out[(seed+repeat)%P];}}
for(int k=0;k<5;k++)std::cout<<f<<","<<seed<<","<<k<<","<<median(st[k])<<","<<median(rt[k])<<","<<median(tot[k])<<","<<hash<<"\n";}}return sink==0;}
