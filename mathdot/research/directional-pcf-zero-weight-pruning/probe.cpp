#include <algorithm>
#include <bit>
#include <array>
#include <cmath>
#include <iostream>
#include <random>
#include <vector>
#include <limits>
#include <cassert>
using std::clamp;
float smooth(float a,float b,float x){float t=clamp((x-a)/(b-a),0.f,1.f);return t*t*(3.f-2.f*t);}
float mixmul(float a,float b,float t){return a*(1-t)+b*t;}
float mixfma(float a,float b,float t){return std::fma(b,t,a*(1-t));}
float mixlerp(float a,float b,float t){return a+(b-a)*t;}
float mixlerpfma(float a,float b,float t){return std::fma(t,b-a,a);}
using Mix=float(*)(float,float,float);
unsigned packed(float s){return unsigned(clamp(s*255.f,0.f,255.f));}
uint32_t hash(uint32_t x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
float half(float x){return float((_Float16)x);}
struct Choice{float fade,blend;};
Choice factors(float d,std::array<float,4> split,float fadeStart){
 // Same source expressions; reversed fade edges use common arithmetic model, not GLSL guarantee.
 float f=smooth(-split[3]*std::min(fadeStart,.999f),-split[3],-d),b=0;
 for(int i=0;i<3;i++)if(d<split[i]){b=smooth(split[i]-split[i]*.1f,split[i],d);break;}
 return{f,b};
}
int main(){
 std::mt19937 rng(362891);
 std::uniform_real_distribution<float> u(0,1);
 Mix mixers[]={mixmul,mixfma,mixlerp,mixlerpfma};
 for(int m=0;m<4;m++){
  auto mix=mixers[m];uint64_t tests=0,b0bad=0,fade1bad=0,overlaybad=0,replacebad=0,replacepack=0,nonfinitebad=0;
  for(int k=0;k<500000;k++){
   float a=k<15361?float(std::bit_cast<_Float16>(uint16_t(k))):(k%2?half(u(rng)):u(rng));
   float b=k%3?half(u(rng)):u(rng);
   if(!std::isfinite(a)||a<0||a>1)continue;
   float mask=k%4?half(u(rng)):u(rng);
   tests++;
   b0bad+=std::bit_cast<uint32_t>(mix(a,b,0))!=std::bit_cast<uint32_t>(a);
   fade1bad+=std::bit_cast<uint32_t>(mix(a,1,1))!=std::bit_cast<uint32_t>(mix(1,1,1));
   overlaybad+=std::bit_cast<uint32_t>(mask*mix(a,1,1))!=std::bit_cast<uint32_t>(mask*mix(1,1,1));
   float x=mix(a,mask,1),y=mix(1,mask,1);
   replacebad+=x!=y; replacepack+=packed(x)!=packed(y);
  }
  uint64_t mask_edge_bad=0,mask_edge_packbad=0;
  for(int mb=0;mb<=255;mb++)for(int h=0;h<=15360;h++){
   float a=float(std::bit_cast<_Float16>(uint16_t(h))),mask=float(mb)/255.f;
   float x=mix(a,mask,1),y=mix(1,mask,1);
   mask_edge_bad+=x!=y;mask_edge_packbad+=packed(x)!=packed(y);
  }
  std::cout<<"mask_edges "<<m<<" valuebad "<<mask_edge_bad<<" packedbad "<<mask_edge_packbad<<"\n";
  float nan=std::numeric_limits<float>::quiet_NaN();
  nonfinitebad+=std::isnan(mix(.5f,nan,0));nonfinitebad+=std::isnan(mix(nan,1,1));
  std::cout<<"mix "<<m<<" tested "<<tests<<" blend0bad "<<b0bad<<" fade1bad "<<fade1bad<<" overlaybad "<<overlaybad<<" replacebad "<<replacebad<<" replacepackbad "<<replacepack<<" nonfinite "<<nonfinitebad<<"\n";
  assert(!b0bad&&!fade1bad&&!overlaybad);
 }
 // Per-fragment model: half PCF outputs from two cascades; separately compare blend gate and fade gate.
 uint64_t parity=0,blendSkip=0,fadeSkip=0,blendbad=0,fadebad=0,overlaybad=0;
 for(int k=0;k<1000000;k++){
  float far=10+990*u(rng);
  std::array<float,4> split{far*.1f,far*.2f,far*.5f,far};
  int si=k%4;
  float d= k%5==0?std::nextafter(split[si],0.f):k%5==1?std::nextafter(split[si]*.9f,far):k%5==2?split[si]*.9f:far*2*u(rng);
  Choice c=factors(d,split,.8f);
  float a=half(u(rng)),b=half(u(rng)),mask=half(u(rng));
  for(auto mix:mixers){
   float before=mix(a,b,c.blend),after=c.blend==0?a:mix(a,b,c.blend);
   blendbad+=std::bit_cast<uint32_t>(before)!=std::bit_cast<uint32_t>(after);
   // Full-fade normal and overlay paths only; lightmap replace held.
   float native=mix(before,1,c.fade),test=mix(c.fade==1?1.f:after,1,c.fade);
   fadebad+=native!=test;overlaybad+=mask*native!=mask*test;
   parity++;
  }
  blendSkip+=c.blend==0;fadeSkip+=c.fade==1;
 }
 std::cout<<"parity "<<parity<<" blendSkip "<<blendSkip<<" fadeSkip "<<fadeSkip<<" blendbad "<<blendbad<<" fadebad "<<fadebad<<" overlaybad "<<overlaybad<<"\n";assert(!blendbad&&!fadebad&&!overlaybad);
 const int W=1920,H=1080;
 for(float far:{40,100,200})for(int scene=0;scene<6;scene++)for(int wave:{32,64})for(int blendOn:{0,1}){
  std::array<float,4>split{far*.1f,far*.2f,far*.5f,far};uint64_t lanes=0,fade1=0,b0=0,waves=0,base=0,newcalls=0,newwave=0,basewave=0;
  for(int gy=0;gy<H;gy+=8)for(int gx=0;gx<W;gx+=8)for(int st=0;st<64;st+=wave){
   bool any1=false,any2=false;int n=0;
   for(int l=st;l<st+wave;l++){
    int x=gx+l%8,y=gy+l/8;if(x>=W||y>=H)continue;
    float xx=float(x)/W,yy=float(y)/H,d=0;
    switch(scene){
      case 0:d=2+18*yy+2*std::sin(xx*6.28f);break; // indoor close
      case 1:d=2+198*yy*yy;break; // open scene
      case 2:d=3+397*std::pow(yy,3.f);if((x/48+y/72)%5==0)d=3+20*yy;break;// crowded near silhouettes+far landscape
      case 3:d=(hash(x+y*W)&1)?far*.095f:far*1.1f;break;// adversarial alternating near transition/far
      case 4:d=far*.095f;break;// all near blend interval
      case 5:d=far*1.1f;break;// all fully faded
    }
    Choice c=factors(d,split,.8f);lanes++;n++;fade1+=c.fade==1;b0+=c.blend==0;
    bool first=c.fade!=1,second=first&&blendOn&&c.blend!=0;newcalls+=first+second;any1|=first;any2|=second;base+=1+blendOn;
   }
   if(!n)continue;waves++;basewave+=1+blendOn;newwave+=any1+any2;
  }
  std::cout<<"grid "<<far<<" "<<scene<<" "<<wave<<" "<<blendOn<<" "<<lanes<<" "<<fade1<<" "<<b0<<" "<<base<<" "<<newcalls<<" "<<waves<<" "<<basewave<<" "<<newwave<<"\n";
 }
}
