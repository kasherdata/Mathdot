#include <bits/stdc++.h>
using namespace std;
struct V{double x,y,z;V operator+(V a)const{return{x+a.x,y+a.y,z+a.z};}V operator-(V a)const{return{x-a.x,y-a.y,z-a.z};}V operator*(double a)const{return{x*a,y*a,z*a};}double dot(V a)const{return x*a.x+y*a.y+z*a.z;}V cross(V a)const{return{y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}V unit()const{double s=sqrt(dot(*this));return s>1e-30?*this*(1/s):V{};}};
struct M{vector<V>p;vector<array<double,8>>a;vector<array<int,3>>t;};
struct PX{double z=1e30;V n{},c{.035,.045,.055};int id=-1;};const int W=320,H=320;const double focal=270;
struct Im{vector<PX>p;long tris=0,verts=0;Im():p(W*H){}};
struct Cam{V eye,x,y,d;V proj(V p){p=p-eye;double z=p.dot(d);assert(z>.08);return{p.dot(x)*focal/z+W*.5,p.dot(y)*focal/z+H*.5,z};}};
double orient(V a,V b,V c){return(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);}
M load(string path){ifstream f(path,ios::binary);uint32_t n,m;f.read((char*)&n,4);f.read((char*)&m,4);assert(f);M a;a.p.resize(n);a.a.resize(n);a.t.resize(m/3);for(auto&p:a.p){float x[3];f.read((char*)x,12);p={x[0],x[1],x[2]};}for(auto&q:a.a){float x[8];f.read((char*)x,32);for(int j=0;j<8;j++)q[j]=x[j];}f.read((char*)a.t.data(),m*4);assert(f);return a;}
void draw(Im&I,const M&m,Cam cam,int id){I.tris+=m.t.size();set<int>used;vector<V>P;for(auto p:m.p)P.push_back(cam.proj(p));V l=V{.3,-.5,.8}.unit(),h=V{.25,-.3,.94}.unit();
 for(auto t:m.t){for(int v:t)used.insert(v);V a=P[t[0]],b=P[t[1]],c=P[t[2]];double det=orient(a,b,c);if(abs(det)<1e-12)continue;
 int x0=max(0,int(floor(min({a.x,b.x,c.x})))),x1=min(W-1,int(ceil(max({a.x,b.x,c.x}))));int y0=max(0,int(floor(min({a.y,b.y,c.y})))),y1=min(H-1,int(ceil(max({a.y,b.y,c.y}))));
 for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){V r{i+.5,j+.5,0};double u=orient(a,r,c)/det,v=orient(a,b,r)/det,w=1-u-v;if(min({u,v,w})<-1e-10)continue;double z=1/(w/a.z+u/b.z+v/c.z);auto&px=I.p[j*W+i];if(z>=px.z)continue;double q[8],aa=w*z/a.z,bb=u*z/b.z,cc=v*z/c.z;for(int k=0;k<8;k++)q[k]=m.a[t[0]][k]*aa+m.a[t[1]][k]*bb+m.a[t[2]][k]*cc;V n=V{q[0],q[1],q[2]}.unit();double mat=.72+.28*sin(29*q[3]+.7*cos(17*q[4]))*sin(31*q[4]);double s=.23+.72*max(0.,n.dot(l))+.05*pow(max(0.,n.dot(h)),30);
 px={z,n,V{q[5],q[6],q[7]}*(mat*s),id};}}
 I.verts+=used.size();}
M occluder(){M m;m.p={{-.18,-.44,-.1},{.18,-.44,-.1},{.18,-.44,.13},{-.18,-.44,.13}};m.a.resize(4,{0,-1,0,0,0,.36,.38,.42});m.t={{0,1,2},{0,2,3}};return m;}
double pixel_hash(int x,int y,int seed){uint32_t h=uint32_t(x)*0x9e3779b1u+uint32_t(y)*0x85ebca77u+uint32_t(seed)*0xc2b2ae3du;h^=h>>16;h*=0x7feb352du;h^=h>>15;h*=0x846ca68bu;h^=h>>16;return (h+.5)/4294967296.;}
Im blend(const Im&a,const Im&b,double t,int mode,int frame){if(t<=0)return a;if(t>=1)return b;Im I;I.tris=a.tris+b.tris;I.verts=a.verts+b.verts;for(int j=0;j<H;j++)for(int i=0;i<W;i++){auto p=a.p[j*W+i],q=b.p[j*W+i];if(mode==0||mode==1){bool k=pixel_hash(i,j,mode==1?frame:0)<t;I.p[j*W+i]=k?q:p;}else{PX x;x.c=p.c*(1-t)+q.c*t;x.n=(p.n*(1-t)+q.n*t).unit();x.id=t<.5?p.id:q.id;x.z=t<.5?p.z:q.z;I.p[j*W+i]=x;}}return I;}
void compare(const Im&r,const Im&q,const Im*c,const Im*pr,const Im*pq,int frame,string lab,double t){long U=0,D=0,inter=0,maskmotion=0,moti=0,oc=0;double color=0,depth=0,temporal=0,endpoint=0,fullcolor=0,fulltemporal=0;vector<double>ang;
 for(int i=0;i<W*H;i++){auto a=r.p[i],b=q.p[i];bool x=a.id==0,y=b.id==0;U+=x||y;D+=x!=y;V fullc=a.c-b.c;fullcolor+=fullc.dot(fullc)/3.;oc+=(a.id!=b.id)&&(x||y);if(x||y){V z=a.c-b.c;color+=z.dot(z)/3.;}if(x&&y){inter++;depth+=(a.z-b.z)*(a.z-b.z);ang.push_back(acos(clamp(a.n.dot(b.n),-1.,1.))*180/M_PI);}
 if(pr&&pq){auto v=pr->p[i],w=pq->p[i];bool r0=v.id==0,q0=w.id==0;bool u=x||y||r0||q0;moti+=u;V fulld=(a.c-v.c)-(b.c-w.c);fulltemporal+=fulld.dot(fulld)/3.;if(u){V d=(a.c-v.c)-(b.c-w.c);temporal+=d.dot(d)/3.;maskmotion+=(int(x)-int(r0))!=(int(y)-int(q0));}}
 if(c){auto z=c->p[i];if(z.id==0||b.id==0){V d=z.c-b.c;endpoint+=d.dot(d)/3.;}}
 }
 double p95=0;if(!ang.empty()){size_t i=.95*(ang.size()-1);nth_element(ang.begin(),ang.begin()+i,ang.end());p95=ang[i];}
 printf("%d %s %.6g %ld %ld %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g\n",frame,lab.c_str(),t,q.tris,q.verts,double(D)/max(1L,U),sqrt(color/max(1L,U)),sqrt(depth/max(1L,inter)),p95,double(maskmotion)/max(1L,moti),sqrt(temporal/max(1L,moti)),sqrt(endpoint/max(1L,U)),sqrt(fullcolor/(W*H)),sqrt(fulltemporal/(W*H)));
}
int main(int argc,char**argv){map<string,Im>prev;M o=occluder();bool coarse_state=false;for(int i=1;i<argc;i++){ifstream f(argv[i]);Cam c;double t,B[9];f>>t>>c.eye.x>>c.eye.y>>c.eye.z;for(auto&x:B)f>>x;c.x={B[0],B[3],B[6]};c.y={B[1],B[4],B[7]};c.d={B[2],B[5],B[8]};map<string,Im>cur;string lab,path;while(f>>lab>>path){auto m=load(path);Im I;draw(I,m,c,0);draw(I,o,c,1);cur.emplace(lab,move(I));}const auto&ref=cur.at("fine");const auto&co=cur.at("coarse");cur["hard"]=t<.5?ref:co;if(t>.6)coarse_state=true;else if(t<.4)coarse_state=false;cur["hard_hysteresis"]=coarse_state?co:ref;cur["dither_stable"]=blend(ref,co,t,0,i);cur["dither_temporal"]=blend(ref,co,t,1,i);cur["ideal_crossfade"]=blend(ref,co,t,2,i);for(auto&[name,I]:cur)if(name!="fine"&&name!="coarse")compare(ref,I,t>=1?&co:nullptr,i>1?&prev.at("fine"):nullptr,i>1?&prev.at(name):nullptr,i-1,name,t);prev=move(cur);}}

