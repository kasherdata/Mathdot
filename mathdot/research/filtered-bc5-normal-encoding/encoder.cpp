#include <array>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <limits>
using namespace std;
struct Entry {uint8_t idx; uint16_t e;};
static Entry nearest[65536][256]; static uint8_t palette[65536][8]; static bool init=false;
static void setup(){if(init)return;for(int e=0;e<65536;e++){auto p=palette[e];int a=e>>8,b=e&255;p[0]=a;p[1]=b;if(a>b){for(int k=1;k<=6;k++)p[k+1]=((7-k)*a+k*b)/7;}else{for(int k=1;k<=4;k++)p[k+1]=((5-k)*a+k*b)/5;p[6]=0;p[7]=255;}for(int x=0;x<256;x++){int v=99999,bi=0;for(int i=0;i<8;i++){int d=x-p[i];if(d*d<v){v=d*d;bi=i;}}nearest[e][x]={(uint8_t)bi,(uint16_t)v};}}init=true;}
struct N{double x,y,z;}; static N normal(int a,int b){double x=a/127.5-1,y=b/127.5-1,z=sqrt(max(0.,1-x*x-y*y));double n=sqrt(x*x+y*y+z*z);return {x/n,y/n,z/n};}
static double err(N a,N b){return (a.x-b.x)*(a.x-b.x)+(a.y-b.y)*(a.y-b.y)+(a.z-b.z)*(a.z-b.z);}
static void pack(uint8_t* out,int e,const uint8_t *idx){out[0]=e>>8;out[1]=e&255;uint64_t v=0;for(int k=0;k<16;k++)v|=uint64_t(idx[k])<<(3*k);for(int k=0;k<6;k++)out[k+2]=v>>(8*k);}
struct End{int loss,e;}; static bool better(End a,End b){return a.loss<b.loss||(a.loss==b.loss&&a.e<b.e);}
struct Block{double loss;array<uint8_t,16> bytes;};
extern "C" int encode_block(const uint8_t *xy,uint8_t *out,int K,int M){
 setup(); vector<End> pool[2];
 for(int ch=0;ch<2;ch++){
  for(int e=0;e<65536;e++){int loss=0;for(int k=0;k<16;k++)loss+=nearest[e][xy[2*k+ch]].e;End q{loss,e};auto &v=pool[ch]; if(v.size()==(size_t)K&&!better(q,v.back()))continue;v.insert(lower_bound(v.begin(),v.end(),q,better),q);if(v.size()>(size_t)K)v.pop_back();}
  int e=pool[ch][0].e;uint8_t ix[16];for(int k=0;k<16;k++)ix[k]=nearest[e][xy[k*2+ch]].idx;pack(out+8*ch,e,ix);
 }
 N src[16];for(int k=0;k<16;k++)src[k]=normal(xy[k*2],xy[k*2+1]);vector<Block> bs;
 for(auto ex:pool[0])for(auto ey:pool[1]){
  N pal[64];for(int i=0;i<8;i++)for(int j=0;j<8;j++)pal[8*i+j]=normal(palette[ex.e][i],palette[ey.e][j]);uint8_t ix[16],iy[16];double loss=0;
  for(int k=0;k<16;k++){double b=1e99;int id=0;for(int j=0;j<64;j++){double v=err(src[k],pal[j]);if(v<b){b=v;id=j;}}loss+=b;ix[k]=id/8;iy[k]=id%8;}
  Block q{loss,{}};pack(q.bytes.data(),ex.e,ix);pack(q.bytes.data()+8,ey.e,iy);
  if(any_of(bs.begin(),bs.end(),[&](const Block &r){return r.bytes==q.bytes;}))continue;
  auto lt=[](const Block&a,const Block&b){return a.loss<b.loss||(a.loss==b.loss&&a.bytes<b.bytes);};
  bs.insert(lower_bound(bs.begin(),bs.end(),q,lt),q);if(bs.size()>(size_t)M)bs.pop_back();
 }
 int n=1;for(auto &b:bs){if(memcmp(out,b.bytes.data(),16)){memcpy(out+16*n,b.bytes.data(),16);n++;}}return n;
}
