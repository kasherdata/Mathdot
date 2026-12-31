#include <bits/stdc++.h>
using namespace std;
struct V{double x,y,z; V operator+(V o)const{return{x+o.x,y+o.y,z+o.z};}V operator-(V o)const{return{x-o.x,y-o.y,z-o.z};}V operator*(double k)const{return{x*k,y*k,z*k};}double dot(V o)const{return x*o.x+y*o.y+z*o.z;}V cross(V o)const{return{y*o.z-z*o.y,z*o.x-x*o.z,x*o.y-y*o.x};}V unit()const{double n=sqrt(dot(*this));return n>1e-30?*this*(1/n):V{};}};
struct M{string label;vector<V>p,n;vector<array<int,3>>t;};const int W=384,H=384;const double focal=300;
struct Pixel{double z=1e30;V flat{},smooth{};};struct Image{vector<Pixel>a;Image():a(W*H){}};
Image render(const M&m,V eye,V x,V y,V dir){Image I;vector<V>p;for(auto q:m.p){q=q-eye;double z=q.dot(dir);assert(z>.08);p.push_back({q.dot(x)*focal/z+W*.5,q.dot(y)*focal/z+H*.5,z});}
 for(auto t:m.t){V a=p[t[0]],b=p[t[1]],c=p[t[2]];double det=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);if(abs(det)<1e-12)continue;
  int x0=max(0,int(floor(min({a.x,b.x,c.x})))),x1=min(W-1,int(ceil(max({a.x,b.x,c.x}))));int y0=max(0,int(floor(min({a.y,b.y,c.y})))),y1=min(H-1,int(ceil(max({a.y,b.y,c.y}))));
  V fn=(m.p[t[2]]-m.p[t[0]]).cross(m.p[t[1]]-m.p[t[0]]).unit();
  for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){double u=((i+.5-a.x)*(c.y-a.y)-(j+.5-a.y)*(c.x-a.x))/det,v=((b.x-a.x)*(j+.5-a.y)-(b.y-a.y)*(i+.5-a.x))/det,w=1-u-v;if(min({u,v,w})<-1e-10)continue;double iz=w/a.z+u/b.z+v/c.z,z=1/iz;auto&px=I.a[j*W+i];if(z<px.z){px.z=z;px.flat=fn;px.smooth=(m.n[t[0]]*(w*z/a.z)+m.n[t[1]]*(u*z/b.z)+m.n[t[2]]*(v*z/c.z)).unit();}}
 }return I;}
bool on(const Pixel&p){return p.z<1e20;}double shade(V n){V l=V{.3,-.5,.8}.unit(),h=V{.25,-.3,.94}.unit();return .8*max(0.,n.dot(l))+.2*pow(max(0.,n.dot(h)),32);}
double p95(vector<double>&v){if(v.empty())return 0;size_t i=size_t(.95*(v.size()-1));nth_element(v.begin(),v.begin()+i,v.end());return v[i];}
struct Result{double mask,depth,flat,smooth,shade;long long ref;};
Result compare(const Image&r,const Image&q){long long uni=0,diff=0,both=0,ref=0;double depth=0,ss=0;vector<double>flat,smooth;for(size_t i=0;i<r.a.size();i++){auto a=r.a[i],b=q.a[i];bool p=on(a),q=on(b);ref+=p;uni+=p||q;diff+=p!=q;if(!(p&&q))continue;both++;depth+=(a.z-b.z)*(a.z-b.z);auto angle=[](V x,V y){return acos(clamp(x.dot(y),-1.,1.))*180/M_PI;};flat.push_back(angle(a.flat,b.flat));smooth.push_back(angle(a.smooth,b.smooth));double e=shade(a.smooth)-shade(b.smooth);ss+=e*e;}return{double(diff)/max(1LL,uni),sqrt(depth/max(1LL,both)),p95(flat),p95(smooth),sqrt(ss/max(1LL,both)),ref};}
double motion(const Image&r0,const Image&r1,const Image&q0,const Image&q1){long long d=0,u=0;for(size_t i=0;i<r0.a.size();i++){bool a=on(r0.a[i]),b=on(r1.a[i]),c=on(q0.a[i]),e=on(q1.a[i]);u+=a||b||c||e;d+=(int(b)-int(a))!=(int(e)-int(c));}return double(d)/max(1LL,u);}
int main(int argc,char**argv){map<string,Image>prev;for(int f=1;f<argc;f++){ifstream in(argv[f]);V eye,x,y,d;double B[9];in>>eye.x>>eye.y>>eye.z;for(auto&v:B)in>>v;x={B[0],B[3],B[6]};y={B[1],B[4],B[7]};d={B[2],B[5],B[8]};map<string,Image>cur;map<string,int>count;string lab;int nv,nt;while(in>>lab>>nv>>nt){M m;m.label=lab;m.p.resize(nv);m.n.resize(nv);m.t.resize(nt);for(int i=0;i<nv;i++)in>>m.p[i].x>>m.p[i].y>>m.p[i].z>>m.n[i].x>>m.n[i].y>>m.n[i].z;for(auto&t:m.t)in>>t[0]>>t[1]>>t[2];cur.emplace(lab,render(m,eye,x,y,d));count[lab]=nt;}
 const Image&r=cur.at("ref");for(auto&[key,q]:cur){if(key=="ref")continue;auto a=compare(r,q);double m=f>1?motion(prev.at("ref"),r,prev.at(key),q):0;printf("%d %s %d %lld %.9g %.9g %.9g %.9g %.9g %.9g\n",f-1,key.c_str(),count[key],a.ref,a.mask,m,a.depth,a.flat,a.smooth,a.shade);}prev=move(cur);}}



