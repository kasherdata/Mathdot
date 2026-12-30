#include <array>
#include <algorithm>
#include <bit>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>
using Half=uint16_t;
using Pixel=std::array<Half,4>;
using F=std::array<float,4>;
constexpr float weights[7]={.071303f,.131514f,.189879f,.214607f,.189879f,.131514f,.071303f};
Half h(float v){return std::bit_cast<Half>((_Float16)v);}
float f(Half v){return float(std::bit_cast<_Float16>(v));}
struct Volume {int w,h,d; std::vector<Pixel> v; Volume(int a,int b,int c):w(a),h(b),d(c),v(a*b*c){} Pixel& at(int x,int y,int z){return v[(z*h+y)*w+x];} Pixel get(int x,int y,int z) const{return v[(z*h+std::clamp(y,0,h-1))*w+std::clamp(x,0,w-1)];}};
struct Counts{uint64_t reads=0,writes=0,sharedWrites=0,sharedReads=0;};
void add(F&sum,Pixel p,int t){for(int c=0;c<4;c++)sum[c]+=f(p[c])*weights[t];}
Pixel pack(F sum){Pixel p; for(int c=0;c<4;c++) p[c]=h(sum[c]);return p;}
Volume baseline(const Volume& a,int axis,Counts& c){Volume o(a.w,a.h,a.d);for(int z=0;z<a.d;z++)for(int y=0;y<a.h;y++)for(int x=0;x<a.w;x++){F s{};for(int k=-3;k<=3;k++){add(s,a.get(x+(axis==0?k:0),y+(axis==1?k:0),z),k+3);c.reads++;}o.at(x,y,z)=pack(s);c.writes++;}return o;}
Volume tiled(const Volume& a,int axis,Counts& c){Volume o(a.w,a.h,a.d);int tw=axis==0?14:8,th=axis==1?14:8;for(int z=0;z<a.d;z++)for(int by=0;by<a.h;by+=8)for(int bx=0;bx<a.w;bx+=8){Pixel tile[112];for(int j=0;j<th;j++)for(int i=0;i<tw;i++){tile[j*tw+i]=a.get(bx+i-(axis==0?3:0),by+j-(axis==1?3:0),z);c.reads++;c.sharedWrites++;}for(int y=0;y<8&&by+y<a.h;y++)for(int x=0;x<8&&bx+x<a.w;x++){F s{};for(int k=0;k<7;k++){add(s,tile[(y+(axis==1?k:0))*tw+x+(axis==0?k:0)],k);c.sharedReads++;}o.at(bx+x,by+y,z)=pack(s);c.writes++;}}return o;}
Volume fused(const Volume& a,Counts& c,bool roundMid=true){Volume o(a.w,a.h,a.d);for(int z=0;z<a.d;z++)for(int by=0;by<a.h;by+=8)for(int bx=0;bx<a.w;bx+=8){Pixel tile[196];F mid[112];for(int y=0;y<14;y++)for(int x=0;x<14;x++){tile[y*14+x]=a.get(bx+x-3,by+y-3,z);c.reads++;c.sharedWrites++;}for(int y=0;y<14;y++)for(int x=0;x<8;x++){F s{};for(int k=0;k<7;k++){add(s,tile[y*14+x+k],k);c.sharedReads++;}if(roundMid){auto p=pack(s);for(int i=0;i<4;i++)s[i]=f(p[i]);}mid[y*8+x]=s;c.sharedWrites++;}for(int y=0;y<8&&by+y<a.h;y++)for(int x=0;x<8&&bx+x<a.w;x++){F s{};for(int k=0;k<7;k++){for(int i=0;i<4;i++)s[i]+=mid[(y+k)*8+x][i]*weights[k];c.sharedReads++;}o.at(bx+x,by+y,z)=pack(s);c.writes++;}}return o;}
uint64_t diff(const Volume&a,const Volume&b,double&maxerr){uint64_t n=0;for(size_t i=0;i<a.v.size();i++)for(int j=0;j<4;j++){if(a.v[i][j]!=b.v[i][j]){n++;maxerr=std::max(maxerr,std::abs(double(f(a.v[i][j]))-f(b.v[i][j])));}}return n;}
int main(){
std::mt19937 gen(91832);std::uniform_real_distribution<float> u(0,1); uint64_t total=0,dt=0,df=0,ds=0;double et=0,ef=0,es=0;
for(auto dims:std::vector<std::array<int,3>>{{1,1,1},{1,5,2},{2,11,3},{7,9,5},{8,8,4},{9,17,6},{16,16,8},{31,47,9},{64,48,16},{160,96,32},{128,128,64}}){
for(int type=0;type<5;type++){
auto[w,ht,d]=dims;Volume a(w,ht,d);for(int z=0;z<d;z++)for(int y=0;y<ht;y++)for(int x=0;x<w;x++)for(int i=0;i<4;i++){float v=0;switch(type){case 0:v=.001f*std::pow(2.f,20*u(gen));break;case 1:v=((x+y+z+i)%2)?65504.f:0.f;break;case 2:v=(x==w/2&&y==ht/2)?(i==3?10:20000):0;break;case 3:v=std::exp(-.02f*((x-w*.4f)*(x-w*.4f)+(y-ht*.6f)*(y-ht*.6f)))*(i==3?.3f:15.f)+.00001f*u(gen);break;default:v=std::ldexp(1.f,-24+(gen()%20));}a.at(x,y,z)[i]=h(v);}
Counts b,t,g,n;auto ref=baseline(baseline(a,0,b),1,b),tile=tiled(tiled(a,0,t),1,t),fu=fused(a,g),neg=fused(a,n,false);
auto x=diff(ref,tile,et),y=diff(ref,fu,ef),zz=diff(ref,neg,es);dt+=x;df+=y;ds+=zz;total+=ref.v.size()*4;
if(type==0)std::cout<<"size "<<w<<" "<<ht<<" "<<d<<" baseline "<<b.reads<<" "<<b.writes<<" tiled "<<t.reads<<" "<<t.writes<<" fused "<<g.reads<<" "<<g.writes<<" shared "<<t.sharedReads<<" "<<t.sharedWrites<<" "<<g.sharedReads<<" "<<g.sharedWrites<<"\n";
}}
std::cout<<"components "<<total<<" tiled_mismatch "<<dt<<" fused_mismatch "<<df<<" unrounded_control "<<ds<<" max_errors "<<et<<" "<<ef<<" "<<es<<"\n";assert(!dt&&!df&&ds);
}

