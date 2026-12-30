#include <bits/stdc++.h>
using namespace std;struct I{double l,u;};struct V{I p[3];};const double BODY=.067,L=.64;
double dn(double x){return nextafter(x,-INFINITY);}double up(double x){return nextafter(x,INFINITY);}
I P(double x){return{x,x};}I add(I a,I b){return{dn(a.l+b.l),up(a.u+b.u)};}I sub(I a,I b){return{dn(a.l-b.u),up(a.u-b.l)};}
I mid(I a,I b){I x=add(a,b);return{dn(x.l*.5),up(x.u*.5)};}
I sq(I a){if(a.l<=0&&a.u>=0)return{0,up(max(a.l*a.l,a.u*a.u))};return{dn(min(a.l*a.l,a.u*a.u)),up(max(a.l*a.l,a.u*a.u))};}
I join(I a,I b){return{min(a.l,b.l),max(a.u,b.u)};}V midpoint(V a,V b){V c;for(int j=0;j<3;j++)c.p[j]=mid(a.p[j],b.p[j]);return c;}
struct T{V p[3];int depth;};
double gap(T t,I A){
 // Triangular convex hull lies within its interval axis box. Distance to full body centerline
 // circle (x=A±A,z=0 plane y=0) is <= distance to finite arc; lower bound is conservative.
 I b[3];for(int j=0;j<3;j++)b[j]=join(join(t.p[0].p[j],t.p[1].p[j]),t.p[2].p[j]);I x=sub(b[0],A);I rr=add(sq(x),sq(b[2]));I rho={dn(sqrt(max(0.,rr.l))),up(sqrt(rr.u))};
 I d=sub(rho,A);I dist=add(sq(d),sq(b[1]));return dn(dn(sqrt(max(0.,dist.l)))-BODY);
}
double pointgap(T t,double A){double p[3]{};for(int j=0;j<3;j++)for(int i=0;i<3;i++)p[j]+=(t.p[i].p[j].l+t.p[i].p[j].u)/6;return hypot(hypot(p[0]-A,p[2])-A,p[1])-BODY;}
int main(int argc,char**argv){ifstream f(argv[1],ios::binary);uint32_t nt,nv,nf;f.read((char*)&nt,4);f.read((char*)&nv,4);f.read((char*)&nf,4);vector<array<uint32_t,3>>F(nf);f.read((char*)F.data(),nf*sizeof(F[0]));
 for(uint32_t frame=0;frame<nt;frame++){double t,b;f.read((char*)&t,8);f.read((char*)&b,8);double A0=L/b;I A={dn(A0),up(A0)};vector<array<double,3>>P0(nv);f.read((char*)P0.data(),nv*3*8);assert(f);long long checked=0,cert=0,unresolved=0,witness=0;int depth=0;double clearance=1,minpoint=1;
  for(auto q:F){T y{};for(int i=0;i<3;i++)for(int j=0;j<3;j++)y.p[i].p[j]=P(P0[q[i]][j]);vector<T>todo{y};while(!todo.empty()){auto x=todo.back();todo.pop_back();checked++;depth=max(depth,x.depth);double g=gap(x,A);if(g>2e-5){clearance=min(clearance,g);cert++;continue;}double p=pointgap(x,A0);minpoint=min(minpoint,p);if(p< -1e-9){witness++;break;}if(x.depth>=14||checked>10000000){unresolved++;continue;}V m01=midpoint(x.p[0],x.p[1]),m12=midpoint(x.p[1],x.p[2]),m20=midpoint(x.p[2],x.p[0]);int d=x.depth+1;todo.push_back({{x.p[0],m01,m20},d});todo.push_back({{m01,x.p[1],m12},d});todo.push_back({{m20,m12,x.p[2]},d});todo.push_back({{m01,m12,m20},d});}}
  cout<<setprecision(15)<<t<<" triangles "<<nf<<" visited "<<checked<<" certified "<<cert<<" unresolved "<<unresolved<<" depth "<<depth<<" min_cert_gap "<<clearance<<" min_sample_gap "<<minpoint<<" collision_witness "<<witness<<"\n";
 }
}

