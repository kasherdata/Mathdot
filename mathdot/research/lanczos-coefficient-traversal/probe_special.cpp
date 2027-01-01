#include <vector>
#include <cmath>
#include <chrono>
#include <iostream>
#include <fstream>
#include <cstring>
#include <algorithm>
#include <cstdint>
#include <array>
#include <random>
using std::vector;
#define MAX(a,b) ((a)>(b)?(a):(b))
#define MIN(a,b) ((a)<(b)?(a):(b))
#define CLAMP(a,l,h) MIN(MAX(a,l),h)
namespace Math {
inline float abs(float x){return std::abs(x);}
inline float sincn(float x){x=(float)3.1415926535897932384626433833*x;return x==0?1:std::sin(x)/x;}
inline int fast_ftoi(float x){return std::rint(x);}
#include "half.inc"
}
enum ImageScaleType{IMAGE_SCALING_INT, IMAGE_SCALING_FLOAT};
#include "bodies.inc"
struct Axis {
 float scale,factor;int half,src,dst;
 vector<int> first,offset;vector<float> kern,sum;
 Axis(int s,int d):scale(float(s)/float(d)),factor(MAX(scale,1)),half(3*factor),src(s),dst(d) {
 first.resize(d);offset.resize(d+1);sum.resize(d);kern.reserve((size_t)d*std::min(s,half*2));
 for(int q=0;q<d;q++){
  float center=(q+0.5f)*scale;
  int a=MAX(0,int32_t(center)-half+1),b=MIN(s-1,int32_t(center)+half);
  first[q]=a;offset[q]=kern.size();float w=0;
  for(int t=a;t<=b;t++){float l=_lanczos((t+0.5f-center)/factor);kern.push_back(l);w+=l;}
  sum[q]=w;
 }offset[d]=kern.size();
 }
};
template<int CC,typename T,ImageScaleType TYPE,int MODE>
__attribute__((noinline)) void cache(const uint8_t* __restrict src,uint8_t* __restrict dst,uint32_t sw,uint32_t sh,uint32_t dw,uint32_t dh){
 const Axis x(sw,dw),y(sh,dh);
 size_t row_size=(size_t)dw*CC;
 vector<float> buffer(row_size*sh),row(row_size);
 for(uint32_t j=0;j<sh;j++){
  const T* __restrict source=(const T*)src+(size_t)j*sw*CC;
  float* __restrict target=buffer.data()+j*row_size;
  for(uint32_t i=0;i<dw;i++){
   float pixel[CC]={};
   for(int t=x.offset[i];t<x.offset[i+1];t++){
    const T* p=source+(x.first[i]+t-x.offset[i])*CC;
    float w=x.kern[t];if constexpr(MODE==3)w/=x.sum[i];
    for(int c=0;c<CC;c++){
     if constexpr(sizeof(T)==2 && TYPE==IMAGE_SCALING_FLOAT)pixel[c]+=Math::half_to_float(p[c])*w;
     else pixel[c]+=p[c]*w;
    }
   }
   for(int c=0;c<CC;c++)target[i*CC+c]=MODE==3?pixel[c]:pixel[c]/x.sum[i];
  }
 }
 for(uint32_t j=0;j<dh;j++){
  std::fill(row.begin(),row.end(),0.f);
  for(int t=y.offset[j];t<y.offset[j+1];t++){
   float w=y.kern[t];if constexpr(MODE==3)w/=y.sum[j];
   const float* __restrict p=buffer.data()+(size_t)(y.first[j]+t-y.offset[j])*row_size;
   for(size_t i=0;i<row_size;i++)row[i]+=p[i]*w;
  }
  T* __restrict d=(T*)dst+j*row_size;
  for(size_t i=0;i<row_size;i++){
   float v=MODE==3?row[i]:row[i]/y.sum[j];
   if constexpr(sizeof(T)==1)d[i]=CLAMP(Math::fast_ftoi(v),0,255);
   else if constexpr(sizeof(T)==2){if constexpr(TYPE==IMAGE_SCALING_FLOAT)d[i]=Math::make_half_float(v);else d[i]=CLAMP(Math::fast_ftoi(v),0,65535);}
   else d[i]=v;
  }
 }
}
struct C{uint32_t k,c,w,h,W,H;vector<uint8_t> in;int bpp(){return k==0?1:k==1?4:2;}};
template<int CC,typename T,ImageScaleType TYPE> void run(C& c,int mode, vector<uint8_t>& out){
 auto a=c.in.data(),b=out.data();
 switch(mode){
 case 0:source<CC,T,TYPE>(a,b,c.w,c.h,c.W,c.H);break;
 case 1:hoist<CC,T,TYPE>(a,b,c.w,c.h,c.W,c.H);break;
 case 2:cache<CC,T,TYPE,2>(a,b,c.w,c.h,c.W,c.H);break;
 case 3:cache<CC,T,TYPE,3>(a,b,c.w,c.h,c.W,c.H);break;
 }
}
template<int CC> void dispatch(C&c,int mode,vector<uint8_t>&out){
 switch(c.k){case 0:run<CC,uint8_t,IMAGE_SCALING_INT>(c,mode,out);break;case 1:run<CC,float,IMAGE_SCALING_FLOAT>(c,mode,out);break;case 2:run<CC,uint16_t,IMAGE_SCALING_FLOAT>(c,mode,out);break;case 3:run<CC,uint16_t,IMAGE_SCALING_INT>(c,mode,out);break;}
}
vector<uint8_t> gen(C&c,int mode){
 vector<uint8_t> out((size_t)c.W*c.H*c.c*c.bpp());
 switch(c.c){case 1:dispatch<1>(c,mode,out);break;case 2:dispatch<2>(c,mode,out);break;case 3:dispatch<3>(c,mode,out);break;case 4:dispatch<4>(c,mode,out);break;}
 return out;
}
long dif(const vector<uint8_t>&a,const vector<uint8_t>&b,int bp){long n=0;for(size_t i=0;i<a.size();i+=bp)n+=memcmp(a.data()+i,b.data()+i,bp)!=0;return n;}
int main(int argc,char**argv){
 std::ifstream f(argv[1],std::ios::binary),native(argv[2],std::ios::binary);
 long count[4]={},diff[4][4]={},cases[4]={}; long classdiff[4]={},non_nan_bitdiff[4]={};C c;
 while(f.read((char*)&c.k,24)){
 int bp=c.bpp();c.in.resize((size_t)c.w*c.h*c.c*bp);f.read((char*)c.in.data(),c.in.size());auto a=gen(c,0);
 vector<uint8_t> n(a.size());native.read((char*)n.data(),n.size());diff[c.k][0]+=dif(a,n,bp);
 for(int m=0;m<4;m++){
  auto q=m==0?n:gen(c,m);
  if(m>0)diff[c.k][m]+=dif(a,q,bp);
  if(c.k==1)for(size_t i=0;i<a.size();i+=4){
    float x,y;memcpy(&x,a.data()+i,4);memcpy(&y,q.data()+i,4);
    if(std::isnan(x)!=std::isnan(y)||std::isinf(x)!=std::isinf(y)||(std::isinf(x)&&std::isinf(y)&&std::signbit(x)!=std::signbit(y)))classdiff[m]++;
    if(!std::isnan(x)&&!std::isnan(y)&&memcmp(a.data()+i,q.data()+i,4)!=0)non_nan_bitdiff[m]++;
  }
 }
 count[c.k]+=a.size()/bp;cases[c.k]++;
 }
 for(int k=0;k<4;k++){std::cout<<"kind "<<k<<" cases "<<cases[k]<<" scalars "<<count[k]<<" native/hoist/cache/normalized diff ";for(auto d:diff[k])std::cout<<d<<" ";std::cout<<"\n";}
 std::cout<<"F32 classification diff ";for(auto d:classdiff)std::cout<<d<<" ";std::cout<<" non-NaN both bitdiff ";for(auto d:non_nan_bitdiff)std::cout<<d<<" ";std::cout<<"\n";
 if(argc>3)return 0;
 std::mt19937 rng(99117);uint64_t check=0;
 std::array<std::array<int,4>,8> sizes={{{64,64,128,128},{512,512,1024,1024},{1024,1024,512,512},{1024,1024,1031,1023},{1024,256,333,768},{256,1024,768,333},{2048,2048,257,257},{2048,32,17,1024}}};
 for(int k:{0,1})for(size_t group=0;group<sizes.size();group++){
 auto d=sizes[group];C c{(uint32_t)k,4,(uint32_t)d[0],(uint32_t)d[1],(uint32_t)d[2],(uint32_t)d[3],{}};int bp=c.bpp();c.in.resize((size_t)c.w*c.h*c.c*bp);
 if(k==0)for(auto &b:c.in)b=rng();else for(size_t i=0;i<c.in.size();i+=4){float v=float(rng()%100000)/10000.f-3;memcpy(c.in.data()+i,&v,4);}
 auto a=gen(c,0);std::cout<<"bench parity "<<k<<" "<<group<<" "<<dif(a,gen(c,1),bp)<<" "<<dif(a,gen(c,2),bp)<<"\n";
 for(int rep=0;rep<5;rep++)for(int m=0;m<3;m++){int mode=rep%2?2-m:m;auto start=std::chrono::steady_clock::now();auto out=gen(c,mode);check+=out[out.size()/2];std::cout<<"bench "<<k<<" "<<group<<" "<<rep<<" "<<mode<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()<<"\n";}
 }
 std::cout<<"checksum "<<check<<"\n";
}
