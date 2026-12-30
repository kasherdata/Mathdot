// Standalone source-order arithmetic model: exact ordered packed influence caching.
// CPU research only; no shader compiler or hardware parity assertion.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <map>
#include <numeric>
#include <vector>
using F3=std::array<float,3>;using F4=std::array<float,4>;using M=std::array<float,12>;
struct Key{std::array<uint16_t,8>b{},w{};bool operator<(const Key&o)const{if(b!=o.b)return b<o.b;return w<o.w;}};
F3 add(F3 a,F3 b){return{a[0]+b[0],a[1]+b[1],a[2]+b[2]};}
F3 sub(F3 a,F3 b){return{a[0]-b[0],a[1]-b[1],a[2]-b[2]};}
F3 mul(F3 a,float x){return{a[0]*x,a[1]*x,a[2]*x};}
float dot(F3 a,F3 b){return (a[0]*b[0]+a[1]*b[1])+a[2]*b[2];}
float dot4(F4 a,F4 b){return ((a[0]*b[0]+a[1]*b[1])+a[2]*b[2])+a[3]*b[3];}
F3 cross(F3 a,F3 b){return{a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
float len(F3 a){return std::sqrt(dot(a,a));}
F3 norm(F3 a){float l=len(a);return l>0?mul(a,1.f/l):F3{0,0,0};}
F4 neg(F4 q){for(float&x:q)x=-x;return q;}
F3 col(M m,int j){return{m[j],m[4+j],m[8+j]};}
F3 row(M m,int j){return{m[j*4],m[j*4+1],m[j*4+2]};}
struct Decomp{F4 q,dplus,dminus;std::array<float,9>s;};
F4 dual(F4 q,F3 t){F3 v{q[0],q[1],q[2]},a=add(mul(t,q[3]),cross(t,v));return{.5f*a[0],.5f*a[1],.5f*a[2],-.5f*dot(t,v)};}
Decomp decompose(M m,bool predual=true){F3 b0=col(m,0),b1=col(m,1),b2=col(m,2);float l0=len(b0);F3 x=l0>1e-12f?mul(b0,1.f/l0):F3{1,0,0};
 F3 y=sub(b1,mul(x,dot(x,b1)));float l1=len(y);y=l1>1e-12f?mul(y,1.f/l1):norm(std::abs(x[0])<.9f?cross(x,{1,0,0}):cross(x,{0,1,0}));F3 z=cross(x,y);
 F4 q;float t=x[0]+y[1]+z[2];
 if(t>0)q={y[2]-z[1],z[0]-x[2],x[1]-y[0],1+t};
 else if(x[0]>y[1]&&x[0]>z[2])q={1+x[0]-y[1]-z[2],x[1]+y[0],x[2]+z[0],y[2]-z[1]};
 else if(y[1]>z[2])q={x[1]+y[0],1+y[1]-x[0]-z[2],y[2]+z[1],z[0]-x[2]};
 else q={x[2]+z[0],y[2]+z[1],1+z[2]-x[0]-y[1],x[1]-y[0]};
 float ql=std::sqrt(dot4(q,q));for(float&u:q)u/=ql;
 F3 t3{m[3],m[7],m[11]};Decomp d{q,predual?dual(q,t3):F4{},predual?dual(neg(q),t3):F4{}, {}};
 std::array<F3,3>R{x,y,z},B{b0,b1,b2};for(int i=0;i<3;i++)for(int j=0;j<3;j++)d.s[i*3+j]=dot(R[i],B[j]);return d;}
M linear(const std::vector<M>&B,const Key&k,int K){M m{};for(int i=0;i<K;i++){float w=float(k.w[i])/65535.f;const M&b=B[k.b[i]];for(int j=0;j<12;j++){float v=b[j]*w;m[j]=i==0?v:m[j]+v;}}return m;}
M volume(const std::vector<M>&B,const Key&k,int K,const std::vector<Decomp>*cache){F4 qsum{},dsum{};std::array<float,9>S{};for(int i=0;i<K;i++){float w=float(k.w[i])/65535.f;if(w<=0)continue;Decomp d=cache?(*cache)[k.b[i]]:decompose(B[k.b[i]],false);bool minus=dot4(d.q,qsum)<0;F4 q=minus?neg(d.q):d.q,D=cache?(minus?d.dminus:d.dplus):dual(q,{B[k.b[i]][3],B[k.b[i]][7],B[k.b[i]][11]});for(int j=0;j<4;j++){qsum[j]+=q[j]*w;dsum[j]+=D[j]*w;}for(int j=0;j<9;j++)S[j]+=d.s[j]*w;}
 float l=std::sqrt(dot4(qsum,qsum));if(l<1e-8f)return {};for(int j=0;j<4;j++){qsum[j]/=l;dsum[j]/=l;}
 float x=qsum[0],y=qsum[1],z=qsum[2],w=qsum[3];F3 qv{x,y,z},dv{dsum[0],dsum[1],dsum[2]};F3 t=mul(add(sub(mul(dv,w),mul(qv,dsum[3])),cross(qv,dv)),2);
 std::array<F3,3> R{{{1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)},{2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)},{2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)}}};
 M m{};for(int i=0;i<3;i++){for(int j=0;j<3;j++)m[i*4+j]=dot(R[i],{S[j],S[3+j],S[6+j]});m[i*4+3]=t[i];}return m;}
struct Vertex{F3 pos,n,t,morph;float sign;};
uint32_t bits(float x){uint32_t y;std::memcpy(&y,&x,4);return y;}
uint32_t pack(F3 v,bool tangent,float sign){float d=std::abs(v[0])+std::abs(v[1])+std::abs(v[2]);if(!(d>0&&std::isfinite(d)))return 0;for(float&x:v)x/=d;float u=v[0],w=v[1];if(v[2]<0){u=(1-std::abs(v[1]))*(v[0]>=0?1.f:-1.f);w=(1-std::abs(v[0]))*(v[1]>=0?1.f:-1.f);}u=u*.5f+.5f;w=w*.5f+.5f;if(tangent){w=w*.5f+.5f;if(sign<0)w=1-w;if(u==0&&w==1)u=1;}return uint32_t(std::clamp(int(u*65535),0,65535))|(uint32_t(std::clamp(int(w*65535),0,65535))<<16);}
std::array<uint32_t,5> apply(M m,Vertex v,float morph){F3 p=add(v.pos,mul(v.morph,morph));F3 a=row(m,0),b=row(m,1),c=row(m,2);
 F3 P{dot(a,p)+m[3],dot(b,p)+m[7],dot(c,p)+m[11]};F3 ca=cross(b,c),cb=cross(c,a),cc=cross(a,b);F3 n{dot(ca,v.n),dot(cb,v.n),dot(cc,v.n)};if(dot(a,ca)<0)n=mul(n,-1);float l=len(n);n=l>1e-15f?mul(n,1.f/l):norm({dot(a,v.n),dot(b,v.n),dot(c,v.n)});
 F3 t=norm({dot(a,v.t),dot(b,v.t),dot(c,v.t)});
 return{bits(P[0]),bits(P[1]),bits(P[2]),pack(n,false,1),pack(t,true,v.sign)};}
uint32_t state=0x28471595;uint32_t rng(){state=1664525u*state+1013904223u;return state;}
float u(){return float(rng()>>8)/16777216.f;}
std::vector<M> bones(int pose){std::vector<M>B(128);for(int i=0;i<128;i++){float angle=(i*.061f+pose*.17f),c=std::cos(angle),s=std::sin(angle),sx=.9f+.5f*u(),sy=.7f+.6f*u(),sz=.8f+.5f*u();if(i%17==0)sx=-sx;B[i]={c*sx,-s*sy+.03f,0,4*u()-2,s*sx,c*sy,0,4*u()-2,.02f,0,sz,4*u()-2};}return B;}
Key makekey(int coh,int i,int K,const std::vector<Key>&past){Key k{};if(coh==0||(coh==4&&i%3==0)){k.b[0]=(i/31)%128;k.w[0]=65535;return k;}
 if(coh==1){int q=(i/11)%64;for(int j=0;j<K;j++)k.b[j]=(q/4+j)%128;int a=300+((q*83)%10000);for(int j=0;j<K;j++)k.w[j]=uint16_t(j==K-1?65535-(K-1)*a:a);return k;}
 if(coh==3&&i%4>0)return past.back();
 int rem=65535,first=(i/20)%120;for(int j=0;j<K;j++){k.b[j]=coh==5?uint16_t(rng()%128):uint16_t((first+j)%128);int w=j==K-1?rem:int(u()*rem*.7f);k.w[j]=uint16_t(w);rem-=w;}return k;}
volatile uint64_t sink=0;
int main(){constexpr int N=24000;std::cout<<"slots,cohort,N,U,rigid,whole_guard,palette_bytes,blend_saved,nonzero,volume_nonzero_per_bone,linear_mismatch,volume_tuple_mismatch,volume_bone_mismatch,rigid_raw_mismatch,linear_direct_ms,linear_tuple_ms,volume_direct_ms,volume_bone_ms,volume_tuple_ms\n";std::cout<<std::setprecision(9);
 for(int K:{4,8})for(int coh=0;coh<6;coh++){std::vector<Key>keys;std::map<Key,unsigned>map;std::vector<Key>uniq;std::vector<unsigned>id;std::vector<Vertex>v;int rigid=0,nonzero=0;
 for(int i=0;i<N;i++){Key k=makekey(coh,i,K,keys);keys.push_back(k);auto p=map.emplace(k,map.size());if(p.second)uniq.push_back(k);id.push_back(p.first->second);int n=0;for(int j=0;j<K;j++)n+=k.w[j]!=0;nonzero+=n;rigid+=(n==1&&k.w[0]==65535);
 F3 nrm=norm({u()-.5f,u()-.5f,1}),t=norm(cross({0,1,0},nrm));v.push_back({{u()*2-1,u()*2-1,u()*2-1},nrm,t,{.02f*u(),.02f*u(),.02f*u()},i%2?1.f:-1.f});}
 int lm=0,vm=0,bm=0,rm=0;double ld=0,lt=0,vd=0,vb=0,vt=0;
 for(int pose=0;pose<4;pose++){auto B=bones(pose);std::vector<Decomp>D;for(auto b:B)D.push_back(decompose(b));std::vector<M>L,V;for(auto k:uniq){L.push_back(linear(B,k,K));V.push_back(volume(B,k,K,&D));}
 for(int i=0;i<N;i++){auto ml=linear(B,keys[i],K),mv=volume(B,keys[i],K,nullptr),mb=volume(B,keys[i],K,&D);float morph=.3f*pose;lm+=apply(ml,v[i],morph)!=apply(L[id[i]],v[i],morph);vm+=apply(mv,v[i],morph)!=apply(V[id[i]],v[i],morph);bm+=apply(mv,v[i],morph)!=apply(mb,v[i],morph);if(keys[i].w[0]==65535)rm+=apply(ml,v[i],morph)!=apply(B[keys[i].b[0]],v[i],morph);}
 // CPU timer includes palette builds per pose, but no GPU dispatch/barrier or memory hierarchy claim.
 for(int run=0;run<3;run++){auto time=[&](int mode){auto start=std::chrono::steady_clock::now();std::vector<Decomp>C;std::vector<M>T;if(mode==1){for(auto k:uniq)T.push_back(linear(B,k,K));}if(mode==3||mode==4){for(auto b:B)C.push_back(decompose(b));if(mode==4)for(auto k:uniq)T.push_back(volume(B,k,K,&C));}
 uint64_t acc=0;for(int i=0;i<N;i++){M m=mode==0?linear(B,keys[i],K):mode==1?T[id[i]]:mode==2?volume(B,keys[i],K,nullptr):mode==3?volume(B,keys[i],K,&C):T[id[i]];auto p=apply(m,v[i],.3f*pose);acc+=p[0];acc+=p[3];}sink+=acc;return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();};
 ld+=time(0);lt+=time(1);vd+=time(2);vb+=time(3);vt+=time(4);}
 }
 std::cout<<K<<","<<coh<<","<<N<<","<<uniq.size()<<","<<rigid<<","<<(uniq.size()*48<=32768&&double(uniq.size())/N<=.25)<<","<<uniq.size()*48<<","<<1-double(uniq.size())/N<<","<<nonzero<<","<<128<<","<<lm<<","<<vm<<","<<bm<<","<<rm<<","<<ld/12<<","<<lt/12<<","<<vd/12<<","<<vb/12<<","<<vt/12<<"\n";
 }}
