#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <random>
#include <vector>
using namespace std;
struct V{double x,y,z;V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}V operator*(double s)const{return{x*s,y*s,z*s};}};
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}V unit(V a){return a*(1/sqrt(dot(a,a)));}
using M=array<double,8>;using SH=array<double,9>;using RGB=array<double,3>;
M basis(V n){return{n.x,n.y,n.z,n.x*n.y,n.y*n.z,3*n.z*n.z-1,n.x*n.z,n.x*n.x-n.y*n.y};}
M add(M a,M b,double w){for(int i=0;i<8;i++)a[i]+=w*b[i];return a;}
double residual(M m){return sqrt(m[3]*m[3]+m[4]*m[4]+m[6]*m[6]+m[7]*m[7]);}
float half(double x){return float((_Float16)x);}double halfup(double x){_Float16 h=x;float d=h;if(d<x){uint16_t b;memcpy(&b,&h,2);b++;memcpy(&h,&b,2);}return double(h);}
struct Tex{int n;vector<M> exact,quant;vector<double>res;double maxres=0;};
vector<Tex> build(vector<V> base,int N){vector<Tex>levels;Tex a;a.n=N;for(auto n:base)a.exact.push_back(basis(n));while(true){for(auto m:a.exact){M q;for(int j=0;j<8;j++)q[j]=half(m[j]);a.quant.push_back(q);double r=halfup(residual(m));a.res.push_back(r);a.maxres=max(a.maxres,r);}levels.push_back(a);if(a.n==1)break;Tex b;b.n=a.n/2;b.exact.resize(b.n*b.n);for(int y=0;y<b.n;y++)for(int x=0;x<b.n;x++)for(int j=0;j<2;j++)for(int i=0;i<2;i++)b.exact[y*b.n+x]=add(b.exact[y*b.n+x],a.exact[(2*y+j)*a.n+2*x+i],.25);a=move(b);}return levels;}
struct Sample{int k,x,y;double w;};vector<Sample> footprint(double u,double v,double lod,const vector<Tex>&l){vector<Sample>s;int k=clamp(int(floor(lod)),0,int(l.size())-1),j=min(k+1,int(l.size())-1);double f=lod-k;for(auto [lev,w]:{pair{k,1-f},pair{j,f}}){if(w==0)continue;int n=l[lev].n;double x=u*n-.5,y=v*n-.5;int a=floor(x),b=floor(y);double dx=x-a,dy=y-b;for(int yy=0;yy<2;yy++)for(int xx=0;xx<2;xx++)s.push_back({lev,(a+xx+n)%n,(b+yy+n)%n,w*(xx?dx:1-dx)*(yy?dy:1-dy)});}return s;}
struct R{V x,y,z;V apply(V n){return x*n.x+y*n.y+z*n.z;}};
R rot(V a,V b){a=unit(a);b=unit(cross(a,b));return{a,b,cross(a,b)};}
SH lighting_basis(V n){return{.282095,.488603*n.y,.488603*n.z,.488603*n.x,1.092548*n.x*n.y,1.092548*n.y*n.z,.315392*(3*n.z*n.z-1),1.092548*n.x*n.z,.546274*(n.x*n.x-n.y*n.y)};}
double eval(SH L,V n){return .886227*L[0]+1.023327*L[1]*n.y+1.023327*L[2]*n.z+1.023327*L[3]*n.x+.858086*L[4]*n.x*n.y+.858086*L[5]*n.y*n.z+.247708*L[6]*(3*n.z*n.z-1)+.858086*L[7]*n.x*n.z+.429043*L[8]*(n.x*n.x-n.y*n.y);}
struct Poly{double c;M p;double norm;double eval(M m)const{double y=c;for(int i=0;i<8;i++)y+=p[i]*m[i];return y;}double compact(M m)const{return c+p[0]*m[0]+p[1]*m[1]+p[2]*m[2]+p[5]*m[5];}double guard(double r)const{return sqrt(p[3]*p[3]+p[4]*p[4]+p[6]*p[6]+p[7]*p[7])*r+(abs(p[0])+abs(p[1])+abs(p[2]))*0x1p-12+abs(p[5])*0x1p-11+1e-12;}};Poly poly(SH L,R r){double a=.429043*L[8],b=.429043*L[4],d=.429043*L[7],e=.429043*L[5],z=3*.247708*L[6];auto Q=[&](V n){return V{a*n.x+b*n.y+d*n.z,b*n.x-a*n.y+e*n.z,d*n.x+e*n.y+z*n.z};};double xx=dot(r.x,Q(r.x)),yy=dot(r.y,Q(r.y)),zz=dot(r.z,Q(r.z)),qavg=(xx+yy)*.5;V l{1.023327*L[3],1.023327*L[1],1.023327*L[2]};return{.886227*L[0]-.247708*L[6]+qavg+(zz-qavg)/3,{dot(l,r.x),dot(l,r.y),dot(l,r.z),2*dot(r.x,Q(r.y)),2*dot(r.y,Q(r.z)),(zz-qavg)/3,2*dot(r.x,Q(r.z)),(xx-yy)/2},max(1e-6,.886227*abs(L[0]))};}
int main(){mt19937_64 g(71293);uniform_real_distribution<double>U(0,1);auto u=[&](){return U(g);};auto vec=[&](){return V{2*u()-1,2*u()-1,2*u()-1};};const int N=64;
printf("profile,n,exact_max,half_max,normalized_rmse,mean_rmse,compact_rmse,gate_accept,gate_max_norm_error,guard_violation,global_accept,clamp_mismatch,static_dynamic_rmse,area_deg\n");
for(int k=0;k<7;k++){vector<V>norms;for(int y=0;y<N;y++)for(int x=0;x<N;x++){double s=.2+.7*u(),t=6.283185307179586*u();V n;if(k==0){s=.65;t=((x%2)+2*(y%2))*1.57079632679;}if(k==2)t=(x%2)*3.14159265359;if(k==3)t=(x%4<2?0:1.57079632679)+((y%2)*3.14159265359);if(k==4){s=.02+.2*(sin(x*.1)+1);t=.7;}if(k==5){s=.65;t=((x%2)+2*(y%2))*1.57079632679;}if(k==6){s=.99*u();t=1.0+2*u();}n={s*cos(t),s*sin(t),sqrt(max(0.,1-s*s))};if(k==5)n=rot({.7,0,.714142842},{0,1,0}).apply(n);norms.push_back(n);}auto lev=build(norms,N);
double exactmax=0,halfmax=0,ns=0,ms=0,cs=0,ss=0,gateerr=0,clampbad=0;int accept=0,viol=0,global=0,clampn=0,adegen=0;long long total=0;
SH staticL[3]{};for(int c=0;c<3;c++){staticL[c][0]=3;auto b=lighting_basis(unit({.5,.4,.7}));for(int j=0;j<9;j++)staticL[c][j]+=2*b[j];}
for(int query=0;query<900;query++){double uu=u(),vv=u(),lod=.5+5.5*u();auto fp=footprint(uu,vv,lod,lev);M m{},q{};double rnorm=0,glob=0;for(auto s:fp){auto&l=lev[s.k];int id=s.y*l.n+s.x;m=add(m,l.exact[id],s.w);q=add(q,l.quant[id],s.w);rnorm+=s.w*l.res[id];glob+=s.w*l.maxres;}
R R0=rot(vec(),vec());SH L[3]{};for(int i=0;i<4;i++){auto b=lighting_basis(unit(vec()));for(int c=0;c<3;c++){double w=u()*2;for(int j=0;j<9;j++)L[c][j]+=w*b[j];}}if(query%5)for(int c=0;c<3;c++)L[c][0]+=3;else{for(int c=0;c<3;c++)L[c]={};auto b=lighting_basis(unit(vec()));for(int c=0;c<3;c++)for(int j=0;j<9;j++)L[c][j]=b[j]*3;}
RGB ref{},clampref{},staticref{};for(auto s:fp){int block=1<<s.k;double w=s.w/(block*block);for(int y=s.y*block;y<(s.y+1)*block;y++)for(int x=s.x*block;x<(s.x+1)*block;x++){auto n=norms[y*N+x],world=R0.apply(n);for(int c=0;c<3;c++){double t=eval(L[c],world);ref[c]+=w*t;clampref[c]+=w*max(0.,t);staticref[c]+=w*eval(staticL[c],n);}}}
bool ok=true,gok=true;double ge=0;for(int c=0;c<3;c++){auto p=poly(L[c],R0);double a=p.eval(m),b=p.eval(q),d=p.compact(q);double normalized=eval(L[c],R0.apply(unit({m[0],m[1],m[2]}))),mean=eval(L[c],R0.apply({m[0],m[1],m[2]}));exactmax=max(exactmax,abs(a-ref[c]));halfmax=max(halfmax,abs(b-ref[c]));double den=p.norm;ns+=pow((normalized-ref[c])/den,2);ms+=pow((mean-ref[c])/den,2);cs+=pow((d-ref[c])/den,2);ss+=pow((staticref[c]-ref[c])/den,2);double bound=p.guard(rnorm),gBound=p.guard(glob);viol+=abs(d-ref[c])>bound+1e-10;ok&=bound<=.005*den;gok&=gBound<=.005*den;ge=max(ge,abs(d-ref[c])/den);clampbad=max(clampbad,abs(max(0.,a)-clampref[c])/den);clampn+=abs(max(0.,a)-clampref[c])/den>1e-5;total++;}
 if(ok){accept++;gateerr=max(gateerr,ge);}global+=gok;if(dot({m[0],m[1],m[2]},{m[0],m[1],m[2]})<1e-8)adegen++;}
printf("%d,900,%.9g,%.9g,%.9g,%.9g,%.9g,%d,%.9g,%d,%d,%.9g,%.9g,%d\n",k,exactmax,halfmax,sqrt(ns/total),sqrt(ms/total),sqrt(cs/total),accept,gateerr,viol,global,clampbad,sqrt(ss/total),adegen);}
}
