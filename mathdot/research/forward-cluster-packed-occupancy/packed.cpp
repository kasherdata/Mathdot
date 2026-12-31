// Research-only CPU emulation of the exact producer/consumer integer range contract.
#include <algorithm>
#include <bit>
#include <cmath>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>
using uint=uint32_t;
uint bitfieldInsert(uint base,uint insert,int off,int width) {
 assert(off>=0&&width>=0&&off+width<=32);
 if(width==0)return base;
 uint m=width==32?~0u:((1u<<width)-1u)<<off;
 return (base&~m)|((insert<<off)&m);
}
using std::min;using std::clamp;
#include "baseline.inc"
uint exact(uint i,uint z_min,uint z_max) {
 int lo=clamp(int(z_min)-int(i)*32,0,32);
 int hi=clamp(int(z_max)-int(i)*32,0,32);
 return lo>=hi?0u:bitfieldInsert(0u,~0u,lo,hi-lo);
}
uint oracle(uint i,uint a,uint b) {
 uint r=0;
 for(uint j=0;j<32;j++)if(a<=32*i+j&&32*i+j<b)r|=1u<<j;
 return r;
}
struct Stats{
 uint64_t tests=0,old_excess=0,old_missing=0,new_bad=0,old_bad_words=0;
 void check(uint i,uint a,uint b){
  auto x=cluster_get_range_clip_mask(i,a,b),y=exact(i,a,b),z=oracle(i,a,b);
  tests++;old_excess+=std::popcount(x&~z);old_missing+=std::popcount(z&~x);new_bad+=y!=z;old_bad_words+=x!=z;
 }
 void print(const char* name){std::cout<<name<<" tests "<<tests<<" old_bad_words "<<old_bad_words<<" old_excess_bits "<<old_excess<<" old_missing "<<old_missing<<" new_bad "<<new_bad<<"\n";}
};
// Three optional representations, no engine ABI or shader code changes.
struct Format {
 int cap, bits, group, groups;
 explicit Format(int c):cap(c) {
   bits=std::bit_width(unsigned(cap-1));
   group=1;
   while(2*bits+1+(cap+group-1)/group>32)group*=2;
   groups=(cap+group-1)/group;
 }
 uint add(uint v,uint id)const {
   assert(id<unsigned(cap));
   if(cap<=32)return v|(1u<<id);
   uint M=(1u<<bits)-1, P=1u<<(2*bits);
   uint first=v&P?v&M:id;
   uint m=1u<<(2*bits+1+id/group);
   assert(!(v&P)||id>=((v>>bits)&M));
   return (v&~((1u<<(2*bits+1))-1))|P|first|(id<<bits)|m;
 }
 uint clip(uint v,int w)const {
   if(cap<=32)return w?0:v;
   uint M=(1u<<bits)-1,P=1u<<(2*bits);
   if(!(v&P))return 0;
   uint b=exact(w,v&M,((v>>bits)&M)+1),mask=0;
   for(int k=0;k<32;k++){int idx=w*32+k;if(idx<cap&&(v&(1u<<(2*bits+1+idx/group))))mask|=1u<<k;}
   return b&mask;
 }
};
uint gap_add(uint v,uint id) {
 assert(id<1024);
 if(!(v>>31))return (1u<<31)|id|(id<<10);
 uint old=(v>>10)&1023;
 assert(id>=old);
 int first=(old>>5)+1,last=int(id>>5)-1;
 int prior=(v&(1u<<30))?int((v>>25)&31)-int((v>>20)&31)+1:0;
 if(last-first+1>prior){
  v=(v&((1u<<20)-1))|(1u<<31)|(1u<<30)|(uint(first)<<20)|(uint(last)<<25);
 }
 return (v&~(1023u<<10))|(id<<10);
}
uint gap_clip(uint v,uint w){
 if(!(v>>31))return 0;
 if((v&(1u<<30))&&w>=((v>>20)&31)&&w<=((v>>25)&31))return 0;
 return exact(w,v&1023,((v>>10)&1023)+1);
}
uint i2_add(uint stored,uint id){
 assert(id<256);
 uint v=stored^0x00ff00ffu; // storage cleared zero is two invalid intervals
 uint a=v&255,b=(v>>8)&255,c=(v>>16)&255,d=(v>>24)&255;
 if(a>b){a=b=id;}
 else{
  uint prev=c<=d?d:b;
  assert(id>=prev);
  uint oldgap=c<=d?c-b-1:0;
  int gap=int(id)-int(prev)-1;
  if(gap>int(oldgap)){b=prev;c=d=id;}
  else if(c<=d)d=id;
  else b=id;
 }
 return (a|(b<<8)|(c<<16)|(d<<24))^0x00ff00ffu;
}
uint i2_clip(uint stored,uint w){
 uint v=stored^0x00ff00ffu,a=v&255,b=(v>>8)&255,c=(v>>16)&255,d=(v>>24)&255;
 return (a<=b?exact(w,a,b+1):0)|(c<=d?exact(w,c,d+1):0);
}
struct Light{int z,lo,hi,x0,x1,y0,y1; double distance;};
struct Tile {std::vector<uint> bits; std::vector<uint> slice; std::vector<int> a,b; std::vector<uint> group,gap,i2;};
struct Work {uint64_t groups=0,lanes=0,orig=0,fix=0,truth=0,g=0,gap=0,i2=0,gloops=0,gaploops=0,i2loops=0,newLoops=0,words=0,miss=0,outside=0;};
int main(){
 Stats a,b;
 for(uint lo=0;lo<=256;lo++)for(uint hi=lo;hi<=256;hi++)for(uint w=0;w<9;w++)a.check(w,lo,hi);
 std::mt19937 rng(0x87db25b);
 auto rnd=[&](int lo,int hi){return std::uniform_int_distribution<int>(lo,hi)(rng);};
 for(int k=0;k<500000;k++){uint lo=rnd(0,65535),hi=rnd(lo,65535);uint w;
 if(k%4==0)w=lo/32;else if(k%4==1)w=hi/32;else if(k%4==2)w=rnd(0,2047);else w=rnd(lo/32,hi/32);
 b.check(w,lo,hi);}
 a.print("exhaustive");b.print("wide-random");
 uint64_t subsets=0,words_tested=0,violations=0;
 for(int capacity:{16,32,64,128,256,512,1024}){
   Format fmt(capacity);int W=(capacity+31)/32;
   int trials=capacity==16?65536:4096;
   for(int tr=0;tr<trials;tr++){
     std::vector<uint> truth(W);uint g=0,p=0,q=0;int lo=capacity,hi=0;
     for(int i=0;i<capacity;i++){
       bool yes;
       if(capacity==16)yes=tr&(1<<i);
       else switch(tr%8){
         case 0:yes=rnd(0,1);break;case 1:yes=rnd(0,100)<3;break;
         case 2:yes=i<4||i>capacity-5;break;case 3:yes=i==capacity-1;break;
         case 4:yes=i==0;break;case 5:yes=false;break;case 6:yes=true;break;
         default:yes=(i/32)%3==0;break;
       }
       if(!yes)continue;
       truth[i/32]|=1u<<(i%32);lo=std::min(lo,i);hi=i+1;
       g=fmt.add(g,i);p=gap_add(p,i);if(capacity<=256)q=i2_add(q,i);
     }
     if(!hi)lo=0;subsets++;
     for(int w=0;w<W;w++){
       uint x=fmt.clip(g,w),y=gap_clip(p,w),z=capacity<=256?i2_clip(q,w):exact(w,lo,hi);
       uint target=truth[w],upper=exact(w,lo,hi);
       violations+=bool(target&~x)+bool(target&~y)+bool(target&~z)+bool((x|y|z)&~upper);
       if(capacity<=32)violations+=x!=target;
       words_tested++;
     }
   }
 }
 std::cout<<"subset_tests "<<subsets<<" words "<<words_tested<<" violations "<<violations<<"\n";
 assert(!violations);
 assert(!a.new_bad&&!b.new_bad&&!a.old_missing&&!b.old_missing);
 // A true producer emits a screen-tile occupancy bit and inclusive depth-bin interval per element.
 // Model those precisely, without assuming generated rectangles correspond to actual render output.
 const int T=8;
 for(int order:{1})for(int lanes:{32,64})for(int how:{0,1,2,3})for(int N:{16,32,64,128,256,512,1024}) {
  Work aggregate;
  for(int rep=0;rep<8;rep++){
   int W=(N+31)/32;Format fmt(N);
   std::vector<Light> light(N);
   for(auto &l:light){
    l.z=rnd(0,31);
    int radius= how==0?rnd(0,1):how==1?rnd(1,4):how==2?rnd(1,10):31;
    l.lo=std::max(0,l.z-radius);l.hi=std::min(31,l.z+radius);
    int x=rnd(0,T-1),y=rnd(0,T-1),s=how==0?rnd(0,1):how==1?rnd(0,3):how==2?rnd(2,6):T;
    double px=2.0*(x+0.5)/T-1,py=2.0*(y+0.5)/T-1;
    l.distance=(l.z+0.5)*std::sqrt(1+px*px+py*py);
    l.x0=std::max(0,x-s);l.x1=std::min(T-1,x+s);l.y0=std::max(0,y-s);l.y1=std::min(T-1,y+s);
   }
   // Source light storage sorts omni, spot and area lights by depth.
   std::stable_sort(light.begin(),light.end(),[&](auto&x,auto&y){return order ? x.distance<y.distance : x.z<y.z;});
   std::vector<Tile> tiles(T*T);
   for(int y=0;y<T;y++)for(int x=0;x<T;x++){
    auto&t=tiles[y*T+x];t.bits.resize(W);t.slice.resize(32*W);t.a.assign(32,N);t.b.assign(32,0);t.group.resize(32);t.gap.resize(32);t.i2.resize(32);
    for(int i=0;i<N;i++){const auto&l=light[i];if(x<l.x0||x>l.x1||y<l.y0||y>l.y1)continue;
     t.bits[i/32]|=1u<<(i%32);
     for(int z=l.lo;z<=l.hi;z++){t.slice[z*W+i/32]|=1u<<(i%32);t.a[z]=std::min(t.a[z],i);t.b[z]=std::max(t.b[z],i+1);t.group[z]=fmt.add(t.group[z],i);t.gap[z]=gap_add(t.gap[z],i);if(N<=256)t.i2[z]=i2_add(t.i2[z],i);}
    }
    for(int z=0;z<32;z++)if(!t.b[z])t.a[z]=0;
   }
   for(int pattern=0;pattern<4;pattern++){
    // Collect baseline/candidate for each pattern independently.
    Work w; 
    for(int g=0;g<64;g++){
     int lx=rnd(0,T-2),ly=rnd(0,T-2),lz=rnd(0,31),lz2=rnd(0,31);
     struct Lane{int tile,z,lo,hi;};std::vector<Lane>L;
     int from=W,to=0;
     for(int lane=0;lane<lanes;lane++){
      int ti=ly*T+lx,z=lz;
      if(pattern==1)z=clamp(lz+(lane/(lanes/4))-1,0,31);
      if(pattern==2)z=lane<lanes/2?lz:lz2;
      if(pattern==3){ti=(ly+lane/(lanes/2))*T+lx+(lane/(lanes/4))%2;z=lane%(lanes/4)<lanes/8?lz:lz2;}
      auto&t=tiles[ti];int l=t.a[z],h=t.b[z];
      from=std::min(from,l/32);to=std::max(to,h?(h-1)/32+1:0);
      L.push_back({ti,z,l,h});
     }
     w.groups++;w.lanes+=L.size();w.words+=to-from;
     for(int i=from;i<to;i++){
      uint om=0,nm=0,gm=0,pm=0,im=0;
      for(auto& lane:L){auto&t=tiles[lane.tile];
       uint bits=t.bits[i], true_mask=t.slice[lane.z*W+i];
       uint orig=bits&cluster_get_range_clip_mask(i,lane.lo,lane.hi);
       uint fix=bits&exact(i,lane.lo,lane.hi);
       w.orig+=std::popcount(orig);w.fix+=std::popcount(fix);w.truth+=std::popcount(true_mask);
       uint g=bits&fmt.clip(t.group[lane.z],i),p=bits&gap_clip(t.gap[lane.z],i),q=N<=256?bits&i2_clip(t.i2[lane.z],i):fix;
       w.g+=std::popcount(g);w.gap+=std::popcount(p);w.i2+=std::popcount(q);
       w.miss+=std::popcount(true_mask&~g)+std::popcount(true_mask&~p)+std::popcount(true_mask&~q);
       w.outside+=std::popcount((g|p|q)&~fix);
       gm|=g;pm|=p;im|=q;
       om|=orig;nm|=fix;
      }
      w.gloops+=std::popcount(gm);w.gaploops+=std::popcount(pm);w.i2loops+=std::popcount(im);w.newLoops+=std::popcount(nm);
     }
    }
    std::cout<<"work "<<order<<" "<<lanes<<" "<<how<<" "<<N<<" "<<rep<<" "<<pattern<<" "<<w.groups<<" "<<w.lanes<<" "<<w.orig<<" "<<w.fix<<" "<<w.truth<<" "<<w.g<<" "<<w.gap<<" "<<w.i2<<" "<<w.gloops<<" "<<w.gaploops<<" "<<w.i2loops<<" "<<w.newLoops<<" "<<w.words<<" "<<w.miss<<" "<<w.outside<<"\n";
    assert(!w.miss&&!w.outside);
   }
  }
 }
}
