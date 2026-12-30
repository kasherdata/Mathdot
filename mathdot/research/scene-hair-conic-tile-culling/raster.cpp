#include <bits/stdc++.h>
using namespace std;
struct V{double x,y,z;V operator+(V o)const{return{x+o.x,y+o.y,z+o.z};}V operator-(V o)const{return{x-o.x,y-o.y,z-o.z};}V operator*(double k)const{return{x*k,y*k,z*k};}};
constexpr int W=768,H=512,TILE=16,NX=W/TILE,NY=H/TILE,NT=NX*NY;constexpr double NEAR=.08,FOCAL=480,PI=3.14159265358979323846;
struct Stat{int touch=0,vis=0,lx=NX,ly=NY,hx=-1,hy=-1,vlx=NX,vly=NY,vhx=-1,vhy=-1;};
struct Renderer{
 int n;vector<double>depth;vector<int>owner;vector<unsigned char>touch,vis;vector<Stat>stat;
 Renderer(int n):n(n),depth(W*H,1e30),owner(W*H,-1),touch(size_t(n)*NT),vis(size_t(n)*NT),stat(n){}
 void tri(V a,V b,V c,int id){
  auto proj=[](V p){return V{FOCAL*p.x/p.z+W*.5,FOCAL*p.y/p.z+H*.5,p.z};};
  a=proj(a);b=proj(b);c=proj(c);double d=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);if(abs(d)<1e-14)return;
  int x0=max(0,int(floor(min({a.x,b.x,c.x})))),x1=min(W-1,int(ceil(max({a.x,b.x,c.x}))));
  int y0=max(0,int(floor(min({a.y,b.y,c.y})))),y1=min(H-1,int(ceil(max({a.y,b.y,c.y}))));
  if(x0>x1||y0>y1)return;
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){double u=((x+.5-a.x)*(c.y-a.y)-(y+.5-a.y)*(c.x-a.x))/d,v=((b.x-a.x)*(y+.5-a.y)-(b.y-a.y)*(x+.5-a.x))/d,w=1-u-v;if(min({u,v,w})<-1e-11)continue;int tile=y/TILE*NX+x/TILE;if(id>=0)touch[size_t(id)*NT+tile]=1;double z=1/(w/a.z+u/b.z+v/c.z);int i=y*W+x;if(z<depth[i]){depth[i]=z;owner[i]=id;}}
 }
 void clip(V a,V b,V c,int id){
  V x[4],p[3]={a,b,c};int m=0;for(int i=0;i<3;i++){V s=p[i],t=p[(i+1)%3];bool s0=s.z>=NEAR,t0=t.z>=NEAR;if(s0)x[m++]=s;if(s0!=t0){double u=(NEAR-s.z)/(t.z-s.z);V q=s+(t-s)*u;q.z=NEAR;x[m++]=q;}}
  if(m<3)return;for(int i=1;i+1<m;i++)tri(x[0],x[i],x[i+1],id);
 }
 void finish(const char*path){
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){int id=owner[y*W+x];if(id>=0)vis[size_t(id)*NT+y/TILE*NX+x/TILE]=1;}
  for(int id=0;id<n;id++){auto&s=stat[id];for(int j=0;j<NT;j++){int x=j%NX,y=j/NX;if(touch[size_t(id)*NT+j]){s.touch++;s.lx=min(s.lx,x);s.ly=min(s.ly,y);s.hx=max(s.hx,x);s.hy=max(s.hy,y);}if(vis[size_t(id)*NT+j]){s.vis++;s.vlx=min(s.vlx,x);s.vly=min(s.vly,y);s.vhx=max(s.vhx,x);s.vhy=max(s.vhy,y);}}}
  static_assert(sizeof(Stat)==10*sizeof(int));ofstream f(path,ios::binary);f.write((char*)stat.data(),n*sizeof(Stat)); ofstream a(string(path)+".touch",ios::binary);a.write((char*)touch.data(),touch.size()); ofstream b(string(path)+".vis",ios::binary);b.write((char*)vis.data(),vis.size());
 }
};
int main(int argc,char**argv){
 if(argc!=3)return 1;ifstream f(argv[1],ios::binary);uint32_t n;f.read((char*)&n,4);vector<array<array<V,3>,4>> cp(n);f.read((char*)cp.data(),n*4*3*sizeof(V));assert(f);Renderer r(n);
 // Scene reference: 6 source segments per span,12 radial samples, actual near clipping and depth; no invented fibers.
 for(uint32_t id=0;id<n;id++){V P[7][12],C[7];for(int i=0;i<7;i++){double t=i/6.,u=1-t,b[4]={u*u*u,3*t*u*u,3*t*t*u,t*t*t};V q[3]{};for(int j=0;j<4;j++)for(int k=0;k<3;k++)q[k]=q[k]+cp[id][j][k]*b[j];C[i]=q[0];for(int j=0;j<12;j++){double a=2*PI*j/12;P[i][j]=q[0]+q[1]*cos(a)+q[2]*sin(a);}}
  for(int i=0;i<6;i++)for(int j=0;j<12;j++){int k=(j+1)%12;r.clip(P[i][j],P[i+1][k],P[i][k],id);r.clip(P[i][j],P[i+1][j],P[i+1][k],id);}
  if(id%8==0)for(int j=0;j<12;j++)r.clip(C[0],P[0][j],P[0][(j+1)%12],id);
  if(id%8==7)for(int j=0;j<12;j++)r.clip(C[6],P[6][(j+1)%12],P[6][j],id);
 }
 // Fixed occluding camera-plane rectangles for a depth-order stress, separate owner=-2.
 for(int i=0;i<3;i++){double z=1.05+.48*i,x=-.35+.29*i,y=.02-.015*i,w=.055,h=.14;V a{x-w,y-h,z},b{x+w,y-h,z},c{x+w,y+h,z},d{x-w,y+h,z};r.clip(a,b,c,-2);r.clip(a,c,d,-2);}
 r.finish(argv[2]);
}
