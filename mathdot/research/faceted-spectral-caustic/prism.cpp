// Original virtual-scene CPU witness. Direct two-interface refracted solar path only.
#include <array>
#include <vector>
#include <cmath>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <string>
#include <sstream>
#include <cassert>
#include <tuple>
using namespace std;
using V=array<double,3>;using P=array<double,2>;using Poly=vector<P>;
V add(V a,V b){for(int i=0;i<3;i++)a[i]+=b[i];return a;}
V mul(V a,double t){for(double &x:a)x*=t;return a;}
double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
V norm(V a){return mul(a,1/sqrt(dot(a,a)));}
V cross(V a,V b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
double area(Poly const&p){double a=0;for(int i=0;i<(int)p.size();i++){auto x=p[i],y=p[(i+1)%p.size()];a+=x[0]*y[1]-x[1]*y[0];}return abs(a)*.5;}
Poly clip(Poly const&p,double a,double b,double c){Poly q;if(p.empty())return q;P x=p.back();double fx=a*x[0]+b*x[1]+c;for(auto y:p){double fy=a*y[0]+b*y[1]+c;if((fy>=0)!=(fx>=0)){double t=fx/(fx-fy);q.push_back({x[0]+t*(y[0]-x[0]),x[1]+t*(y[1]-x[1])});}if(fy>=0)q.push_back(y);x=y;fx=fy;}return q;}
struct Aff {P b,a,c;P operator()(P p)const{return {b[0]+a[0]*p[0]+c[0]*p[1], b[1]+a[1]*p[0]+c[1]*p[1]};}};
Poly boxpre(Poly p,Aff f,P lo,P hi){for(int i=0;i<2;i++){p=clip(p,f.a[i],f.c[i],f.b[i]-lo[i]);p=clip(p,-f.a[i],-f.c[i],hi[i]-f.b[i]);}return p;}
template<class F> Aff affine(F f){P b=f({0,0}),a=f({1,0}),c=f({0,1});return {b,{a[0]-b[0],a[1]-b[1]},{c[0]-b[0],c[1]-b[1]}};}
bool refract(V d,V normal,double n1,double n2,V &t,double &T){double ca=-dot(d,normal),eta=n1/n2,k=1-eta*eta*(1-ca*ca);if(ca<=0||k<=0)return false;double cb=sqrt(k);t=add(mul(d,eta),mul(normal,eta*ca-cb));double rs=(n1*ca-n2*cb)/(n1*ca+n2*cb),rp=(n2*ca-n1*cb)/(n2*ca+n1*cb);T=1-.5*(rs*rs+rp*rp);return true;}
struct Prism{double x,z,w,h,s,thick;};
vector<Prism> prisms={{-.60,0,.035,.65,.58,.018},{-.16,0,.039,.65,.42,.016},{.34,0,.040,.65,-.53,.018}};
const double H=2.8, xmin=-2.25,xmax=2.55,zmin=-.59,zmax=.59;const int W=600,K=160;
const double dx=(xmax-xmin)/W,dz=(zmax-zmin)/K;
using Image=vector<V>;
struct Stats{double launch=0,accepted=0,transmitted=0,blocked=0,receiver=0;int refused=0;};
void raster(Image &im,Poly p,V density,double sign,int msaa=0){
 if(p.size()<3||area(p)<1e-18)return;
 double ax=p[0][0],bx=ax,ay=p[0][1],by=ay;for(auto q:p){ax=min(ax,q[0]);bx=max(bx,q[0]);ay=min(ay,q[1]);by=max(by,q[1]);}
 int i0=max(0,int(floor((ax-xmin)/dx))),i1=min(W-1,int(floor((bx-xmin)/dx))),j0=max(0,int(floor((ay-zmin)/dz))),j1=min(K-1,int(floor((by-zmin)/dz)));
 for(int j=j0;j<=j1;j++)for(int i=i0;i<=i1;i++){
  double x=xmin+i*dx,z=zmin+j*dz,cv=0;
  if(!msaa){auto q=clip(p,1,0,-x);q=clip(q,-1,0,x+dx);q=clip(q,0,1,-z);q=clip(q,0,-1,z+dz);cv=area(q)/(dx*dz);}
  else{for(int b=0;b<msaa;b++)for(int a=0;a<msaa;a++){P q={x+dx*(a+.5)/msaa,z+dz*(b+.5)/msaa};bool pos=true,neg=true;for(int n=0;n<(int)p.size();n++){auto u=p[n],v=p[(n+1)%p.size()];double r=(v[0]-u[0])*(q[1]-u[1])-(v[1]-u[1])*(q[0]-u[0]);pos&=r>=0;neg&=r<=0;}cv+=pos||neg;}cv/=msaa*msaa;}
  im[j*W+i]=add(im[j*W+i],mul(density,sign*cv));
 }
}
vector<pair<double,V>> spectrum(string file,int bins){ifstream f(file);assert(f);vector<pair<double,V>> raw;string l;double sY=0;while(getline(f,l)){replace(l.begin(),l.end(),',',' ');istringstream ss(l);double w;V q;if(!(ss>>w>>q[0]>>q[1]>>q[2]))continue;if(w<400||w>700)continue;double sun=pow(550/w,5)*expm1(2489.0/550)/expm1(2489.0/w);q=mul(q,sun);raw.push_back({w,q});sY+=q[1];}assert(raw.size()==301);vector<pair<double,V>> out;
 for(int i=0;i<bins;i++){int a=i*301/bins,b=(i+1)*301/bins;V w={};double wv=0,wt=0;for(int j=a;j<b;j++){w=add(w,raw[j].second);double t=raw[j].second[0]+raw[j].second[1]+raw[j].second[2];wv+=t*raw[j].first;wt+=t;}out.push_back({wv/wt,mul(w,1/sY)});}return out;}
vector<pair<V,double>> disk(V S,double angle,int n){vector<pair<V,double>> out;V U=norm(cross(S,{0,1,0})),T=cross(S,U);double r=tan(angle*acos(-1)/180),sum=0;for(int i=0;i<n;i++){double rho=sqrt((i+.5)/n),phi=i*2.399963229728653;V a=add(S,add(mul(U,r*rho*cos(phi)),mul(T,r*rho*sin(phi))));double inv=1/sqrt(dot(a,a));V d=mul(a,inv);double w=inv*inv*inv;out.push_back({d,w});sum+=w;}for(auto &x:out)x.second/=sum;return out;}
Image render(vector<pair<double,V>> sp,vector<pair<V,double>> rays,bool straight,bool blocker,int msaa,Stats& st){Image im(W*K,V{});for(auto [D,dw]:rays)for(auto [lambda,col]:sp)for(auto p:prisms){
 double n=1.55+0.025*pow(550/lambda,2),T1,T2;V d=D,e=D;double flux=dw*max(0.0,-D[1]);Poly q={{-p.w/2,-p.h/2},{p.w/2,-p.h/2},{p.w/2,p.h/2},{-p.w/2,p.h/2}};
 st.launch+=flux*p.w*p.h*col[1];if(!refract(D,{0,1,0},1,n,d,T1)||!refract(d,norm({-p.s,1,0}),n,1,e,T2)||e[1]>=-1e-5){st.refused++;continue;}
 auto exit=[&](P a){double t=(-p.thick+p.s*a[0])/(d[1]-p.s*d[0]);return V{p.x+a[0]+t*d[0],H+t*d[1],p.z+a[1]+t*d[2]};};
 auto ex=affine([&](P a){auto x=exit(a);return P{x[0]-p.x,x[2]-p.z};});
 q=boxpre(q,ex,{-p.w/2,-p.h/2},{p.w/2,p.h/2});if(q.size()<3){st.refused++;continue;}
 auto reach=[&](P a,double y){auto x=exit(a);if(straight){x={p.x+a[0],H,p.z+a[1]};double t=(y-x[1])/D[1];return P{x[0]+t*D[0],x[2]+t*D[2]};}
 double t=(y-x[1])/e[1];return P{x[0]+t*e[0],x[2]+t*e[2]};};
 auto F=affine([&](P a){return reach(a,0);});double jac=abs(F.a[0]*F.c[1]-F.a[1]*F.c[0]);if(jac<1e-8){st.refused++;continue;}
 double A=area(q); st.accepted+=flux*A*col[1];double ty=flux*T1*T2;st.transmitted+=ty*A*col[1];
 V density=mul(col,ty/jac);Poly footprint;for(auto a:q)footprint.push_back(F(a));raster(im,footprint,density,1,msaa);
 if(blocker){auto B=affine([&](P a){return reach(a,.9);});auto b=boxpre(q,B,{-.61,-.12},{-.49,.13});st.blocked+=ty*area(b)*col[1];Poly cut;for(auto a:b)cut.push_back(F(a));raster(im,cut,density,-1,msaa);}
 }for(auto c:im)st.receiver+=c[1]*dx*dz;return im;}
void save(Image const&im,string file){ofstream f(file,ios::binary);f.write((char*)im.data(),im.size()*sizeof(V));}
double error(Image const&a,Image const&b){double s=0,d=0;for(int i=0;i<W*K;i++)for(int k=0;k<3;k++){s+=pow(a[i][k]-b[i][k],2);d+=pow(b[i][k],2);}return sqrt(s/d);}
int main(int argc,char**argv){assert(argc>=3);string observer=argv[1],out=argv[2];cout<<setprecision(12);
 for(int frame=0;frame<3;frame++){V dir=norm(frame==1?V{.12,-1,.03}:V{.045,-1,-.018});bool block=frame==2;double angle=.25;
 Stats st;Image ref=render(spectrum(observer,101),disk(dir,angle,96),false,block,0,st);save(ref,out+"/ref-"+to_string(frame)+".bin");cout<<"ref "<<frame<<" flux "<<st.launch<<" accepted "<<st.accepted<<" transmitted "<<st.transmitted<<" blocked "<<st.blocked<<" captured "<<st.receiver<<" refused "<<st.refused<<"\n";
 for(auto [name,bands,dirs,straight,msaa]:vector<tuple<string,int,int,bool,int>>{{"straight",101,16,true,0},{"rgb",3,16,false,0},{"nine",9,16,false,0},{"thirtyone",31,16,false,0},{"msaa",9,16,false,4},{"densecheck",151,128,false,0}}){Stats a;auto im=render(spectrum(observer,bands),disk(dir,angle,dirs),straight,block,msaa,a);save(im,out+"/"+name+"-"+to_string(frame)+".bin");cout<<name<<" "<<frame<<" relative_XYZ_RMS "<<error(im,ref)<<" transmitted "<<a.transmitted<<" blocked "<<a.blocked<<" captured "<<a.receiver<<" refused "<<a.refused<<"\n";}
 }
}
