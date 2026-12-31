// Original anisotropic Smith GGX direct path histogram and virtual sphere image.
#include <array>
#include <cmath>
#include <vector>
#include <iostream>
#include <fstream>
#include <iomanip>
#include <algorithm>
#include <cassert>
#include <cstdint>
using namespace std;using V=array<double,3>;const double PI=acos(-1);
V add(V a,V b){for(int i=0;i<3;i++)a[i]+=b[i];return a;}V mul(V a,double k){for(auto &x:a)x*=k;return a;}V prod(V a,V b){for(int i=0;i<3;i++)a[i]*=b[i];return a;}
double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}V unit(V a){return mul(a,1/sqrt(dot(a,a)));}V cross(V a,V b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
struct RNG{uint64_t x;double r(){x+=0x9e3779b97f4a7c15ULL;uint64_t z=x;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return ((z^(z>>31))>>11)*0x1.0p-53+0x1.0p-54;}};
struct Mat{double ax,ay;V f0;};
double lambda(V d,Mat a){double z=max(1e-150,abs(d[2]));return .5*(hypot(z,hypot(a.ax*d[0],a.ay*d[1]))/z-1);}
V normal(V i,Mat a,RNG &r){
 V w=unit({a.ax*i[0],a.ay*i[1],i[2]});double h=hypot(w[0],w[1]);V t=h>1e-15?V{-w[2]*w[0]/h,-w[2]*w[1]/h,h}:V{1,0,0};V b=cross(w,t);
 double x,y;do{y=2*r.r()-1;x=2*r.r()-1;}while(x*x+y*y>=1);
 double z=sqrt(1-y*y),xx=z*(-w[2]+(1+w[2])*r.r()),zz=sqrt(max(0.,1-xx*xx-y*y));V s=add(add(mul(t,xx),mul(b,y)),mul(w,zz));return unit({a.ax*s[0],a.ay*s[1],s[2]});
}
struct Path{V d,w;int n;};
Path walk(V i,Mat a,RNG&r){double C=1;V w={1,1,1};for(int k=0;k<128;k++){V d=mul(i,-1);double l=lambda(d,a),u=r.r();if(d[2]>0){if(l==0||log(u)<=l*log(C))return {d,w,k};C=exp(log(C)-log(u)/l);}else C*=exp(log(u)/(1+l));
  V n=normal(i,a,r);double c=clamp(dot(i,n),0.,1.),f=pow(1-c,5);for(int j=0;j<3;j++)w[j]*=a.f0[j]+(1-a.f0[j])*f;i=add(i,mul(n,-2*c));
 }return {{},{},-1};}
const int N=10,M=16,K=N*M;
V direction(int k){double z=sqrt((k/M+.5)/N),phi=2*PI*(k%M+.5)/M,h=sqrt(1-z*z);return {h*cos(phi),h*sin(phi),z};}
int bin(V d){int i=min(N-1,max(0,int(d[2]*d[2]*N))),j=min(M-1,int(fmod(atan2(d[1],d[0])+2*PI,2*PI)/(2*PI)*M));return i*M+j;}
double D(V h,Mat a){double z=pow(h[0]/a.ax,2)+pow(h[1]/a.ay,2)+h[2]*h[2];return 1/(PI*a.ax*a.ay*z*z);}
double energy(V v,Mat a,int nr,int na){double q=0;for(int i=0;i<nr;i++){double z=(i+.5)/nr,t=sqrt(1-z*z);for(int j=0;j<na;j++){double phi=2*PI*(j+.5)/na;V l={t*cos(phi),t*sin(phi),z},h=unit(add(l,v));q+=D(h,a)/(1+lambda(v,a)+lambda(l,a));}}return q*2*PI/(nr*na*4*v[2]);}
struct Data{vector<V> S,H;vector<double>E,EI,EMC,E0,E90;double avg=0,isoavg=0,maxcheck=0,conv=0;long lost=0,total=0;};
Data build(Mat a,double alpha,int count,uint64_t seed){
 Data t;t.E0.resize(N);t.E90.resize(N);for(int i=0;i<N;i++){double z=sqrt((i+.5)/N),h=sqrt(1-z*z);t.E0[i]=energy({h,0,z},a,96,192);t.E90[i]=energy({0,h,z},a,96,192);}t.S.assign(K*K,V{});t.H.assign(K*K,V{});t.E.resize(K);t.EI.resize(K);t.EMC.resize(K);Mat iso={alpha,alpha,a.f0};
 for(int v=0;v<K;v++){V view=direction(v);double e=energy(view,a,64,128),e2=energy(view,a,96,192);t.E[v]=e2;t.EI[v]=energy(view,iso,96,192);t.avg+=e2/K;t.isoavg+=t.EI[v]/K;t.conv=max(t.conv,abs(e-e2));RNG r{seed+uint64_t(v)*719931};
 for(int k=0;k<count;k++){auto p=walk(view,a,r);t.total++;if(p.n<1){t.lost++;continue;}int j=bin(p.d);auto &g=p.n==1?t.S:t.H;g[v*K+j]=add(g[v*K+j],mul(p.w,1./count));if(p.n==1)t.EMC[v]+=1./count;}
 t.maxcheck=max(t.maxcheck,abs(t.EMC[v]-e2));
 }return t;}
struct Blend{int v[4];double a[4];};
Blend blend(V v){double x=clamp(v[2]*v[2]*N-.5,0.,double(N-1)),y=fmod(atan2(v[1],v[0])+2*PI,2*PI)/(2*PI)*M-.5;if(y<0)y+=M;int i=floor(x),j=floor(y);double a=x-i,b=y-j;return {{i*M+j,i*M+(j+1)%M,min(i+1,N-1)*M+j,min(i+1,N-1)*M+(j+1)%M},{(1-a)*(1-b),(1-a)*b,a*(1-b),a*b}};}
V fetch(vector<V>const&d,Blend b,int j){V q={};for(int k=0;k<4;k++)q=add(q,mul(d[b.v[k]*K+j],b.a[k]));return q;}
double fetch(vector<double>const&d,Blend b){double x=0;for(int i=0;i<4;i++)x+=d[b.v[i]]*b.a[i];return x;}
V light(V d,int kind){ // authored contrasting area-like smooth environmental emitters.
 if(kind==2)return {1,1,1};
 V a=kind==1?unit({-.20,.70,.65}):unit({-.65,.2,.74}),b=kind==1?unit({.8,.1,.45}):unit({.6,-.25,.76});
 double p=pow(max(0.,dot(d,a)),20),q=pow(max(0.,dot(d,b)),30);return add({.04,.06,.095},add(mul({4.5,2.3,.8},p),mul({.5,1.6,4.1},q)));
}
const int W=256,H=192;
using Image=vector<V>;
void save(Image const&a,string p){ofstream f(p,ios::binary);f.write((char*)a.data(),a.size()*sizeof(V));}
struct Images{array<Image,6> a;vector<int> mask;};
Images render(Data const&t,Mat mat,int kind){
 Images o;for(auto &i:o.a)i.assign(W*H,V{.025,.025,.025});o.mask.assign(W*H,0);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){double X=(2*(x+.5)/W-1)*1.32,Y=1-2*(y+.5)/H;if(X*X+Y*Y>=.94*.94)continue;X/=.94;Y/=.94;V n={X,Y,sqrt(max(0.,1-X*X-Y*Y))};V T=unit(cross({0,1,0},n)),B=cross(n,T),v={T[2],B[2],n[2]};Blend z=blend(v);double E=fetch(t.E,z),EI=fetch(t.EI,z),A=t.avg;double xmu=clamp(v[2]*v[2]*N-.5,0.,double(N-1)),f=xmu-floor(xmu),den=v[0]*v[0]+v[1]*v[1],axw=den>1e-12?v[0]*v[0]/den:.5;int m0=floor(xmu),m1=min(m0+1,N-1);double ax0=(1-f)*t.E0[m0]+f*t.E0[m1],ax90=(1-f)*t.E90[m0]+f*t.E90[m1],EA=axw*ax0+(1-axw)*ax90;
 V S={},R={},Kulla={};for(int j=0;j<K;j++){V l=direction(j);V w=add(add(mul(T,l[0]),mul(B,l[1])),mul(n,l[2]));V L=light(w,kind),ss=fetch(t.S,z,j),hh=fetch(t.H,z,j);S=add(S,prod(L,ss));R=add(R,prod(L,add(ss,hh)));
  double f=(1-E)*(1-t.E[j])/(K*max(1e-12,1-A));V q;for(int k=0;k<3;k++){double F=(1+20*mat.f0[k])/21.;q[k]=f*(F*F*A/(1-F*(1-A)));}Kulla=add(Kulla,prod(q,L));}
 V native,aniso,axis;for(int k=0;k<3;k++){native[k]=S[k]*(1+mat.f0[k]*(1/EI-1));aniso[k]=S[k]*(1+mat.f0[k]*(1/E-1));axis[k]=S[k]*(1+mat.f0[k]*(1/EA-1));}
 int p=y*W+x;o.mask[p]=1;o.a[0][p]=S;o.a[1][p]=native;o.a[2][p]=aniso;o.a[3][p]=add(S,Kulla);o.a[4][p]=R;o.a[5][p]=axis;
 }return o;
}
double err(Images const&a,int j){double x=0,y=0;for(int p=0;p<W*H;p++)if(a.mask[p])for(int c=0;c<3;c++){x+=pow(a.a[j][p][c]-a.a[4][p][c],2);y+=pow(a.a[4][p][c],2);}return sqrt(x/y);}
double crossref(Images const&a,Images const&b){double x=0,y=0;for(int p=0;p<W*H;p++)if(a.mask[p])for(int c=0;c<3;c++){x+=pow(a.a[4][p][c]-b.a[4][p][c],2);y+=pow(b.a[4][p][c],2);}return sqrt(x/y);}
int main(int argc,char**argv){assert(argc==2);string out=argv[1];cout<<setprecision(10);
 for(int k=0;k<3;k++){double rough=k==2?.8:.72,alpha=rough*rough,aniso=k==0?0:.8,asp=sqrt(1-.9*aniso);Mat a={alpha/asp,alpha*asp,{.94,.66,.27}};
  auto t=build(a,alpha,16000,110117),u=build(a,alpha,32000,916771);
  double dif=0,emin=1,emax=0,axismax=0,axisrms=0;for(int i=0;i<K;i++){dif=max(dif,abs(t.E[i]-t.EI[i]));emin=min(emin,t.E[i]);emax=max(emax,t.E[i]);V d=direction(i);double w=d[0]*d[0]/max(1e-30,d[0]*d[0]+d[1]*d[1]),q=w*t.E0[i/M]+(1-w)*t.E90[i/M];axismax=max(axismax,abs(q-t.E[i]));axisrms+=pow(q-t.E[i],2)/K;}
  cout<<"mat "<<k<<" rough "<<rough<<" anis "<<aniso<<" ax "<<a.ax<<" ay "<<a.ay<<" paths "<<t.total+u.total<<" lost "<<t.lost+u.lost<<" Eavg "<<t.avg<<" Eiso_avg "<<t.isoavg<<" Eiso_max_delta "<<dif<<" range "<<emin<<" "<<emax<<" direct_energy_max_MC_gap "<<max(t.maxcheck,u.maxcheck)<<" axis_Emax "<<axismax<<" axis_Erms "<<sqrt(axisrms)<<" quadrature_convergence "<<t.conv<<"\n";
  for(int l=0;l<3;l++){auto i=render(u,a,l),j=render(t,a,l);cout<<"scene "<<k<<" "<<l<<" scalar/anisotropic/Kulla/uncorrected/two_axis RMS "<<err(i,1)<<" "<<err(i,2)<<" "<<err(i,3)<<" "<<err(i,0)<<" "<<err(i,5)<<" ref_MC_gap "<<crossref(i,j)<<"\n";for(int m=0;m<6;m++)save(i.a[m],out+"/metal-"+to_string(k)+"-"+to_string(l)+"-"+to_string(m)+".bin");}
 }
}
