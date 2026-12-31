#include <bits/stdc++.h>
using namespace std;
const double PI=acos(-1),R=.22,H=.64;const int W=320,SH=1024;
struct V{double x,y,z;V operator+(V a)const{return{x+a.x,y+a.y,z+a.z};}V operator-(V a)const{return{x-a.x,y-a.y,z-a.z};}V operator*(double k)const{return{x*k,y*k,z*k};}V operator/(double k)const{return *this*(1/k);}double dot(V a)const{return x*a.x+y*a.y+z*a.z;}V cross(V a)const{return{y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}double len()const{return sqrt(dot(*this));}V unit()const{return *this/max(1e-30,len());}};
double wrap(double x){return x-floor(x);}
double G(double x,double s){return exp(-x*x/(s*s));}
double height(double u,double v){
 u=wrap(u);double th=2*PI*u,env=pow(sin(PI*clamp(v,0.,1.)),2);
 // Authored periodic rosette rows, vine tendrils, fluted cuts, pitting and radial tool marks.
 double a=2*(wrap(8*u+.5)-.5),b=2*(wrap(3*v+.5)-.5);
 double rr=hypot(a,b),phi=atan2(b,a);
 double petal=.009*G(rr-(.47+.12*cos(7*phi)),.070)*G(rr-.47,.33);
 double ring=.0045*G(rr-.72,.033),boss=.010*G(rr,.13);
 double groove=-.0035*G(rr-.30,.032);
 double vine=.004*G(sin(8*th+2.2*sin(6*PI*v)),.25)*(.4+.6*pow(sin(3*PI*v),2));
 double flute=.0032*pow(.5+.5*cos(32*th+1.1*cos(4*PI*v)),6);
 double bands=.006*(G(v-.11,.009)+G(v-.89,.009))+.0022*(G(v-.095,.003)+G(v-.905,.003));
 double pits=-.0015*pow(max(0.,sin(47*th+78*PI*v)*sin(71*th-62*PI*v)),8);
 double tool=.0012*sin(83*th+128*PI*v)*sin(37*th-74*PI*v)+.0005*sin(151*th+242*PI*v);
 return env*(petal+ring+boss+groove+vine+flute+bands+pits+tool);
}
V pos(double u,double v,bool flat=false){double th=2*PI*wrap(u),r=R+(flat?0:height(u,v));return{r*cos(th),r*sin(th),H*v};}
V normal(double u,double v){double e=1e-5;V a=pos(u+e,v)-pos(u-e,v),b=pos(u,min(1.,v+e))-pos(u,max(0.,v-e));return a.cross(b).unit();}
struct Pt{V p;double u,v;};
struct Cam{V eye,x,y,z;double f;int n;};
Cam camera(V eye,V target,int n,double f){V z=(target-eye).unit(),x=z.cross({0,0,1}).unit(),y=x.cross(z).unit();return{eye,x,y,z,f,n};}
struct Pixel{double z=1e30,u=0,v=0;V p={},n={};bool on()const{return z<1e20;}};
struct Img{int n;vector<Pixel>a;Img(int n):n(n),a(n*n){}};
struct Mesh{vector<Pt>p;vector<array<int,3>>t;};
Mesh mesh(int U,int Z,bool flat=false){Mesh m;for(int i=0;i<=U;i++)for(int j=0;j<=Z;j++)m.p.push_back({pos(double(i)/U,double(j)/Z,flat),double(i)/U,double(j)/Z});
 for(int i=0;i<U;i++)for(int j=0;j<Z;j++){int a=i*(Z+1)+j,b=a+Z+1,c=b+1,d=a+1;m.t.push_back({a,b,c});m.t.push_back({a,c,d});}return m;}
struct Proj{double x,y,z;};
Proj proj(Cam c,V p){V v=p-c.eye;double z=v.dot(c.z);return{c.n*.5+c.f*v.dot(c.x)/z,c.n*.5-c.f*v.dot(c.y)/z,z};}
Img raster(const Mesh&m,Cam cam,bool depthOnly=false){
 Img out(cam.n);vector<Proj> P;for(auto&p:m.p)P.push_back(proj(cam,p.p));
 for(auto f:m.t){auto A=P[f[0]],B=P[f[1]],C=P[f[2]];if(min({A.z,B.z,C.z})<=.025)continue;
 double d=(B.x-A.x)*(C.y-A.y)-(B.y-A.y)*(C.x-A.x);if(abs(d)<1e-12)continue;
 int l=max(0,int(floor(min({A.x,B.x,C.x})))),r=min(cam.n-1,int(ceil(max({A.x,B.x,C.x})))),t=max(0,int(floor(min({A.y,B.y,C.y})))),b=min(cam.n-1,int(ceil(max({A.y,B.y,C.y}))));
 V fn=(m.p[f[1]].p-m.p[f[0]].p).cross(m.p[f[2]].p-m.p[f[0]].p).unit();
 for(int y=t;y<=b;y++)for(int x=l;x<=r;x++){double s=((x+.5-A.x)*(C.y-A.y)-(y+.5-A.y)*(C.x-A.x))/d,k=((B.x-A.x)*(y+.5-A.y)-(B.y-A.y)*(x+.5-A.x))/d,j=1-s-k;if(min({s,k,j})<-1e-10)continue;
 double z=1/(j/A.z+s/B.z+k/C.z);auto &p=out.a[y*cam.n+x];if(z>=p.z)continue;p.z=z;if(depthOnly)continue;
 double w0=j*z/A.z,w1=s*z/B.z,w2=k*z/C.z;p.u=w0*m.p[f[0]].u+w1*m.p[f[1]].u+w2*m.p[f[2]].u;p.v=w0*m.p[f[0]].v+w1*m.p[f[1]].v+w2*m.p[f[2]].v;p.p=m.p[f[0]].p*w0+m.p[f[1]].p*w1+m.p[f[2]].p*w2;p.n=fn;
 }}return out;
}
bool roots(V e,V d,double r,double &a,double &b){double A=d.x*d.x+d.y*d.y,B=2*(e.x*d.x+e.y*d.y),C=e.x*e.x+e.y*e.y-r*r,disc=B*B-4*A*C;if(disc<0||A<1e-12)return false;a=(-B-sqrt(disc))/(2*A);b=(-B+sqrt(disc))/(2*A);return b>0;}
V ray(Cam c,int x,int y){return(c.z+c.x*((x+.5-c.n*.5)/c.f)+c.y*((c.n*.5-y-.5)/c.f)).unit();}
Pixel getpx(Cam c,V p){Pixel z;z.p=p;z.z=(p-c.eye).dot(c.z);z.u=wrap(atan2(p.y,p.x)/(2*PI));z.v=p.z/H;z.n=normal(z.u,z.v);return z;}
Img base_geo(Cam c){Img a(c.n);for(int y=0;y<c.n;y++)for(int x=0;x<c.n;x++){V d=ray(c,x,y);double t0,t1;if(!roots(c.eye,d,R,t0,t1))continue;for(double t:{t0,t1}){V p=c.eye+d*t;if(t>0&&p.z>=0&&p.z<=H){a.a[y*c.n+x]=getpx(c,p);break;}}}return a;}
double field(V p){double u=wrap(atan2(p.y,p.x)/(2*PI)),v=p.z/H;return hypot(p.x,p.y)-R-height(u,clamp(v,0.,1.));}
Img pom(Cam c,Img const&base,int steps){Img a(c.n);for(int y=0;y<c.n;y++)for(int x=0;x<c.n;x++){int idx=y*c.n+x;if(!base.a[idx].on())continue;V d=ray(c,x,y);double lo,far;if(!roots(c.eye,d,R+.04,lo,far))continue;
 double tbase=(base.a[idx].p-c.eye).len(),inner0,inner1;if(roots(c.eye,d,R-.009,inner0,inner1))far=min(far,inner0);else far=min(far,tbase+.04);lo=max(lo,0.);
 double p0=lo,f0=field(c.eye+d*p0);
 for(int j=1;j<=steps;j++){double t=lo+(far-lo)*j/steps;V p=c.eye+d*t;double f=field(p);if(f0>=0&&f<=0&&p.z>=0&&p.z<=H){double A=p0,B=t;for(int k=0;k<12;k++){double C=(A+B)*.5;if(field(c.eye+d*C)>0)A=C;else B=C;}a.a[idx]=getpx(c,c.eye+d*((A+B)*.5));break;}p0=t;f0=f;}
 // If no valid crossing (e.g. edge through open end), leave base-surface fallback as a realistic shader limit.
 if(!a.a[idx].on())a.a[idx]=base.a[idx];
 }return a;}
double shadow(const Img&s,Cam lc,V p){auto q=proj(lc,p);int x=int(floor(q.x)),y=int(floor(q.y));if(x<1||y<1||x>=s.n-1||y>=s.n-1)return 1;double v=0;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)v+=q.z<=s.a[(y+j)*s.n+x+i].z+.00045;return v/9;}
V color(Pixel p,Cam c,Cam lc,Img const&sm,bool oracle_shadow=false,bool flatShade=false){
 if(!p.on())return{.035,.043,.056};V n=flatShade?p.n:normal(p.u,p.v);if(n.dot(c.eye-p.p)<0)n=n*-1;
 V lp=lc.eye,d=lp-p.p,L=d.unit(),Vv=(c.eye-p.p).unit(),hh=(L+Vv).unit();double nl=max(0.,n.dot(L)),nv=max(.001,n.dot(Vv)),nh=max(0.,n.dot(hh)),vh=max(0.,Vv.dot(hh));double vis=shadow(sm,lc,oracle_shadow?pos(p.u,p.v):p.p);
 double rough=.58,alpha=rough*rough,a2=alpha*alpha,den=nh*nh*(a2-1)+1,D=a2/(PI*den*den),kk=(rough+1)*(rough+1)/8,Gv=nv/(nv*(1-kk)+kk),Gl=nl/(nl*(1-kk)+kk),F=.035+.965*pow(1-vh,5),spec=D*Gv*Gl*F/(4*max(nl*nv,.001));
 double tex=.5*sin(72*PI*p.u+40*PI*p.v)+.3*sin(146*PI*p.u-136*PI*p.v)+.2*sin(208*PI*p.u+212*PI*p.v);
 V alb=V{.59,.48,.34}*(1+.07*tex);double light=1.6/(.35+d.len()*d.len()*3.0);double direct=nl*vis*light;
 return alb*(.13+direct)+V{1,.87,.68}*(spec*direct*.9);
}
unsigned char sRGB(double v){v=clamp(v,0.,1.);return (unsigned char)round(255*(v<=.0031308?12.92*v:1.055*pow(v,1/2.4)-.055));}
void save(string path,vector<V>const&pix,int n){ofstream f(path,ios::binary);f<<"P6\n"<<n<<" "<<n<<"\n255\n";for(V v:pix){unsigned char b[3]={sRGB(v.x),sRGB(v.y),sRGB(v.z)};f.write((char*)b,3);}}
vector<V>shade(Img const&a,Cam c,Cam lc,Img const&sm,bool oracle=false){vector<V>v;v.reserve(a.a.size());for(auto&p:a.a)v.push_back(color(p,c,lc,sm,oracle));return v;}
void compare(string name,int tris,Img const&r,Img const&a,vector<V>const&Rc,vector<V>const&Ac,int ci,int f,Img const*prevR=nullptr,Img const*prevA=nullptr){
 double dep=0,im=0,shade0=0,normal0=0;long long union0=0,diff=0,both=0,ref=0,motion=0,motunion=0;vector<double>ang;
 for(size_t i=0;i<r.a.size();i++){auto x=r.a[i],y=a.a[i];bool B=x.on(),C=y.on();ref+=B;union0+=B||C;diff+=B!=C;V e=Rc[i]-Ac[i];im+=e.dot(e)/3;
 if(prevR&&prevA){bool b=prevR->a[i].on(),c=prevA->a[i].on();motunion+=b||c||B||C;motion+=(int(B)-int(b))!=(int(C)-int(c));}
 if(B&&C){both++;dep+=(x.z-y.z)*(x.z-y.z);shade0+=e.dot(e)/3;ang.push_back(acos(clamp(normal(x.u,x.v).dot(normal(y.u,y.v)),-1.,1.))*180/PI);}}
 double p95=0;if(ang.size()){size_t ix=size_t(.95*(ang.size()-1));nth_element(ang.begin(),ang.begin()+ix,ang.end());p95=ang[ix];}
 printf("%d %d %s %d %lld %.9g %.9g %.9g %.9g %.9g %.9g\n",ci,f,name.c_str(),tris,ref,double(diff)/max(1LL,union0),double(motion)/max(1LL,motunion),sqrt(dep/max(1LL,both)),p95,sqrt(shade0/max(1LL,both)),sqrt(im/r.a.size()));fflush(stdout);
}
int main(int argc,char**argv){
 string dir=argv[1];int mode=argc>2?atoi(argv[2]):0;vector<pair<int,int>> dims={{64,32},{128,64},{256,128},{512,256},{1024,512}};vector<Mesh> meshes;for(auto[a,b]:dims)meshes.push_back(mesh(a,b));
 Mesh base=mesh(256,128,true);
 // Close grazing point light, same physical light, map resolution and bias across every method.
 Cam lc=camera({.39,-.40,.47},{0,0,.32},SH,510);vector<Img> shadowmaps;for(auto&m:meshes)shadowmaps.push_back(raster(m,lc,true));Img sb=raster(base,lc,true);
 for(int ci=0;ci<4;ci++){
  V eyes[]={{.60,-.60,.37},{.37,-.30,.38},{.48,-.58,.36},{.78,-.68,.52}};
  V targets[]={{0,0,.34},{.08,-.08,.36},{.10,.085,.34},{0,0,.32}};
  double focal[]={300,370,360,320};map<string,Img> prev;
  for(int frame=0;frame<3;frame++){double t=(frame-1)*.032;auto eye=eyes[ci];eye={eye.x*cos(t)-eye.y*sin(t),eye.x*sin(t)+eye.y*cos(t),eye.z};Cam c=camera(eye,targets[ci],W,focal[ci]);
   map<string,Img> imgs;map<string,vector<V>> colors;map<string,int> tris;
   for(int i=0;i<5;i++){string label=i==4?"ref":to_string(meshes[i].t.size());auto im=raster(meshes[i],c);colors[label]=shade(im,c,lc,shadowmaps[i]);tris[label]=meshes[i].t.size();imgs.emplace(label,move(im));}
   auto b=base_geo(c);colors["normal"]=shade(b,c,lc,sb);imgs.emplace("normal",b);tris["normal"]=0;
   colors["normal_oracle_shadow"]=shade(b,c,lc,shadowmaps[4],true);imgs.emplace("normal_oracle_shadow",b);tris["normal_oracle_shadow"]=0;
   auto p=pom(c,b,128);colors["pom128"]=shade(p,c,lc,shadowmaps[4]);imgs.emplace("pom128",p);tris["pom128"]=0;
   // Strong oracle: exact reference geometry/depth/shading wherever ordinary base covers. Never invent silhouette outside base.
   auto clip=imgs.at("ref");auto cc=colors.at("ref");for(size_t i=0;i<clip.a.size();i++)if(!b.a[i].on()){clip.a[i]=Pixel{};cc[i]={.035,.043,.056};}
   colors["clipped_ref"]=cc;imgs.emplace("clipped_ref",move(clip));tris["clipped_ref"]=0;
   auto &r=imgs.at("ref");auto &Rc=colors.at("ref");
   for(auto&[lab,a]:imgs){if(lab=="ref")continue;compare(lab,tris[lab],r,a,Rc,colors.at(lab),ci,frame,frame?&prev.at("ref"):nullptr,frame?&prev.at(lab):nullptr);}
   if(frame==1)for(auto&[lab,col]:colors)save(dir+"/view"+to_string(ci)+"."+lab+".ppm",col,W);
   prev=move(imgs);
  }
 }
}
