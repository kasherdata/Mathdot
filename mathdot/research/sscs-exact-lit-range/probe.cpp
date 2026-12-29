#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <iostream>
#include <random>
#include <vector>
#include <limits>
#include <cassert>
using std::clamp;using std::min;using std::max;
float delta(float start,float depth,float scale){return std::abs(start-depth*scale);}
float signed_delta(float start,float depth,float scale){return start-depth*scale;}
struct Range{float lo=0,hi=0;bool finite=true;};
struct Result{float value;int prefix=0,suffix=0;std::vector<bool> processed;int count=0;bool hardzero=false; bool global_lit=false,chunk_lit=false;};
bool lit_bound(Range u,float start,float scale){
 if(!u.finite||!std::isfinite(start)||!std::isfinite(scale))return false;
 float a=signed_delta(start,u.lo,scale),b=signed_delta(start,u.hi,scale);
 return ((a>=0&&b>=0)||(a<=0&&b<=0))&&min(std::abs(a),std::abs(b))>=1.0f;
}
Result scan(const std::vector<float>&D,int lane,int RC,float start,float scale,int B,const std::vector<Range>&ranges,bool skip,bool hard_early,bool groupfinite){
 int S=(RC-1)*64-1,j=lane+1;
 float hard=1;std::array<float,4>shadow{1,1,1,1};
 Result r;
 for(int i=0;i<4;i++)hard=min(hard,delta(start,D[j+i],scale));
 r.hardzero=hard<=0.5f&&groupfinite&&std::isfinite(start)&&std::isfinite(scale);
 if(hard_early&&r.hardzero){r.value=0;return r;}
 auto step=[&](int i){shadow[i&3]=min(shadow[i&3],delta(start,D[j+i],scale));r.count++;};
 int i=4,end=S-8;
 if(!skip){while(i<end)step(i++);}
 else{
  for(;i<end&&((j+i)%B);i++){step(i);r.prefix++;}
  for(;i+B<=end;i+=B){
   auto u=ranges[(j+i)/B];float threshold=max(max(shadow[0],shadow[1]),max(shadow[2],shadow[3]));
   bool ok=u.finite&&std::isfinite(start)&&std::isfinite(scale)&&std::isfinite(shadow[0])&&std::isfinite(shadow[1])&&std::isfinite(shadow[2])&&std::isfinite(shadow[3]);
   bool omit=false;
   if(ok){
    float a=signed_delta(start,u.lo,scale),b=signed_delta(start,u.hi,scale);
    if((a>=0&&b>=0)||(a<=0&&b<=0))omit=min(std::abs(a),std::abs(b))>=threshold;
   }
   r.processed.push_back(!omit);
   if(!omit)for(int k=i;k<i+B;k++)step(k);
  }
  for(;i<end;i++){step(i);r.suffix++;}
 }
 for(i=S-8;i<S;i++){
  float fade=float(i+1-(S-8))/float(8+1)*.75f;
  shadow[i&3]=min(shadow[i&3],delta(start,D[j+i],scale)+fade);
 }
 for(auto &x:shadow)x=clamp(x*2-1,0.f,1.f);
 hard=clamp(hard*2-1,0.f,1.f);
 r.value=min(hard,shadow[0]*.25f+shadow[1]*.25f+shadow[2]*.25f+shadow[3]*.25f);return r;
}
std::vector<Range> ranges(const std::vector<float>&D,int B){
 std::vector<Range>x(D.size()/B);
 for(int i=0;i<int(D.size());i+=B){auto &v=x[i/B];v.lo=v.hi=D[i];for(int j=i;j<i+B;j++){v.finite&=std::isfinite(D[j]);v.lo=min(v.lo,D[j]);v.hi=max(v.hi,D[j]);}}
 return x;
}
struct Stats{uint64_t n=0,skip=0,hard=0,lane_reads=0,base_reads=0,hard_reads=0,wave_base=0,wave_main=0,wave_range=0,wave_hard=0,global_lit=0,chunk_lit=0,global_wave=0,chunk_wave=0,waves=0,blocks=0,omitted=0,bad=0;};
int main(){
 std::mt19937 rng(692841);auto u=[&](double a,double b){return float(std::uniform_real_distribution<double>(a,b)(rng));};
 uint64_t tested=0,bad=0,global_accept=0,chunk_accept=0;
 // Actual reduction contract plus adversarial float32 values, including NaN/Inf.
 for(int k=0;k<100000;k++){
  int RC=2+k%3,B=k%2?8:16;std::vector<float>D(RC*64);
  for(auto &x:D){x=u(-1,1);if(k%4==1)x=std::ldexp(x,int(u(-120,120)));if(k%4==2&&u(0,1)<.02)x=std::numeric_limits<float>::quiet_NaN();if(k%4==3&&u(0,1)<.02)x=std::numeric_limits<float>::infinity();}
  float start=u(-4,4),scale=u(-10,10);if(k%5==0)scale=std::ldexp(scale,int(u(-100,100)));
  bool fin=std::all_of(D.begin(),D.end(),[](float f){return std::isfinite(f);});
  auto R=ranges(D,B);int lane=k%64;
  auto a=scan(D,lane,RC,start,scale,B,R,false,false,fin),b=scan(D,lane,RC,start,scale,B,R,true,false,fin),c=scan(D,lane,RC,start,scale,B,R,true,true,fin);
  // Nonfinite shader min semantics unspecified; compare CPU model but count separately later.
  bad+=((std::isnan(a.value)!=std::isnan(b.value))||(!std::isnan(a.value)&&a.value!=b.value));
  bad+=((std::isnan(a.value)!=std::isnan(c.value))||(!std::isnan(a.value)&&a.value!=c.value));
  auto G=ranges(D,int(D.size())),C=ranges(D,64);bool gl=lit_bound(G[0],start,scale),cl=true;
  int S=(RC-1)*64-1;for(int k=(lane+1)/64;k<=(lane+S)/64;k++)cl&=lit_bound(C[k],start,scale);
  global_accept+=gl;chunk_accept+=cl;bad+=(gl||cl)&&a.value!=1.f;
  tested++;
 }
 std::cout<<"adversarial "<<tested<<" global_accept "<<global_accept<<" chunk_accept "<<chunk_accept<<" cpu_value_diffs "<<bad<<"\n";assert(!bad);
 for(int RC:{2,3,4})for(int B:{8,16})for(float thickness:{.001f,.01f,.1f})for(int mode=0;mode<6;mode++)for(int projection:{0,1,-1})for(int wave:{32,64}){
  Stats st;int S=(RC-1)*64-1,M=S-12;
  for(int scene=0;scene<64;scene++){
   int N=RC*64;std::vector<float>D(N),d(N),dist(N);
   float base=u(.1,.9),L=projection?u(0,1):u(-.001,.001),distance=u(300,900),slope=u(-.0002,.0002),az=u(0,6.28);
   for(int j=0;j<N;j++){
    dist[j]=projection?distance+projection*j:float(j);
    float ideal=projection?L+(base-L)*dist[j]/distance:base+L*j;
    switch(mode){case 0:break;case 1:ideal+=slope*j;break;case 2:ideal+=.002f*std::sin(.1f*j+az);break;case 3:ideal+=.05f*((j/16)%3);break;case 4:if(j%17<2)ideal+=.08f;break;case 5:ideal+=u(-.12,.12);break;}
    d[j]=clamp(ideal,.001f,1.f);
    float neighbor=clamp(d[j]+u(-.003,.003),.001f,1.f);
    bool point=std::abs(d[j]-neighbor)>d[j]*.02f;
    float z=point?d[j]:d[j]-std::abs(d[j]-neighbor);
    D[j]=projection?(z-L)/dist[j]:z-L*dist[j];
   }
   auto R=ranges(D,B);auto G=ranges(D,N);auto C=ranges(D,64);std::vector<Result>rs;
   for(int lane=0;lane<64;lane++){
    float scale=projection?(1.f/thickness)*dist[lane]/d[lane]:(10.f/thickness)/d[lane];
    float start=projection?(d[lane]-L)/dist[lane]:d[lane]-L*dist[lane];
    start=start*scale+1.f+u(0,1); // source blur1 and normalized jitter sample
    auto a=scan(D,lane,RC,start,scale,B,R,false,false,true),b=scan(D,lane,RC,start,scale,B,R,true,false,true);
    st.n++;st.bad+=a.value!=b.value;b.global_lit=lit_bound(G[0],start,scale);b.chunk_lit=true;for(int k=(lane+1)/64;k<=(lane+S)/64;k++)b.chunk_lit&=lit_bound(C[k],start,scale);st.global_lit+=b.global_lit;st.chunk_lit+=b.chunk_lit;st.bad+=(b.global_lit||b.chunk_lit)&&a.value!=1.f;
    st.base_reads+=M;st.lane_reads+=b.count+2*b.processed.size()+RC; // min/max shared read per block; precompute amortized
    st.hard+=b.hardzero;st.hard_reads+=b.hardzero?0:M+8;
    for(bool p:b.processed){st.blocks++;st.omitted+=!p;}
    rs.push_back(std::move(b));
   }
   for(int w=0;w<64;w+=wave){
    st.waves++;st.wave_base+=M;
    int pref=0,suff=0,bl=0;bool allhard=true,allglobal=true,allchunk=true;
    for(int l=w;l<w+wave;l++){pref=max(pref,rs[l].prefix);suff=max(suff,rs[l].suffix);bl=max(bl,int(rs[l].processed.size()));allhard&=rs[l].hardzero;allglobal&=rs[l].global_lit;allchunk&=rs[l].chunk_lit;}
    int used=0;
    for(int k=0;k<bl;k++){bool any=false;for(int l=w;l<w+wave;l++)any|=k<int(rs[l].processed.size())&&rs[l].processed[k];used+=any;}
    st.wave_main+=pref+suff+used*B;
    st.wave_range+=pref+suff+used*B+2*bl+B*(w==0?1:0); // pessimistic precompute read slot per first wave
    st.wave_hard+=allhard?0:M+8;st.global_wave+=allglobal;st.chunk_wave+=allchunk;
   }
  }
  assert(!st.bad);
  std::cout<<"row "<<RC<<" "<<B<<" "<<thickness<<" "<<mode<<" "<<projection<<" "<<wave<<" "<<st.n<<" "<<st.base_reads<<" "<<st.lane_reads<<" "<<st.blocks<<" "<<st.omitted<<" "<<st.hard<<" "<<st.hard_reads<<" "<<st.waves<<" "<<st.wave_base<<" "<<st.wave_main<<" "<<st.wave_range<<" "<<st.wave_hard<<" "<<st.global_lit<<" "<<st.chunk_lit<<" "<<st.global_wave<<" "<<st.chunk_wave<<" "<<st.bad<<"\n";
 }
}
