#include <cmath>
#include <cstdio>
#include <vector>
#include <array>
#include <random>
#include <algorithm>
#include <limits>
#include <chrono>
#include <type_traits>
using I=long long;
struct Texture{int n,m;std::vector<float> h;std::vector<float> block;
 int wrap(int x,int s)const{int v=x%s;return v<0?v+s:v;}
 float get(int x,int y)const{return h[wrap(y,m)*n+wrap(x,n)];}
 float minblock(int x,int y)const{int a=n/4,b=m/4;return block[wrap(y,b)*a+wrap(x,a)];}
 void build(){if(n%4||m%4)return;for(int j=0;j<m/4;j++)for(int i=0;i<n/4;i++){float v=1;for(int k=0;k<=4;k++)for(int l=0;l<=4;l++)v=std::min(v,get(4*i+l,4*j+k));block.push_back(v);}}
};
struct Ray{float x,y,dx,dy;float layers;};
template<class T>T height(const Texture& h,T x,T y){
 int i=(int)std::floor(x),j=(int)std::floor(y);T u=x-i,v=y-j;
 return (T(h.get(i,j))*(1-u)+T(h.get(i+1,j))*u)*(1-v)+(T(h.get(i,j+1))*(1-u)+T(h.get(i+1,j+1))*u)*v;
}
template<class T>T fvalue(const Texture& h,const Ray& r,T t){return height(h,T(r.x)+T(r.dx)*t,T(r.y)+T(r.dy)*t)-t;}
double march(const Texture& h,const Ray&r,int layers,int& reads,bool fractional){
 float step=1.f/(fractional?r.layers:float(layers)),td=0;float x=r.x,y=r.y,dx=r.dx*step,dy=r.dy*step;
 float a=height(h,x,y);reads=1;
 for(int it=0;it<66+(layers>64?layers:0);it++){
  if(td>=a){float prev=height(h,x-dx,y-dy)-td+step,after=a-td;reads++;float denom=after-prev;return denom==0?td:td-step*after/denom;}
  x+=dx;y+=dy;td+=step;a=height(h,x,y);reads++;
 }
 return NAN;
}
struct Result{double t=-1;int cells=0,meta=0,texels=0,refuse=0,steps=0;};
template<class T>std::array<T,3> coeff(const Texture& h,const Ray&r,int ix,int iy,T t0,T t1){
 T dt=t1-t0,u=std::fma(T(r.dx),t0,T(r.x)-T(ix)),v=std::fma(T(r.dy),t0,T(r.y)-T(iy)),du=T(r.dx)*dt,dv=T(r.dy)*dt;
 T a=h.get(ix,iy),b=T(h.get(ix+1,iy))-a,c=T(h.get(ix,iy+1))-a,d=T(h.get(ix+1,iy+1))-a-b-c;
 return {a+b*u+c*v+d*u*v-t0,b*du+c*dv+d*(u*dv+v*du)-dt,d*du*dv};
}
// Reference: independent all boundary times and monotone bisection after splitting each quadratic at its extremum.
long double reference(const Texture& h,Ray r){
 std::vector<long double> ts={0,1};
 for(auto p:{std::array<float,2>{r.x,r.dx},std::array<float,2>{r.y,r.dy}}){
  long double a=p[0],d=p[1];if(d==0)continue;
  int m=ceil(std::min(a,a+d)),n=floor(std::max(a,a+d));for(int i=m;i<=n;i++){long double t=(i-a)/d;if(t>0&&t<1)ts.push_back(t);}
 }
 std::sort(ts.begin(),ts.end());ts.erase(std::unique(ts.begin(),ts.end()),ts.end());
 for(size_t i=1;i<ts.size();i++){
  long double t0=ts[i-1],t1=ts[i],dt=t1-t0,mid=(t0+t1)*.5L;
  int ix=floorl((long double)r.x+r.dx*mid),iy=floorl((long double)r.y+r.dy*mid);
  // independently reconstruct quadratic from exact height samples at interval endpoints and midpoint.
  long double y0=fvalue(h,r,t0),ym=fvalue(h,r,mid),y1=fvalue(h,r,t1);
  long double A=2*(y1+y0-2*ym),B=y1-y0-A,C=y0;
  if(C<=0)return t0;
  std::array<long double,3> loc={0,1,1};int n=2;
  if(A!=0){long double s=-B/(2*A);if(s>0&&s<1){loc={0,s,1};n=3;}}
  for(int k=1;k<n;k++){
   long double lo=loc[k-1],hi=loc[k];auto eval=[&](long double s){return (A*s+B)*s+C;};
   long double b=eval(hi);if(b>0)continue;
   if(b==0)return t0+dt*hi;
   for(int z=0;z<80;z++){long double mid=(lo+hi)*.5L;if(eval(mid)>0)lo=mid;else hi=mid;}
   return t0+dt*(lo+hi)*.5L;
  }
 }
 return 1;
}
template<class T>int outgoing(T p,T vel){int i=(int)floor(p);if(vel<0&&p==T(i))--i;return i;}
template<class T>bool interval_root(const std::array<T,3>& c,T& root,T tol,bool guarded,bool atzero,bool& uncertain){
 T C=c[0],B=c[1],A=c[2],end=C+B+A;
 uncertain=false;auto f=[&](T s){return std::fma(std::fma(A,s,B),s,C);};
 if(C<=0&&!guarded){root=0;return true;}
 if(guarded&&C<=tol){if(atzero&&C==0){root=0;return true;}uncertain=true;return false;}
 // positive Bernstein lower bound rejects without root solve.
 if(std::min({C,C+B*.5f,end})>tol)return false;
 T hi=1;bool vertex=false;if(A>0){T s=-B/(2*A);if(s>0&&s<1){vertex=true;hi=s;}}
 T lowval=f(hi);
 if(lowval>tol)return false;
 if(guarded&&lowval>=-tol){uncertain=true;return false;}
 if(!guarded&&lowval==0){root=hi;return true;}
 if(!guarded&&lowval>0)return false;
 // one crossing in [0,hi], stable quadratic root using q formula then validation/fallback bisection.
 T candidate=-1;
 if(A==0){if(B!=0)candidate=-C/B;}
 else{
  T disc=std::fma(B,B,-4*A*C);
  if(disc>=0){T q=-.5f*(B+std::copysign(std::sqrt(disc),B));T s0=q/A,s1=q!=0?C/q:T(-1);
   if(s0>=0&&s0<=hi)candidate=s0;if(s1>=0&&s1<=hi&&(candidate<0||s1<candidate))candidate=s1;}
 }
 if(candidate<0||candidate>hi||std::abs(f(candidate))>T(8)*std::numeric_limits<T>::epsilon()*(1+std::abs(C)+std::abs(B)+std::abs(A))){
  T lo=0;for(int k=0;k<(sizeof(T)==4?32:64);k++){T s=(lo+hi)*.5f;if(f(s)>0)lo=s;else hi=s;}candidate=(lo+hi)*.5f;
 }
 if(guarded&&std::abs(f(candidate))>tol){uncertain=true;return false;}
 root=candidate;return true;
}
template<class T>Result dda(const Texture& h,Ray r,bool hierarchy,bool guarded,int cap=512){
 Result out;T t=0;int ix=outgoing(T(r.x),T(r.dx)),iy=outgoing(T(r.y),T(r.dy));T inf=std::numeric_limits<T>::infinity();
 int lastbx=999999,lastby=999999,lastx=999999,lasty=999999;
 T tol=guarded?T(32)*std::numeric_limits<T>::epsilon()*(2+std::abs(r.dx)+std::abs(r.dy)):T(0);
 auto boundary=[&](int cell,T p,T d,int stride){if(d==0)return inf;int b=d>0?(cell+1)*stride:cell*stride;return (T(b)-p)/d;};
 while(t<1 && out.steps++<cap){
  if(hierarchy&&!h.block.empty()){
   int bx=(int)floor(double(ix)/4),by=(int)floor(double(iy)/4);
   T tx=boundary(bx,T(r.x),T(r.dx),4),ty=boundary(by,T(r.y),T(r.dy),4),te=std::min({tx,ty,T(1)});
   bool newblock=(bx!=lastbx||by!=lastby);
   if(newblock){out.meta++;lastbx=bx;lastby=by;}
   if(newblock&&te>t&&T(h.minblock(bx,by))>te+tol){
    if(te>=1){out.t=1;return out;}
    if(guarded&&std::isfinite(tx)&&std::isfinite(ty)&&std::abs(tx-ty)<T(16)*std::numeric_limits<T>::epsilon()){out.refuse=1;return out;}
    // derive next per-axis cell from known outgoing block boundary or interior reconstructed coordinate.
    if(tx==te)ix=r.dx>0?(bx+1)*4:bx*4-1;else ix=outgoing(std::fma(T(r.dx),te,T(r.x)),T(r.dx));
    if(ty==te)iy=r.dy>0?(by+1)*4:by*4-1;else iy=outgoing(std::fma(T(r.dy),te,T(r.y)),T(r.dy));
    t=te;continue;
   }
  }
  T tx=boundary(ix,T(r.x),T(r.dx),1),ty=boundary(iy,T(r.y),T(r.dy),1),te=std::min({tx,ty,T(1)});
  if(guarded&&std::isfinite(tx)&&std::isfinite(ty)&&std::abs(tx-ty)<T(16)*std::numeric_limits<T>::epsilon()&&te<1){out.refuse=1;return out;}
  if(!(te>t)){out.refuse=1;return out;}
  auto c=coeff(h,r,ix,iy,t,te);out.cells++;int ax=std::abs(ix-lastx),ay=std::abs(iy-lasty);out.texels+=ax+ay==1?2:ax==1&&ay==1?3:4;lastx=ix;lasty=iy;T s;bool unclear;
  if(interval_root(c,s,tol,guarded,t==0,unclear)){out.t=double(t+(te-t)*s);return out;}
  if(unclear){out.refuse=1;return out;}
  if(te>=1){out.t=1;return out;}
  if(tx==te)ix+=r.dx>0?1:-1;if(ty==te)iy+=r.dy>0?1:-1;
  t=te;
 }
 out.refuse=1;return out;
}
float rnd(std::mt19937_64&g,float a,float b){return std::uniform_real_distribution<float>(a,b)(g);}
Texture texture(int n,int mode,std::mt19937_64&g){Texture t{n,n};for(int j=0;j<n;j++)for(int i=0;i<n;i++){
 float x=float(i)/n,y=float(j)/n,h=.5f;
 if(mode==0)h=.65f+.25f*sinf(6.28318f*(3*x+y))+.08f*cosf(6.28318f*(x-2*y));
 else if(mode==1)h=((i/2+j/3)%2)? .92f:.08f;
 else if(mode==2)h=(i%17==0||j%23==0)?.06f:.94f;
 else if(mode==3)h=rnd(g,0,1);
 else h=.75f;
 t.h.push_back(std::round(std::clamp(h,0.f,1.f)*255)/255);
 }t.build();return t;}
int main(){
 std::mt19937_64 g(5291);
 for(int n:{32,128,512})for(int mode=0;mode<5;mode++){
  Texture t=texture(n,mode,g);float bmean=0;for(float v:t.block)bmean+=v;bmean/=t.block.size();int count=2000;long long cost[6]={};long long rawtex[3]={};double fpmax=0;int selected_h=0;int miss[6]={},refused[3]={};double max[6]={},sq[6]={};int fpcount=0;
  for(int j=0;j<count;j++){
   float z=rnd(g,0,1),angle=rnd(g,0,2*M_PI),scale=rnd(g,.005,.16),p=scale*n*sqrtf(1-z*z);
   Ray r{rnd(g,-.5,n-.5),rnd(g,-.5,n-.5),p*cosf(angle),p*sinf(angle),64.f+(8.f-64.f)*z};
   auto ref=reference(t,r);int a,b,c;double aa=march(t,r,64,a,true),bb=march(t,r,64,b,false),cc=march(t,r,128,c,false);
   Result d=dda<double>(t,r,false,false),h=dda<double>(t,r,true,false);bool use_h=(std::abs(r.dx)+std::abs(r.dy)>16&&bmean>.25f);selected_h+=use_h;Result f=dda<float>(t,r,use_h,true);Result sel=use_h?h:d;
   auto track=[&](int k,double x,int reads){cost[k]+=reads;double e=std::abs(x-ref);max[k]=std::max(max[k],e);sq[k]+=e*e;miss[k]+=e>1e-3;};
   track(0,aa,a);track(1,bb,b);track(2,cc,c);
   refused[0]+=d.refuse;refused[1]+=h.refuse;refused[2]+=f.refuse;
   if(!d.refuse)track(3,d.t,d.cells);if(!h.refuse)track(4,h.t,h.cells+h.meta);track(5,sel.t,sel.cells+sel.meta);rawtex[0]+=d.texels;rawtex[1]+=h.texels+h.meta;rawtex[2]+=sel.texels+sel.meta;
   if(!f.refuse){fpcount++;fpmax=std::max(fpmax,(double)std::abs(f.t-ref));if(std::abs(f.t-ref)>1e-3){printf("F32 accepted error n%d mode%d %.9Lg %.9g\n",n,mode,ref,f.t);return 2;}}
  }
  printf("n%d mode%d cost",n,mode);for(auto v:cost)printf(" %lld",v);printf(" >.001");for(auto v:miss)printf(" %d",v);printf(" max");for(auto v:max)printf(" %.8g",v);printf(" rms");for(auto v:sq)printf(" %.8g",sqrt(v/count));printf(" refuse %d %d %d fpcount%d fpmax%.9g selectH%d reuseTexels %lld %lld %lld\n",refused[0],refused[1],refused[2],fpcount,fpmax,selected_h,rawtex[0],rawtex[1],rawtex[2]);
 }
return 0;
}
