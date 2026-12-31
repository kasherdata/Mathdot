#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <limits>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;
static uint8_t pal[65536][8];static uint16_t loss[65536][256];static bool initialized=false;
extern "C" void setup(){if(initialized)return;for(int e=0;e<65536;e++){int a=e>>8,b=e&255;auto p=pal[e];p[0]=a;p[1]=b;if(a>b){for(int k=1;k<=6;k++)p[k+1]=((7-k)*a+k*b)/7;}else{for(int k=1;k<=4;k++)p[k+1]=((5-k)*a+k*b)/5;p[6]=0;p[7]=255;}for(int x=0;x<256;x++){int m=INT32_MAX;for(int i=0;i<8;i++){int d=x-p[i];m=min(m,d*d);}loss[e][x]=m;}}initialized=true;}
struct Stats{uint64_t hits, blocks, endpoint_tests, score_terms, pruned;};
static int full(const uint8_t*v,Stats&st){int best=INT32_MAX,be=0;for(int e=0;e<65536;e++){auto p=loss[e];int s=0;for(int k=0;k<16;k++)s+=p[v[k]];if(s<best){best=s;be=e;}}st.endpoint_tests+=65536;st.score_terms+=65536*16;return be;}
struct Hist{int v,c;};
static int prune(const uint8_t* v,Stats&st){uint8_t sorted[16];memcpy(sorted,v,16);sort(sorted,sorted+16);Hist h[16];int n=0;for(int i=0;i<16;i++){if(!n||h[n-1].v!=sorted[i])h[n++]={sorted[i],1};else h[n-1].c++;}
// The highest frequency bins are likely the most decisive partial score. Tie-break by the farthest value from the midpoint, then value.
 int center=sorted[0]+sorted[15];sort(h,h+n,[&](Hist a,Hist b){if(a.c!=b.c)return a.c>b.c;int x=abs(2*a.v-center),y=abs(2*b.v-center);return x!=y?x>y:a.v<b.v;});
 int best=INT32_MAX,be=0;
 auto seed=[&](int e){int s=0;auto p=loss[e];for(int k=0;k<n;k++)s+=h[k].c*p[h[k].v];st.endpoint_tests++;st.score_terms+=n;if(s<best||(s==best&&e<be)){best=s;be=e;}};
 // Cheap feasible incumbent. No endpoint is eliminated by seed. All legal pairs considered below.
 for(int da=-3;da<=3;da++)for(int db=-3;db<=3;db++){int a=clamp((int)sorted[0]+da,0,255),b=clamp((int)sorted[15]+db,0,255);seed((a<<8)|b);seed((b<<8)|a);}
 seed(0);seed(65535);
 for(int e=0;e<65536;e++){
  if(best==0 && e>=be) break; // nonnegative integer losses; no strictly smaller tie possible.
  auto p=loss[e];int s=0,k=0;for(;k<n;k++){s+=h[k].c*p[h[k].v];if(s>best||(s==best&&e>=be)){k++;break;}}
  st.endpoint_tests++;st.score_terms+=k;
  if(k<n){st.pruned++;continue;}
  if(s<best||(s==best&&e<be)){best=s;be=e;}
 }
 return be;
}
static void emit(uint8_t*out,int e,const uint8_t*v){out[0]=e>>8;out[1]=e&255;uint64_t bits=0;for(int k=0;k<16;k++){int d=INT32_MAX,idx=0;for(int i=0;i<8;i++){int x=v[k]-pal[e][i];if(x*x<d){d=x*x;idx=i;}}bits|=uint64_t(idx)<<(k*3);}for(int k=0;k<6;k++)out[k+2]=bits>>(k*8);}
extern "C" void encode(const uint8_t* source,int n,uint8_t*out,int mode,Stats* st){
 setup();*st={};int w=(n+3)/4;unordered_map<string,int> cache;
 for(int by=0;by<w;by++)for(int bx=0;bx<w;bx++)for(int ch=0;ch<2;ch++){
  uint8_t values[16];for(int k=0;k<16;k++){int x=min(n-1,bx*4+k%4),y=min(n-1,by*4+k/4);values[k]=source[2*(y*n+x)+ch];}
  st->blocks++;int e;
  if(mode==0)e=full(values,*st);else if(mode==1)e=prune(values,*st);else{
   uint8_t ordered[16];memcpy(ordered,values,16);sort(ordered,ordered+16);string key((const char*)ordered,16);auto it=cache.find(key);
   if(it!=cache.end()){e=it->second;st->hits++;}else{e=prune(values,*st);cache.emplace(std::move(key),e);}
  }emit(out+(by*w+bx)*16+8*ch,e,values);
 }
}
