// Mathdot offline quantized UV orientation certificate. Synthetic corpus only.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
using I=std::int64_t;
using Q=std::array<std::uint16_t,6>;
using P=std::array<I,6>;
struct Range{I lo,hi;};
constexpr I M=65535;
bool eq(Range a,Range b){return a.lo==b.lo&&a.hi==b.hi;}
int sign(Range r){return r.lo>0?1:r.hi<0?-1:0;}
I det(const P& p){return (p[2]-p[0])*(p[5]-p[1])-(p[4]-p[0])*(p[3]-p[1]);}
std::array<Range,6> box(const Q&q){
 std::array<Range,6>b{};
 for(int i=0;i<6;++i){I v=2*I(q[i]);b[i]={std::max(I(0),v-1),std::min(2*M,v+1)};}
 return b;
}
Range brute(const Q&q){
 auto b=box(q);Range r{std::numeric_limits<I>::max(),std::numeric_limits<I>::min()};
 for(unsigned k=0;k<64;++k){P p{};for(unsigned j=0;j<6;++j)p[j]=(k>>j)&1?b[j].hi:b[j].lo;I v=det(p);r.lo=std::min(r.lo,v);r.hi=std::max(r.hi,v);}
 return r;
}
Range exact8(const Q&q){
 auto b=box(q);Range r{std::numeric_limits<I>::max(),std::numeric_limits<I>::min()};
 for(unsigned k=0;k<8;++k){
  I x0=(k&1)?b[0].hi:b[0].lo,x1=(k&2)?b[2].hi:b[2].lo,x2=(k&4)?b[4].hi:b[4].lo;
  I a=x2-x1,c=x0-x2,d=x1-x0;
  auto mn=[](I v,Range z){return v*(v<0?z.hi:z.lo);};
  auto mx=[](I v,Range z){return v*(v<0?z.lo:z.hi);};
  r.lo=std::min(r.lo,mn(a,b[1])+mn(c,b[3])+mn(d,b[5]));
  r.hi=std::max(r.hi,mx(a,b[1])+mx(c,b[3])+mx(d,b[5]));
 }
 return r;
}
Range cheap(const Q&q){
 P p{};for(int i=0;i<6;++i)p[i]=2*I(q[i]);
 I d=det(p);
 I e=2*(std::abs(p[2]-p[0])+std::abs(p[3]-p[1])+std::abs(p[4]-p[0])+std::abs(p[5]-p[1]))+8;
 return {d-e,d+e};
}
int baseline(const Q&q){return sign(brute(q));}
int eight(const Q&q){return sign(exact8(q));}
int hybrid(const Q&q){int s=sign(cheap(q));return s?s:eight(q);}
struct Rng{std::uint32_t s=0x3ac45e19;std::uint32_t next(){s^=s<<13;s^=s>>17;s^=s<<5;return s;}I pick(I n){return I(next()%std::uint32_t(n));}};
std::uint16_t clip(I v){return std::uint16_t(std::min(M,std::max(I(0),v)));}
struct Case{int group;Q q;};
std::vector<Case> corpus(){
 std::vector<Case> a;Rng rng;
 const std::array<std::uint16_t,4> e{0,1,65534,65535};
 for(unsigned i=0;i<4096;++i){Q q{};for(int j=0;j<6;++j)q[j]=e[(i>>(2*j))&3];a.push_back({0,q});}
 // 1=uniform; 2=tiny; 3=thin; 4=mirrored-thin; 5=collinear; 6=boundary-mixed.
 for(int g=1;g<=6;++g)for(int i=0;i<5000;++i){
  Q q{};
  if(g==1){for(auto&x:q)x=clip(rng.pick(M+1));}
  else if(g==6){for(auto&x:q){I choose=rng.pick(3);x=choose==0?e[unsigned(rng.pick(4))]:choose==1?clip(rng.pick(M+1)):clip(32768+rng.pick(11)-5);}}
  else{
   I x=rng.pick(M+1),y=rng.pick(M+1),dx=rng.pick(20001)-10000,dy=rng.pick(20001)-10000;
   if(g==2){q={clip(x),clip(y),clip(x+rng.pick(11)-5),clip(y+rng.pick(11)-5),clip(x+rng.pick(11)-5),clip(y+rng.pick(11)-5)};}
   else{
    I k=1+rng.pick(3),d=rng.pick(5)-2;
    if(g==5){x=12000+rng.pick(30000);y=12000+rng.pick(30000);dx=rng.pick(3001)-1500;dy=rng.pick(3001)-1500;k=2;d=0;}
    q={clip(x),clip(y),clip(x+dx),clip(y+dy),clip(x+k*dx+d),clip(y+k*dy+d)};
    if(g==4){std::swap(q[2],q[4]);std::swap(q[3],q[5]);}
   }
  }
  a.push_back({g,q});
 }
 return a;
}
void require(bool a){if(!a)throw std::runtime_error("certificate disagreement");}
int run(bool vectors){
 const auto cases=corpus();
 std::array<unsigned,7> certified{},cheap_cert{},uncertified{},can_reverse{};
 std::array<I,7> sums{}; I max_abs=0;
 for(auto t:cases){
  Range r=exact8(t.q),b=brute(t.q),c=cheap(t.q);int s=sign(r),h=sign(c);
  require(eq(r,b)&&c.lo<=r.lo&&c.hi>=r.hi&&(!h||h==s)&&hybrid(t.q)==s);
  auto m=t.q;std::swap(m[2],m[4]);std::swap(m[3],m[5]);Range rev=exact8(m);
  require(rev.lo==-r.hi&&rev.hi==-r.lo);
  certified[t.group]+=s!=0;cheap_cert[t.group]+=h!=0;sums[t.group]+=s;
  P p{};for(int i=0;i<6;++i)p[i]=2*I(t.q[i]);I rounded=det(p);
  uncertified[t.group]+=(rounded!=0&&!s);
  can_reverse[t.group]+=(rounded>0&&r.lo<0)||(rounded<0&&r.hi>0);
  max_abs=std::max(max_abs,std::max(std::abs(r.lo),std::abs(r.hi)));
  if(vectors){std::cout<<t.group;for(auto x:t.q)std::cout<<','<<x;std::cout<<','<<r.lo<<','<<r.hi<<','<<c.lo<<','<<c.hi<<'\n';}
 }
 if(vectors)return 0;
 std::cout<<"checks="<<cases.size()<<" corner_evals="<<cases.size()*64<<" max_abs="<<max_abs<<'\n';
 std::cout<<"group,n,certified,cheap,uncertified_nonzero,can_reverse,checksum\n";
 for(int g=0;g<7;++g)std::cout<<g<<','<<(g==0?4096:5000)<<','<<certified[g]<<','<<cheap_cert[g]<<','<<uncertified[g]<<','<<can_reverse[g]<<','<<sums[g]<<'\n';
 using Fn=int(*)(const Q&); const std::array<Fn,3> f{baseline,eight,hybrid};
 for(int group=-1;group<=6;++group){
  std::vector<Q> data;I expected=0;for(auto t:cases)if(group==-1||t.group==group){data.push_back(t.q);expected+=sign(exact8(t.q));}
  std::array<std::vector<double>,3> timings;constexpr int loops=20;
  for(int run=0;run<8;++run)for(int j=0;j<3;++j){
   int a=(j+run)%3;I sum=0;auto begin=std::chrono::steady_clock::now();
   for(int k=0;k<loops;++k)for(const Q&q:data)sum+=f[a](q);
   auto end=std::chrono::steady_clock::now();require(sum==expected*loops);
   if(run)timings[a].push_back(std::chrono::duration<double,std::nano>(end-begin).count()/double(loops*data.size()));
  }
  std::cout<<"ns_per_case_group="<<group;
  for(auto&t:timings){std::sort(t.begin(),t.end());std::cout<<','<<t[3]<<','<<t.front()<<','<<t.back();}
  std::cout<<'\n';
 }
 return 0;
}
int main(int argc,char**argv){try{if(argc==1)return run(false);if(argc==2&&std::string(argv[1])=="--vectors")return run(true);return 2;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

