// Balanced history sampling: test bench. Independent code.
#include <cstdio>
#include <cmath>
#include <vector>
#include <array>
#include <random>
#include <algorithm>
#include <cstring>
#include <string>
#include <cstdint>
#include <fstream>
#include <omp.h>
using namespace std; typedef float F;
struct V{F x,y,z;}; V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}V operator*(V a,F s){return{a.x*s,a.y*s,a.z*s};}
F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}V cr(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}V nrm(V a){return a*(1/sqrtf(dot(a,a)));}
const int W=256,H=144,N=W*H;
struct Box{V a,b;F alb;};struct Sph{V c;F r;F alb;};vector<Box>B;vector<Sph>S;
void scene(){mt19937 g(5);uniform_real_distribution<F>u(0,1);
 for(int i=0;i<26;i++){F x=u(g)*26-13,z=u(g)*20-10,w=.3+u(g)*1.2,d=.3+u(g)*1.2,h=.4+u(g)*2.6;B.push_back({{x-w,0,z-d},{x+w,h,z+d},.3f+.6f*u(g)});}
 for(int i=0;i<10;i++){F x=u(g)*26-13,z=u(g)*20-10;B.push_back({{x-.08f,0,z-.08f},{x+.08f,3.2,z+.08f},.7});B.push_back({{x-.8f,3.0,z-.06f},{x+.8f,3.12,z+.06f},.7});}
 for(int i=0;i<14;i++){F r=.25+u(g)*.6;S.push_back({{u(g)*26-13,r*(.8f+u(g)),u(g)*20-10},r,.3f+.6f*u(g)});}}
bool hit(V o,V d,F tm,F&t,V*n,F*al,bool any){t=tm;bool h=false;V inv={1/d.x,1/d.y,1/d.z};
 if(d.y<0){F q=-o.y/d.y;if(q>1e-4&&q<t){t=q;h=true;if(any)return true;if(n){*n={0,1,0};V p=o+d*q;*al=((int)floorf(p.x)+(int)floorf(p.z))&1?.35:.65;}}}
 for(auto&b:B){F x0=(b.a.x-o.x)*inv.x,x1=(b.b.x-o.x)*inv.x,y0=(b.a.y-o.y)*inv.y,y1=(b.b.y-o.y)*inv.y,z0=(b.a.z-o.z)*inv.z,z1=(b.b.z-o.z)*inv.z;
  F a=max(max(min(x0,x1),min(y0,y1)),min(z0,z1)),c=min(min(max(x0,x1),max(y0,y1)),max(z0,z1));if(a<=c&&a>1e-4&&a<t){t=a;h=true;if(any)return true;if(n){*al=b.alb;*n=a==min(x0,x1)?V{d.x>0?-1.f:1.f,0,0}:a==min(y0,y1)?V{0,d.y>0?-1.f:1.f,0}:V{0,0,d.z>0?-1.f:1.f};}}}
 for(auto&s:S){V q=o-s.c;F b=dot(q,d),c=dot(q,q)-s.r*s.r,D=b*b-c;if(D>0){F a=-b-sqrtf(D);if(a>1e-4&&a<t){t=a;h=true;if(any)return true;if(n){*n=nrm(o+d*a-s.c);*al=s.alb;}}}}
 return h;}
struct G{V p,n;F z;F al;bool ok;};
struct Cam{V o,f,r,u;F s;};
Cam cam(F t,F sp,F rot){Cam c;F a=rot*t;c.f=nrm({.5f*sinf(a+.3f),-1.1f,-.5f*cosf(a+.3f)-.35f});c.o=V{-2+sp*t,11,8-.6f*sp*t};c.r=nrm(cr(c.f,{0,1,0}));c.u=cr(c.r,c.f);c.s=.62;return c;}
void gbuf(Cam c,vector<G>&g){g.resize(N);
#pragma omp parallel for
 for(int i=0;i<N;i++){int x=i%W,y=i/W;F a=((x+.5f)/W*2-1)*c.s,b=(1-(y+.5f)/H*2)*c.s*H/W;V d=nrm(c.f+c.r*a+c.u*b);F t;V n;F al;g[i].ok=hit(c.o,d,1e3,t,&n,&al,false);if(g[i].ok){g[i].p=c.o+d*t;g[i].n=n;g[i].z=t;g[i].al=al;}}}
int SIG;V sun=nrm({.55,.75,.35});
V tang(V n,V&b){V a=fabsf(n.y)<.9?V{0,1,0}:V{1,0,0};V t=nrm(cr(a,n));b=cr(n,t);return t;}
void disk(F u,F v,F&x,F&y){F r=sqrtf(u),a=6.2831853f*v;x=r*cosf(a);y=r*sinf(a);}
F f(const G&g,F dx,F dy){ // dx,dy uniform in unit disk
 V o=g.p+g.n*2e-3f;F t;
 if(SIG==0||SIG==1){V b;V a=tang(sun,b);F s=SIG==0?.045:.12;V d=nrm(sun+a*(dx*s)+b*(dy*s));if(dot(d,g.n)<=0)return 0;return hit(o,d,100,t,0,0,true)?0:1;}
 V b;V a=tang(g.n,b);F z=sqrtf(max(0.f,1-dx*dx-dy*dy));V d=a*dx+b*dy+g.n*z; // cosine hemisphere
 if(SIG==2)return hit(o,d,2.f,t,0,0,true)?0:1;
 V n;F al;if(!hit(o,d,100,t,&n,&al,false))return .35; // bounce: sky .35 or sunlit albedo
 F c=dot(n,sun);if(c<=0)return .05f*al;V q=o+d*t+n*2e-3f;F tt;return al*(.05f+(hit(q,sun,100,tt,0,0,true)?0:1.6f*c));}
// orthonormal (over unit disk) Zernike, order<=2
const int KM=5;void phi(F x,F y,F*o){o[0]=2*x;o[1]=2*y;F r=x*x+y*y;o[2]=1.7320508f*(2*r-1);o[3]=2.4494897f*(x*x-y*y);o[4]=2.4494897f*2*x*y;}
uint32_t hsh(uint32_t a){a^=a>>16;a*=0x7feb352d;a^=a>>15;a*=0x846ca68b;a^=a>>16;return a;}F rnd(uint32_t a,uint32_t b,uint32_t c){return (hsh(a+hsh(b+hsh(c)))>>8)/16777216.f;}
vector<F> bn[2];const int BS=64;
void vac(int ch){int n=BS*BS;mt19937 g(11+ch);vector<F>e(n,0);vector<char>on(n,0);bn[ch].assign(n,0);vector<F>k(n);for(int i=0;i<n;i++){int x=i%BS,y=i/BS;x=min(x,BS-x);y=min(y,BS-y);k[i]=expf(-(x*x+y*y)/(2*1.9f*1.9f));}
 auto add=[&](int p,F s){int px=p%BS,py=p/BS;for(int i=0;i<n;i++)e[i]+=s*k[((i/BS-py+BS)%BS)*BS+(i%BS-px+BS)%BS];};
 vector<int>I;for(int i=0;i<n/10;){int p=g()%n;if(!on[p]){on[p]=1;add(p,1);i++;}}
 for(int it=0;it<2000;it++){int c=-1,v=-1;for(int i=0;i<n;i++)if(on[i]&&(c<0||e[i]>e[c]))c=i;on[c]=0;add(c,-1);for(int i=0;i<n;i++)if(!on[i]&&(v<0||e[i]<e[v]))v=i;on[v]=1;add(v,1);if(v==c)break;}
 vector<char>o2=on;auto e2=e;int m=n/10;for(int r=m-1;r>=0;r--){int c=-1;for(int i=0;i<n;i++)if(on[i]&&(c<0||e[i]>e[c]))c=i;on[c]=0;add(c,-1);bn[ch][c]=r;}
 on=o2;e=e2;for(int r=m;r<n;r++){int v=-1;for(int i=0;i<n;i++)if(!on[i]&&(v<0||e[i]<e[v]))v=i;on[v]=1;add(v,1);bn[ch][v]=r;}for(auto&q:bn[ch])q=(q+.5f)/n;}
struct St{vector<F>C,Mo[KM],Bc[KM],L,su,sv;vector<int>si;void init(){C.assign(N,0);L.assign(N,0);su=sv=C;si.assign(N,0);for(int k=0;k<KM;k++)Mo[k]=Bc[k]=C;}};
F fr(F x){return x-floorf(x);}
struct Meth{const char*n;int samp;int K;int cv;F lam;};
// guided spatial filter
void blur(const vector<F>&in,const vector<G>&g,vector<F>&out,int R,F sg){out.resize(N);
#pragma omp parallel for
 for(int i=0;i<N;i++){if(!g[i].ok){out[i]=0;continue;}int x=i%W,y=i/W;F s=0,w=0;for(int b=-R;b<=R;b++)for(int a=-R;a<=R;a++){int X=x+a,Y=y+b;if(X<0||Y<0||X>=W||Y>=H)continue;int j=Y*W+X;if(!g[j].ok||dot(g[i].n,g[j].n)<.9||fabsf(dot(g[j].p-g[i].p,g[i].n))>.05)continue;F q=expf(-(a*a+b*b)/(2*sg*sg));s+=q*in[j];w+=q;}out[i]=s/w;}}
vector<F> OB[KM];void reference(const vector<G>&g,vector<F>&r,int spp){r.assign(N,0);for(auto&q:OB)q.assign(N,0);
#pragma omp parallel for schedule(dynamic,256)
 for(int i=0;i<N;i++)if(g[i].ok){double s=0,z[KM]={};for(int k=0;k<spp;k++){F u=(k+.5f)/spp,v=fr(k*.6180339887f+rnd(i,0,9)),x,y;disk(u,v,x,y);F a=f(g[i],x,y),ph[KM];phi(x,y,ph);s+=a;for(int l=0;l<KM;l++)z[l]+=a*ph[l];}r[i]=s/spp;for(int l=0;l<KM;l++)OB[l][i]=z[l]/spp;}}
int main(int c,char**v){SIG=atoi(v[1]);F sp=atof(v[2]),rot=c>3?atof(v[3]):0;const char*dump=c>4?v[4]:0;int T=28;F amin=.1;scene();vac(0);vac(1);
 vector<Meth>M={{"inf",4,0,0,0},{"white",0,0,0,0},{"white fix5 est",0,5,2,0},{"white fix5 oracle",0,5,4,0},{"blue+R2",1,0,0,0},{"blue+R2 fix2 est",1,2,2,0},{"blue+R2 fix5 est",1,5,2,0},{"blue+R2 fix5 oracle",1,5,4,0},{"locked R2",2,0,0,0},{"locked fix5 oracle",2,5,4,0},{"steer5",3,5,0,0},{"steer5 fix5 est",3,5,2,0},{"steer5 oracle",3,5,4,0}};
 int m=M.size();vector<St>A(m),P(m);for(auto&a:A)a.init();vector<vector<F>>last(m),ls(m),pr(m),ps(m);vector<G>g,pg;vector<F>ref,pref;vector<double>e1(m),e2(m),fl(m),fs(m);int ne=0;Cam pc;
 for(int t=0;t<T;t++){Cam cm=cam(t,sp,rot);gbuf(cm,g);bool ev=t>=T-5;reference(g,ref,ev?400:160);
  for(int q=0;q<m;q++){swap(A[q],P[q]);St&a=A[q],&p=P[q];if(a.C.empty())a.init();Meth me=M[q];
   vector<F> hC(N),hM[KM],hB[KM],hL(N);for(int k=0;k<KM;k++){hM[k].assign(N,0);hB[k].assign(N,0);}
#pragma omp parallel for
   for(int i=0;i<N;i++){hL[i]=0;hC[i]=0;a.si[i]=0;if(!g[i].ok||t==0)continue;V d=g[i].p-pc.o;F z=dot(d,pc.f);F X=(dot(d,pc.r)/z/pc.s+1)*.5f*W-.5f,Y=(1-dot(d,pc.u)/z/pc.s*W/H)*.5f*H-.5f;int x0=floorf(X),y0=floorf(Y);F fx=X-x0,fy=Y-y0;F w=0;F bw=0;int bj=-1;
     for(int s=0;s<4;s++){int x=x0+(s&1),y=y0+(s>>1);if(x<0||y<0||x>=W||y>=H)continue;int j=y*W+x;if(!pg[j].ok||dot(pg[j].n,g[i].n)<.9||fabsf(dot(pg[j].p-g[i].p,g[i].n))>.03)continue;F q=((s&1)?fx:1-fx)*((s>>1)?fy:1-fy);w+=q;hC[i]+=q*p.C[j];hL[i]+=q*p.L[j];for(int k=0;k<me.K;k++){hM[k][i]+=q*p.Mo[k][j];hB[k][i]+=q*p.Bc[k][j];}if(q>bw){bw=q;bj=j;}}
     if(w>.01f){hC[i]/=w;hL[i]/=w;for(int k=0;k<me.K;k++){hM[k][i]/=w;hB[k][i]/=w;}a.su[i]=p.su[bj];a.sv[i]=p.sv[bj];a.si[i]=p.si[bj]+1;}else{hL[i]=0;hC[i]=0;for(int k=0;k<me.K;k++)hM[k][i]=hB[k][i]=0;}}
   vector<F> nM[KM];if(me.lam>0)for(int k=0;k<me.K;k++)blur(hM[k],g,nM[k],1,1.);
#pragma omp parallel for
   for(int i=0;i<N;i++){if(!g[i].ok){a.C[i]=0;continue;}int x=i%W,y=i/W,b=(y%BS)*BS+x%BS;F al=max(amin,1/(hL[i]+1));F u,vv,dx,dy;F b0=bn[0][b],b1=bn[1][b];
     if(me.samp==4){dx=dy=0;}else if(me.samp==0){u=rnd(i,t,1);vv=rnd(i,t,2);disk(u,vv,dx,dy);}
     else if(me.samp==1){u=fr(b0+t*.7548776662f);vv=fr(b1+t*.5698402910f);disk(u,vv,dx,dy);}
     else if(me.samp==2){if(a.si[i]==0){a.su[i]=fr(b0+t*.7548776662f);a.sv[i]=fr(b1+t*.5698402910f);}u=fr(a.su[i]+a.si[i]*.7548776662f);vv=fr(a.sv[i]+a.si[i]*.5698402910f);disk(u,vv,dx,dy);}
     else{F best=1e9;F o0=fr(b0+t*.7548776662f),o1=fr(b1+t*.5698402910f);const int KC=12;for(int s=0;s<KC;s++){F uu=fr(o0+s*.7548776662f),v2=fr(o1+s*.5698402910f),X,Y,ph[KM];disk(uu,v2,X,Y);phi(X,Y,ph);F e=0;for(int k=0;k<me.K;k++){F m0=hM[k][i];if(me.lam>0)m0=(1-me.lam)*m0+me.lam*nM[k][i];F z=(1-al)*m0+al*ph[k];e+=z*z;}if(e<best){best=e;dx=X;dy=Y;}}}
     F val=me.samp==4?ref[i]:f(g[i],dx,dy);F ph[KM];phi(dx,dy,ph);F cc=hC[i];for(int k=0;k<me.K&&me.cv;k++)cc-=hB[k][i]*hM[k][i];
     a.C[i]=hC[i]+al*(val-hC[i]);a.L[i]=min(hL[i]+1,64.f);F ab=me.cv==3?1.f:me.cv==4?al:max(.05f,1/(hL[i]+1));F cc2=me.cv==1?cc:hC[i];
     for(int k=0;k<me.K;k++){a.Mo[k][i]=hM[k][i]+al*(ph[k]-hM[k][i]);a.Bc[k][i]=hB[k][i]+ab*((me.cv>=3?OB[k][i]:ph[k]*(val-(hL[i]>0?cc2:.5f)))-hB[k][i]);}}
   if(!ev)continue;vector<F>o=a.C;if(me.cv)for(int k=0;k<me.K;k++){vector<F>bb;if(me.cv>=3)bb=a.Bc[k];else blur(a.Bc[k],g,bb,3,2.);
#pragma omp parallel for
     for(int i=0;i<N;i++)o[i]-=bb[i]*a.Mo[k][i];}
   vector<F>s;blur(o,g,s,2,1.2);double x1=0,x2=0;int n=0;pr[q]=last[q];ps[q]=ls[q];last[q]=o;ls[q]=s;vector<F>rs;blur(ref,g,rs,2,1.2);
   for(int i=0;i<N;i++)if(g[i].ok){x1+=pow(o[i]-last[0][i],2);x2+=pow(s[i]-ls[0][i],2);n++;}e1[q]+=x1/n;e2[q]+=x2/n;
   if(dump&&t==T-1){ofstream z(string(dump)+"_"+to_string(q)+".bin",ios::binary);z.write((char*)o.data(),4*N);z.write((char*)s.data(),4*N);}}
  if(ev)ne++;if(dump&&t==T-1){ofstream z(string(dump)+"_ref.bin",ios::binary);z.write((char*)ref.data(),4*N);}
  pg=g;pc=cm;}
 for(int q=0;q<m;q++)printf("%d %.2f %.3f %-18s temporal %.4f  +blur %.4f\n",SIG,sp,rot,M[q].n,sqrt(e1[q]/ne),sqrt(e2[q]/ne));}
