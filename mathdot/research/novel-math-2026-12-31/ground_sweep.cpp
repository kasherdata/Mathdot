// Raised ground from one height value per pixel: a sweep along the screen lines that run to the point straight below the camera.
// Compared with an exact ray cast of the same height field and with ordinary relief (steps inside the material).
// build: g++ -O2 -fopenmp ground_sweep.cpp -o ground_sweep ; use: ground_sweep DIST LOOKS_DOWN FOV HEIGHT_CM WIDTH SUN_ELEVATION PREFIX
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <algorithm>
#include <functional>
using namespace std; typedef float F;
F cl(F a,F l,F h){return max(l,min(h,a));}
unsigned hs(int a,int b){unsigned h=a*374761393u+b*668265263u;h=(h^(h>>13))*1274126177u;return h^(h>>16);} F rn(int a,int b){return (hs(a,b)&0xffffff)/16777216.f;}
F vn(F x,F y){int i=floorf(x),j=floorf(y);F u=x-i,v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);return (rn(i,j)*(1-u)+rn(i+1,j)*u)*(1-v)+(rn(i,j+1)*(1-u)+rn(i+1,j+1)*u)*v;}
// cobbles, 20 cm, with a slow swell: height 0..1 and a color number
F hgt(F x,F y,F&c){F X=x*5,Y=y*5;int j=floorf(Y);if(j&1)X+=.5;int i=floorf(X);F u=X-i-.5,v=Y-j-.5;u+=.12*(rn(i,j)-.5);v+=.12*(rn(j,i+9)-.5);F d=powf(powf(fabsf(u)/.44f,3)+powf(fabsf(v)/.44f,3),1/3.f);c=.35+.35*rn(i+7,j);return (cl((1-d)*2.6f,0,1)*(.72+.2*rn(i,j+3))+.08f*vn(X*3,Y*3))*(.7f+.3f*vn(x*1.3f,y*1.3f));}
int W,H;F A,cy,f,sp,cp,sunx,sunz,sune;
struct P{F s,k;}; // horizontal distance from the camera's foot, along unit direction; k unused
void ray(F x,F y,F&dx,F&dy,F&dz){F a=(x-W/2.f)/f,b=(H/2.f-y)/f;dx=a;dy=b*cp-sp;dz=b*sp+cp;}
F colr(F gx,F gz,bool lit){F c,c1,e=.002;F h=hgt(gx,gz,c);F nx=-(hgt(gx+e,gz,c1)-hgt(gx-e,gz,c1))*A/(2*e),nz=-(hgt(gx,gz+e,c1)-hgt(gx,gz-e,c1))*A/(2*e);F l=1/sqrtf(nx*nx+nz*nz+1);F ce=cosf(sune);F d=max(0.f,(nx*sunx*ce+nz*sunz*ce+sinf(sune))*l);c*=.45f+.55f*cl(h*2.2f,0,1);return 255*powf(cl(c*(.30f+(lit?1.05f*d:0)),0,1),1/2.2f);}
bool sunlit(F gx,F gz,F h,int n,bool exact){F tl=tanf(sune),L=(A-h)/tl;if(L<=0)return true;F c;if(exact)n=max(4,(int)(L/.002f));for(int k=1;k<=n;k++){F t=L*k/n;if(hgt(gx+sunx*t,gz+sunz*t,c)*A>h+t*tl+.0008f)return false;}return true;}
int main(int ac,char**av){F D=atof(av[1]),pit=atof(av[2])*M_PI/180,fov=atof(av[3])*M_PI/180;A=atof(av[4])/100;W=atoi(av[5]);H=W*9/16;sune=atof(av[6])*M_PI/180;sunx=cosf(.6);sunz=-sinf(.6)*.0f+sqrtf(1-sunx*sunx);
 cy=D*sinf(pit)+0.f;f=H/2.f/tanf(fov/2);sp=sinf(pit);cp=cosf(pit);int N=W*H;
 F far=60; F yv=H/2.f+f*cp/sp; // row of the point straight below the camera
 vector<F> ref(N),col;vector<F> rs(N,-1);vector<char> rl(N);
 auto base=[&](F x,F y,F&gx,F&gz,F&s){F a,b,c;ray(x,y,a,b,c);if(b>=-1e-4)return false;F t=cy/-b;gx=a*t;gz=c*t;s=sqrtf(gx*gx+gz*gz);return s<far;};
 #pragma omp parallel for schedule(dynamic,4)
 for(int i=0;i<N;i++){F x=i%W+.5f,y=i/W+.5f,gx,gz,s;ref[i]=150;if(!base(x,y,gx,gz,s))continue;F ux=gx/s,uz=gz/s,s0=s*(cy-A)/cy;int n=max(8,(int)((s-s0)/.0015f));F c,ph=0,pt=s0;bool ok=false;for(int k=0;k<=n;k++){F q=s0+(s-s0)*k/n,ry=cy*(1-q/s),e=ry-hgt(ux*q,uz*q,c)*A;if(e<=0){F w=k?ph/(ph-e):1;q=pt+(q-pt)*w;s=q;ok=true;break;}ph=e;pt=q;}
   rs[i]=s;F h=hgt(ux*s,uz*s,c)*A;rl[i]=sunlit(ux*s,uz*s,h,0,true);ref[i]=colr(ux*s,uz*s,rl[i]);}
 auto save=[&](const vector<F>&v,const char*n){char b[200];sprintf(b,"%s_%s.pgm",av[7],n);FILE*o=fopen(b,"wb");fprintf(o,"P5 %d %d 255\n",W,H);for(F q:v)fputc((int)cl(q+.5f,0,255),o);fclose(o);};save(ref,"exact");
 auto rep=[&](const char*n,const vector<F>&v,const vector<F>&s,const vector<char>&l,double hc,double br){double e=0,m=0;int c=0,b=0,bs=0,lw=0;for(int i=0;i<N;i++)if(rs[i]>0){double d=fabs(v[i]-ref[i]);e+=d;b+=d>20;c++;F px=fabsf(s[i]-rs[i])*cy/(rs[i]*rs[i]+cy*cy)*f;bs+=px>1;lw+=l[i]!=rl[i];}
   printf("  %-34s mean error %5.2f  clearly wrong %5.1f%%  place off by over a pixel %5.1f%%  shadow wrong %5.1f%%  height lookups %5.1f  plain buffer reads %4.1f\n",n,e/c,100.*b/c,100.*bs/c,100.*lw/c,hc,br);save(v,n);};
 printf("camera %.1f m away, %.0f degrees down, %.0f degree view, %.0f cm high, %dx%d, sun %.0f degrees\n",D,pit*180/M_PI,fov*180/M_PI,A*100,W,H,sune*180/M_PI);
 {vector<F>v(N,150),s(N,-1);vector<char>l(N,1);
 #pragma omp parallel for
  for(int i=0;i<N;i++){F gx,gz,q;if(base(i%W+.5f,i/W+.5f,gx,gz,q)){s[i]=q;v[i]=colr(gx,gz,1);}}rep("flat",v,s,l,1,0);}
 for(int st:{4,8,16,32}){vector<F>v(N,150),s(N,-1);vector<char>l(N,1);double cnt=0;int cn=0;
 #pragma omp parallel for reduction(+:cnt,cn)
  for(int i=0;i<N;i++){F gx,gz,q;if(!base(i%W+.5f,i/W+.5f,gx,gz,q))continue;F ux=gx/q,uz=gz/q,s0=q*(cy-A)/cy,ph=0,pt=s0,c;F S=q;for(int k=0;k<=st;k++){cnt++;F t=s0+(q-s0)*k/st,ry=cy*(1-t/q),e=ry-hgt(ux*t,uz*t,c)*A;if(e<=0){F w=k?ph/(ph-e):1;S=pt+(t-pt)*w;break;}ph=e;pt=t;}
   s[i]=S;F h=hgt(ux*S,uz*S,c)*A;l[i]=sunlit(ux*S,uz*S,h,st/2,false);cnt+=st/2;cn++;v[i]=colr(ux*S,uz*S,l[i]);}
  char n[40];sprintf(n,"relief_%d",st);rep(n,v,s,l,cnt/cn,0);}
 // sweep. One height per pixel; a few extra rows below the picture
 {int G=0;{F a,b;for(int g=1;g<H;g++){F gx,gz,s;base(W/2,H+g,gx,gz,s);F top=cy-A;F rowtop=H/2.f-f*((-top*cp+s*sp)/(top*sp+s*cp));if(rowtop<H){G=g+1;}else break;}}
  int HB=H+G;vector<F>hb(W*HB,0);
 #pragma omp parallel for
  for(int i=0;i<W*HB;i++){F gx,gz,s,c;if(base(i%W+.5f,i/W+.5f,gx,gz,s))hb[i]=hgt(gx,gz,c)*A;}
  // sun first: shade height carried along lines that run with the sun on the ground (all meet in one point on the horizon)
  // shadow height at a pixel = max over the way toward the sun; done as a scan from the sun side
  vector<F> sh(W*HB,0);
  {F vxn=sunx,vzn=sunz; // vanishing point of the ground direction toward the sun
   F q=vzn*cp,VX=W/2.f+f*vxn/q,VY=H/2.f-f*(vzn*sp)/q;bool steep=fabsf(VY-HB/2.f)>fabsf(VX-W/2.f);bool ahead=q>0;
   // lines through (VX,VY); walk one pixel at a time on the longer axis, starting from the sun's side
   int L=steep?HB:W,M=steep?W:HB;F va=steep?VY:VX,vb=steep?VX:VY;bool fromVP=ahead; // sun side is the vanishing point's side
   F a0=va<L/2.f?0.5f:L-.5f,a1=va<L/2.f?L-.5f:.5f; if(!fromVP)swap(a0,a1);int dir=a1>a0?1:-1;
   // lines one pixel apart at the end that is far from the vanishing point
   F ae=fabsf(.5f-va)>fabsf(L-.5f-va)?.5f:L-.5f,an=ae<L/2?L-.5f:.5f;F r=(an-va)/(ae-va);F lo=min(0.f,vb+(0-vb)/r),hi=max((F)M,vb+(M-vb)/r);int nl=min(20000,(int)(hi-lo)+1);vector<F> acc(W*HB,-1);
 #pragma omp parallel for
   for(int li=0;li<nl;li++){F be=lo+li+.5f;F top=0;F pgx=0,pgz=0;bool pv=false;F tl=tanf(sune);for(int k=0;k<L;k++){F a=a0+dir*k,b=vb+(be-vb)*(a-va)/(ae-va);if(b<0||b>=M){pv=false;top=0;continue;}F X=steep?b:a,Y=steep?a:b,gx,gz,s;if(!base(X,Y,gx,gz,s)){pv=false;top=0;continue;}
      F fx=cl(b-.5f,0,M-1.001f);int j=fx;F w=fx-j;int ia=a;auto id=[&](int bb){return steep?ia*W+bb:bb*W+ia;};F h=hb[id(j)]*(1-w)+hb[id(min(j+1,M-1))]*w;
      if(pv){F ds=hypotf(gx-pgx,gz-pgz);top-=ds*tl;}int o=id(min(M-1,(int)b));sh[o]=max(0.f,top);top=max(top,h);pgx=gx;pgz=gz;pv=true;}}
  }
  // view: running highest row along each line
  F ytop=0;{F gx,gz,s;while(ytop<H&&!base(W/2.f,ytop+.5f,gx,gz,s))ytop++;}int y0=ytop;F r=(HB-yv)/(y0+.5f-yv);F lo=0,hi=W; // lines one pixel apart in the top row
  F ex=W/2.f*(1/r-1);if(ex>0){lo-=0;}
  // at the bottom the lines are closer together; cover the bottom corners too
  lo=min(0.f,W/2.f+(0-W/2.f)/r);hi=max((F)W,W/2.f+(W/2.f)/r);int nl=hi-lo;int nr=H-y0;vector<F> src(nl*nr,-1);double reads=0;
 #pragma omp parallel for reduction(+:reads)
  for(int li=0;li<nl;li++){F xt=lo+li+.5f;F M=1e9,ps=0,pY=0;bool pv=false;for(int y=HB-1;y>=y0;y--){F Y=y+.5f,X=W/2.f+(xt-W/2.f)*(Y-yv)/(y0+.5f-yv);if(X<0||X>=W){pv=false;M=1e9;continue;}F gx,gz,s;if(!base(X,Y,gx,gz,s))continue;F fx=cl(X-.5f,0,W-1.001f);int j=fx;F w=fx-j;F h=hb[y*W+j]*(1-w)+hb[y*W+min(W-1,j+1)]*w;reads++;
     // row where the raised point lands; along one line only the forward distance matters
     F lx=gx/s,lz=gz/s;F zc=(cy-h)*sp+s*lz*cp,yc=-(cy-h)*cp+s*lz*sp;F Yp=H/2.f-f*yc/zc;
     if(!pv){pv=true;M=Yp;ps=s;pY=Yp;for(int q=min(H-1,(int)ceilf(Y-.5f));q>=max(y0,(int)ceilf(Yp-.5f));q--)src[(q-y0)*nl+li]=s;continue;}
     if(Yp<M){int qa=(int)ceilf(M-.5f)-1,qb=max(y0,(int)ceilf(Yp-.5f));for(int q=min(qa,H-1);q>=qb;q--){F t=(pY-(q+.5f))/(pY-Yp);src[(q-y0)*nl+li]=ps+(s-ps)*cl(t,0,1);}M=Yp;}ps=s;pY=Yp;}}
  vector<F>v(N,150),s(N,-1);vector<char>l(N,1);
 #pragma omp parallel for
  for(int i=0;i<N;i++){F x=i%W+.5f,y=i/W+.5f,gx,gz,q;if(!base(x,y,gx,gz,q))continue;int row=i/W-y0;F xt=W/2.f+(x-W/2.f)*(y0+.5f-yv)/(y-yv)-lo;int li=cl(floorf(xt),0,nl-1);F S=src[row*nl+li];if(S<0)S=q;s[i]=S;F ux=gx/q,uz=gz/q,c;F px=ux*S,pz=uz*S;F h=hgt(px,pz,c)*A;
    // shade height at the place that was hit, read from the buffer
    F zc=cy*sp+pz*cp,yc=-cy*cp+pz*sp;F X=W/2.f+f*px/zc,Y=H/2.f-f*yc/zc;int a=cl(X,0,W-1),b=cl(Y,0,HB-1);l[i]=sh[b*W+a]<=h+.0015f;v[i]=colr(px,pz,l[i]);}
  rep("sweep_both",v,s,l,(double)HB/H+0,reads/N*2+2+3);
 #pragma omp parallel for
  for(int i=0;i<N;i++)if(s[i]>0){F x=i%W+.5f,y=i/W+.5f,gx,gz,q,c;base(x,y,gx,gz,q);F px=gx/q*s[i],pz=gz/q*s[i];l[i]=sunlit(px,pz,hgt(px,pz,c)*A,8,false);v[i]=colr(px,pz,l[i]);}
  rep("sweep_view_8_sun_steps",v,s,l,(double)HB/H+8,reads/N+1);printf("  sweep: %d extra rows, %.2f line points per pixel\n",G,reads/N);}
}
