#include <array>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <algorithm>
#include <limits>
#include <vector>
struct V{long double x,y,w;};struct F{float x,y,w;};
struct UV{long double x,y;};struct UF{float x,y;};
struct Case{V prev,cur,delta;UV jprev,jcur;bool direct_provenance;};
F f(V a){return{float(a.x),float(a.y),float(a.w)};}
V add(V a,V b){return{a.x+b.x,a.y+b.y,a.w+b.w};}
V mul(V a,long double b){return{a.x*b,a.y*b,a.w*b};}
V jitter(V a,UV j){return{a.x+j.x*a.w,a.y+j.y*a.w,a.w};}
UF ordinary(F p,F c,UF jp,UF jc){return{.5f*((p.x/p.w-jp.x)-(c.x/c.w-jc.x)),.5f*((p.y/p.w-jp.y)-(c.y/c.w-jc.y))};}
UF cross_rounded(F p,F c){float dx=p.x-c.x,dy=p.y-c.y,dw=p.w-c.w;return{.5f*std::fma(-c.x/c.w,dw,dx)/p.w,.5f*std::fma(-c.y/c.w,dw,dy)/p.w};}
UF delta_method(F c,F d){float p=c.w+d.w;return{.5f*std::fma(-c.x/c.w,d.w,d.x)/p,.5f*std::fma(-c.y/c.w,d.w,d.y)/p};}
UF rounded_double(F p,F c){return{float(.5*(double(p.x)/p.w-double(c.x)/c.w)),float(.5*(double(p.y)/p.w-double(c.y)/c.w))};}
UV ref(Case q){return{.5L*(q.prev.x/q.prev.w-q.cur.x/q.cur.w),.5L*(q.prev.y/q.prev.w-q.cur.y/q.cur.w)};}
float half(float x){return float((_Float16)x);}
bool good(F a){return std::isfinite(a.x)&&std::isfinite(a.y)&&std::isfinite(a.w);}
bool eligible(Case q,F c,F d){
 float pw=c.w+d.w;
 return q.direct_provenance&&good(c)&&good(d)&&c.w>=.01f&&pw>=.01f&&
 std::abs(c.x/c.w)<=2&&std::abs(c.y/c.w)<=2&&std::abs(d.w)<=.25f*c.w&&
 std::abs(d.x)<=.25f*c.w&&std::abs(d.y)<=.25f*c.w;
}
struct RNG{uint32_t x;long double next(){x^=x<<13;x^=x>>17;x^=x<<5;return (long double)x/4294967296.L;}};
Case make(int seed,int family){
 RNG r{uint32_t(seed)};long double w=std::pow(10.L,-1.L+3*r.next()),nx=(r.next()-.5L)*1.8L,ny=(r.next()-.5L)*1.8L;
 long double scale=family==0?0:family==1?std::pow(10.L,-9.L+4*r.next()):family==2?std::pow(10.L,-5.L+3*r.next()):family==3?std::pow(10.L,-5.L+3*r.next()):.01L+.2L*r.next();
 V cur{nx*w,ny*w,w};long double dw=scale*w*(2*r.next()-1),dx=scale*w*(2*r.next()-1),dy=scale*w*(2*r.next()-1);
 if(family==0)dx=dy=dw=0;
 if(family==3){dx=nx*dw+scale*w*1e-5L*(2*r.next()-1);dy=ny*dw+scale*w*1e-5L*(2*r.next()-1);}
 if(family==5){w=.001L+ .002L*r.next();cur={nx*w,ny*w,w};dx=w*.01L;dy=0;dw=-2*w;}
 V d{dx,dy,dw};V prev=add(cur,d);
 UV jp{(r.next()-.5L)/1000,(r.next()-.5L)/1000},jc{(r.next()-.5L)/1000,(r.next()-.5L)/1000};
 return{prev,cur,d,jp,jc,family!=6};
}
struct Stat{long double sq=0,max=0,halfSq=0,halfMax=0;long long halfZero=0,improve=0,worse=0,n=0;};
long double error(UF v,UV ref,bool h){long double x=h?half(v.x):v.x,y=h?half(v.y):v.y;return std::hypot((x-ref.x)*3840,(y-ref.y)*2160);}
void accum(Stat& s,UF v,UV r,UF b){auto e=error(v,r,false),eh=error(v,r,true),base=error(b,r,true);s.sq+=e*e;s.max=std::max(s.max,e);s.halfSq+=eh*eh;s.halfMax=std::max(s.halfMax,eh);s.halfZero+=(half(v.x)==0&&half(v.y)==0&&(r.x!=0||r.y!=0));s.improve+=eh<base;s.worse+=eh>base;s.n++;}
void show(Stat s){std::cout<<"{\"n\":"<<s.n<<",\"rmse_px\":"<<std::sqrt(s.sq/s.n)<<",\"max_px\":"<<s.max<<",\"half_rmse_px\":"<<std::sqrt(s.halfSq/s.n)<<",\"half_max_px\":"<<s.halfMax<<",\"half_zero\":"<<s.halfZero<<",\"half_improve\":"<<s.improve<<",\"half_worse\":"<<s.worse<<"}";}
int main(){std::cout<<std::setprecision(12)<<"{\"rows\":[";
 for(int fam=0;fam<7;fam++){std::array<Stat,5> st{};int refusals=0;
  for(int i=1;i<=20000;i++){auto q=make(i*319+fam*31,fam);auto cur=f(q.cur),prev=f(q.prev),d=f(q.delta);UF jp{float(q.jprev.x),float(q.jprev.y)},jc{float(q.jcur.x),float(q.jcur.y)};
   UF base=ordinary(f(jitter(q.prev,q.jprev)),f(jitter(q.cur,q.jcur)),jp,jc);
   bool ok=eligible(q,cur,d);if(!ok)refusals++;
   UF ideal32=ordinary(prev,cur,{0,0},{0,0}),better=cross_rounded(prev,cur),dbl=rounded_double(prev,cur),candidate=ok?delta_method(cur,d):base;
   if(!ok&&(candidate.x!=base.x||candidate.y!=base.y))return 2;
   if(fam>=5)continue; // explicit invalid/fallback controls not error benchmarks
   auto rr=ref(q);
   accum(st[0],base,rr,base);accum(st[1],ideal32,rr,base);accum(st[2],better,rr,base);accum(st[3],dbl,rr,base);accum(st[4],candidate,rr,base);
  }
  if(fam){std::cout<<",";} std::cout<<"{\"family\":"<<fam<<",\"refused\":"<<refusals;
  if(fam<5){std::cout<<",\"ordinary\":";show(st[0]);std::cout<<",\"unjittered\":";show(st[1]);std::cout<<",\"cross_rounded\":";show(st[2]);std::cout<<",\"rounded_double\":";show(st[3]);std::cout<<",\"delta\":";show(st[4]);}
  std::cout<<"}";
 }std::cout<<"]}\n";
}
