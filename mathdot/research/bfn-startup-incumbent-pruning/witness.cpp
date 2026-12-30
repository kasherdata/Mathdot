#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <limits>
using namespace std;
static constexpr float qlo=1.f/256.f;
struct Count {uint64_t steps=0, comps=0,bounds=0,pruned=0,inc=0;};
struct Result {float t,e;int idx;};
template<bool Even> inline float rnd(float x){return Even?nearbyintf(x):roundf(x);}
template<bool Even> inline float quant(float c){return rnd<Even>(clamp(c*.5f+.5f,0.f,1.f)*255.f)*(1.f/255.f)*2.f-1.f;}
template<bool Even> inline float err(float n,float t){float vp=n*t;return fabsf((quant<Even>(vp)-vp)/t);}
template<bool Even> Result native(float x,float y,Count &c){
 float best=100000.f,tbest=0;int idx=-1;
 for(int i=0;i<126;i++){float t=(1.5f+i)/127.5f;float e=max(err<Even>(x,t),max(err<Even>(y,t),err<Even>(1.f,t)));c.steps++;c.comps+=3;if(e<best){best=e;tbest=t;idx=i;c.inc++;}}
 return {tbest,best,idx};
}
template<bool Even,int Interval> Result reduced(float x,float y,Count &c){
 float best=100000.f,tbest=0;int idx=-1;
 for(int i=125;i>=0;i--){
   float t=(1.5f+i)/127.5f;
   if constexpr(Interval>0){if((125-i)%Interval==0){c.bounds++;float vp=y*t;float lower=max(0.f,qlo-vp)/t;if(lower>best){c.pruned+=i+1;break;}}}
   c.steps++;
   // Same source component expression, only elide components which cannot alter incumbent.
   float ex=err<Even>(x,t);c.comps++;
   if(ex>best)continue;
   float ey=err<Even>(y,t);c.comps++;
   if(ey>best)continue;
   float ez=err<Even>(1.f,t);c.comps++;
   float e=max(ex,max(ey,ez));
   if(e<=best){best=e;tbest=t;idx=i;c.inc++;}
 }
 return {tbest,best,idx};
}
uint32_t bits(float x){uint32_t b;memcpy(&b,&x,4);return b;}
int encodedByte(float x){return (int)roundf(clamp(x,0.f,1.f)*255.f);}
double now(){return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count();}
template<bool Even,int Interval> void compare(const vector<Result>& baseline, const char* name){
 Count c{};uint64_t bad=0,badb=0,bade=0;double t0=now();
 for(int yy=0;yy<1024;yy++)for(int xx=0;xx<1024;xx++){float x=(float)xx*(1.f/1024.f)+.5f/1024.f;float y=((float)yy*(1.f/1024.f)+.5f/1024.f)*x;
   auto r=reduced<Even,Interval>(x,y,c);auto n=baseline[yy*1024+xx];bad+=(r.idx!=n.idx);badb+=(encodedByte(r.t)!=encodedByte(n.t));bade+=(bits(r.e)!=bits(n.e));}
 printf("%s %s interval=%d bad_idx=%llu bad_byte=%llu bad_error=%llu steps=%llu components=%llu bounds=%llu pruned=%llu improvements=%llu sec=%.6f\n",Even?"even":"away",name,Interval,(unsigned long long)bad,(unsigned long long)badb,(unsigned long long)bade,(unsigned long long)c.steps,(unsigned long long)c.comps,(unsigned long long)c.bounds,(unsigned long long)c.pruned,(unsigned long long)c.inc,now()-t0);
}
template<bool Even> void run(){
 vector<Result> b(1024*1024);Count c{};double t0=now();uint64_t hash=1469598103934665603ULL;
 for(int yy=0;yy<1024;yy++)for(int xx=0;xx<1024;xx++){float x=(float)xx*(1.f/1024.f)+.5f/1024.f;float y=((float)yy*(1.f/1024.f)+.5f/1024.f)*x;auto r=native<Even>(x,y,c);b[yy*1024+xx]=r;hash=(hash^encodedByte(r.t))*1099511628211ULL;}
 printf("%s native steps=%llu components=%llu inc=%llu hash=%016llx sec=%.6f\n",Even?"even":"away",(unsigned long long)c.steps,(unsigned long long)c.comps,(unsigned long long)c.inc,(unsigned long long)hash,now()-t0);
 compare<Even,0>(b,"staged");compare<Even,1>(b,"bound");compare<Even,4>(b,"bound");compare<Even,8>(b,"bound");compare<Even,16>(b,"bound");
}
int main(){float mn=100.f;for(int q=0;q<=255;q++){float v=q*(1.f/255.f)*2.f-1.f;mn=min(mn,fabsf(v));}printf("minimum signed float32 quantization magnitude=%.12g conservative=%.12g\n",mn,qlo);run<false>();run<true>();}
