#include <cstdio>
#include <cmath>
#include <vector>
#include <random>
#include <algorithm>
#include <string>
#include <omp.h>
using namespace std;typedef double D;const int LG=10,S=1<<LG;vector<float>h(S*S);
float H(int x,int y){return h[(y&(S-1))*S+(x&(S-1))];}
int CAP=4000;struct Nd{float a,b,lo,hi;};vector<Nd>P[LG+1],Q[LG+1];
D bil(D x,D y){int X=floor(x),Y=floor(y);D u=x-X,v=y-Y;return (H(X,Y)*(1-u)+H(X+1,Y)*u)*(1-v)+(H(X,Y+1)*(1-u)+H(X+1,Y+1)*u)*v;}
void build(){for(int L=0;L<=LG;L++){int n=S>>L,w=1<<L;P[L].resize(n*n);Q[L].resize(n*n);
#pragma omp parallel for schedule(dynamic)
 for(int j=0;j<n;j++)for(int i=0;i<n;i++){D sx=0,sy=0,m=0,sxx=0;int c=0;D o=w*.5;for(int y=0;y<=w;y++)for(int x=0;x<=w;x++){D z=H(i*w+x,j*w+y);m+=z;sx+=z*(x-o);sy+=z*(y-o);sxx+=(x-o)*(x-o);c++;}
  D a=sx/sxx,b=sy/sxx;D l=1e9,u=-1e9,l0=1e9,u0=-1e9;for(int y=0;y<=w;y++)for(int x=0;x<=w;x++){D z=H(i*w+x,j*w+y);l0=min(l0,z);u0=max(u0,z);D r=z-a*(x-o)-b*(y-o);l=min(l,r);u=max(u,r);}
  if(u-l>=u0-l0){a=b=0;l=l0;u=u0;}P[L][j*n+i]={(float)a,(float)b,(float)l,(float)u};Q[L][j*n+i]={0,0,(float)l0,(float)u0};}}}
// ray: pos texels (x,y), height z decreasing; param t horizontal texels. returns t hit
D trace(vector<Nd>*T,D ox,D oy,D dx,D dy,D z0,D dz,D tol,int top,int&fet,int cap=4000){D t=0,tm=z0/-dz;int L=top;fet=0;D eps=1e-7;
 for(int it=0;it<cap;it++){if(t>=tm)return tm;D x=ox+dx*(t+eps),y=oy+dy*(t+eps);int w=1<<L,n=S>>L;D i=floor(x/w),j=floor(y/w);D tx=dx>0?((i+1)*w-ox)/dx:dx<0?(i*w-ox)/dx:1e9,ty=dy>0?((j+1)*w-oy)/dy:dy<0?(j*w-oy)/dy:1e9;D t1=max(min(tx,ty),t+eps);
  Nd&q=T[L][(((int)j)&(n-1))*n+(((int)i)&(n-1))];fet++;D cx=(i+.5)*w,cy=(j+.5)*w;auto pl=[&](D s){return z0+dz*s-(q.a*(ox+dx*s-cx)+q.b*(oy+dy*s-cy));};
  D f0=pl(t)-q.hi,f1=pl(t1)-q.hi;if(f0>0&&f1>0){t=t1;if(L<top){int W2=1<<(L+1);D X=ox+dx*(t+eps),Y=oy+dy*(t+eps);if(floor(X/W2)!=floor((ox+dx*(t-eps))/W2)||floor(Y/W2)!=floor((oy+dy*(t-eps))/W2))L++;}continue;}
  D te=f0<=0?t:t+(t1-t)*f0/(f0-f1);
  if(q.hi-q.lo<=tol||L==0){D mid=(q.hi+q.lo)/2;D g0=pl(te)-mid,g1=pl(t1)-mid;if(L==0&&q.hi-q.lo>tol){ // exact in cell
     D p=te;D a=te,b=t1;D fa=z0+dz*a-bil(ox+dx*a,oy+dy*a);if(fa<=0)return a;bool ok=false;for(int k=1;k<=8;k++){D c=te+(t1-te)*k/8;D fc=z0+dz*c-bil(ox+dx*(c-1e-9),oy+dy*(c-1e-9));if(fc<=0){b=c;ok=true;break;}a=c;}if(!ok){t=t1;continue;}for(int k=0;k<40;k++){D m=(a+b)/2;if(z0+dz*m-bil(ox+dx*m,oy+dy*m)>0)a=m;else b=m;}return b;}
   if(g0<=0)return te;if(g1<=0)return te+(t1-te)*g0/(g0-g1);t=t1;continue;}
  t=te;L--;}
 return cap<4000?t:tm;}
vector<Nd>K[LG+1];void pack(D depth){for(int L=0;L<=LG;L++){int n=S>>L,w=1<<L;D am=1e-9;for(auto&q:P[L])am=max(am,(D)max(fabsf(q.a),fabsf(q.b)));K[L].resize(n*n);
#pragma omp parallel for
 for(int e=0;e<n*n;e++){int i=e%n,j=e/n;D a=round(P[L][e].a/am*127)/127*am,b=round(P[L][e].b/am*127)/127*am,o=w*.5,l=1e9,u=-1e9;for(int y=0;y<=w;y++)for(int x=0;x<=w;x++){D r=H(i*w+x,j*w+y)-a*(x-o)-b*(y-o);l=min(l,r);u=max(u,r);}
  D st=depth*1.6/1023;D hi=ceil((u+.3*depth)/st)*st-.3*depth;D th=hi-l;D c=th<=.01*1?.01:.01*exp2(ceil(log2(th/.01)*4)/4);K[L][e]={(float)a,(float)b,(float)(hi-c),(float)hi};}}}
D noise(D x,D y,int per,int seed){auto r=[&](int i,int j){unsigned a=((i%per+per)%per)*73856093u^((j%per+per)%per)*19349663u^seed*83492791u;a^=a>>13;a*=0x5bd1e995;a^=a>>15;return (a&0xffffff)/16777215.0;};int i=floor(x),j=floor(y);D u=x-i,v=y-j;u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);return (r(i,j)*(1-u)+r(i+1,j)*u)*(1-v)+(r(i,j+1)*(1-u)+r(i+1,j+1)*u)*v;}
void gen(int k){for(int y=0;y<S;y++)for(int x=0;x<S;x++){D u=(D)x/S,v=(D)y/S,z=0;
 if(k==0){ // carved ornament: smooth
  z=.5+.22*sin(2*M_PI*(3*u+.35*sin(2*M_PI*2*v)))*cos(2*M_PI*(3*v+.3*sin(2*M_PI*2*u)))+.12*sin(2*M_PI*9*u)*sin(2*M_PI*7*v);}
 if(k==1){ // bricks, bevelled, each tilted a little
  D r=v*12;int j=floor(r);D c=u*6+(j&1)*.5;int i=floor(c);D a=c-i,b=r-j;D e=min(min(a,1-a)*2.,min(b,1-b));D t=min(1.,max(0.,(e-.04)/.06));D tl=noise((i%6)*7.3,j*3.1,64,3)-.5;z=t*(.8+.15*tl+.1*(a-.5)*tl);}
 if(k==2){ // roof tiles: sloped planes with steps
  D r=v*10;int j=floor(r);D c=u*8+(j&1)*.5;D a=c-floor(c);z=.15+.6*(r-j)+.2*sin(M_PI*a);}
 if(k==3){D a=.5;for(int o=0;o<7;o++){z+=a*noise(u*(6<<o),v*(6<<o),6<<o,o);a*=.5;}z=min(1.,max(0.,(z-.25)*1.7));} // rough rock
 if(k==4){ // cobbles + fine grain
  D m=9,m2=9;int I=floor(u*10),J=floor(v*10);for(int q=-1;q<=1;q++)for(int p=-1;p<=1;p++){int ii=(I+p+10)%10,jj=(J+q+10)%10;D cx=I+p+.2+.6*noise(ii*5.7,jj*3.3,64,8),cy=J+q+.2+.6*noise(ii*2.9,jj*6.1,64,9);D d=hypot(u*10-cx,v*10-cy);if(d<m){m2=m;m=d;}else if(d<m2)m2=d;}z=min(1.,(m2-m)*2.2);z=sqrt(z*(2-z))*.9+.06*noise(u*128,v*128,128,2);}
 h[y*S+x]=z;}}

int main(){D depth=.06*S;const char*nm[]={"ornament","bricks","roof","rock","cobbles"};
 for(int k=0;k<5;k++){gen(k);for(auto&z:h)z*=depth;build();pack(depth);mt19937 g(2);
  for(D ang:{50.,20.}){D dz=-tan(ang*M_PI/180);D f[3]={},e[3]={};int n=20000;for(int i=0;i<n;i++){D x=g()%100000*S/1e5,y=g()%100000*S/1e5;int q;D ex=trace(Q,x,y,.6,.8,depth,dz,0,LG-3,q);vector<Nd>*T[3]={Q,P,K};for(int m=0;m<3;m++){D r=trace(T[m],x,y,.6,.8,depth,dz,.5,LG-3,q);f[m]+=q;e[m]+=fabs(r-ex)*hypot(1,dz);}}
   printf("%-9s %2g deg: reads minmax %.1f tilted %.1f tilted packed in 32 bits %.1f | mean error %.3f %.3f %.3f texels\n",nm[k],ang,f[0]/n,f[1]/n,f[2]/n,e[0]/n,e[1]/n,e[2]/n);}
  if(k==2||k==1||k==4){ // picture strip: exact, linear, minmax, tilted at an equal budget of reads
   const int W=420,Hh=300;D ang=28*M_PI/180;D dz=-tan(ang);D sc=1.15;FILE*o=fopen((string("p_")+nm[k]+".ppm").c_str(),"wb");fprintf(o,"P6 %d %d 255\n",W*4,Hh);vector<unsigned char>I(W*4*Hh*3);const int BUD=8;
   D az=.45,dx=cos(az),dy=sin(az);
#pragma omp parallel for
   for(int Y=0;Y<Hh;Y++)for(int X=0;X<W;X++){D u=(X-W/2)*sc,v=(Hh-Y)*sc/sin(ang);D x=dx*v-dy*u,y=dy*v+dx*u;for(int m=0;m<4;m++){D t;int q;
     if(m==0)t=trace(Q,x,y,dx,dy,depth,dz,0,LG-3,q);
     else if(m==1){int ns=BUD-1;D tm=depth/-dz,p=0,fp=depth-bil(x,y);t=tm;for(int s=1;s<=ns;s++){D qq=tm*s/ns,fq=depth+dz*qq-bil(x+dx*qq,y+dy*qq);if(fq<=0){t=p+(qq-p)*fp/(fp-fq);break;}p=qq;fp=fq;}}
     else t=trace(m==2?Q:K,x,y,dx,dy,depth,dz,.5,LG-3,q,BUD);
     D px=x+dx*t,py=y+dy*t;D gx=(bil(px+1,py)-bil(px-1,py))/2,gy=(bil(px,py+1)-bil(px,py-1))/2,l=1/sqrt(1+gx*gx+gy*gy);D li=max(0.,(-gx*-.5-gy*.62+.6)*l/1.0);D c=(.16+.8*li)*(.55+.45*bil(px,py)/depth);int V=min(255.,255*pow(c,1/1.6));size_t z=(Y*(size_t)W*4+X+m*W)*3;I[z]=V;I[z+1]=V*.93;I[z+2]=V*.82;}}
   fwrite(I.data(),1,I.size(),o);fclose(o);}
 }}
