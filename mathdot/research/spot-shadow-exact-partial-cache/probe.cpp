#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>
#include <limits>
#include <cassert>
#include <map>
using std::clamp;using std::min;using std::max;
struct V{double x,y,z;};
struct P{double x,y,d;};
struct Rect{int x0=0,y0=0,x1=0,y1=0;bool empty()const{return x0>=x1||y0>=y1;}};
Rect intersection(Rect a,Rect b){return {max(a.x0,b.x0),max(a.y0,b.y0),min(a.x1,b.x1),min(a.y1,b.y1)};}
uint64_t area(Rect a){return a.empty()?0:uint64_t(a.x1-a.x0)*(a.y1-a.y0);}
struct Obj{
 int id,rev;bool dynamic,visible,alpha;
 V p;double w,h,tilt;
};
struct Projection{double f=1.0,dx=0.,dy=0.,near=.025,far=40.;int epoch=0;};
std::array<V,4> vertices(const Obj&o){return {{{o.p.x-o.w,o.p.y-o.h,o.p.z-o.tilt},{o.p.x+o.w,o.p.y-o.h,o.p.z+o.tilt},{o.p.x+o.w,o.p.y+o.h,o.p.z+o.tilt},{o.p.x-o.w,o.p.y+o.h,o.p.z-o.tilt}}};}
P project(V v,Projection p,int N){return {(0.5+0.5*p.f*(v.x-p.dx)/v.z)*N,(0.5+0.5*p.f*(v.y-p.dy)/v.z)*N,p.near*(p.far/v.z-1)/(p.far-p.near)};}
Rect bound(const Obj&o,Projection p,int N,bool&unknown){
 if(!o.visible)return {};
 auto v=vertices(o);
 double l=1e99,r=-1e99,b=1e99,t=-1e99,zl=1e99,zr=-1e99;
 for(auto q:v){l=min(l,q.x);r=max(r,q.x);b=min(b,q.y);t=max(t,q.y);zl=min(zl,q.z);zr=max(zr,q.z);}
 if(zl<=p.near||!std::isfinite(zl)){unknown=true;return{0,0,N,N};}
 if(zl>=p.far)return {};
 double x0=1e99,y0=x0,x1=-1e99,y1=x1;
 for(double x:{l,r})for(double y:{b,t})for(double z:{zl,zr}){auto q=project({x,y,z},p,N);x0=min(x0,q.x);x1=max(x1,q.x);y0=min(y0,q.y);y1=max(y1,q.y);}
 // Synthetic double-raster conservative pixel-center envelope, not production shader FP32 certification.
 return intersection({int(std::floor(x0))-1,int(std::floor(y0))-1,int(std::ceil(x1))+1,int(std::ceil(y1))+1},{0,0,N,N});
}
std::vector<V> clip_z(std::vector<V>v,double z,bool near){
 std::vector<V>o;for(size_t i=0;i<v.size();i++){V a=v[i],b=v[(i+1)%v.size()];bool A=near?a.z>=z:a.z<=z,B=near?b.z>=z:b.z<=z;
 if(A)o.push_back(a);if(A!=B){double t=(z-a.z)/(b.z-a.z);o.push_back({a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,z});}}
 return o;
}
double edge(P a,P b,double x,double y){return(b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x);}
struct Cost{uint64_t draws=0,tris=0,pixels=0,clear=0,copy=0,rects=0;};
template<class D> D quant(double z);
template<> uint16_t quant<uint16_t>(double z){return uint16_t(std::round(clamp(z,0.,1.)*65535));}
template<> float quant<float>(double z){return float(clamp(z,0.,1.));}
template<class D> void tri(std::vector<D>&buf,int N,P a,P b,P c,Rect scissor,bool alpha,int rev,Cost&cost){
 Rect r={int(std::floor(min({a.x,b.x,c.x}))),int(std::floor(min({a.y,b.y,c.y}))),int(std::ceil(max({a.x,b.x,c.x}))),int(std::ceil(max({a.y,b.y,c.y})))};
 r=intersection(r,scissor);if(r.empty())return;
 double A=edge(a,b,c.x,c.y);if(A==0)return;
 cost.pixels+=area(r);cost.tris++;
 for(int y=r.y0;y<r.y1;y++)for(int x=r.x0;x<r.x1;x++){
  double la=edge(b,c,x+.5,y+.5)/A,lb=edge(c,a,x+.5,y+.5)/A,lc=edge(a,b,x+.5,y+.5)/A;
  if(la<0||lb<0||lc<0)continue;
  if(alpha&&((x/3+y/3+rev)%3==0))continue;
  D d=quant<D>(la*a.d+lb*b.d+lc*c.d);
  auto &t=buf[y*N+x];t=max(t,d);
 }
}
template<class D> void draw(std::vector<D>&buf,int N,const Obj&o,Projection p,Rect scissor,Cost&cost){
 if(!o.visible)return;
 bool unk=false;Rect b=bound(o,p,N,unk);if(intersection(b,scissor).empty())return;
 cost.draws++;
 auto v=vertices(o);
 for(auto idx:std::array<std::array<int,3>,2>{{{0,1,2},{0,2,3}}}){
  auto a=clip_z({v[idx[0]],v[idx[1]],v[idx[2]]},p.near,true);if(a.empty())continue;a=clip_z(a,p.far,false);if(a.size()<3)continue;
  for(size_t i=1;i+1<a.size();i++)tri(buf,N,project(a[0],p,N),project(a[i],p,N),project(a[i+1],p,N),scissor,o.alpha,o.rev,cost);
 }
}
template<class D> void redraw(std::vector<D>&buf,int N,const std::vector<Obj>&o,Projection p,Rect r,Cost&cost,bool staticOnly=false,bool dynamicOnly=false){
 if(!dynamicOnly){for(int y=r.y0;y<r.y1;y++)std::fill(buf.begin()+y*N+r.x0,buf.begin()+y*N+r.x1,D(0));cost.clear+=area(r);}
 cost.rects++;
 for(auto &x:o)if((!staticOnly||!x.dynamic)&&(!dynamicOnly||x.dynamic))draw(buf,N,x,p,r,cost);
}
void mark(std::vector<int>&pages,int N,int B,Rect r){if(r.empty())return;int M=N/B;for(int y=r.y0/B;y<=(r.y1-1)/B;y++)for(int x=r.x0/B;x<=(r.x1-1)/B;x++)pages[y*M+x]=1;}
std::vector<Rect> merged(const std::vector<int>&pages,int N,int B){
 int M=N/B;std::vector<Rect>r;std::map<std::pair<int,int>,size_t>last,next;
 for(int y=0;y<M;y++){next.clear();for(int x=0;x<M;){if(!pages[y*M+x]){x++;continue;}int a=x++;while(x<M&&pages[y*M+x])x++;auto k=std::pair(a,x);auto z=last.find(k);
  if(z!=last.end()){r[z->second].y1=(y+1)*B;next[k]=z->second;}
  else{next[k]=r.size();r.push_back({a*B,y*B,x*B,(y+1)*B});}
 }last.swap(next);}
 return r;
}
bool same(const Obj&a,const Obj&b){return a.id==b.id&&a.rev==b.rev&&a.dynamic==b.dynamic&&a.visible==b.visible&&a.alpha==b.alpha&&a.p.x==b.p.x&&a.p.y==b.p.y&&a.p.z==b.p.z&&a.w==b.w&&a.h==b.h&&a.tilt==b.tilt;}
bool proj_same(Projection a,Projection b){return a.f==b.f&&a.dx==b.dx&&a.dy==b.dy&&a.near==b.near&&a.far==b.far&&a.epoch==b.epoch;}
Cost estimate(const std::vector<Obj>&o,Projection p,int N,Rect r,bool staticOnly=false,bool dynamicOnly=false){
 Cost c;if(!dynamicOnly)c.clear=area(r);c.rects++;
 for(auto&x:o)if((!staticOnly||!x.dynamic)&&(!dynamicOnly||x.dynamic)){
  bool unk=false;Rect b=intersection(bound(x,p,N,unk),r);if(!b.empty()){c.draws++;c.tris+=2;c.pixels+=2*area(b);}
 }
 return c;
}
void add(Cost&a,const Cost&b){a.draws+=b.draws;a.tris+=b.tris;a.pixels+=b.pixels;a.clear+=b.clear;a.copy+=b.copy;a.rects+=b.rects;}
double proxy(Cost c,double setup,double copy){return c.pixels+c.clear+c.draws*setup+c.copy*copy;}
template<class D> void run(int N,int B,int mode){
 std::mt19937 rng(98231+mode*313);auto u=[&](double a,double b){return std::uniform_real_distribution<double>(a,b)(rng);};
 std::vector<Obj>o;
 int ns=mode==0?160:mode==1?300:mode==2?80:180,nd=mode==0?2:mode==1?8:mode==2?35:10;
 for(int i=0;i<ns+nd;i++){bool dyn=i>=ns;double z=u(3,32);double size=dyn?u(.18,.55):u(.25,1.1);o.push_back({i,0,dyn,true,(i%7)==0,{u(-.8,.8)*z,u(-.8,.8)*z,z},size,size*u(.6,1.5),u(-.2,.2)});}
 Projection p;std::vector<D>ref(N*N),partial(N*N),badnew(N*N),stat(N*N),layer(N*N),stale(N*N),staleLayer(N*N);
 Cost full,pg,layers;uint64_t redraws=0,nochange=0,dirtyPages=0,totalPages=0,fullFallback=0,stathi=0,pgbad=0,layerbad=0,onlynewbad=0,stalebad=0,changedstatic=0;
 double hybrid[3]={},online[3]={},credit[3]={},bf[3]={},bp[3]={},bl[3]={};uint64_t selected[3][3]={},onlineSelected[3][3]={};bool hyValid[3]={},onlineValid[3]={};Cost staticBuild,staticEst;
 // First render, count as all paths needing initial fill.
 for(int frame=0;frame<60;frame++){
  auto old=o;auto op=p;
  if(frame>0&&frame%7!=0){
   for(int i=ns;i<ns+nd;i++){if(mode==0&&i!=ns)continue;
    // Sparse motion; crowded regime spreads motion and cutout changes.
    o[i].p.x+=u(-.15,.15);o[i].p.y+=u(-.12,.12);o[i].rev++;
   }
   if(frame==9){o[ns].visible=false;o[ns].rev++;}
   if(frame==11){o[ns].visible=true;o[ns].rev++;}
   if(frame==17){o[3].rev++;o[3].alpha=true;} // material/cutout same bounds
   if(frame==22){o[4].visible=false;o[4].rev++;} // remove static caster
   if(frame==25){p.epoch++;} // atlas allocation generation changes
   if(frame==29&&mode==3){p.dx+=0.4;p.epoch++;} // light move
   if(frame==33){o[5].w*=.6;o[5].rev++;} // LOD/shape version change
   if(frame==37&&mode==3){o[ns].p={0,0,.035};o[ns].tilt=.04;} // near-plane crossing fallback
   if(frame==39&&mode==3){o[ns].p={0,0,3};o[ns].tilt=.01;}
  }
  bool changed=frame==0||!proj_same(p,op),staticChanged=changed;
  std::vector<int>pages((N/B)*(N/B)),newpages(pages);bool unknown=false,unknew=false;
  if(changed){std::fill(pages.begin(),pages.end(),1);newpages=pages;}
  else for(size_t i=0;i<o.size();i++)if(!same(o[i],old[i])){
   changed=true;if(!o[i].dynamic||!old[i].dynamic)staticChanged=true;
   mark(pages,N,B,bound(o[i],p,N,unknown));mark(pages,N,B,bound(old[i],op,N,unknown));
   mark(newpages,N,B,bound(o[i],p,N,unknew));
  }
  if(!changed){nochange++;continue;}redraws++;if(staticChanged)changedstatic++;
  if(unknown){std::fill(pages.begin(),pages.end(),1);fullFallback++;}if(unknew)std::fill(newpages.begin(),newpages.end(),1);
  dirtyPages+=std::count(pages.begin(),pages.end(),1);totalPages+=pages.size();
  Cost a,b,c,dyn;Rect fullRect={0,0,N,N};
  redraw(ref,N,o,p,fullRect,a);
  for(Rect r:merged(pages,N,B))redraw(partial,N,o,p,r,b);
  Cost dummy;for(Rect r:merged(newpages,N,B))redraw(badnew,N,o,p,r,dummy);
  if(staticChanged){Cost t;redraw(stat,N,o,p,fullRect,t,true,false);staticBuild=t;staticEst=estimate(o,p,N,fullRect,true,false);add(c,t);for(auto &v:hyValid)v=false;for(auto &v:onlineValid)v=false;for(auto &v:credit)v=0;}else stathi++;
  if(frame==0)stale=stat;staleLayer=stale;Cost dead;redraw(staleLayer,N,o,p,fullRect,dead,false,true);
  layer=stat;dyn.copy+=N*N;redraw(layer,N,o,p,fullRect,dyn,false,true);add(c,dyn);
  Cost ea=estimate(o,p,N,fullRect),eb,ed=estimate(o,p,N,fullRect,false,true);ed.copy=N*N;for(Rect r:merged(pages,N,B))add(eb,estimate(o,p,N,r));
  for(size_t i=0;i<ref.size();i++){pgbad+=ref[i]!=partial[i];layerbad+=ref[i]!=layer[i];onlynewbad+=ref[i]!=badnew[i];stalebad+=ref[i]!=staleLayer[i];}
  add(full,a);add(pg,b);add(layers,c);
  for(int k=0;k<3;k++){double setup=double(64u<<k*2),copy= k==0?0.25:k==1?1:4;
   Cost estLayer=ed,actLayer=dyn;if(!hyValid[k]){add(estLayer,staticEst);add(actLayer,staticBuild);}
   double e[3]={proxy(ea,setup,copy),proxy(eb,setup,copy),proxy(estLayer,setup,copy)};
   int j=std::min_element(e,e+3)-e;double v[3]={proxy(a,setup,copy),proxy(b,setup,copy),proxy(actLayer,setup,copy)};
   hybrid[k]+=v[j];selected[k][j]++;if(j==2)hyValid[k]=true;bf[k]+=v[0];bp[k]+=v[1];bl[k]+=proxy(c,setup,copy);
   double rent=min(e[0],e[1]),reuse=proxy(ed,setup,copy),buy=proxy(staticEst,setup,copy);
   int z=e[0]<=e[1]?0:1;
   if(onlineValid[k]){if(reuse<rent)z=2;}
   else{
     credit[k]+=max(0.,rent-reuse);
     if(reuse<rent&&credit[k]>=buy)z=2;
   }
   Cost actOnline=dyn;if(!onlineValid[k])add(actOnline,staticBuild);
   online[k]+=z==2?proxy(actOnline,setup,copy):v[z];onlineSelected[k][z]++;
   if(z==2)onlineValid[k]=true;
  }
 }
 std::cout<<"row "<<sizeof(D)<<" "<<N<<" "<<B<<" "<<mode<<" "<<redraws<<" "<<nochange<<" "<<dirtyPages<<" "<<totalPages<<" "<<fullFallback<<" "<<stathi<<" "<<changedstatic<<" "<<pgbad<<" "<<layerbad<<" "<<onlynewbad<<" "<<stalebad;
 for(Cost c:{full,pg,layers})std::cout<<" "<<c.draws<<" "<<c.tris<<" "<<c.pixels<<" "<<c.clear<<" "<<c.copy<<" "<<c.rects;
 for(int k=0;k<3;k++)std::cout<<" "<<bf[k]<<" "<<bp[k]<<" "<<bl[k]<<" "<<hybrid[k]<<" "<<selected[k][0]<<" "<<selected[k][1]<<" "<<selected[k][2];
 for(int k=0;k<3;k++)std::cout<<" "<<online[k]<<" "<<onlineSelected[k][0]<<" "<<onlineSelected[k][1]<<" "<<onlineSelected[k][2];
 std::cout<<"\n";assert(!pgbad&&!layerbad);
}
int main(){
 // Mathematical witness: project convex combinations inside a positive-w AABB.
 std::mt19937 rng(63291);auto u=[&](double a,double b){return std::uniform_real_distribution<double>(a,b)(rng);};
 uint64_t checks=0,violations=0,near=0;
 for(int k=0;k<6000;k++){Obj o{k,0,false,true,false,{u(-10,10),u(-10,10),u(.05,50)},u(.001,4),u(.001,4),u(-.4,.4)};
  Projection p;bool unk=false;auto r=bound(o,p,256,unk);near+=unk;
  if(unk||o.p.z-std::abs(o.tilt)>=p.far)continue;
  auto v=vertices(o);
  for(int j=0;j<32;j++){double t=u(0,1),s=u(0,1);V q{v[0].x+(v[2].x-v[0].x)*t,v[0].y+(v[2].y-v[0].y)*s,v[0].z+(v[2].z-v[0].z)*t};if(q.z<.025||q.z>40)continue;
    auto x=project(q,p,256);if(x.x>=0&&x.x<256&&x.y>=0&&x.y<256){checks++;violations+=!(x.x>=r.x0&&x.x<=r.x1&&x.y>=r.y0&&x.y<=r.y1);}
  }
 }
 std::cout<<"projection "<<checks<<" misses "<<violations<<" near_fallback "<<near<<"\n";assert(!violations);
 for(int N:{128,256})for(int B:{16,32,64})for(int mode=0;mode<4;mode++){run<uint16_t>(N,B,mode);run<float>(N,B,mode);}
}
