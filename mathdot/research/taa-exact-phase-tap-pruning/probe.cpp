#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>
#include <string>
#include <limits>
#include <cassert>
using std::clamp;
struct Axis {float f,w0,w12,w3,p0,p12,p3;};
Axis axis(float uv,float res){
 float sample_pos=uv*res;
 float t1=std::floor(sample_pos-0.5f)+0.5f;
 float f=sample_pos-t1;
 float w0=f*(-0.5f+f*(1.0f-0.5f*f));
 float w1=1.0f+f*f*(-2.5f+1.5f*f);
 float w2=f*(0.5f+f*(2.0f-1.5f*f));
 float w3=f*f*(-0.5f+0.5f*f);
 float w12=w1+w2;
 float off=w2/(w1+w2);
 return{f,w0,w12,w3,(t1-1.0f)/res,(t1+off)/res,(t1+2.0f)/res};
}
int category(Axis x,Axis y){bool a=x.w0==0&&x.w3==0,b=y.w0==0&&y.w3==0;return int(a)+2*int(b);}
uint32_t hash(uint32_t x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
float tex(int x,int y,int c,int w,int h,int type){
 x=clamp(x,0,w-1);y=clamp(y,0,h-1);
 float r=float(hash(uint32_t(x)*73856093u^uint32_t(y)*19349663u^uint32_t(c)*83492791u)&65535)/65535.f;
 switch(type){
 case 0:return float((_Float16)(r*8));
 case 1:return ((x+y+c)%2)?65504.f:0;
 case 2:return x==w/2&&y==h/2?65504.f:0;
 case 3:return x<w/2?float(c):float(c+5);
 case 4:return float((_Float16)((r-.5f)*131008.f));
 case 5:return ((x+y+c)%2)?-0.f:+0.f;
 case 6:return 0.5f;
 default:return (x%5==0)?std::numeric_limits<float>::infinity():0.1f;
 }
}
float sample(float u,float v,int c,int W,int H,int type,int q){
 float px=u*W-.5f,py=v*H-.5f;
 int x=int(std::floor(px)),y=int(std::floor(py));
 float fx=px-x,fy=py-y;
 if(q){fx=std::round(fx*q)/q;fy=std::round(fy*q)/q;}
 float a=tex(x,y,c,W,H,type),b=tex(x+1,y,c,W,H,type);
 float d=tex(x,y+1,c,W,H,type),e=tex(x+1,y+1,c,W,H,type);
 float ab=a*(1-fx)+b*fx,de=d*(1-fx)+e*fx;
 return ab*(1-fy)+de*fy;
}
float resolve(Axis x,Axis y,int c,int W,int H,int type,int q,bool prune){
 std::array<float,3> px{x.p0,x.p12,x.p3},py{y.p0,y.p12,y.p3},wx{x.w0,x.w12,x.w3},wy{y.w0,y.w12,y.w3};
 bool ax=x.w0==0&&x.w3==0,ay=y.w0==0&&y.w3==0;
 float acc=0.f;
 for(int j=0;j<3;j++)for(int i=0;i<3;i++){
  if(prune&&((ax&&i!=1)||(ay&&j!=1)))continue;
  acc+=sample(px[i],py[j],c,W,H,type,q)*wx[i]*wy[j];
 }
 return std::max(acc,0.f);
}
float half(float x){return float((_Float16)x);}
int main(){
 std::mt19937 rng(1128347);auto rnd=[&](int a,int b){return std::uniform_int_distribution<int>(a,b)(rng);};
 uint64_t eligible=0,compared=0,diff=0,zero_sign=0,invaliddiff=0,invalidcount=0;
 for(int type=0;type<8;type++)for(int q:{0,256,1024})for(int k=0;k<12000;k++){
   int W=rnd(19,2048),H=rnd(19,2048),i=rnd(-1,W),j=rnd(-1,H);
   float u=(float(i)+.5f)/W,v=(float(j)+.5f)/H;
   switch(k%5){case 0:break;case 1:u+=half(.25f/W);break;case 2:v+=half(.375f/H);break;case 3:v+=half(.6f/H);u+=half(.25f/W);break;case 4:u+=half(float(rnd(-4,4))/W);v+=half(float(rnd(-4,4))/H);break;}
   auto x=axis(u,W),y=axis(v,H);int cat=category(x,y);
   if(type<7)eligible+=cat!=0;
   for(int c=0;c<3;c++){
    float a=resolve(x,y,c,W,H,type,q,false),b=resolve(x,y,c,W,H,type,q,true);
    if(type==7){invalidcount++;invaliddiff+=std::isnan(a)!=std::isnan(b)||(!std::isnan(a)&&!std::isnan(b)&&a!=b);continue;}
    compared++;auto ab=std::bit_cast<uint32_t>(a),bb=std::bit_cast<uint32_t>(b);
    diff+=ab!=bb&&a!=b;zero_sign+=ab!=bb&&a==b;
   }
 }
 std::cout<<"parity eligible "<<eligible<<" compared "<<compared<<" value_diff "<<diff<<" zero_sign_diff "<<zero_sign<<" invalid_count "<<invalidcount<<" invalid_diff "<<invaliddiff<<"\n";
 assert(!diff);
 const int T[4]={9,3,3,1};
 for(auto [W,H]:std::vector<std::pair<int,int>>{{1280,720},{1920,1080},{2560,1440},{3840,2160},{3440,1440},{1919,1079}}){
  for(int mode=0;mode<8;mode++)for(int wave:{32,64}){
   uint64_t cats[4]={},waves=0,source=0,divergent=0,uniform=0,branch_per_tap=0,lanetaps=0;
   // TAA workgroups 8x8; row-major lane packing proxy. Real subgroup assignment must be measured.
   for(int gy=0;gy<H;gy+=8)for(int gx=0;gx<W;gx+=8)for(int start=0;start<64;start+=wave){
    int mask=0,valid=0;
    for(int local=start;local<start+wave;local++){
     int x=gx+(local%8),y=gy+(local/8);if(x>=W||y>=H)continue;
     float u=(float(x)+.5f)/W,v=(float(y)+.5f)/H,vx=0,vy=0;
     bool central=x>=W/4&&x<W*3/4&&y>=H/4&&y<H*3/4;
     switch(mode){
       case 0:break; // zero motion
       case 1:vx=.25f/W;vy=.37f/H;break; // two-axis pan
       case 2:vx=.25f/W;break; // x-only pan
       case 3:vx=1.f/W;vy=1.f/H;break; // integer pixel with half normalized storage
       case 4:if(central){vx=.25f/W;vy=.37f/H;}break; // coherent moving island
       case 5:if((hash(x+y*W)&3)==0){vx=.25f/W;vy=.37f/H;}break; // incoherent movement
       case 6:vx=1e-7f;vy=-1e-7f;break; // tiny nonzero jitter subtraction residual
       case 7:if(central){vx=std::sin(float(x)*.013f)*.6f/W;vy=std::sin(float(y)*.01f)*.6f/H;}break;
     }
     auto a=axis(u+half(vx),W),b=axis(v+half(vy),H);int cat=category(a,b);
     cats[cat]++;valid++;mask|=1<<cat;lanetaps+=T[cat];
    }
    if(!valid)continue;waves++;source+=9;
    for(int cat=0;cat<4;cat++)if(mask&(1<<cat))divergent+=T[cat];
    bool allx=(mask&((1<<0)|(1<<2)))==0,ally=(mask&((1<<0)|(1<<1)))==0;
    uniform+=allx?(ally?1:3):(ally?3:9);
    // Cost in texture instruction groups if shared center and condition each outer sample.
    branch_per_tap+=1+((mask&3)?2:0)+((mask&5)?2:0)+((mask&1)?4:0);
   }
   std::cout<<"grid "<<W<<" "<<H<<" "<<mode<<" "<<wave<<" "<<cats[0]<<" "<<cats[1]<<" "<<cats[2]<<" "<<cats[3]<<" "<<waves<<" "<<source<<" "<<lanetaps<<" "<<divergent<<" "<<uniform<<" "<<branch_per_tap<<"\n";
  }
 }
}
