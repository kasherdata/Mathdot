#include <bits/stdc++.h>
using namespace std;
struct V{double x,y,z; V operator+(V o)const{return{x+o.x,y+o.y,z+o.z};} V operator-(V o)const{return{x-o.x,y-o.y,z-o.z};} V operator*(double k)const{return{x*k,y*k,z*k};} double dot(V o)const{return x*o.x+y*o.y+z*o.z;} V cross(V o)const{return{y*o.z-z*o.y,z*o.x-x*o.z,x*o.y-y*o.x};} V unit()const{double d=sqrt(dot(*this));return d>1e-30?*this*(1/d):V{};}};
struct M{string label; vector<V> p,n,tan;vector<array<int,3>>t;};
const int W=384,H=384;
struct Pixel{double z=-1e30;V flat{},smooth{},tan{};};
struct Image{vector<Pixel> a;Image():a(W*H){}};
Image render(const M&m,V center,double az,double el,double scale){
 V d{cos(az)*cos(el),sin(az)*cos(el),sin(el)};V x=V{0,0,1}.cross(d).unit(),y=d.cross(x).unit();Image I;
 vector<V> proj;proj.reserve(m.p.size());
 for(auto p:m.p){p=p-center;proj.push_back({p.dot(x)*scale+W*.5,p.dot(y)*scale+H*.5,p.dot(d)});}
 for(auto t:m.t){V a=proj[t[0]],b=proj[t[1]],c=proj[t[2]];double det=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);if(abs(det)<1e-12)continue;
  int x0=max(0,int(floor(min({a.x,b.x,c.x})))),x1=min(W-1,int(ceil(max({a.x,b.x,c.x}))));
  int y0=max(0,int(floor(min({a.y,b.y,c.y})))),y1=min(H-1,int(ceil(max({a.y,b.y,c.y}))));
  V fn=(m.p[t[2]]-m.p[t[0]]).cross(m.p[t[1]]-m.p[t[0]]).unit();
  for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){double u=((i+.5-a.x)*(c.y-a.y)-(j+.5-a.y)*(c.x-a.x))/det,v=((b.x-a.x)*(j+.5-a.y)-(b.y-a.y)*(i+.5-a.x))/det,w=1-u-v;if(min({u,v,w})<-1e-10)continue;double z=a.z*w+b.z*u+c.z*v;auto&px=I.a[j*W+i];if(z>px.z){px.z=z;px.flat=fn;px.smooth=(m.n[t[0]]*w+m.n[t[1]]*u+m.n[t[2]]*v).unit();V tt=(m.tan[t[0]]*w+m.tan[t[1]]*u+m.tan[t[2]]*v);px.tan=(tt-px.smooth*tt.dot(px.smooth)).unit();}}
 }return I;
}
bool on(const Pixel&p){return p.z>-1e20;}
double shade(V n){V l=V{.3,.5,.8}.unit(),h=V{.25,.3,.94}.unit();return .8*max(0.,n.dot(l))+.2*pow(max(0.,n.dot(h)),32);}
struct Acc{long long ref=0,uni=0,xor_=0,both=0,temporal=0,tempu=0;double max_depth=0,depthSq=0,flatShadeSq=0,smoothShadeSq=0;vector<double>flatAng,smoothAng,tanAng;};
void accum(Acc&a,const Image&r,const Image&q){
 for(size_t i=0;i<r.a.size();i++){auto p=r.a[i],s=q.a[i];bool b=on(p),c=on(s);a.ref+=b;a.uni+=b||c;a.xor_+=b!=c;if(!(b&&c))continue;a.both++;double dz=abs(p.z-s.z);a.max_depth=max(a.max_depth,dz);a.depthSq+=dz*dz;auto angle=[](V x,V y){return acos(clamp(x.dot(y),-1.,1.))*180/M_PI;};a.flatAng.push_back(angle(p.flat,s.flat));a.smoothAng.push_back(angle(p.smooth,s.smooth));a.tanAng.push_back(angle(p.tan,s.tan));double z=shade(p.flat)-shade(s.flat);a.flatShadeSq+=z*z;z=shade(p.smooth)-shade(s.smooth);a.smoothShadeSq+=z*z;}
}
double p95(vector<double>&v){if(v.empty())return 0;size_t i=size_t(.95*(v.size()-1));nth_element(v.begin(),v.begin()+i,v.end());return v[i];}
int main(int argc,char**argv){
 ifstream in(argv[1]);vector<M> meshes;string lab;int nv,nt;while(in>>lab>>nv>>nt){M m;m.label=lab;m.p.resize(nv);m.n.resize(nv);m.tan.resize(nv);m.t.resize(nt);for(int i=0;i<nv;i++)in>>m.p[i].x>>m.p[i].y>>m.p[i].z>>m.n[i].x>>m.n[i].y >>m.n[i].z>>m.tan[i].x>>m.tan[i].y>>m.tan[i].z;for(auto&t:m.t)in>>t[0]>>t[1]>>t[2];meshes.push_back(move(m));}
 V lo=meshes[0].p[0],hi=lo;for(V p:meshes[0].p){lo={min(lo.x,p.x),min(lo.y,p.y),min(lo.z,p.z)};hi={max(hi.x,p.x),max(hi.y,p.y),max(hi.z,p.z)};}V center=(lo+hi)*.5;
 vector<pair<double,double>> views={{0,0},{2,0},{45,0},{47,0},{90,25},{92,25},{135,70},{137,70}};
 for(double scale:{128.,480.}){
  vector<Image> refs;for(auto[v,e]:views)refs.push_back(render(meshes[0],center,v*M_PI/180,e*M_PI/180,scale));
  for(size_t j=1;j<meshes.size();j++){Acc a;vector<Image> imgs;for(auto[v,e]:views)imgs.push_back(render(meshes[j],center,v*M_PI/180,e*M_PI/180,scale));for(size_t k=0;k<refs.size();k++)accum(a,refs[k],imgs[k]);
   for(size_t k=0;k<refs.size();k+=2)for(size_t i=0;i<refs[k].a.size();i++){bool r0=on(refs[k].a[i]),r1=on(refs[k+1].a[i]),s0=on(imgs[k].a[i]),s1=on(imgs[k+1].a[i]);a.tempu+=r0||r1||s0||s1;a.temporal+=(int(r1)-int(r0))!=(int(s1)-int(s0));}
   printf("%s %.0f %zu %lld %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g\n",meshes[j].label.c_str(),scale,meshes[j].t.size(),a.ref,double(a.xor_)/max(1LL,a.uni),double(a.temporal)/max(1LL,a.tempu),sqrt(a.depthSq/max(1LL,a.both)),a.max_depth,p95(a.flatAng),p95(a.smoothAng),sqrt(a.flatShadeSq/max(1LL,a.both)),sqrt(a.smoothShadeSq/max(1LL,a.both)),p95(a.tanAng));
  }
 }
}

