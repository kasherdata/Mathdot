#include "../../../core/io/image_alpha_edge_math.h"
#include <chrono>
#include <cstdlib>
#include <iostream>
#include <random>
#include <string>
#include <vector>
using Bytes=std::vector<uint8_t>;
using namespace ImageAlphaEdgeMath;
// Independent reproduction of exact legacy stable square loop, including snapshot.
static void legacy(Bytes &dst,int w,int h){const Bytes src=dst;for(int y=0;y<h;y++)for(int x=0;x<w;x++){size_t p=(size_t(y)*w+x)*4;if(src[p+3]>=20)continue;int best=0x7fffffff;size_t donor=0;for(int sy=std::max(0,y-4);sy<=std::min(h-1,y+4);sy++)for(int sx=std::max(0,x-4);sx<=std::min(w-1,x+4);sx++){int d=(sy-y)*(sy-y)+(sx-x)*(sx-x);if(d>=best)continue;size_t q=(size_t(sy)*w+sx)*4;if(src[q+3]<20)continue;best=d;donor=q;}if(best!=0x7fffffff)std::memcpy(dst.data()+p,src.data()+donor,3);}}
static void sep(Bytes &v,int w,int h){std::vector<int8_t> ring(cache_size(w,h));row_cache(v.data(),w,h,ring.data());}
static void exact(Bytes &v,int w,int h){auto c=choose_search(v.data(),w,h);if(c==Search::ROW_CACHE)sep(v,w,h);else if(c==Search::DIRECT)direct(v.data(),w,h);}
static Bytes fixture(int w,int h,std::mt19937 &rng,int pattern){Bytes v(size_t(w)*h*4);for(int y=0;y<h;y++)for(int x=0;x<w;x++){size_t p=(size_t(y)*w+x)*4;for(int c=0;c<3;c++)v[p+c]=uint8_t(rng());uint32_t r=rng()%1000;bool opaque=false;switch(pattern){case 0:opaque=true;break;case 1:opaque=r>=10;break;case 2:opaque=r>=100;break;case 3:opaque=r>=500;break;case 4:opaque=r<10;break;case 5:opaque=false;break;case 6:opaque=((x/std::max(1,w/16))+(y/std::max(1,h/16)))%2;break;case 7:opaque=(x-w/2)*(int64_t(x)-w/2)+(y-h/2)*(int64_t(y)-h/2)<int64_t(std::min(w,h)/3)*std::min(w,h)/3;break;case 8:opaque=(x+y)%2;break;case 9:opaque=r>=20;break;case 10:opaque=r>=40;break;case 11:opaque=r>=60;break;case 12:opaque=!(x==w/2&&y==h/2);break;case 13:opaque=x==w/2&&y==h/2;break;default:opaque=r>=uint32_t((pattern-14)*60);}v[p+3]=opaque?uint8_t(20+rng()%236):uint8_t(rng()%20);}return v;}
static void compare(Bytes a,int w,int h){auto b=a,c=a,d=a;legacy(a,w,h);exact(b,w,h);sep(c,w,h);direct(d.data(),w,h);if(a!=b||a!=c||a!=d){std::cerr<<"BYTE MISMATCH "<<w<<"x"<<h<<"\n";std::exit(1);}}
static double median_ms(const Bytes &src,int w,int h,void(*fn)(Bytes&,int,int),const Bytes &expect){std::vector<double> t;for(int i=0;i<3;i++){Bytes a=src;auto t0=std::chrono::steady_clock::now();fn(a,w,h);auto t1=std::chrono::steady_clock::now();if(a!=expect)std::exit(2);t.push_back(std::chrono::duration<double,std::milli>(t1-t0).count());}std::sort(t.begin(),t.end());return t[1];}
int main(){std::mt19937 rng(513004);uint64_t n=0;
 for(int i=0;i<6000;i++){int w=1+rng()%47,h=1+rng()%47;auto v=fixture(w,h,rng,rng()%30);compare(v,w,h);n+=size_t(w)*h;}
 for(int mask=0;mask<4096;mask++){Bytes a(12*4);for(int i=0;i<12;i++){a[i*4]=i*17;a[i*4+1]=i*9;a[i*4+2]=i*11;a[i*4+3]=(mask>>i)&1?20:19;}compare(a,4,3);n+=12;}
 for(int dy=-5;dy<=5;dy++)for(int dx=-5;dx<=5;dx++)for(int alpha:{19,20,21,255}){Bytes a(11*11*4+17,0);for(size_t j=0;j<a.size();j+=4)a[j]=17;size_t q=(size_t(5+dy)*11+5+dx)*4;a[q]=201;a[q+1]=31;a[q+2]=77;a[q+3]=alpha;compare(a,11,11);legacy(a,11,11);if(dx||dy){size_t p=(5*11+5)*4;bool good=alpha>=20&&std::abs(dx)<=4&&std::abs(dy)<=4;if(a[p]!=(good?201:17)||a[p+3]!=0)return 3;}n+=121;}
 if(cache_size(16777216,1)!=16777216||cache_size(16777216,16)!=size_t(9)*16777216)return 4;
 std::cout<<"Byte-exact actual proposed kernel: 6000 randomized, 4096 exhaustive masks, 484 explicit radius/threshold/mip-tail fixtures, "<<n<<" base pixels.\n";
 const char* names[]={"opaque","1% transparent","10% transparent","50% transparent","1% donors","all transparent","block atlas","circle sprite","checkerboard","2% transparent","4% transparent","6% transparent","single transparent","single donor"};
 auto bench=[&](int w,int h,int i){auto a=fixture(w,h,rng,i),e=a;legacy(e,w,h);double old=median_ms(a,w,h,legacy,e),current=median_ms(a,w,h,exact,e);std::cout<<w<<"x"<<h<<","<<names[i]<<",legacy="<<old<<",candidate="<<current<<",speedup="<<old/current<<"\n";};
 for(int s:{8,32,256,1024,2048})for(int i=0;i<14;i++)bench(s,s,i);
 for(auto d:{std::array<int,2>{1,32768},std::array<int,2>{32768,1},std::array<int,2>{2,32768},std::array<int,2>{32768,2},std::array<int,2>{3,16384},std::array<int,2>{16384,3},std::array<int,2>{32768,9},std::array<int,2>{16384,17}})for(int i:{0,1,3,7,12,13})bench(d[0],d[1],i);
}
