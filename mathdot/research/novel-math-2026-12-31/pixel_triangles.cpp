// Pixel triangles: every pixel of a finished picture becomes two tiny triangles, pushed out by a height map and drawn again.
// Compared with an exact ray cast of the displaced scene, one sample per pixel, all with the same shading.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <cstring>
#include <algorithm>
#include <functional>
using namespace std; typedef float F;
struct V{F x,y,z;V(F a=0,F b=0,F c=0):x(a),y(b),z(c){}};
V operator+(V a,V b){return V(a.x+b.x,a.y+b.y,a.z+b.z);} V operator-(V a,V b){return V(a.x-b.x,a.y-b.y,a.z-b.z);} V operator*(V a,F s){return V(a.x*s,a.y*s,a.z*s);}
F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} V cross(V a,V b){return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);} V norm(V a){return a*(1/sqrtf(dot(a,a)));}
F cl(F a,F l,F h){return max(l,min(h,a));} F ss(F a,F b,F x){x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x);}
unsigned hs(int a,int b){unsigned h=a*374761393u+b*668265263u;h=(h^(h>>13))*1274126177u;return h^(h>>16);} F rn(int a,int b){return (hs(a,b)&0xffffff)/16777216.f;}
F vn(F x,F y){int i=floorf(x),j=floorf(y);F u=x-i,v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);return (rn(i,j)*(1-u)+rn(i+1,j)*u)*(1-v)+(rn(i,j+1)*(1-u)+rn(i+1,j+1)*u)*v;}
// height 0..1 and a color number; coordinates in meters
F cob(F x,F y,F*c){x*=5;y*=5;int j=floorf(y);if(j&1)x+=.5;int i=floorf(x);F u=x-i-.5,v=y-j-.5;u+=.12*(rn(i,j)-.5);v+=.12*(rn(j,i+9)-.5);F d=powf(powf(fabsf(u)/.44f,3)+powf(fabsf(v)/.44f,3),1/3.f);*c=.35+.35*rn(i+7,j);return cl((1-d)*2.6f,0,1)*(.72+.2*rn(i,j+3))+.08f*vn(x*6,y*6);}
F brk(F x,F y,F*c){x*=3;y*=6;int j=floorf(y);if(j&1)x+=.5;int i=floorf(x);F u=fabsf(x-i-.5f),v=fabsf(y-j-.5f);F e=min((.5f-u)/3,(.5f-v)/6)*60;*c=.4+.25*rn(i+5,j+2);return ss(.25,.9,e)*(.75+.2*rn(i,j))+.06f*vn(x*9,y*5);}
F orn(F x,F y,F*c){F t=x*2.5f*2*M_PI/1.0f;*c=.62;F r=.5+.5*sinf(t*2+3*sinf(y*9));F k=.5+.5*cosf(y*18);return .15+.55*powf(r,.6)*(.35+.65*k)+.2*ss(.75,.9,.5f+.5f*sinf(y*36+t));}
struct Hit{F t;V p,n,ng;F u,v,h,c;int id;F amp;};
// surfaces: each gives (distance above base, u, v, geometric normal, base point) for a point
struct Srf{int kind;V a;F r,hh,amp;};
vector<Srf> S; F mode_bias=0; // base plane sits at h=bias
bool loc(const Srf&s,V p,F&d,F&u,F&v,V&n){
  if(s.kind==0){d=p.y;u=p.x;v=p.z;n=V(0,1,0);return true;}
  if(s.kind==1){F x=p.x-s.a.x,z=p.z-s.a.z,r=sqrtf(x*x+z*z)+1e-9;d=r-s.r;u=atan2f(z,x)*s.r;v=p.y;n=V(x/r,0,z/r);return p.y<s.hh;}
  if(s.kind==2){d=p.z-s.a.z;u=p.x;v=p.y;n=V(0,0,1);return p.y<s.hh&&p.x>s.a.x&&p.x<s.a.x+s.r;}
  // box: nearest face, sharp corners; displaced along the face normal
  V q=p-s.a;F ax=fabsf(q.x)-s.r,az=fabsf(q.z)-s.r;if(ax>az){d=ax;n=V(q.x>0?1:-1,0,0);u=q.z+7*n.x;}else{d=az;n=V(0,0,q.z>0?1:-1);u=q.x+3*n.z;}v=p.y;return p.y<s.hh;}
F hgt(const Srf&s,F u,F v,F*c){return s.kind==0?cob(u,v,c):s.kind==1?orn(u/(2*M_PI*s.r)*floorf(2*M_PI*s.r*2.5f+.5f)/2.5f,v,c):brk(u,v,c);}
V C,R,U,D3;F foc;int W=480,H=270;
V ray(F x,F y){return norm(R*((x-W/2.f)/foc)+U*((H/2.f-y)/foc)+D3);}
bool proj(V p,F&x,F&y,F&z){V q=p-C;z=dot(q,D3);x=W/2.f+foc*dot(q,R)/z;y=H/2.f-foc*dot(q,U)/z;return z>.01;}
void nrm(Hit&h){const Srf&s=S[h.id];F e=.002,c;F a=hgt(s,h.u+e,h.v,&c),b=hgt(s,h.u-e,h.v,&c),f=hgt(s,h.u,h.v+e,&c),g=hgt(s,h.u,h.v-e,&c);V tu,tv=V(0,1,0);
  if(s.kind==0){tu=V(1,0,0);tv=V(0,0,1);}else if(s.kind==1)tu=V(-h.ng.z,0,h.ng.x);else if(s.kind==2)tu=V(1,0,0);else tu=fabsf(h.ng.x)>.5?V(0,0,1):V(1,0,0);
  h.n=norm(h.ng-tu*((a-b)*s.amp/(2*e))-tv*((f-g)*s.amp/(2*e)));h.h=hgt(s,h.u,h.v,&h.c);}
// first hit; disp=0 plain base, 1 exact displaced (h*amp outwards from base-bias*amp)
Hit cast(V o,V d,int disp,int skip=-1){Hit b;b.t=1e9;b.id=-1;
  for(int i=0;i<(int)S.size();i++){if(i==skip)continue;const Srf&s=S[i];F lo=-mode_bias*s.amp,step=disp?.0015f:.004f;F t0=.05f,t1=60;
    // limit the interval where the shell can be
    if(s.kind==0){if(d.y>=0)continue;t0=(s.amp*1.1f-o.y)/d.y;t1=(-s.amp*1.1f-o.y)/d.y;t0=max(t0,.05f);}
    else if(s.kind==1){F x=o.x-s.a.x,z=o.z-s.a.z,A=d.x*d.x+d.z*d.z,B=x*d.x+z*d.z,rr=s.r+s.amp*1.1f,Q=B*B-A*(x*x+z*z-rr*rr);if(Q<0)continue;t0=(-B-sqrtf(Q))/A;t1=(-B+sqrtf(Q))/A;}
    else if(s.kind==2){if(d.z>=0)continue;t0=(s.a.z+s.amp*1.1f-o.z)/d.z;t1=(s.a.z-s.amp*1.1f-o.z)/d.z;}
    else{F rr=s.r+s.amp*1.1f;V q=o-s.a;F a0=(-rr-q.x)/d.x,a1=(rr-q.x)/d.x,c0=(-rr-q.z)/d.z,c1=(rr-q.z)/d.z;if(a0>a1)swap(a0,a1);if(c0>c1)swap(c0,c1);t0=max(a0,c0);t1=min(a1,c1);if(t0>t1)continue;}
    t0=max(t0,.05f);t1=min(t1,b.t);
    F pd=1;for(F t=t0;t<t1+step;t+=step){V p=o+d*t;F q,u,v,c;V n;bool in=loc(s,p,q,u,v,n);F g=q-lo;if(disp&&in)g-=hgt(s,u,v,&c)*s.amp;else if(!disp)g=q;
      if(in&&p.y>-.2&&g<=0){F a=t-step,e=t;if(pd>0)for(int k=0;k<14;k++){F m=(a+e)/2;V pm=o+d*m;bool im=loc(s,pm,q,u,v,n);F gm=q-lo;if(disp)gm-=hgt(s,u,v,&c)*s.amp;else gm=q;if(im&&gm<=0)e=m;else a=m;}
        if(e<b.t){b.t=e;b.id=i;b.p=o+d*e;loc(s,b.p,q,b.u,b.v,b.ng);b.amp=s.amp;}break;}
      pd=in?g:1;}}
  // flat tops
  for(int i=0;i<(int)S.size();i++){if(i==skip)continue;const Srf&s=S[i];if(s.kind!=1&&s.kind!=3||d.y>=0)continue;F t=(s.hh-o.y)/d.y;if(t<.05||t>b.t)continue;V p=o+d*t;F q,u,v,c=0;V n;loc(s,V(p.x,s.hh-.001f,p.z),q,u,v,n);F l=disp?hgt(s,u,v,&c)*s.amp-mode_bias*s.amp:0;if(q<l){b.t=t;b.id=100+i;b.p=p;b.ng=b.n=V(0,1,0);b.c=.6;b.amp=0;b.h=0;}}
  if(b.id>=0&&b.id<100)nrm(b);return b;}
int SIDES=0;struct Fac{V p,n;F u;};
bool facet(const Srf&s,int k,V o,V d,Fac&f,F&t){F a0=2*M_PI*k/SIDES-M_PI,a1=a0+2*M_PI/SIDES,am=(a0+a1)/2,ap=s.r*cosf(M_PI/SIDES);V n(cosf(am),0,sinf(am));F dn=dot(d,n);if(fabsf(dn)<1e-6f)return false;t=(ap-dot(o-s.a,n))/dn;f.p=o+d*t;V tv(-n.z,0,n.x);F w=dot(f.p-s.a,tv)/(2*s.r*sinf(M_PI/SIDES))+.5f;f.n=norm(V(cosf(a0),0,sinf(a0))*(1-w)+V(cosf(a1),0,sinf(a1))*w);f.u=(a0+(a1-a0)*w)*s.r;return dn<0&&w>=0&&w<=1&&f.p.y<s.hh;}
int fk[4000000];
void poly(vector<Hit>&G){if(!SIDES)return;const Srf&s=S[1];
  #pragma omp parallel for
  for(int i=0;i<W*H;i++){fk[i]=-1;V d=ray(i%W+.5f,i/W+.5f);if(G[i].id==1||G[i].id==101){G[i]=cast(C,d,0,1);}for(int k=0;k<SIDES;k++){Fac f;F t;if(facet(s,k,C,d,f,t)&&t>0&&t<G[i].t){Hit&h=G[i];h.t=t;h.id=1;h.p=f.p;h.ng=f.n;h.u=f.u;h.v=f.p.y;h.amp=s.amp;nrm(h);fk[i]=k;}}
    if(d.y<0){F t=(s.hh-C.y)/d.y;V p=C+d*t;V q=p-s.a;bool in=t>0&&t<G[i].t;for(int k=0;k<SIDES&&in;k++){F am=2*M_PI*(k+.5f)/SIDES;if(q.x*cosf(am)+q.z*sinf(am)>s.r*cosf(M_PI/SIDES))in=false;}if(in){Hit&h=G[i];h.t=t;h.id=101;h.p=p;h.ng=h.n=V(0,1,0);h.c=.6;h.amp=0;h.h=0;}}}}
V L;void shade(const Hit&h,F*o){if(h.id<0){o[0]=.05;o[1]=.06;o[2]=.08;return;}F l=max(0.f,dot(h.n,L))*1.25f+.22f+.12f*h.n.y;F ao=h.id<100?.55f+.45f*cl(h.h*1.6f,0,1):1;F a=h.c*ao;int k=h.id<100?S[h.id].kind:4;F t[5][3]={{.95,.9,.82},{.95,.93,.88},{1,.72,.58},{.85,.88,.95},{.9,.9,.9}};for(int c=0;c<3;c++)o[c]=a*l*t[k][c];}
typedef vector<F> Im; void save(const char*f,const Im&a){FILE*p=fopen(f,"wb");fprintf(p,"P6\n%d %d\n255\n",W,H);for(F v:a)fputc((int)(255*powf(cl(v,0,1),1/2.2f)+.5f),p);fclose(p);}
long tests=0,writes=0,tris=0;
int main(int ac,char**av){int view=atoi(av[1]);mode_bias=atof(av[2]);const char*pre=av[3];if(ac>4){W=atoi(av[4]);H=W*9/16;}if(ac>5)SIDES=atoi(av[5]);
  F A=.045;S={{0,V(),0,0,A},{1,V(-1.1,0,.2),.42,2.1,A},{3,V(1.1,0,-.1),.45,1.1,A},{2,V(-4,0,-1.6),8,1.7,A}};
  V look;if(view==0){C=V(.3,7.2,6.4);look=V(0,.4,0);foc=W*1.15f;}else if(view==1){C=V(.4,1.6,4.2);look=V(0,.75,0);foc=W*.8f;}else{C=V(-.1,1.5,1.9);look=V(-1,.8,.1);foc=W*.9f;}
  D3=norm(look-C);R=norm(cross(D3,V(0,1,0)));U=cross(R,D3);L=norm(V(-.55,.75,.5));
  vector<Hit> G(W*H),T(W*H);
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){V d=ray(x+.5f,y+.5f);G[y*W+x]=cast(C,d,0);T[y*W+x]=cast(C,d,1);}
  poly(G);Im ref(W*H*3),flat(W*H*3);for(int i=0;i<W*H;i++){shade(T[i],&ref[3*i]);shade(G[i],&flat[3*i]);}
  // relief inside each material: 32 steps along the ray below the base surface; the outline stays
  Im rel=flat;vector<F> rz(W*H);
  #pragma omp parallel for schedule(dynamic,4)
  for(int i=0;i<W*H;i++){Hit g=G[i];if(g.id<0||g.id>=100)continue;const Srf&s=S[g.id];V d=norm(g.p-C);F cn=max(.08f,-dot(d,g.ng));V tang=d+g.ng*cn;F c;
    // the search starts at the top of the relief; with a base in the middle it can start above the mesh
    F top=(1-mode_bias)*s.amp,ph=0,pt=-top/cn;V bp;F best=0;Hit q=g;bool ok=false;for(int k=0;k<=32;k++){F h=1.08f-1.08f*k/32;F t=(-(h-mode_bias)*s.amp)/cn;V p=g.p+tang*t;F dd,u,v;V n;loc(s,p,dd,u,v,n);F e=h-hgt(s,u,v,&c);if(e<=0){F w=k?ph/(ph-e):1;t=pt+(t-pt)*w;p=g.p+tang*t;loc(s,p,dd,u,v,n);q.u=u;q.v=v;q.ng=g.ng;nrm(q);ok=true;break;}ph=e;pt=t;}if(ok)shade(q,&rel[3*i]);}
  // the same with the bend of the surface, from how normals change between pixels; rays that come out again show what lies behind
  Im rc=flat;long cut=0,steps=0,nrel=0;
  #pragma omp parallel for schedule(dynamic,4) reduction(+:cut,steps,nrel)
  for(int i=0;i<W*H;i++){Hit g=G[i];if(g.id<0||g.id>=100)continue;nrel++;const Srf&s=S[g.id];V d=norm(g.p-C);F cn=max(.02f,-dot(d,g.ng));
    // shape of the surface from two neighbors (as ddx and ddy give it): dn = K dp
    int x=i%W,y=i/W,jx=i+((x&1)?-1:1),jy=i+((y&1)?-W:W);if(x==W-1)jx=i-1;if(y==H-1)jy=i-W;F K=0;V tg=d+g.ng*cn;F tl=sqrtf(dot(tg,tg))+1e-9f;V td=tg*(1/tl);
    if(g.id==1&&SIDES){Fac f1,f2;F t;facet(s,fk[i],C,ray(x+1.5f,y+.5f),f1,t);facet(s,fk[i],C,ray(x+.5f,y+1.5f),f2,t);V a=f1.p-g.p,b=f2.p-g.p,na=f1.n-g.ng,nb=f2.n-g.ng;a=a-g.ng*dot(a,g.ng);b=b-g.ng*dot(b,g.ng);F aa=dot(a,a),bb=dot(b,b),ab=dot(a,b),de=aa*bb-ab*ab;if(de>1e-16f){F ta=dot(td,a),tb=dot(td,b);F p=(ta*bb-tb*ab)/de,q=(tb*aa-ta*ab)/de;K=max(0.f,dot(na,td)*p+dot(nb,td)*q);}}
    else if(G[jx].id==g.id&&G[jy].id==g.id&&dot(G[jx].ng,g.ng)>.8f&&dot(G[jy].ng,g.ng)>.8f){V a=G[jx].p-g.p,b=G[jy].p-g.p,na=G[jx].ng-g.ng,nb=G[jy].ng-g.ng;a=a-g.ng*dot(a,g.ng);b=b-g.ng*dot(b,g.ng);F aa=dot(a,a),bb=dot(b,b),ab=dot(a,b),de=aa*bb-ab*ab;if(de>1e-14f){F ta=dot(td,a),tb=dot(td,b);F p=(ta*bb-tb*ab)/de,q=(tb*aa-ta*ab)/de;K=max(0.f,dot(na,td)*p+dot(nb,td)*q);}}
    // height above the mesh along the ray: -cn t + K tl^2 t^2/2 ; relief lies between 0 and -amp (mesh on top)
    F A2=.5f*K*tl*tl,dep=s.amp*1.0f,tmax,disc=cn*cn-4*A2*dep;bool leaves=A2>1e-7f&&disc<0;tmax=leaves?cn/A2:(2*dep)/(cn+sqrtf(max(0.f,disc)));
    F ph=0,pt=0,c;Hit q=g;bool ok=false;int N=32;for(int k=0;k<=N;k++){steps++;F t=tmax*k/N;F h=(-cn*t+A2*t*t)/s.amp+mode_bias;V p=g.p+tg*t;F dd,u,v;V n;loc(s,p,dd,u,v,n);if(s.kind==1){F bend=K*tl*t;u=g.u+dot(tg,V(-g.ng.z,0,g.ng.x))*t*(bend>1e-4f?atanf(bend)/bend:1);v=g.v+tg.y*t;}F e=h-hgt(s,u,v,&c);if(e<=0){F w=k?ph/(ph-e):1;t=pt+(t-pt)*w;p=g.p+tg*t;if(s.kind==1){F bend=K*tl*t;q.u=g.u+dot(tg,V(-g.ng.z,0,g.ng.x))*t*(bend>1e-4f?atanf(bend)/bend:1);q.v=g.v+tg.y*t;q.ng=norm(g.ng+td*(K*tl*t));}else{loc(s,p,dd,q.u,q.v,n);}nrm(q);ok=true;break;}ph=e;pt=t;}
    if(ok)shade(q,&rc[3*i]);else if(leaves){cut++;Hit z=cast(C,d,1,g.id);shade(z,&rc[3*i]);}}
  // pixel triangles
  vector<F> sx(W*H),sy(W*H),sz(W*H);for(int i=0;i<W*H;i++){Hit&g=G[i];if(g.id<0){sx[i]=i%W+.5f;sy[i]=i/W+.5f;sz[i]=1e6;continue;}V p=g.p+g.ng*((g.h-mode_bias)*g.amp);proj(p,sx[i],sy[i],sz[i]);}
  vector<F> zb(W*H,1e9);vector<F> srcx(W*H,-1),srcy(W*H,-1);vector<char> how(W*H,0);
  auto joined=[&](int a,int b){Hit&p=G[a],&q=G[b];if(p.id!=q.id)return false;if(p.id<0)return true;if(dot(p.ng,q.ng)<.7f)return false;F e=fabsf(dot(q.p-p.p,p.ng))+fabsf(dot(q.p-p.p,q.ng));return e<.35f*sqrtf(dot(q.p-p.p,q.p-p.p))+.002f;};
  auto tri=[&](int a,int b,int c){tris++;F ax=sx[a],ay=sy[a],bx=sx[b],by=sy[b],cx=sx[c],cy=sy[c];F ar=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax);if(fabsf(ar)<1e-9f)return;int x0=max(0,(int)ceilf(min(ax,min(bx,cx))-.5f)),x1=min(W-1,(int)floorf(max(ax,max(bx,cx))-.5f)),y0=max(0,(int)ceilf(min(ay,min(by,cy))-.5f)),y1=min(H-1,(int)floorf(max(ay,max(by,cy))-.5f));
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){tests++;F px=x+.5f,py=y+.5f;F w1=((px-ax)*(cy-ay)-(py-ay)*(cx-ax))/ar,w2=((bx-ax)*(py-ay)-(by-ay)*(px-ax))/ar,w0=1-w1-w2;if(w0<-1e-5f||w1<-1e-5f||w2<-1e-5f)continue;F z=1/(w0/sz[a]+w1/sz[b]+w2/sz[c]);if(z<zb[y*W+x]){writes++;zb[y*W+x]=z;how[y*W+x]=1;srcx[y*W+x]=w0*(a%W)+w1*(b%W)+w2*(c%W);srcy[y*W+x]=w0*(a/W)+w1*(b/W)+w2*(c/W);}}};
  for(int y=0;y<H-1;y++)for(int x=0;x<W-1;x++){int a=y*W+x,b=a+1,c=a+W,d=c+1;bool ab=joined(a,b),ac_=joined(a,c),bd=joined(b,d),cd=joined(c,d),bc=joined(b,c),ad=joined(a,d);
    if(bc){if(ab&&ac_)tri(a,b,c);if(bd&&cd)tri(b,d,c);}else if(ad){if(ab&&bd)tri(a,b,d);if(ac_&&cd)tri(a,d,c);}}
  // edges: each pixel at a border also stands for its own little square
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){int a=y*W+x;bool e=false;static const int dx[]={1,-1,0,0},dy[]={0,0,1,-1};for(int k=0;k<4;k++){int X=x+dx[k],Y=y+dy[k];if(X<0||Y<0||X>=W||Y>=H||!joined(a,Y*W+X))e=true;}
    if(!e)continue;int X=floorf(sx[a]),Y=floorf(sy[a]);if(X<0||Y<0||X>=W||Y>=H)continue;tests++;if(sz[a]<zb[Y*W+X]-.0f){zb[Y*W+X]=sz[a];srcx[Y*W+X]=x;srcy[Y*W+X]=y;how[Y*W+X]=2;}}
  // holes: take the farther of the filled neighbors, a few rounds
  long holes=0;for(int r=0;r<12;r++){auto z2=zb;auto X2=srcx,Y2=srcy;int left=0;for(int y=0;y<H;y++)for(int x=0;x<W;x++){int a=y*W+x;if(zb[a]<1e8)continue;if(!r)holes++;F bz=-1;for(int k=0;k<4;k++){int X=x+(k==0)-(k==1),Y=y+(k==2)-(k==3);if(X<0||Y<0||X>=W||Y>=H)continue;int b=Y*W+X;if(zb[b]<1e8&&zb[b]>bz){bz=zb[b];X2[a]=srcx[b];Y2[a]=srcy[b];z2[a]=bz;how[a]=3;}}if(bz<0)left++;}zb=z2;srcx=X2;srcy=Y2;if(!left)break;}
  // color: from the finished flat picture, blended only between joined pixels
  Im pt(W*H*3),pm(W*H*3);for(int i=0;i<W*H;i++){F x=cl(srcx[i],0,W-1.001f),y=cl(srcy[i],0,H-1.001f);int X=x,Y=y;F u=x-X,v=y-Y;int near=(int)(y+.5f)*W+(int)(x+.5f);F s=0,o[3]={0,0,0};for(int k=0;k<4;k++){int j=(Y+(k>>1))*W+X+(k&1);F w=((k&1)?u:1-u)*((k>>1)?v:1-v);if(w<=0||!(j==near||joined(near,j)))continue;s+=w;for(int c=0;c<3;c++)o[c]+=w*flat[3*j+c];}for(int c=0;c<3;c++)pt[3*i+c]=s>0?o[c]/s:flat[3*near+c];
    // deferred variant: move the place on the surface, then shade there
    Hit h=G[near];if(h.id>=0&&h.id<100){V bp;F s2=0;V acc;for(int k=0;k<4;k++){int j=(Y+(k>>1))*W+X+(k&1);F w=((k&1)?u:1-u)*((k>>1)?v:1-v);if(w<=0||!(j==near||joined(near,j)))continue;s2+=w;acc=acc+G[j].p*w;}h.p=acc*(1/s2);F dd;loc(S[h.id],h.p,dd,h.u,h.v,h.ng);nrm(h);}shade(h,&pm[3*i]);}
  // 2008 method: pyramid of displacement vectors, pull from coarse to fine
  Im p8(W*H*3);{vector<vector<F>> ax,ay;vector<int> ws,hs_;ax.push_back({});ay.push_back({});ax[0].resize(W*H);ay[0].resize(W*H);for(int i=0;i<W*H;i++){ax[0][i]=sx[i]-(i%W+.5f);ay[0][i]=sy[i]-(i/W+.5f);}ws={W};hs_={H};for(int l=1;l<=4;l++){int w=(ws[l-1]+1)/2,h=(hs_[l-1]+1)/2;vector<F>a(w*h),b(w*h);for(int y=0;y<h;y++)for(int x=0;x<w;x++){F s=0,t=0;for(int k=0;k<4;k++){int X=min(ws[l-1]-1,2*x+(k&1)),Y=min(hs_[l-1]-1,2*y+(k>>1));s+=ax[l-1][Y*ws[l-1]+X];t+=ay[l-1][Y*ws[l-1]+X];}a[y*w+x]=s/4;b[y*w+x]=t/4;}ax.push_back(a);ay.push_back(b);ws.push_back(w);hs_.push_back(h);}
    auto smp=[&](int l,F x,F y,F&a,F&b){F k=1<<l;x=cl(x/k-.5f,0,ws[l]-1.001f);y=cl(y/k-.5f,0,hs_[l]-1.001f);int X=x,Y=y;F u=x-X,v=y-Y;a=b=0;for(int q=0;q<4;q++){int j=min(hs_[l]-1,Y+(q>>1))*ws[l]+min(ws[l]-1,X+(q&1));F w=((q&1)?u:1-u)*((q>>1)?v:1-v);a+=w*ax[l][j];b+=w*ay[l][j];}};
    for(int i=0;i<W*H;i++){F tx=i%W+.5f,ty=i/W+.5f,x=tx,y=ty;for(int l=4;l>=0;l--){F a,b,sa=0,sb=0,k=(1<<l)*.5f;for(int q=0;q<4;q++){smp(l,x+((q&1)?k:-k),y+((q>>1)?k:-k),a,b);sa+=a/4;sb+=b/4;}x=tx-sa;y=ty-sb;}int j=(int)cl(y,0,H-1)*W+(int)cl(x,0,W-1);for(int c=0;c<3;c++)p8[3*i+c]=flat[3*j+c];}}
  // pull with a search: 24 steps along the push of the strongest neighbor (this is how newer screen passes work, roughly)
  Im rm(W*H*3);{int rr=6;for(int y=0;y<H;y++)for(int x=0;x<W;x++){int i=y*W+x;F mx=0,my=0,m=-1;for(int Y=max(0,y-rr);Y<=min(H-1,y+rr);Y+=3)for(int X=max(0,x-rr);X<=min(W-1,x+rr);X+=3){int j=Y*W+X;Hit&g=G[j];if(g.id<0||g.id>=100)continue;F a,b,z;proj(g.p+g.ng*g.amp,a,b,z);a-=X+.5f;b-=Y+.5f;F l=a*a+b*b;if(l>m){m=l;mx=a;my=b;}}
      F bz=1e9;int bj=i;if(m>0){F a0=-(1-mode_bias)*1.1f-.0f,a1=mode_bias*1.1f;for(int k=0;k<=24;k++){F t=a0+(a1-a0)*k/24;F X=x+.5f+mx*t,Y=y+.5f+my*t;if(X<0||Y<0||X>=W||Y>=H)continue;int j=(int)Y*W+(int)X;F ex=sx[j]+(X-(int)X-.5f)-(x+.5f),ey=sy[j]+(Y-(int)Y-.5f)-(y+.5f);F st=sqrtf(m)*(a1-a0)/24;if(ex*ex+ey*ey<max(.6f,st*st)&&sz[j]<bz){bz=sz[j];bj=j;}}}
      if(bz>1e8)bj=i;for(int c=0;c<3;c++)rm[3*i+c]=flat[3*bj+c];}}
  auto rep=[&](const char*n,const Im&a){long po=0,pq=0;double e=0;long bad=0,ob=0,ot=0,pn=0,pb=0;for(int i=0;i<W*H;i++){F m=0,s=0;for(int c=0;c<3;c++){F d=powf(cl(a[3*i+c],0,1),1/2.2f)-powf(cl(ref[3*i+c],0,1),1/2.2f);m=max(m,fabsf(d));s+=fabsf(d);}e+=s/3;bad+=m>20/255.f;bool o=T[i].id!=G[i].id;if(G[i].id==1||T[i].id==1){pn++;pb+=m>20/255.f;if(o){po++;pq+=m>20/255.f;}}ot+=o;ob+=o&&m>20/255.f;}printf("%-34s mean %.2f  pixels off by >20: %5.2f %%   of the %ld outline pixels wrong: %5.1f %% | pillar: %5.2f %% off, outline %5.1f %% wrong of %ld\n",n,e/(W*H)*255,100.*bad/(W*H),ot,100.*ob/max(1l,ot),100.*pb/max(1l,pn),100.*pq/max(1l,po),po);};
  printf("view %d, base at %.1f, %dx%d\n",view,mode_bias,W,H);rep("flat with normal maps",flat);rep("relief in the material, 32 steps",rel);rep("relief that knows the bend",rc);rep("screen pass of 2008",p8);rep("screen pass with search",rm);rep("pixel triangles, move the picture",pt);rep("pixel triangles, move the place",pm);
  printf("bend: cut %ld pixels, %.1f steps per pixel\n",cut,steps/(double)max(1l,nrel));printf("per pixel: triangles %.2f, inside tests %.2f, writes %.2f; holes %.3f %%\n",tris/(double)(W*H),tests/(double)(W*H),writes/(double)(W*H),100.*holes/(W*H));
  char f[200];const char*nm[]={"ref","flat","rel","p8","rm","pt","pm","rc"};const Im*im[]={&ref,&flat,&rel,&p8,&rm,&pt,&pm,&rc};for(int k=0;k<8;k++){sprintf(f,"%s_%s.ppm",pre,nm[k]);save(f,*im[k]);}}
