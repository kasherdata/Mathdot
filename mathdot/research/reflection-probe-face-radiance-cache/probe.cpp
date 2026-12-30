#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>
#include <limits>
#include <cassert>
#include <string>
using std::clamp;using std::min;using std::max;
constexpr double PI=3.14159265358979323846;
struct V{double x=0,y=0,z=0;double&operator[](int n){return n==0?x:n==1?y:z;}double operator[](int n)const{return n==0?x:n==1?y:z;}V operator+(V a)const{return{x+a.x,y+a.y,z+a.z};}V operator-(V a)const{return{x-a.x,y-a.y,z-a.z};}V operator*(double t)const{return{x*t,y*t,z*t};}};
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
double len(V a){return std::sqrt(dot(a,a));}
V norm(V a){return a*(1/len(a));}
struct C{float r=0,g=0,b=0;float operator[](int i)const{return i==0?r:i==1?g:b;}C operator+(C c)const{return{r+c.r,g+c.g,b+c.b};}C operator*(float k)const{return{r*k,g*k,b*k};}bool operator==(C c)const{return r==c.r&&g==c.g&&b==c.b;}};
struct Box{int id,rev;V c,h;C col;bool visible=true,dynamic=false;};
struct Light{int id,rev;V c;double r;C col;bool visible=true;};
struct Probe{V p;std::array<double,6>far;double importance;int epoch=0;};
struct AABB{V lo,hi;};
AABB aabb(Box b){return{b.c-b.h,b.c+b.h};}
AABB aabb(Light l){V h{l.r,l.r,l.r};return{l.c-h,l.c+h};}
int axis(int face){return face/2;}
double sign(int face){return face%2?-1:1;}
double minabs(double a,double b){return a<=0&&b>=0?0:min(std::abs(a),std::abs(b));}
int mask(AABB b,Probe p){
 V lo=b.lo-p.p,hi=b.hi-p.p;int m=0;
 for(int f=0;f<6;f++){
  int a=axis(f),u=(a+1)%3,v=(a+2)%3;
  double ml=sign(f)>0?lo[a]:-hi[a],mh=sign(f)>0?hi[a]:-lo[a];
  double threshold=max({.01,minabs(lo[u],hi[u]),minabs(lo[v],hi[v]),ml});
  if(mh>=threshold&&p.far[f]>=threshold)m|=1<<f;
 }
 return m;
}
double solidAngleBound(AABB b,Probe p){
 V c=(b.lo+b.hi)*.5-p.p,h=(b.hi-b.lo)*.5;double d=len(c),r=len(h);
 if(d<=r)return 4*PI;
 double q=r/d;return 2*PI*(q*q/(1+std::sqrt(max(0.,1-q*q)))); // cancellation-safe cap
}
V dir(int face,double u,double v){V d;int a=axis(face);d[a]=sign(face);d[(a+1)%3]=u;d[(a+2)%3]=v;return norm(d);}
bool intersect(V ro,V rd,AABB b,double tmin,double tmax,double& t,V& normal){
 double lo=tmin,hi=tmax;int front=-1,back=-1;double fs=0,bs=0;
 for(int i=0;i<3;i++){
  if(std::abs(rd[i])<1e-14){if(ro[i]<b.lo[i]||ro[i]>b.hi[i])return false;continue;}
  double a=(b.lo[i]-ro[i])/rd[i],z=(b.hi[i]-ro[i])/rd[i],as=-1,zs=1;
  if(a>z){std::swap(a,z);std::swap(as,zs);}
  if(a>lo){lo=a;front=i;fs=as;}
  if(z<hi){hi=z;back=i;bs=zs;}
  if(lo>hi)return false;
 }
 if(front>=0){t=lo;normal={};normal[front]=fs;return true;}
 if(back>=0){t=hi;normal={};normal[back]=bs;return true;}
 return false;
}
struct Scene{std::vector<Box>boxes;std::vector<Light>lights;float exposure=1,sky=1;bool shadows=false,unbounded=false;int global=0;};
struct Hit{double t;int id;V n;};
Hit trace(const Scene&s,const Probe&p,int face,V d){
 double major=std::abs(d[axis(face)]),tn=.01/major,tf=p.far[face]/major,best=tf;int hit=-1;V n;
 for(int i=0;i<(int)s.boxes.size();i++)if(s.boxes[i].visible){double t;V q;if(intersect(p.p,d,aabb(s.boxes[i]),tn,best,t,q)&&t<best){hit=i;best=t;n=q;}}
 return{best,hit,n};
}
C shade(const Scene&s,const Probe&p,V d,Hit h){int hit=h.id;double best=h.t;V n=h.n;
 C out;
 if(hit<0)out={float(.15+.35*max(0.,d.y))*s.sky,float(.2+.4*max(0.,d.y))*s.sky,float(.35+.6*max(0.,d.y))*s.sky};
 else{
  const Box&b=s.boxes[hit];out=b.col*.18f;V x=p.p+d*best;
  for(const auto &l:s.lights)if(l.visible){
   V lv=l.c-x;double dist=len(lv);
   if(dist<1e-8)continue;
   double a=max(0.,1-dist/l.r);a*=a;
   if(s.unbounded)a=1/(1+dist*dist);
   if(a<=0)continue;
   double nd=max(0.,dot(n,lv*(1/dist)));
   if(s.shadows){
    bool occluded=false;for(int i=0;i<(int)s.boxes.size();i++)if(i!=hit&&s.boxes[i].visible){double tt;V q;if(intersect(x+n*1e-4,lv*(1/dist),aabb(s.boxes[i]),1e-4,dist-1e-4,tt,q)){occluded=true;break;}}
    if(occluded)continue;
   }
   out=out+C{b.col.r*l.col.r,b.col.g*l.col.g,b.col.b*l.col.b}*float(a*nd);
  }
 }
 out=out*s.exposure;
 // Simulated bounded HDR FP16 storage, identical in baseline and candidate.
 return{float((_Float16)clamp(out.r,0.f,65504.f)),float((_Float16)clamp(out.g,0.f,65504.f)),float((_Float16)clamp(out.b,0.f,65504.f))};
}
C sample(const Scene&s,const Probe&p,int face,V d){return shade(s,p,d,trace(s,p,face,d));}
using Face=std::vector<C>;using Cube=std::array<Face,6>;using HitCube=std::array<std::vector<Hit>,6>;
Face render(const Scene&s,const Probe&p,int f,int N){Face a(N*N);for(int y=0;y<N;y++)for(int x=0;x<N;x++)a[y*N+x]=sample(s,p,f,dir(f,2*(x+.5)/N-1,2*(y+.5)/N-1));return a;}
uint64_t diff(const Face&a,const Face&b){if(a.size()!=b.size())return max(a.size(),b.size());uint64_t n=0;for(size_t i=0;i<a.size();i++)n+=!(a[i]==b[i]);return n;}
bool eq(V a,V b){return a.x==b.x&&a.y==b.y&&a.z==b.z;}
bool same(const Box&a,const Box&b){return a.id==b.id&&a.rev==b.rev&&eq(a.c,b.c)&&eq(a.h,b.h)&&a.col==b.col&&a.visible==b.visible;}
bool same(const Light&a,const Light&b){return a.id==b.id&&a.rev==b.rev&&eq(a.c,b.c)&&a.r==b.r&&a.col==b.col&&a.visible==b.visible;}
bool same(const Probe&a,const Probe&b){return eq(a.p,b.p)&&a.far==b.far&&a.epoch==b.epoch;}
struct Dirty{int faces=0;std::array<double,6>score{};bool global=false;int geometry=0;};
Dirty dirty(const Scene&old,const Scene&s,const Probe&op,const Probe&p,bool narrow=true){
 Dirty d;
 bool global=old.global!=s.global||old.exposure!=s.exposure||old.sky!=s.sky||!same(op,p);
 if(narrow&&(s.shadows||old.shadows||s.unbounded||old.unbounded))global=true;
 if(global){d.faces=63;d.score.fill(4*PI);d.global=true;}
 if(!same(op,p))d.geometry=63;
 auto add=[&](AABB b){int m=mask(b,p);double q=solidAngleBound(b,p);d.faces|=m;for(int f=0;f<6;f++)if(m&(1<<f))d.score[f]+=q;};
 for(size_t i=0;i<s.boxes.size();i++)if(!same(old.boxes[i],s.boxes[i])){if(old.boxes[i].visible)add(aabb(old.boxes[i]));if(s.boxes[i].visible)add(aabb(s.boxes[i]));
  // Synthetic opaque material revision only changes shading; geometry changes hit state.
  if(!eq(old.boxes[i].c,s.boxes[i].c)||!eq(old.boxes[i].h,s.boxes[i].h)||old.boxes[i].visible!=s.boxes[i].visible){if(old.boxes[i].visible)d.geometry|=mask(aabb(old.boxes[i]),p);if(s.boxes[i].visible)d.geometry|=mask(aabb(s.boxes[i]),p);}}
 for(size_t i=0;i<s.lights.size();i++)if(!same(old.lights[i],s.lights[i])){if(old.lights[i].visible)add(aabb(old.lights[i]));if(s.lights[i].visible)add(aabb(s.lights[i]));}
 return d;
}
Probe makeProbe(V p,double importance,int epoch=0){
 // Actual source max_distance grows across faces in fixed order. Synthetic probe size/origin offset.
 Probe q{p,{},importance,epoch};double far=16;V extent{19,14,23},offset{1,-2,3};
 for(int f=0;f<6;f++){double dist=std::abs(sign(f)*extent[axis(f)]-sign(f)*offset[axis(f)]);far=max(far,dist);q.far[f]=far;}
 return q;
}
struct Query{std::vector<std::array<double,6>>faceWeights;};
struct Convolution{
 std::vector<std::vector<float>>w;int N;
 explicit Convolution(int n):N(n){
  // Positive finite normalized spherical cosine-power kernels, *not* native fast GGX octmap filter.
  for(int q=0;q<6;q++){
   double z=2*(q+.5)/6-1,t=q*2.399963229728653;V v{std::sqrt(1-z*z)*std::cos(t),std::sqrt(1-z*z)*std::sin(t),z};
   for(double power:{1.,16.}){
    std::vector<float>a(6*N*N);double sum=0;
    for(int f=0;f<6;f++)for(int y=0;y<N;y++)for(int x=0;x<N;x++){
     double u=2*(x+.5)/N-1,vv=2*(y+.5)/N-1;V d=dir(f,u,vv);
     double area=1/std::pow(1+u*u+vv*vv,1.5),k=std::pow(max(0.,dot(v,d)),power)*area;
     a[(f*N+y)*N+x]=float(k);sum+=k;
    }
    for(float &k:a)k=float(k/sum);w.push_back(std::move(a));
   }
  }
 }
 std::vector<C> eval(const Cube&c)const{
  std::vector<C>out;for(auto&a:w){double r=0,g=0,b=0;for(int f=0;f<6;f++)for(int i=0;i<N*N;i++){float k=a[f*N*N+i];r+=double(c[f][i].r)*k;g+=double(c[f][i].g)*k;b+=double(c[f][i].b)*k;}out.push_back({float(r),float(g),float(b)});}return out;
 }
};
struct Budget{
 std::vector<Cube>c;std::vector<std::array<double,6>>score;std::vector<std::array<int,6>>age;std::vector<int>pending;uint64_t captures=0,filters=0,lag=0,pendingFrames=0,maxAge=0,errors=0,forced=0,peak=0,publishedBad=0;double mae[2]={},mse[2]={},worst[2]={},temporal[2]={};uint64_t count[2]={};std::vector<std::vector<C>>prev;
};
void budget_step(Budget&b,const std::vector<Dirty>&d,const std::vector<Cube>&truth,const std::vector<Probe>&p,int lim,int mode,int frame,const Convolution&conv,const std::vector<std::vector<C>>&gt,const std::vector<std::vector<C>>&prevgt){
 int P=p.size();std::vector<bool>changed(P);int mandatory=0;for(int i=0;i<P;i++)for(int f=0;f<6;f++){if(b.pending[i]&(1<<f))b.age[i][f]++;if(d[i].faces&(1<<f)){b.pending[i]|=1<<f;b.score[i][f]=min(4*PI,b.score[i][f]+d[i].score[f]);if(b.age[i][f]==0)b.age[i][f]=1;}if(d[i].global){b.c[i][f]=truth[i][f];b.pending[i]&=~(1<<f);b.score[i][f]=0;b.age[i][f]=0;b.captures++;mandatory++;changed[i]=true;}}
 int used=mandatory;
 if(mode<2){
  std::vector<std::pair<double,int>>q;for(int i=0;i<P;i++)for(int f=0;f<6;f++)if(b.pending[i]&(1<<f)){
   double v=mode==1?p[i].importance*(b.score[i][f]+.04*b.age[i][f]):double(b.age[i][f]);q.push_back({v,i*6+f});
  }
  std::sort(q.begin(),q.end(),[](auto a,auto c){if(a.first!=c.first)return a.first>c.first;return a.second<c.second;});
  for(int k=0;k<min(max(0,lim-mandatory),int(q.size()));k++){int i=q[k].second/6,f=q[k].second%6;b.c[i][f]=truth[i][f];b.pending[i]&=~(1<<f);b.score[i][f]=0;b.age[i][f]=0;b.captures++;used++;changed[i]=true;}
 }else{
  struct Item{int i,age;double score;};std::vector<Item>q;
  for(int i=0;i<P;i++)if(b.pending[i]){int age=0;double score=0;for(int f=0;f<6;f++)if(b.pending[i]&(1<<f)){age=max(age,b.age[i][f]);score+=b.score[i][f];}q.push_back({i,age,score*p[i].importance});}
  std::sort(q.begin(),q.end(),[](auto a,auto b){if(a.age!=b.age)return a.age>b.age;if(a.score!=b.score)return a.score>b.score;return a.i<b.i;});
  for(auto x:q){int i=x.i,cost=std::popcount(unsigned(b.pending[i]));bool force=mode==3&&x.age>=4;if(cost+used>lim&&!force)continue;
   if(force&&cost+used>lim)b.forced+=cost;
   for(int f=0;f<6;f++)if(b.pending[i]&(1<<f)){b.c[i][f]=truth[i][f];b.score[i][f]=0;b.age[i][f]=0;b.captures++;used++;}
   b.pending[i]=0;changed[i]=true;
  }
 }
 b.peak=max<uint64_t>(b.peak,used);
 if(mode>=2)for(int i=0;i<P;i++)if(changed[i])for(int f=0;f<6;f++)b.publishedBad+=diff(b.c[i][f],truth[i][f]);
 for(int i=0;i<P;i++){b.filters+=changed[i];b.lag+=std::popcount(unsigned(b.pending[i]));b.pendingFrames+=b.pending[i]!=0;
  for(int f=0;f<6;f++)b.maxAge=max<uint64_t>(b.maxAge,b.age[i][f]);
  auto c=conv.eval(b.c[i]);
  for(int k=0;k<int(c.size());k++)for(int j=0;j<3;j++){
   int type=k%2;double err=std::abs(c[k][j]-gt[i][k][j]);
   b.mae[type]+=err;b.mse[type]+=err*err;b.worst[type]=max(b.worst[type],err);b.count[type]++;
   if(frame>0)b.temporal[type]+=std::abs((double(c[k][j])-b.prev[i][k][j])-(double(gt[i][k][j])-prevgt[i][k][j]));
  }
  b.prev[i]=std::move(c);
 }
}
void run(int N,int mode){
 std::mt19937 rng(12732+mode*77);auto u=[&](double a,double b){return std::uniform_real_distribution<double>(a,b)(rng);};
 Scene s;
 // 6 room walls, background and smaller offscreen geometry.
 for(int i=0;i<6;i++){V c{},h{14,14,14};c[axis(i)]=sign(i)*14.5;h[axis(i)]=.5;s.boxes.push_back({i,0,c,h,{.5f,.55f,.6f},true,false});}
 int staticCount=18+6, movers=mode==0?1:mode==1?4:mode==2?8:0;
 for(int i=6;i<staticCount+movers;i++){
  bool dyn=i>=staticCount;V c;
  if(dyn&&mode==0)c={5,1,1};else c={u(-9,9),u(-9,9),u(-9,9)};
  V h=dyn?V{u(.3,.8),u(.5,1),u(.3,.8)}:V{u(.3,1.6),u(.3,1.6),u(.3,1.6)};
  s.boxes.push_back({i,0,c,h,{float(u(.1,2.2)),float(u(.1,2.2)),float(u(.1,2.2))},true,dyn});
 }
 int lm=mode==0?1:mode==1?2:4;
 for(int i=0;i<lm;i++)s.lights.push_back({i,0,{u(-7,7),u(-7,7),u(-7,7)},u(3,6),{float(u(3,12)),float(u(3,12)),float(u(3,12))},true});
 std::vector<Probe>p{makeProbe({0,0,0},1),makeProbe({3,0,0},.8),makeProbe({-3,0,2},.55),makeProbe({0,2,-3},.35)};
 int P=p.size();Convolution conv(N);
 std::vector<Cube>cache(P),relit(P);std::vector<HitCube>hits(P);std::vector<std::vector<C>>prevgt(P);Budget fifo,prio,coh,deadline;
 for(auto*b:{&fifo,&prio,&coh,&deadline}){b->c.resize(P);b->score.resize(P);b->age.resize(P);b->pending.resize(P);b->prev.resize(P);}
 uint64_t captures=0,filters=0,fullFaces=0,fullFilters=0,rawdiff=0,rawchecks=0,filterdiff=0,unchanged=0,maskEvents=0,globalEvents=0,dirtyhist[7]={},traced=0,relitFaces=0,hitbad=0,quantbad=0;double quanterr=0;
 for(int frame=0;frame<48;frame++){
  auto old=s;auto op=p;
  if(frame>0&&frame%8!=0){
   for(int i=staticCount;i<int(s.boxes.size());i++){s.boxes[i].c=s.boxes[i].c+V{u(-.24,.24),u(-.2,.2),u(-.24,.24)};s.boxes[i].rev++;}
   if(frame%3==0||mode==3)for(auto &l:s.lights){l.c=l.c+V{u(-.35,.35),u(-.35,.35),u(-.35,.35)};l.rev++;}
   if(frame==10&&movers){s.boxes[staticCount].visible=false;s.boxes[staticCount].rev++;}
   if(frame==12&&movers){s.boxes[staticCount].visible=true;s.boxes[staticCount].rev++;}
   if(frame==17){s.boxes[7].col={5,.1f,.4f};s.boxes[7].rev++;}
   if(frame==19){s.exposure=1.4f;s.global++;}
   if(frame==22){s.boxes[8].h=s.boxes[8].h*.7;s.boxes[8].rev++;}
   if(frame==25){s.lights[0].visible=false;s.lights[0].rev++;}
   if(frame==27){p[1].p=p[1].p+V{.3,0,0};p[1].epoch++;}
   if(frame==31){s.lights[0].visible=true;s.lights[0].rev++;}
   if(frame==34){s.sky=.65f;s.global++;}
   if(frame==37){p[2].epoch++;} // atlas ownership/layout event
  }
  std::vector<Dirty>changes(P);std::vector<Cube>truth(P);std::vector<std::vector<C>>gt(P);
  for(int i=0;i<P;i++){
   auto d=frame==0?Dirty{63,{4*PI,4*PI,4*PI,4*PI,4*PI,4*PI},true,63}:dirty(old,s,op[i],p[i]);changes[i]=d;
   int n=std::popcount(unsigned(d.faces));dirtyhist[n]++;captures+=n;filters+=n>0;fullFaces+=6;fullFilters++;unchanged+=n==0;globalEvents+=n==6;maskEvents+=n>0&&n<6;
   for(int f=0;f<6;f++){
    truth[i][f]=render(s,p[i],f,N);
    if(d.faces&(1<<f))cache[i][f]=truth[i][f]; // reuse exact cached untouched raw face, render command modeled
    if(d.geometry&(1<<f)){hits[i][f].resize(N*N);traced++;for(int y=0;y<N;y++)for(int x=0;x<N;x++)hits[i][f][y*N+x]=trace(s,p[i],f,dir(f,2*(x+.5)/N-1,2*(y+.5)/N-1));}
    if(d.faces&(1<<f)){relitFaces++;relit[i][f].resize(N*N);for(int y=0;y<N;y++)for(int x=0;x<N;x++){auto v=dir(f,2*(x+.5)/N-1,2*(y+.5)/N-1);auto h=hits[i][f][y*N+x];auto c=shade(s,p[i],v,h);relit[i][f][y*N+x]=c;h.t=float(h.t);auto q=shade(s,p[i],v,h);quantbad+=!(q==c);for(int j=0;j<3;j++)quanterr=max(quanterr,std::abs(double(q[j])-c[j]));}}
    hitbad+=diff(relit[i][f],truth[i][f]);
    rawdiff+=diff(cache[i][f],truth[i][f]);rawchecks+=N*N;
   }
   gt[i]=conv.eval(truth[i]);auto calc=conv.eval(cache[i]);for(size_t k=0;k<calc.size();k++)filterdiff+=!(calc[k]==gt[i][k]);
  }
  // OPTIONAL stale quality mode: update dirty raw faces under budget, independent from exact cache proof.
  if(frame==0){fifo.c=prio.c=coh.c=deadline.c=truth;fifo.prev=prio.prev=coh.prev=deadline.prev=gt;}
  else{budget_step(fifo,changes,truth,p,6,false,frame,conv,gt,prevgt);budget_step(prio,changes,truth,p,6,1,frame,conv,gt,prevgt);budget_step(coh,changes,truth,p,6,2,frame,conv,gt,prevgt);budget_step(deadline,changes,truth,p,6,3,frame,conv,gt,prevgt);}
  prevgt=gt;
 }
 std::cout<<"row "<<N<<" "<<mode<<" "<<captures<<" "<<fullFaces<<" "<<filters<<" "<<fullFilters<<" "<<unchanged<<" "<<maskEvents<<" "<<globalEvents<<" "<<rawchecks<<" "<<rawdiff<<" "<<filterdiff<<" "<<traced<<" "<<relitFaces<<" "<<hitbad<<" "<<quantbad<<" "<<quanterr;
 for(auto n:dirtyhist)std::cout<<" "<<n;
 for(auto*b:{&fifo,&prio,&coh,&deadline}){std::cout<<" "<<b->captures<<" "<<b->filters<<" "<<b->lag<<" "<<b->pendingFrames<<" "<<b->maxAge<<" "<<b->forced<<" "<<b->peak<<" "<<b->publishedBad;for(int j=0;j<2;j++)std::cout<<" "<<b->mae[j]/b->count[j]<<" "<<std::sqrt(b->mse[j]/b->count[j])<<" "<<b->worst[j]<<" "<<b->temporal[j]/b->count[j];}
 std::cout<<"\n";assert(!rawdiff&&!filterdiff&&!hitbad&&!coh.publishedBad&&!deadline.publishedBad);
}
void adversarial(){
 Probe p=makeProbe({0,0,0},1);
 Scene s;s.shadows=true;s.boxes={{0,0,{8,0,0},{.3,6,6},{.8,.8,.8},true,false},{1,0,{2,4,0},{.6,.5,.6},{1,1,1},true,true}};s.lights={{0,0,{0,6,0},18,{12,12,12},true}};
 Scene old=s;Cube prev;int N=64;for(int f=0;f<6;f++)prev[f]=render(old,p,f,N);
 s.boxes[1].c.z=1.9;s.boxes[1].rev++;
 auto wrong=dirty(old,s,p,p,false),good=dirty(old,s,p,p,true);uint64_t bad=0;for(int f=0;f<6;f++)if(!(wrong.faces&(1<<f)))bad+=diff(prev[f],render(s,p,f,N));
 std::cout<<"shadow_adversary wrong_mask "<<wrong.faces<<" safe_mask "<<good.faces<<" missed_pixels "<<bad<<"\n";
 s=old;s.shadows=false;s.unbounded=true;s.lights[0].r=.5;old=s;for(int f=0;f<6;f++)prev[f]=render(old,p,f,N);
 s.lights[0].c.z=3;s.lights[0].rev++;
 wrong=dirty(old,s,p,p,false);good=dirty(old,s,p,p,true);bad=0;for(int f=0;f<6;f++)if(!(wrong.faces&(1<<f)))bad+=diff(prev[f],render(s,p,f,N));
 std::cout<<"light_adversary wrong_mask "<<wrong.faces<<" safe_mask "<<good.faces<<" missed_pixels "<<bad<<"\n";
}
int main(){
 std::mt19937 rng(5517);auto u=[&](double a,double b){return std::uniform_real_distribution<double>(a,b)(rng);};uint64_t checks=0,miss=0;
 for(int k=0;k<10000;k++){Probe p=makeProbe({u(-4,4),u(-4,4),u(-4,4)},1);Box b{k,0,{u(-20,20),u(-20,20),u(-20,20)},{u(.01,6),u(.01,6),u(.01,6)},{},true,false};int m=mask(aabb(b),p);
  for(int j=0;j<32;j++){V q=b.c+V{u(-1,1)*b.h.x,u(-1,1)*b.h.y,u(-1,1)*b.h.z}-p.p;for(int f=0;f<6;f++){int a=axis(f),x=(a+1)%3,y=(a+2)%3;double major=sign(f)*q[a];if(major>=.01&&major<=p.far[f]&&major>=std::abs(q[x])&&major>=std::abs(q[y])){checks++;miss+=!(m&(1<<f));}}}
 }
 std::cout<<"face_bound "<<checks<<" misses "<<miss<<"\n";assert(!miss);
 adversarial();
 for(int N:{16,32,64})for(int mode=0;mode<4;mode++)run(N,mode);
}
