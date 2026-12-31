#define main prior_carve_main
#include "carve.cpp"
#undef main
double actual_shadow(Pixel p,Cam lc){
 V d=(lc.eye-p.p).unit();double len=(lc.eye-p.p).len(),lo,hi;
 // Only sample author radial field inside its bounding cylinder; no oracle shadow texture.
 if(roots(p.p,d,R+.05,lo,hi))len=min(len,hi+.0005);
 double a=.0005;for(int i=1;i<=96;i++){double t=a+(len-a)*i/96.;V q=p.p+d*t;if(q.z>=0&&q.z<=H&&field(q)<-.0001)return 0;}
 return 1;
}
V shade_actual(Pixel p,Cam c,Cam lc){
 if(!p.on())return{.035,.043,.056};V n=normal(p.u,p.v);if(n.dot(c.eye-p.p)<0)n=n*-1;
 V d=lc.eye-p.p,L=d.unit(),Vv=(c.eye-p.p).unit(),hh=(L+Vv).unit();double nl=max(0.,n.dot(L)),nv=max(.001,n.dot(Vv)),nh=max(0.,n.dot(hh)),vh=max(0.,Vv.dot(hh));double vis=nl>0?actual_shadow(p,lc):0;
 double rough=.58,alpha=rough*rough,a2=alpha*alpha,den=nh*nh*(a2-1)+1,D=a2/(PI*den*den),kk=(rough+1)*(rough+1)/8,Gv=nv/(nv*(1-kk)+kk),Gl=nl/(nl*(1-kk)+kk),F=.035+.965*pow(1-vh,5),spec=D*Gv*Gl*F/(4*max(nl*nv,.001));
 double tex=.5*sin(72*PI*p.u+40*PI*p.v)+.3*sin(146*PI*p.u-136*PI*p.v)+.2*sin(208*PI*p.u+212*PI*p.v);
 V alb=V{.59,.48,.34}*(1+.07*tex);double light=1.6/(.35+d.len()*d.len()*3.0),direct=nl*vis*light;
 return alb*(.13+direct)+V{1,.87,.68}*(spec*direct*.9);
}
void guard_contact(const Mesh& m,int id){
 double seam=0,normal_seam=0,hmin=1e10,hmax=-1e10;int U[]={128,256,512,1024,2048}; // use independent exact seam source function at all sampled axial rows
 for(int j=0;j<=512;j++){double v=double(j)/512;seam=max(seam,(pos(0,v)-pos(1,v)).len());normal_seam=max(normal_seam,(normal(0,v)-normal(1,v)).len());}
 double support[12]={};for(auto&p:m.p){double rad=hypot(p.p.x,p.p.y)-R;hmin=min(hmin,rad);hmax=max(hmax,rad);for(int j=0;j<12;j++){double a=2*PI*j/12;support[j]=max(support[j],p.p.x*cos(a)+p.p.y*sin(a));}}
 printf("contact,%d,%.12g,%.12g,%.12g,%.12g",id,seam,normal_seam,hmin,hmax);
 for(double x:support)printf(",%.12g",x);printf("\n");fflush(stdout);
}
int main(int argc,char**argv){
 string dir=argv[1];vector<Mesh> M={mesh(64,32),mesh(128,64),mesh(256,128),mesh(512,256),mesh(1024,512)};
 for(int i=0;i<5;i++)guard_contact(M[i],M[i].t.size());
 Cam lc=camera({.39,-.40,.47},{0,0,.32},SH,510);auto s65=raster(M[2],lc,true),s262=raster(M[3],lc,true),sr=raster(M[4],lc,true);
 for(int ci=0;ci<4;ci++){
  V E[]={{.60,-.60,.37},{.37,-.30,.38},{.48,-.58,.36},{.78,-.68,.52}};
  V T[]={{0,0,.34},{.08,-.08,.36},{.10,.085,.34},{0,0,.32}};double f[]={300,370,360,320};auto c=camera(E[ci],T[ci],W,f[ci]);
  auto a=raster(M[2],c),b=raster(M[3],c),r=raster(M[4],c),g=base_geo(c);auto Rc=shade(r,c,lc,sr);
  Img union0=g;for(size_t i=0;i<union0.a.size();i++)if(!union0.a[i].on()){if(a.a[i].on())union0.a[i]=a.a[i];else if(b.a[i].on())union0.a[i]=b.a[i];}
  auto p=pom(c,union0,128);
  auto run=[&](string lab,Img const&mask,Img const&Sh,int count,bool actual){
   Img q=p;for(size_t i=0;i<q.a.size();i++){if(!mask.a[i].on())q.a[i]=Pixel{};else if(!q.a[i].on())q.a[i]=mask.a[i];}
   vector<V>C;if(actual){C.reserve(q.a.size());for(auto z:q.a)C.push_back(shade_actual(z,c,lc));}else C=shade(q,c,lc,Sh);
   compare(lab,count,r,q,Rc,C,ci,1);save(dir+"/hybrid"+to_string(ci)+"."+lab+".ppm",C,W);};
  // Actual same-tier shadow map may not match displaced fragment depth. Keep explicit ref shadow oracle as best possible control.
  run("hybrid65_oracle",a,sr,65536,false);run("hybrid262_oracle",b,sr,262144,false);
  run("hybrid65_actualray",a,s65,65536,true);run("base_pom_actualray",g,s65,0,true);
  run("hybrid65_geomshadow",a,s65,65536,false);
 }
}
