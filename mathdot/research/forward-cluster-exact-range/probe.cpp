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
struct Light{int z,lo,hi,x0,x1,y0,y1; double distance;};
struct Tile {std::vector<uint> bits; std::vector<uint> slice; std::vector<int> a,b;};
struct Work {uint64_t groups=0,lanes=0,orig=0,fix=0,truth=0,oldLoops=0,newLoops=0,words=0,miss=0,outside=0;};
int main(){
 Stats a,b;
 for(uint lo=0;lo<=256;lo++)for(uint hi=lo;hi<=256;hi++)for(uint w=0;w<9;w++)a.check(w,lo,hi);
 std::mt19937 rng(0x87db25b);
 auto rnd=[&](int lo,int hi){return std::uniform_int_distribution<int>(lo,hi)(rng);};
 for(int k=0;k<500000;k++){uint lo=rnd(0,65535),hi=rnd(lo,65535);uint w;
 if(k%4==0)w=lo/32;else if(k%4==1)w=hi/32;else if(k%4==2)w=rnd(0,2047);else w=rnd(lo/32,hi/32);
 b.check(w,lo,hi);}
 a.print("exhaustive");b.print("wide-random");
 assert(!a.new_bad&&!b.new_bad&&!a.old_missing&&!b.old_missing);
 // A true producer emits a screen-tile occupancy bit and inclusive depth-bin interval per element.
 // Model those precisely, without assuming generated rectangles correspond to actual render output.
 const int T=8;
 for(int order:{0,1})for(int lanes:{32,64})for(int how:{0,1,2,3})for(int N:{16,32,64,128,256,512,1024}) {
  Work aggregate;
  for(int rep=0;rep<24;rep++){
   int W=(N+31)/32;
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
    auto&t=tiles[y*T+x];t.bits.resize(W);t.slice.resize(32*W);t.a.assign(32,N);t.b.assign(32,0);
    for(int i=0;i<N;i++){const auto&l=light[i];if(x<l.x0||x>l.x1||y<l.y0||y>l.y1)continue;
     t.bits[i/32]|=1u<<(i%32);
     for(int z=l.lo;z<=l.hi;z++){t.slice[z*W+i/32]|=1u<<(i%32);t.a[z]=std::min(t.a[z],i);t.b[z]=std::max(t.b[z],i+1);}
    }
    for(int z=0;z<32;z++)if(!t.b[z])t.a[z]=0;
   }
   for(int pattern=0;pattern<4;pattern++){
    // Collect baseline/candidate for each pattern independently.
    Work w; 
    for(int g=0;g<128;g++){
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
      uint om=0,nm=0;
      for(auto& lane:L){auto&t=tiles[lane.tile];
       uint bits=t.bits[i], true_mask=t.slice[lane.z*W+i];
       uint orig=bits&cluster_get_range_clip_mask(i,lane.lo,lane.hi);
       uint fix=bits&exact(i,lane.lo,lane.hi);
       w.orig+=std::popcount(orig);w.fix+=std::popcount(fix);w.truth+=std::popcount(true_mask);
       w.miss+=std::popcount(true_mask&~fix);w.outside+=std::popcount(fix&~orig);
       om|=orig;nm|=fix;
      }
      w.oldLoops+=std::popcount(om);w.newLoops+=std::popcount(nm);
     }
    }
    std::cout<<"work "<<order<<" "<<lanes<<" "<<how<<" "<<N<<" "<<rep<<" "<<pattern<<" "<<w.groups<<" "<<w.lanes<<" "<<w.orig<<" "<<w.fix<<" "<<w.truth<<" "<<w.oldLoops<<" "<<w.newLoops<<" "<<w.words<<" "<<w.miss<<" "<<w.outside<<"\n";
    assert(!w.miss&&!w.outside);
   }
  }
 }
}
