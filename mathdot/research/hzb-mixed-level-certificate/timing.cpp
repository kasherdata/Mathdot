#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <iomanip>
#include <vector>
struct Level{int w,h;std::vector<float>d;}; using HZ=std::vector<Level>;
struct Rect{float x0,y0,x1,y1,D;};
struct Bounds{int x0,y0,x1,y1;};
Bounds box(Rect r,int w,int h){return{std::clamp(int(r.x0*w-1),0,w-1),std::clamp(int(r.y0*h-1),0,h-1),std::clamp(int(r.x1*w+1),0,w-1),std::clamp(int(r.y1*h+1),0,h-1)};}
int lod(const HZ&a,Rect r){float s=std::max((r.x1-r.x0)*a[0].w,(r.y1-r.y0)*a[0].h);return std::clamp(int(std::ceil(std::log2(s))),0,int(a.size())-1);}
bool old(const HZ&a,Rect r){int samples=0;for(int l=lod(a,r);l>=0;l--){const auto &v=a[l];Bounds b=box(r,v.w,v.h);samples+=(b.x1-b.x0+1)*(b.y1-b.y0+1);if(samples>512)return false;bool vis=false;for(int y=b.y0;y<=b.y1&&!vis;y++)for(int x=b.x0;x<=b.x1;x++)if(v.d[y*v.w+x]>r.D){vis=true;break;}if(!vis)return true;}return false;}
bool oracle(const HZ&a,Rect r){const auto &v=a[0];Bounds b=box(r,v.w,v.h);for(int y=b.y0;y<=b.y1;y++)for(int x=b.x0;x<=b.x1;x++)if(v.d[y*v.w+x]>r.D)return false;return true;}
struct State{const HZ &a;Bounds q;float D;int seen,W,H,visits=1;};
bool visit(State&s,int x,int y,int k){if(s.visits==512)return false;++s.visits;const auto &v=s.a[k];int u=1<<k,bx0=x*u,by0=y*u,bx1=x==v.w-1?s.W-1:(x+1)*u-1,by1=y==v.h-1?s.H-1:(y+1)*u-1;
 if(bx0>s.q.x1||by0>s.q.y1||bx1<s.q.x0||by1<s.q.y0)return true;
 if(k==0&&y*s.W+x==s.seen)return true;
 if(v.d[y*v.w+x]<=s.D)return true;if(!k)return false;const auto&p=s.a[k-1];int xx1=x==v.w-1?p.w-1:std::min(p.w-1,2*x+1),yy1=y==v.h-1?p.h-1:std::min(p.h-1,2*y+1);
 for(int yy=2*y;yy<=yy1;yy++)for(int xx=2*x;xx<=xx1;xx++)if(!visit(s,xx,yy,k-1))return false;return true;}
bool mixed(const HZ&a,Rect r){int W=a[0].w,H=a[0].h;Bounds q=box(r,W,H);int seen=((q.y0+q.y1)>>1)*W+((q.x0+q.x1)>>1);if(a[0].d[seen]>r.D)return false;State s{a,q,r.D,seen,W,H};int l=lod(a,r),u=1<<l,w=a[l].w,h=a[l].h;for(int y=std::min(h-1,q.y0/u);y<=std::min(h-1,q.y1/u);y++)for(int x=std::min(w-1,q.x0/u);x<=std::min(w-1,q.x1/u);x++)if(!visit(s,x,y,l))return false;return true;}
HZ mips(Level v){HZ a;a.push_back(std::move(v));do{auto &p=a.back();Level v{std::max(1,p.w>>1),std::max(1,p.h>>1),{}};v.d.resize(v.w*v.h);for(int y=0;y<v.h;y++)for(int x=0;x<v.w;x++){float z=-1;for(int j=0;j<=1+p.h%2;j++)for(int i=0;i<=1+p.w%2;i++)z=std::max(z,p.d[std::min(p.h-1,2*y+j)*p.w+std::min(p.w-1,2*x+i)]);v.d[y*v.w+x]=z;}a.push_back(std::move(v));}while(a.back().w!=1||a.back().h!=1);return a;}
uint32_t seed=0xbad73d19;float rnd(){seed=1664525u*seed+1013904223u;return float(seed>>8)/16777216.f;}
volatile uint64_t sink=0;
int main(){std::cout<<std::fixed<<std::setprecision(4);for(int typ=0;typ<5;typ++) {int W=227,H=127;Level p{W,H,{}};p.d.resize(W*H);for(int y=0;y<H;y++)for(int x=0;x<W;x++){bool wall=x>W/5&&x<W*4/5&&y>H/5&&y<H*4/5;float z=wall?2:100;if(typ==0)z=2;if(typ==1)z=100;if(typ==3&&wall&&rnd()<.006f)z=100;if(typ==4)z=rnd()<.95f?2:100;p.d[y*W+x]=z;}HZ a=mips(std::move(p));std::vector<Rect> rr;for(int i=0;i<6000;i++){float w=1.f/W+.44f*rnd(),h=1.f/H+.44f*rnd(),x=(1-w)*rnd(),y=(1-h)*rnd();if(i%4==0){w=std::min(w,.29f);h=std::min(h,.29f);x=.201f+(.6f-w)*rnd();y=.201f+(.6f-h)*rnd();}rr.push_back({x,y,x+w,y+h,10});}
 int oc=0,mo=0,truth=0,bad=0,lost=0;for(auto r:rr){bool o=old(a,r),m=mixed(a,r),q=oracle(a,r);oc+=o;mo+=m;truth+=q;bad+=m&&!q;lost+=o&&!m;}std::vector<double> ot,mt;for(int pair=0;pair<8;pair++){for(int z=0;z<2;z++){bool m=(pair&1)^z;auto begin=std::chrono::steady_clock::now();uint64_t c=0;for(int rep=0;rep<40;rep++)for(auto r:rr){c+=m?mixed(a,r):old(a,r);}auto end=std::chrono::steady_clock::now();sink+=c;double ms=std::chrono::duration<double,std::milli>(end-begin).count();(m?mt:ot).push_back(ms);}}std::sort(ot.begin(),ot.end());std::sort(mt.begin(),mt.end());std::cout<<typ<<" "<<truth<<" "<<oc<<" "<<mo<<" "<<bad<<" "<<lost<<" "<<ot[4]<<" "<<mt[4]<<" "<<mt[4]/ot[4]<<"\n";}}
