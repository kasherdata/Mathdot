// Counts reads of a depth pyramid walk for reflections in a hall, plain cells against cells with a plane.
#include <cstdio>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstdlib>
using namespace std; typedef double D; struct V{D x,y,z;};
V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} V operator*(V a,D s){return{a.x*s,a.y*s,a.z*s};} V operator-(V a,V b){return a+b*-1;} D dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} V nrm(V a){return a*(1/sqrt(dot(a,a)));}
struct Box{V a,b;}; vector<Box> boxes;
D cast(V o,V d,V&n,int&id){D best=1e9;id=-1;for(size_t i=0;i<boxes.size();i++){D t0=1e-6,t1=1e9;int ax=0;D*O=&o.x,*Dd=&d.x,*A=&boxes[i].a.x,*B=&boxes[i].b.x;bool ok=true;for(int k=0;k<3;k++){D p=(A[k]-O[k])/Dd[k],q=(B[k]-O[k])/Dd[k];if(p>q)swap(p,q);if(p>t0){t0=p;ax=k;}t1=min(t1,q);if(t0>t1){ok=false;break;}}if(ok&&t0>1e-5&&t0<best){best=t0;id=i;n={0,0,0};(&n.x)[ax]=(&d.x)[ax]>0?-1:1;}}return best;}
int main(int c,char**v){int W=1920/2*2,H=1080/2*2; D camh=atof(v[1]),pitch=atof(v[2])*M_PI/180,fov=45*M_PI/180; int stat=atoi(v[3]);
 boxes.push_back({{-30,-1,-60},{30,0,20}});boxes.push_back({{-30,-1,-60},{30,12,-40}});boxes.push_back({{-13,0,-60},{-12,12,20}});boxes.push_back({{12,0,-60},{13,12,20}});
 for(int i=0;i<9;i++)for(int s=-1;s<=1;s+=2)boxes.push_back({{s*6.-.5,0,-38.+5*i},{s*6.+.5,9,-37.+5*i}}); srand(1);for(int i=0;i<40;i++){D x=rand()%2000/100.-10,z=-(rand()%4000/100.);D w=.2+rand()%50/100.;boxes.push_back({{x,0,z},{x+w,.4+rand()%150/100.,z+w}});}
 V cam{0,camh,8}; D cp=cos(pitch),sp=sin(pitch); V F{0,-sp,-cp},U{0,cp,-sp},R{1,0,0}; D f=1/tan(fov/2),asp=D(W)/H,nr=.05;
 vector<vector<float>> hz(1); hz[0].resize(W*H); vector<V> P(W*H),N(W*H); vector<int> ID(W*H);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){D nx=((x+.5)/W*2-1)*asp/f,ny=(1-(y+.5)/H*2)/f;V d=F+U*ny+R*nx;V n;int id;D t=cast(cam,d,n,id);int i=y*W+x;ID[i]=id;P[i]=cam+d*t;N[i]=n;hz[0][i]=id<0?0:nr/t;}
 int L=8;auto cnt=[&](int l){return pair<int,int>(max(1,W>>l),max(1,H>>l));};
 for(int l=1;l<L;l++){auto[w,h]=cnt(l);auto[pw,ph]=cnt(l-1);hz.push_back(vector<float>(w*h));for(int y=0;y<h;y++)for(int x=0;x<w;x++){float m=0;for(int b=0;b<3;b++)for(int a=0;a<3;a++){if((a==2&&!(pw&1))||(b==2&&!(ph&1)))continue;m=max(m,hz[l-1][min(2*y+b,ph-1)*pw+min(2*x+a,pw-1)]);}hz[l][y*w+x]=m;}}
 // planes: depth <= a*x+b*y+c over the cell (slope from the middle, offset from the largest rest)
 struct Pl{float a,b,c;};vector<vector<Pl>> pl(L);for(int l=1;l<L;l++){auto[w,h]=cnt(l);pl[l].resize(w*h);for(int y=0;y<h;y++)for(int x=0;x<w;x++){D x0=D(x)/w*W,x1=D(x+1)/w*W,y0=D(y)/h*H,y1=D(y+1)/h*H;int a0=x0,a1=min(W-1,(int)ceil(x1)-1),b0=y0,b1=min(H-1,(int)ceil(y1)-1);auto at=[&](int X,int Y){return (D)hz[0][Y*W+X];};D sx=((at(a1,b0)-at(a0,b0))+(at(a1,b1)-at(a0,b1)))/2/max(1,a1-a0),sy=((at(a0,b1)-at(a0,b0))+(at(a1,b1)-at(a1,b0)))/2/max(1,b1-b0);D m=-1;for(int Y=b0;Y<=b1;Y++)for(int X=a0;X<=a1;X++)m=max(m,at(X,Y)-sx*(X+.5)-sy*(Y+.5));
   // the plane may not promise more room than the flat cell inside of the cell
   pl[l][y*w+x]={(float)sx,(float)sy,(float)m};}}
 auto proj=[&](V p){V q=p-cam;D z=dot(q,F);return V{(dot(q,R)*f/asp/z+1)/2*W,(1-dot(q,U)*f/z)/2*H,nr/z};};
 for(int mode=0;mode<2;mode++){long rays=0,reads=0,over=0,hits=0;vector<int> all;for(int y=3;y<H;y+=7)for(int x=3;x<W;x+=7){int i=y*W+x;if(ID[i]!=0)continue;V d=nrm(P[i]-cam);V r=d-N[i]*(2*dot(d,N[i]));D rough=.0;V o=P[i]+N[i]*1e-3;V s=proj(o),far=o+r*.1;if(dot(far-cam,F)<=nr)continue;V e=proj(o+r*.1);V g=e-s;D gl=hypot(g.x,g.y);if(gl<1e-12)continue;g=g*(1/gl);D tm=1e18;if(g.x>0)tm=min(tm,(W-s.x)/g.x);if(g.x<0)tm=min(tm,-s.x/g.x);if(g.y>0)tm=min(tm,(H-s.y)/g.y);if(g.y<0)tm=min(tm,-s.y/g.y);if(g.z<0)tm=min(tm,-s.z/g.z);
   auto edge=[&](D t,int l){auto[w,h]=cnt(l);D cw=D(W)/w,ch=D(H)/h;D X=s.x+g.x*t,Y=s.y+g.y*t;int cx=min(w-1,max(0,(int)(X/cw))),cy=min(h-1,max(0,(int)(Y/ch)));D tx=g.x==0?1e18:(((g.x>0?cx+1:cx)*cw)-s.x)/g.x,ty=g.y==0?1e18:(((g.y>0?cy+1:cy)*ch)-s.y)/g.y;return make_pair(cy*w+cx,min(tx,ty)+1e-4);};
   D t=edge(0,0).second;int l=0,st=0;bool hit=false;while(t<tm&&st<2000){st++;auto[ci,te]=edge(t,l);te=min(te,tm);bool h;D th=t;if(mode==0||l==0){D cd=hz[l][ci];D z0=s.z+g.z*t,z1=s.z+g.z*te;h=min(z0,z1)<=cd; if(h&&g.z<0&&z0>cd){th=(cd-s.z)/g.z;} }
     else{Pl q=pl[l][ci];auto rm=[&](D tt){return s.z+g.z*tt-(q.a*(s.x+g.x*tt)+q.b*(s.y+g.y*tt)+q.c);};D r0=rm(t),r1=rm(te);D cd=hz[l][ci];D z0=s.z+g.z*t,z1=s.z+g.z*te;h=min(r0,r1)<=1e-9&&min(z0,z1)<=cd;if(h&&r0>1e-9&&r1<r0)th=t+(te-t)*r0/(r0-r1);if(h&&g.z<0&&z0>cd)th=max(th,(cd-s.z)/g.z);}
     if(h){t=max(t,min(th,te));if(l==0){hit=true;break;}l--;}else{t=te;l=min(L-1,l+1);}}
   rays++;reads+=st;hits+=hit;if(st>stat)over++;all.push_back(st);}
  sort(all.begin(),all.end());printf("%s: %ld rays, mean %.1f reads, median %d, 95%% %d, hits %.1f%%, over %d: %.1f%%\n",mode?"planes":"plain ",rays,D(reads)/rays,all[all.size()/2],all[all.size()*95/100],100.*hits/rays,stat,100.*over/rays);}
}
