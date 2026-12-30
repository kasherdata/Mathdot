#include <bits/stdc++.h>
using namespace std;
struct V{double a[3];};struct Span{V c[4][3];};struct Box{double lo[2],hi[2];};
const double F=480,NEAR=.08,ctr[2]={384,256};inline double dn(double x){return nextafter(x,-INFINITY);}inline double up(double x){return nextafter(x,INFINITY);}
struct Bounds{Span m,l,h;};
Box empty(){return{{1e9,1e9},{-1e9,-1e9}};}
void include(Box&b,int j,double lo,double hi){b.lo[j]=min(b.lo[j],lo);b.hi[j]=max(b.hi[j],hi);}
bool front(const Bounds&s){
 for(int i=0;i<4;i++){double z=s.l.c[i][0].a[2];double e=max(abs(s.l.c[i][1].a[2]),abs(s.h.c[i][1].a[2])),f=max(abs(s.l.c[i][2].a[2]),abs(s.h.c[i][2].a[2]));double r=up(sqrt(up(up(e*e)+up(f*f))));if(dn(z-r)<=NEAR)return false;}return true;
}
Box conic(const Bounds&s){Box b=empty();for(int i=0;i<4;i++){auto C=s.m.c[i][0],U=s.m.c[i][1],V=s.m.c[i][2];double D=C.a[2],e=U.a[2],f=V.a[2],A=D*D-e*e-f*f;for(int j=0;j<2;j++){double h=C.a[j]/D,b1=U.a[j]-h*e,c=V.a[j]-h*f,g=b1*e+c*f,k=b1*b1+c*c,q=-g-copysign(sqrt(max(0.,g*g+A*k)),g);double x=q/A,y=q?-k/q:0;include(b,j,F*(h+min(x,y))+ctr[j],F*(h+max(x,y))+ctr[j]);}}return b;}
Box para(const Bounds&s){Box b=empty();for(int i=0;i<4;i++)for(int u:{-1,1})for(int v:{-1,1}){auto C=s.m.c[i][0],U=s.m.c[i][1],V=s.m.c[i][2];double z=C.a[2]+u*U.a[2]+v*V.a[2];if(z<=NEAR)return empty();for(int j=0;j<2;j++){double x=F*((C.a[j]+u*U.a[j]+v*V.a[j])/z)+ctr[j];include(b,j,x,x);}}return b;}
Box axis(const Bounds&s){Box b=empty();for(int i=0;i<4;i++){double lo[3],hi[3];for(int j=0;j<3;j++){double u=max(abs(s.l.c[i][1].a[j]),abs(s.h.c[i][1].a[j])),v=max(abs(s.l.c[i][2].a[j]),abs(s.h.c[i][2].a[j])),r=up(sqrt(up(up(u*u)+up(v*v))));lo[j]=dn(s.l.c[i][0].a[j]-r);hi[j]=up(s.h.c[i][0].a[j]+r);}for(int j=0;j<2;j++){double a=lo[j]/lo[2],c=lo[j]/hi[2],d=hi[j]/lo[2],e=hi[j]/hi[2];include(b,j,dn(dn(dn(min({a,c,d,e}))*F)+ctr[j]),up(up(up(max({a,c,d,e}))*F)+ctr[j]));}}return b;}
pair<double,double> term(double h,double l,double u,double a,double b){return {dn(dn(min(h*l,h*u))-up(F*b)),up(up(max(h*l,h*u))-dn(F*a))};}
bool cert(const Bounds&s,const Box&b){
 for(int upper=0;upper<2;upper++)for(int j=0;j<2;j++){double h=(upper?b.hi[j]:b.lo[j])-ctr[j];for(int i=0;i<4;i++){
  auto t=term(h,s.l.c[i][0].a[2],s.h.c[i][0].a[2],s.l.c[i][0].a[j],s.h.c[i][0].a[j]);double r=upper?t.first:-t.second;if(r<0)return false;
  auto u=term(h,s.l.c[i][1].a[2],s.h.c[i][1].a[2],s.l.c[i][1].a[j],s.h.c[i][1].a[j]);auto v=term(h,s.l.c[i][2].a[2],s.h.c[i][2].a[2],s.l.c[i][2].a[j],s.h.c[i][2].a[j]);double x=max(abs(u.first),abs(u.second)),y=max(abs(v.first),abs(v.second));if(dn(r*r)<up(up(x*x)+up(y*y)))return false;
 }}return true;
}
pair<double,double> fastterm(double h,double l,double u,double a,double b){
 const double K=0x1p-40;double M=abs(h)*max(abs(l),abs(u))+F*max(abs(a),abs(b))+1.;double E=K*M;
 return {min(h*l,h*u)-F*b-E,max(h*l,h*u)-F*a+E};
}
bool fastcert(const Bounds&s,const Box&b){
 const double K=0x1p-40;
 for(int upper=0;upper<2;upper++)for(int j=0;j<2;j++){double h=(upper?b.hi[j]:b.lo[j])-ctr[j];if(!isfinite(h)||abs(h)>=0x1p30)return false;
  for(int i=0;i<4;i++){
   // explicit bounded range: inputs prevalidated in benchmark/scene, production validate each coefficient and supported F64 arithmetic.
   auto t=fastterm(h,s.l.c[i][0].a[2],s.h.c[i][0].a[2],s.l.c[i][0].a[j],s.h.c[i][0].a[j]);double r=upper?t.first:-t.second;if(r<0)return false;
   auto u=fastterm(h,s.l.c[i][1].a[2],s.h.c[i][1].a[2],s.l.c[i][1].a[j],s.h.c[i][1].a[j]);auto v=fastterm(h,s.l.c[i][2].a[2],s.h.c[i][2].a[2],s.l.c[i][2].a[j],s.h.c[i][2].a[j]);double x=max(abs(u.first),abs(u.second)),y=max(abs(v.first),abs(v.second));if(r*r<(1+K)*(x*x+y*y)+K)return false;
  }
 }return true;
}
using Fn=Box(*)(const Bounds&);
int main(int argc,char**argv){ifstream f(argv[1],ios::binary);uint32_t n;f.read((char*)&n,4);vector<Bounds> a(n);f.read((char*)a.data(),n*sizeof(Bounds));assert(f);vector<Bounds> fronta;for(auto&s:a)if(front(s))fronta.push_back(s);
 for(auto&s:fronta){for(auto fn:{conic,para,axis}){auto b=fn(s);for(int j=0;j<2;j++){b.lo[j]=floor(b.lo[j]);b.hi[j]=ceil(b.hi[j]);}if(!fastcert(s,b)){for(int j=0;j<2;j++){b.lo[j]-=1;b.hi[j]+=1;}}if(fastcert(s,b))assert(cert(s,b));}}
 volatile double sink=0;for(auto mode:{"raw","verified","fast"})for(auto [lab,fn]:vector<pair<string,Fn>>{{"conic",conic},{"para",para},{"axis",axis}}){
  size_t pass=0,expand=0,refuse=0;vector<double>tm;
  for(int r=0;r<7;r++){auto t0=chrono::steady_clock::now();for(int repeat=0;repeat<25;repeat++)for(auto&s:fronta){Box b=fn(s);
   if(string_view(mode)!="raw"){auto verifier=string_view(mode)=="fast"?fastcert:cert;for(int j=0;j<2;j++){b.lo[j]=floor(b.lo[j]);b.hi[j]=ceil(b.hi[j]);}if(!verifier(s,b)){for(int j=0;j<2;j++){b.lo[j]-=1;b.hi[j]+=1;}expand++;if(!verifier(s,b)){refuse++;continue;}}pass++;}
   sink=sink+(b.hi[0]-b.lo[0]+b.hi[1]-b.lo[1]);
  }tm.push_back(chrono::duration<double,nano>(chrono::steady_clock::now()-t0).count()/(25*fronta.size()));}
  sort(tm.begin(),tm.end());cout<<mode<<" "<<lab<<" n "<<fronta.size()<<" ns "<<tm[3]<<" min "<<tm[0]<<" max "<<tm[6]<<" accepted "<<pass<<" expanded "<<expand<<" refused "<<refuse<<" sink "<<sink<<"\n";
 }}
