#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <random>
#include <vector>
using V=std::array<double,3>;
using I=int64_t;
V add(V a,V b){for(int k=0;k<3;k++)a[k]+=b[k];return a;}
V sub(V a,V b){for(int k=0;k<3;k++)a[k]-=b[k];return a;}
V mul(V a,double f){for(int k=0;k<3;k++)a[k]*=f;return a;}
struct SAT{
 int w,h;std::vector<V> p;
 SAT(int W,int H,const std::vector<V>&a):w(W),h(H),p(size_t(W+1)*(H+1)){
  for(int y=0;y<h;y++){V s{};for(int x=0;x<w;x++){s=add(s,a[y*w+x]);at(x+1,y+1)=add(s,at(x+1,y));}}
 }
 V &at(int x,int y){return p[size_t(y)*(w+1)+x];}
 V cell(int x0,int y0,int x1,int y1){return add(sub(sub(at(x1,y1),at(x0,y1)),at(x1,y0)),at(x0,y0));}
 V prefix(double x,double y){
  int i=std::min(int(x),w-1),j=std::min(int(y),h-1);double u=x-i,v=y-j;
  return add(add(mul(at(i,j),(1-u)*(1-v)),mul(at(i+1,j),u*(1-v))),
             add(mul(at(i,j+1),(1-u)*v),mul(at(i+1,j+1),u*v)));
 }
 V bilerp(int x,int y,int dw,int dh){
  double x0=double(x)*w/dw,y0=double(y)*h/dh,x1=double(x+1)*w/dw,y1=double(y+1)*h/dh;
  return mul(add(sub(sub(prefix(x1,y1),prefix(x0,y1)),prefix(x1,y0)),prefix(x0,y0)),1/((x1-x0)*(y1-y0)));
 }
 struct Range{int begin,end;I weight;};
 struct Groups{Range r[3];int n=0;};
 static Groups split(int x,int src,int dst){
  I l=I(x)*src, r=I(x+1)*src, a=l/dst, b=(r-1)/dst;
  Groups g;
  if(a==b){g.r[g.n++]={int(a),int(a+1),r-l};return g;}
  if(l%dst !=0){g.r[g.n++]={int(a),int(a+1),(a+1)*dst-l};a++;}
  I full_end=r/dst;
  if(a<full_end)g.r[g.n++]={int(a),int(full_end),dst};
  if(r%dst!=0)g.r[g.n++]={int(full_end),int(full_end+1),r-full_end*dst};
  return g;
 }
 V rational(int x,int y,int dw,int dh){
  Groups gx=split(x,w,dw),gy=split(y,h,dh);V z{};
  for(int i=0;i<gx.n;i++)for(int j=0;j<gy.n;j++){
   auto a=gx.r[i],b=gy.r[j];z=add(z,mul(cell(a.begin,b.begin,a.end,b.end),double(a.weight)*b.weight));
  }
  return mul(z,1/(double(w)*h));
 }
};
V oracle(int w,int h,const std::vector<V>&a,int dw,int dh,int x,int y){
 I x0=I(x)*w,x1=I(x+1)*w,y0=I(y)*h,y1=I(y+1)*h;V v{};
 for(I j=y0/dh;j<=(y1-1)/dh;j++)for(I i=x0/dw;i<=(x1-1)/dw;i++){
  I wx=std::min(x1,(i+1)*dw)-std::max(x0,i*dw);
  I wy=std::min(y1,(j+1)*dh)-std::max(y0,j*dh);
  v=add(v,mul(a[j*w+i],double(wx)*wy));
 }
 return mul(v,1/(double(w)*h));
}
double delta(V a,V b){double e=0;for(int k=0;k<3;k++)e=std::max(e,std::abs(a[k]-b[k]));return e;}
double rough(V n,double base=.2){
 double r=std::sqrt(std::max(0.,n[0]*n[0]+n[1]*n[1]+n[2]*n[2]));
 double variance=0;if(r<1){double r2=r*r,k=(3*r-r*r2)/(1-r2);variance=.25/k;}
 return std::sqrt(base*base+std::min(3*variance,.16));
}
int main(){
 std::mt19937 gen(928361);std::uniform_real_distribution<double> un(-1,1);
 double er=0,eb=0,ef=0,con=0,legacy_max=0;long long cases=0,legacy_zero=0,legacy_wrong=0;
 for(int c=0;c<2200;c++){
  int w=1+gen()%80,h=1+gen()%80,dw=1+gen()%100,dh=1+gen()%100;
  if(c%11==0)w=1;if(c%13==0)h=1;if(c%17==0)dw=1;if(c%19==0)dh=1;
  std::vector<V>a(w*h); V total{};
  for(auto&v:a){double u=un(gen),t=un(gen),l=std::hypot(u,t);if(l>1){u/=l;t/=l;}v={u,t,std::sqrt(std::max(0.,1-u*u-t*t))};total=add(total,v);}
  SAT sat(w,h,a);V sum{};
  for(int y=0;y<dh;y++)for(int x=0;x<dw;x++){
   V o=oracle(w,h,a,dw,dh,x,y),r=sat.rational(x,y,dw,dh),b=sat.bilerp(x,y,dw,dh);
   er=std::max(er,delta(o,r));eb=std::max(eb,delta(o,b));ef=std::max(ef,std::abs(rough(o)-rough(r)));cases++;sum=add(sum,r);
   int fx=x*w/dw,fy=y*h/dh,tx=(x+1)*w/dw-1,ty=(y+1)*h/dh-1;
   if(tx<fx||ty<fy){legacy_zero++;continue;}
   V l{};
   if(fx>0 && fy>0)l=add(l,sat.at(fx,fy));
   if(fy>0 && tx>0)l=sub(l,sat.at(tx+1,fy));
   if(fx>0 && ty>0)l=sub(l,sat.at(fx,ty+1));
   if(ty>0 && tx>0)l=add(l,sat.at(tx+1,ty+1));
   l=mul(l,1./((tx-fx+1)*(ty-fy+1)));
   double e=delta(l,o);legacy_max=std::max(legacy_max,e);if(e>1e-8)legacy_wrong++;
  }
  con=std::max(con,delta(mul(sum,1./(dw*dh)),mul(total,1./(w*h))));
 }
 std::cout<<std::setprecision(12)<<"cases="<<cases<<" rational_error="<<er<<" bilerp_error="<<eb<<" roughness_delta="<<ef<<" conservative_mean_error="<<con<<" legacy_nonempty_wrong="<<legacy_wrong<<" legacy_zero_area="<<legacy_zero<<" legacy_max="<<legacy_max<<"\n";
 for(int w:{1,2,17,1024}){
  int h=w==1024?2:w,dw=32768,dh=32767;std::vector<V>a(w*h);
  for(auto&v:a)v={.6,0,.8};SAT sat(w,h,a);double rerr=0,berr=0,rr=0,br=0;
  for(int i=0;i<10000;i++){
   int x=gen()%dw,y=gen()%dh;V r=sat.rational(x,y,dw,dh),b=sat.bilerp(x,y,dw,dh);
   rerr=std::max(rerr,delta(r,{.6,0,.8}));berr=std::max(berr,delta(b,{.6,0,.8}));rr=std::max(rr,std::abs(rough(r)-.2));br=std::max(br,std::abs(rough(b)-.2));
  }std::cout<<"extreme "<<w<<"x"<<h<<" -> "<<dw<<"x"<<dh<<" rational="<<rerr<<" bilerp="<<berr<<" roughness_rational="<<rr<<" roughness_bilerp="<<br<<"\n";
 }
 for(auto wh:std::array<std::pair<int,int>,3>{{{1024,1024},{1023,1009},{127,71}}}){
  auto[w,h]=wh;std::vector<V>a(w*h);for(auto&v:a)v={.3,.4,std::sqrt(.75)};
  SAT sat(w,h,a);int dw=512,dh=512;volatile double checksum=0;
  for(int method=0;method<3;method++){
   std::vector<double> ms;
   for(int t=0;t<5;t++){auto s=std::chrono::steady_clock::now();
    for(int y=0;y<dh;y++)for(int x=0;x<dw;x++){
     V r=method==0?sat.bilerp(x,y,dw,dh):method==1?sat.rational(x,y,dw,dh):sat.cell(x*w/dw,y*h/dh,(x+1)*w/dw,(y+1)*h/dh);checksum+=r[0];
    }
    auto e=std::chrono::steady_clock::now();ms.push_back(std::chrono::duration<double,std::milli>(e-s).count());
   }
   std::sort(ms.begin(),ms.end());std::cout<<"timing "<<w<<"x"<<h<<" -> "<<dw<<"x"<<dh<<" method="<<method<<" median_ms="<<ms[2]<<" checksum="<<checksum<<"\n";
  }
 }
}
