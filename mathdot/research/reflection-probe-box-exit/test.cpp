#include <array>
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <random>
#include <limits>
#include <chrono>
using V=std::array<float,3>; using D=std::array<long double,3>;
struct Case{V E,P,O,R;};
V old(const Case& c){
 V n=c.R,q;float len=sqrtf(n[0]*n[0]+n[1]*n[1]+n[2]*n[2]);
 for(auto& x:n)x/=len;
 float t=INFINITY;
 for(int i=0;i<3;i++){float a=(c.E[i]-c.P[i])/n[i], b=(-c.E[i]-c.P[i])/n[i];t=std::min(t,n[i]>0?a:b);}
 for(int i=0;i<3;i++)q[i]=c.P[i]+n[i]*t-c.O[i];return q;
}
V lagarde(const Case& c){
 float t=INFINITY;
 for(int i=0;i<3;i++){float a=(c.E[i]-c.P[i])/c.R[i],b=(-c.E[i]-c.P[i])/c.R[i];t=std::min(t,std::max(a,b));}
 V q;for(int i=0;i<3;i++)q[i]=c.P[i]+c.R[i]*t-c.O[i];return q;
}
V reciprocal(const Case& c){
 float t=INFINITY;
 int k=-1; for(int i=0;i<3;i++)if(c.R[i]!=0){float a=(std::copysign(c.E[i],c.R[i])-c.P[i])/c.R[i];if(a<t){t=a;k=i;}}
 V q;for(int i=0;i<3;i++)q[i]=std::fma(c.R[i],t,c.P[i]-c.O[i]);if(k>=0)q[k]=std::copysign(c.E[k],c.R[k])-c.O[k];return q;
}
V homogeneous(const Case& c,bool &ok){
 V a,d,s,q;ok=true;
 float mx=0;for(int i=0;i<3;i++){
 if(!std::isfinite(c.E[i])||!std::isfinite(c.P[i])||!std::isfinite(c.O[i])||!std::isfinite(c.R[i])||c.E[i]<=0||fabsf(c.P[i])>c.E[i]||fabsf(c.O[i])>=c.E[i])ok=false;
 mx=std::max(mx,fabsf(c.R[i]));}
 if(!ok||mx==0){ok=false;return {};}
 // guard input scale and direction tiny without division or extra normalization;
 // reflection direction is originally a normalized shader vector in ordinary usage
 if(mx<.125f||mx>8){ok=false;return {};}
 for(int i=0;i<3;i++){a[i]=fabsf(c.R[i]);s[i]=std::copysign(c.E[i],c.R[i]);d[i]=fabsf(s[i]-c.P[i]);}
 int k=-1;
 for(int i=0;i<3;i++)if(a[i]>0&&(k<0||d[i]*a[k]<d[k]*a[i]))k=i;
 for(int i=0;i<3;i++)q[i]=std::fma(c.R[i],d[k],(c.P[i]-c.O[i])*a[k]);
 q[k]=(s[k]-c.O[k])*a[k];
 float norm=fabsf(q[0])+fabsf(q[1])+fabsf(q[2]);if(!std::isfinite(norm)||norm==0){ok=false;return {};}return q;
}
D reference(const Case& c){
 long double t=INFINITY;int k=-1;
 for(int i=0;i<3;i++)if(c.R[i]!=0){long double a=((long double)std::copysign(c.E[i],c.R[i])-c.P[i])/c.R[i];if(a<t){t=a;k=i;}}
 D q;for(int i=0;i<3;i++)q[i]=(long double)c.P[i]+(long double)c.R[i]*t-c.O[i];
 if(k>=0)q[k]=(long double)std::copysign(c.E[k],c.R[k])-c.O[k];return q;
}
double angle(const V& q,const D& r){
 D a={q[0],q[1],q[2]},z={a[1]*r[2]-a[2]*r[1],a[2]*r[0]-a[0]*r[2],a[0]*r[1]-a[1]*r[0]};
 long double n=sqrtl(z[0]*z[0]+z[1]*z[1]+z[2]*z[2]), d=a[0]*r[0]+a[1]*r[1]+a[2]*r[2];
 if(!std::isfinite(n)||!std::isfinite(d)||(n==0&&d==0))return INFINITY;
 return atan2l(n,d);
}
int main(){
 std::mt19937_64 rng(147539); std::uniform_real_distribution<float> u(-1,1),v(0,1); 
 for(int mode=0;mode<7;mode++){
 double maxe[4]={},sse[4]={};int bad[4]={},large[4]={},refused=0;
 std::vector<Case> cases;
 for(int j=0;j<120000;j++){
 Case c;for(int i=0;i<3;i++){c.E[i]=powf(10,u(rng)*(mode==4?6:2));c.P[i]=c.E[i]*u(rng);c.O[i]=c.E[i]*u(rng)*.9f;c.R[i]=u(rng);}
 if(mode==1){int k=j%3;c.R[k]=(j&1)?0.f:-0.f;c.P[k]=(j&2)?c.E[k]:-c.E[k];}
 if(mode==2){int k=j%3;c.E[k]=.1f+v(rng)*40;c.P[k]=std::nextafter(c.E[k],0.f);c.O[k]=std::min(c.P[k],c.E[k]-.01f);c.R[k]=v(rng);}
 if(mode==3){int k=j%3;c.P[k]=c.E[k];c.R[k]=-std::max(v(rng),.01f);c.R[(k+1)%3]=0;c.E[(k+1)%3]=c.P[(k+1)%3]=1;}
 if(mode==6){c.E={1,1,1};c.P={.25f,.125f,-.5f};c.O={.1f,0,0};c.R={0.f,0.f,1.f};}
 if(mode==5){int k=j%3;c.E[k]=10;c.P[k]=10;c.R[k]=0;c.R[(k+1)%3]=std::nextafter(0.f,1.f);c.R[(k+2)%3]=1;}
 bool ok;V q[4]={old(c),reciprocal(c),homogeneous(c,ok),lagarde(c)};D ref=reference(c);if(!ok)refused++;
 for(int i=0;i<4;i++){if(i==2&&!ok)continue;double e=angle(q[i],ref);if(!std::isfinite(e)){bad[i]++;continue;} maxe[i]=std::max(maxe[i],e);sse[i]+=e*e;large[i]+=e>1e-4;}
 if(mode==0)cases.push_back(c);
 }
 printf("mode %d refused %d\n",mode,refused);for(int i=0;i<4;i++)printf("method %d invalid %d angular max %.9g rms %.9g >1e-4 %d\n",i,bad[i],maxe[i],sqrt(sse[i]/(120000-bad[i]-(i==2?refused:0))),large[i]);
 if(mode==0){volatile float sink=0;for(int i=0;i<4;i++){auto a=std::chrono::steady_clock::now();for(int j=0;j<12;j++)for(auto &c:cases){bool ok;V q=i==0?old(c):i==1?reciprocal(c):i==2?homogeneous(c,ok):lagarde(c);float norm=fabsf(q[0])+fabsf(q[1])+fabsf(q[2]);sink=sink+q[0]/norm;}auto b=std::chrono::steady_clock::now();printf("timing %d %.4f ms\n",i,std::chrono::duration<double,std::milli>(b-a).count());}}
 }
}
