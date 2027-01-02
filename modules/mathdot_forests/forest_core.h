// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
namespace md_forest {
constexpr double PI=3.14159265358979323846;
struct V{double x=0,y=0,z=0; V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};} V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};} V operator*(double s)const{return{x*s,y*s,z*s};} V operator/(double s)const{return *this*(1/s);} };
inline double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}inline double len(V a){return std::sqrt(dot(a,a));}inline V unit(V a){double n=len(a);return n>1e-12?a/n:V{0,1,0};}inline double clamp(double a,double lo,double hi){return std::max(lo,std::min(hi,a));}
struct RNG{uint64_t s;uint64_t next(){s+=0x9e3779b97f4a7c15ULL;uint64_t z=s;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);} double u(){return double(next()>>11)*(1.0/9007199254740992.0);}double range(double a,double b){return a+(b-a)*u();}};
struct Vertex{V p,n,c;double wind,id=0;V anchor{};};
struct Tri{std::array<Vertex,3> a;int lod;bool leaf;};
struct Tree{std::vector<Tri> tris;double h=1,radius=1,nominal_h=1;V center;int shoots=0;};
enum Kind{OAK,CYPRESS,PALM,OLIVE,PINE,DEAD,BUSH};
struct Builder{
 RNG rng;Tree tree;int kind;double h;
 V bark,green;
 void tri(Vertex a,Vertex b,Vertex c,int lod,bool leaf){if(len(cross(b.p-a.p,c.p-a.p))>1e-10)tree.tris.push_back({{a,b,c},lod,leaf});}
 V radial(double a){return{cos(a),0,sin(a)};}
 Vertex vert(V p,V n,V col,double w){return{p,n,col,w,0,{}};}
 void chain(const std::vector<V>&points,const std::vector<double>&radii,int sides,int lod,double w0,double w1){
  std::vector<std::vector<Vertex>> rings(points.size());
  V previous{};
  for(size_t k=0;k<points.size();k++){
   V d=unit(points[std::min(k+1,points.size()-1)]-points[k?k-1:0]);
   V u=k?unit(previous-d*dot(previous,d)):unit(cross(std::abs(d.y)>.94?V{0,0,1}:V{0,1,0},d));
   if(std::abs(dot(u,d))>.95)u=unit(cross(V{0,0,1},d));
   previous=u;V v=cross(d,u);
   double w=w0+(w1-w0)*k/(points.size()-1);
   for(int i=0;i<sides;i++){
    double t=2*PI*i/sides;V n=u*cos(t)+v*sin(t);
    double ridge=1+.075*sin(t*3+.6)+.045*sin(t*5+1.4),shade=.84+.13*sin(i*2.39)+.06*cos(i*3.1);
    rings[k].push_back(vert(points[k]+n*(radii[k]*ridge),n,bark*shade,w));
   }
  }
  for(size_t k=0;k+1<points.size();k++)for(int i=0;i<sides;i++){
   int j=(i+1)%sides;auto A=rings[k][i],B=rings[k][j],C=rings[k+1][j],D=rings[k+1][i];
   tri(A,C,B,lod,false);tri(A,D,C,lod,false);
  }
 }
 void tube(V a,V b,double r0,double r1,int sides,int lod,double w0,double w1){chain({a,b},{r0,r1},sides,lod,w0,w1);}
 void twig(V a,V d,double l,double r,int lod){V b=a+d*l; tube(a,b,r,r*.15,5,lod,.55,.9);}
 void blade(V origin,V dir,double size,double width,int lod,V color){
   dir=unit(dir);V side=unit(cross(std::abs(dir.y)>.95?V{1,0,0}:V{0,1,0},dir));V n=unit(cross(dir,side));
   V top=origin+dir*size,mid=origin+dir*(size*.53),rib=mid+n*(width*.17);
   auto a=vert(origin,n,color,1),b=vert(mid+side*width,n,color*.88,1),c=vert(top,n,color,1),d=vert(mid-side*width,n,color*.96,1),e=vert(rib,n,color*1.10,1);
   double id=rng.u();a.id=b.id=c.id=d.id=e.id=id;a.anchor=b.anchor=c.anchor=d.anchor=e.anchor=mid;if(kind==OAK||kind==OLIVE||kind==BUSH){
    Vertex q1=vert(origin+dir*size*.24+side*width*.68,n,color*.93,1),q2=vert(origin+dir*size*.79+side*width*.60,n,color,1),q3=vert(origin+dir*size*.79-side*width*.60,n,color*.95,1),q4=vert(origin+dir*size*.24-side*width*.68,n,color*.94,1);
    for(auto*v:{&q1,&q2,&q3,&q4}){v->id=id;v->anchor=mid;}
    tri(a,q1,e,lod,true);tri(q1,b,e,lod,true);tri(b,q2,e,lod,true);tri(q2,c,e,lod,true);tri(c,q3,e,lod,true);tri(q3,d,e,lod,true);tri(d,q4,e,lod,true);tri(q4,a,e,lod,true);
   }else{tri(a,b,e,lod,true);tri(b,c,e,lod,true);tri(c,d,e,lod,true);tri(d,a,e,lod,true);}
 }
 void spray(V p,V d,double scale,int count){
   if(kind==DEAD){return;} d=unit(d);
   double leaf_len=(kind==OAK?.024:kind==OLIVE?.023:kind==BUSH?.029:kind==CYPRESS?.026:.028)*h;
   const int cluster=5;
   for(int j=0;j<count;j+=cluster){
    double a=rng.range(0,2*PI),r=scale*sqrt(rng.u());
    V off=radial(a)*r+V{0,rng.range(-scale*.38,scale*.46),0}+d*rng.range(-scale*.16,scale*.32);
    V tip=p+off;
    double twig_radius=std::max(h*.00038,scale*.008);
    tube(p,tip,twig_radius,twig_radius*.12,4,2,.75,.95);
    V axis=unit(tip-p),side=unit(cross(axis,std::abs(axis.y)>.94?V{1,0,0}:V{0,1,0}));
    for(int q=0;q<cluster&&j+q<count;q++){
     double f=.38+.62*(q+.5)/cluster;
     V pos=p+off*f;V direction=unit(axis*.55+side*(q%2?1:-1)+V{0,rng.range(-.8,.12),0});
     double s=leaf_len*rng.range(.75,1.42),w=s*(kind==PINE||kind==CYPRESS?.12:kind==OLIVE?.24:.34);
     if(kind==PINE)direction=unit(axis*.3+side*(q%2?1:-1)+V{0,rng.range(-.32,.48),0});
     blade(pos,direction,s,w,((j+q)%4==0)?2:((j+q)%2==0?1:0),green*rng.range(.54,1.16)*(0.78+0.22*std::min(1.0,r/(scale+.00001))));
    }
   }
 }
 void roots(double radius){int n=6+(rng.next()%4); for(int i=0;i<n;i++){double a=(i+rng.range(-.24,.24))*2*PI/n;V d=radial(a);V b=d*(radius*rng.range(1.2,1.65))+V{0,radius*.08,0};V c=d*(radius*rng.range(2.5,3.65))+V{0,-radius*.25,0};chain({{0,radius*.48,0},b,c},{radius*.38,radius*.19,radius*.025},7,2,0,0);}}
 void secondary(V a,V d,double length,double radius,int depth){d=unit(d);V b=a+d*length*.53;V tip=b+unit(d+V{0,rng.range(.02,.33),0})*length*.47;
  chain({a,b,tip},{radius,radius*.62,radius*.10},6,2,.45,.95);
  if(depth>0){for(int j=0;j<3;j++){double t=.35+.25*j;V at=t<.5?a+(b-a)*(2*t):b+(tip-b)*(2*t-1);V side=radial(rng.range(0,2*PI));V nd=unit(d*.48+side*.7+V{0,.35,0});secondary(at,nd,length*rng.range(.36,.52),radius*.38,depth-1);}}
  if(kind!=DEAD){int count=kind==PINE||kind==CYPRESS?34:45;double area=length*(kind==CYPRESS?.57:.52);spray(tip,d,area,count);spray(b,d,area*.72,count/2);}
 }
 void bough(V a,V d,double l,double radius){d=unit(d);V b=a+d*l*.47,tip=b+unit(d+V{0,.22,0})*l*.53;
   chain({a,b,tip},{radius,radius*.66,radius*.15},8,2,.18,.78);
   for(int j=0;j<4;j++){double t=.23+.19*j;V at=t<.5?a+(b-a)*(2*t):b+(tip-b)*(2*t-1);V side=radial(rng.range(0,2*PI));V nd=unit(d*.58+side*.84+V{0,rng.range(.15,.75),0});secondary(at,nd,l*rng.range(.33,.51)*(1-.08*j),radius*.35,kind==DEAD?0:1);}
   if(kind!=DEAD)spray(tip,d,l*.13,45);
 }
 void palm(V top){
   for(int i=0;i<18;i++){double a=(i+rng.range(-.24,.24))*2*PI/18;V d=radial(a);double l=h*rng.range(.25,.4);double rise=(i%3==0?.61:.21)*l;V last=top;
    for(int j=1;j<=22;j++){double t=j/22.0;V p=top+d*(l*t)+V{0,rise*sin(PI*t)-l*.42*t*t,0};tube(last,p,h*.005*(1-.88*t),h*.005*(1-.94*t),5,2,.8,1);last=p;
      if(j<22){V s=radial(a+PI/2);double m=l*.30*sin(PI*t)*rng.range(.85,1.13);for(int sign:{-1,1})blade(p,unit(s*sign+d*.28+V{0,-.48,0}),m,m*.22,j%4==0?2:(j%2==0?1:0),green*rng.range(.75,1.15));}
    }
   }
 }
 Tree run(){tree.nominal_h=h;double shape=rng.range(.84,1.20);double radius=h*shape*(kind==PALM?.026:kind==CYPRESS?.024:kind==BUSH?.024:kind==OLIVE?.065:.046);roots(radius);V drift=radial(rng.range(0,2*PI));std::array<V,11> trunk{};std::vector<double> trunk_radii{radius};double trunk_h=h*(kind==PALM?.85:kind==CYPRESS?.96:kind==PINE?.96:kind==DEAD?.94:kind==BUSH?.52:kind==OAK?.68:kind==OLIVE?.65:.78);
   for(int i=1;i<=10;i++){double t=i/10.0;trunk[i]=V{0,trunk_h*t*(.96+.04*shape),0}+drift*h*(kind==OLIVE?.20:kind==PALM?.12:kind==OAK?.075:.045)*sin(t*2.2)+radial(rng.range(0,2*PI))*(h*.018*t*rng.u());trunk_radii.push_back(radius*(1-.93*t));}chain(std::vector<V>(trunk.begin(),trunk.end()),trunk_radii,14,2,0,.30);
   if(kind==PALM)palm(trunk[10]);else{
    int count=kind==CYPRESS?27:kind==PINE?24:kind==BUSH?15:kind==OAK?14:kind==OLIVE?13:12;
    double turn=rng.range(0,2*PI);
    for(int i=0;i<count;i++){
     double t=(i+.6)/count,frac=kind==BUSH?.03+.68*t:kind==CYPRESS?.15+.83*t:kind==PINE?.25+.73*t:.28+.70*t;
     double pos=frac*10;int k=std::min(9,int(pos));V a=trunk[k]+(trunk[k+1]-trunk[k])*(pos-k);
     double az=turn+2.399963229728653*i+rng.range(-.24,.24),rise=kind==PINE?.12:kind==CYPRESS?.8:kind==BUSH?.55:kind==OAK?.36:kind==OLIVE?.28:.22;
     double envelope=kind==CYPRESS?.12*(1-.77*t):kind==PINE?.31*(1-.82*t):kind==BUSH?.45*(1-.45*t):kind==OAK?.51*(1-.45*t):kind==OLIVE?.48*(1-.38*t):.30*(1-.48*t);
     double l=h*envelope*shape*rng.range(.72,1.18);
     bough(a,unit(radial(az)+V{0,rise+rng.range(-.16,.24),0}),l,radius*rng.range(.28,.48)*(1-.67*t));tree.shoots++;
    }
    if(kind!=DEAD)spray(trunk[10],{0,1,0},h*(kind==CYPRESS?.05:.09),70);
   }
   V lo{1e9,1e9,1e9},hi{-1e9,-1e9,-1e9};for(auto&t:tree.tris)for(auto&v:t.a){lo.x=std::min(lo.x,v.p.x);lo.y=std::min(lo.y,v.p.y);lo.z=std::min(lo.z,v.p.z);hi.x=std::max(hi.x,v.p.x);hi.y=std::max(hi.y,v.p.y);hi.z=std::max(hi.z,v.p.z);}
   tree.center=(lo+hi)*.5;tree.h=hi.y-lo.y;tree.radius=.01;for(auto&t:tree.tris)for(auto&v:t.a)tree.radius=std::max(tree.radius,len(v.p-tree.center));tree.radius*=1.035;return std::move(tree);
 }
};
// Opt-in ordinary pine fascicle proxy. Replace exactly four contiguous
// triangles of each original pine blade with four tapered narrow needles.
// No RNG draws, no changes to wood, original LOD/leaf-loss identity/anchor,
// no extra triangles. Keep legacy tree center/radius; actual mesh AABB still
// derived by engine. This is an authored visual proxy, not botanical geometry.
inline bool narrow_pine_fascicles(Tree &tree) {
 for(size_t j=0;j<tree.tris.size();){
  if(!tree.tris[j].leaf){++j;continue;}
  if(j+3>=tree.tris.size())return false;
  const Tri t0=tree.tris[j],t1=tree.tris[j+1],t2=tree.tris[j+2],t3=tree.tris[j+3];
  const Vertex a=t0.a[0],b=t0.a[1],c=t1.a[1],d=t2.a[1],e=t0.a[2];
  const auto same=[](V x,V y){return x.x==y.x&&x.y==y.y&&x.z==y.z;};
  for(const Tri *t:{&t0,&t1,&t2,&t3}){
   if(!t->leaf||t->lod!=t0.lod)return false;
   for(const Vertex &v:t->a)if(v.id!=a.id||v.wind!=a.wind||!same(v.anchor,a.anchor))return false;
  }
  if(!same(t1.a[0].p,b.p)||!same(t2.a[0].p,c.p)||!same(t3.a[0].p,d.p)||!same(t3.a[1].p,a.p)||
     !same(t1.a[2].p,e.p)||!same(t2.a[2].p,e.p)||!same(t3.a[2].p,e.p))return false;
  const double L=len(c.p-a.p);if(!std::isfinite(L)||L<1e-8)return false;
  const V axis=unit(c.p-a.p),side=unit(b.p-d.p),up=unit(cross(axis,side));
  const double fan[4]={-.105,-.035,.035,.105};
  const double depth[4]={-.038,.035,-.035,.038};
  const double lengths[4]={.86,1.00,.95,.89};
  const double twists[4]={-.75,.80,-.80,.75};
  for(int k=0;k<4;k++){
   const V base=a.p+side*(L*fan[k]*.16);
   const V tip=a.p+axis*(L*lengths[k])+side*(L*fan[k])+up*(L*depth[k]);
   const V tangent=unit(tip-base),raw=side*std::cos(twists[k])+up*std::sin(twists[k]);
   const V width=unit(raw-tangent*dot(raw,tangent))*(.018*L);
   Vertex left=b,top=c,right=d;
   left.p=base-width;top.p=tip;right.p=base+width;
   const V n=unit(cross(right.p-left.p,top.p-left.p)); // Godot clockwise
   left.n=top.n=right.n=n;
   if(len(cross(top.p-left.p,right.p-left.p))<=1e-10)return false;
   tree.tris[j+k]={{left,top,right},t0.lod,true};
  }
  j+=4;
 }
 return true;
}
inline Tree generate(int kind,uint64_t seed,double height){if(kind<0||kind>6||!std::isfinite(height)||height<.5||height>30)return{};Builder b{{seed},Tree{},kind,height,{},{}};const V bark[]={{.28,.17,.097},{.24,.13,.08},{.39,.29,.19},{.37,.32,.23},{.33,.16,.09},{.36,.29,.23},{.28,.23,.13}};const V green[]={{.10,.22,.040},{.055,.14,.045},{.13,.30,.035},{.19,.27,.15},{.075,.17,.065},{0,0,0},{.14,.30,.055}};b.bark=bark[kind];b.green=green[kind];return b.run();}
struct Atlas{int tile=0,width=0,height=0;std::vector<uint8_t> rgba,normal;};
inline uint8_t quant(double x){return uint8_t(std::round(clamp(x,0,1)*255));}
inline double srgb(double x){x=clamp(x,0,1);return x<=.0031308?12.92*x:1.055*pow(x,1/2.4)-.055;}
inline Atlas atlas(const Tree&t,int tile=96,double az_offset=0,double el_offset=0){Atlas at;if(t.tris.empty()||tile<32||tile>256)return at;at.tile=tile;at.width=tile*8;at.height=tile*3;at.rgba.resize(at.width*at.height*4);at.normal.resize(at.rgba.size());std::vector<double>depth(tile*tile);
 for(int row=0;row<3;row++)for(int az=0;az<8;az++){std::fill(depth.begin(),depth.end(),-1e20);double a=az*PI/4+az_offset,e=row*PI*35/180+el_offset;V d{sin(a)*cos(e),sin(e),cos(a)*cos(e)},right=unit(cross(V{0,1,0},d)),up=cross(d,right);double s=(tile-4)/(2*t.radius);
  for(const Tri&tri:t.tris){double x[3],y[3],z[3];for(int k=0;k<3;k++){V v=tri.a[k].p-t.center;x[k]=tile*.5+dot(v,right)*s;y[k]=tile*.5-dot(v,up)*s;z[k]=dot(v,d);}double denom=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2]);if(std::abs(denom)<1e-9)continue;
   int x0=std::max(0,int(floor(std::min({x[0],x[1],x[2]})))),x1=std::min(tile-1,int(ceil(std::max({x[0],x[1],x[2]})))),y0=std::max(0,int(floor(std::min({y[0],y[1],y[2]})))),y1=std::min(tile-1,int(ceil(std::max({y[0],y[1],y[2]}))));
   for(int yy=y0;yy<=y1;yy++)for(int xx=x0;xx<=x1;xx++){double u=((y[1]-y[2])*(xx+.5-x[2])+(x[2]-x[1])*(yy+.5-y[2]))/denom,v=((y[2]-y[0])*(xx+.5-x[2])+(x[0]-x[2])*(yy+.5-y[2]))/denom,w=1-u-v;if(u<0||v<0||w<0)continue;double zz=u*z[0]+v*z[1]+w*z[2];int q=yy*tile+xx;if(zz<=depth[q])continue;depth[q]=zz;V c=tri.a[0].c*u+tri.a[1].c*v+tri.a[2].c*w,n=unit(tri.a[0].n*u+tri.a[1].n*v+tri.a[2].n*w);if(tri.leaf&&dot(n,d)<0)n=n*-1;int p=((row*tile+yy)*at.width+az*tile+xx)*4;at.rgba[p]=quant(srgb(c.x));at.rgba[p+1]=quant(srgb(c.y));at.rgba[p+2]=quant(srgb(c.z));at.rgba[p+3]=255;at.normal[p]=quant(n.x*.5+.5);at.normal[p+1]=quant(n.y*.5+.5);at.normal[p+2]=quant(n.z*.5+.5);at.normal[p+3]=255;}
  }
 }return at;
}
}
