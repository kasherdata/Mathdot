// Original CPU exact finite rectangular emitter projection from each authored mirror point.
// No engine/vendor code. Polygon clipping and positive quadrature.
#include <cmath>
#include <algorithm>
#include <vector>
#include <array>
struct V{double x,y,z;};
static V add(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
static V sub(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
static V mul(V a,double s){return {a.x*s,a.y*s,a.z*s};}
static double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static double len(V a){return std::sqrt(dot(a,a));}
static V unit(V a){return mul(a,1/len(a));}
static V reflected(V s,V n){return sub(mul(n,2*dot(s,n)),s);}
struct P2{double x,y;};
using Poly=std::vector<P2>;
static Poly clip(const Poly&p,int axis,double edge,int sign){
 Poly q;q.reserve(p.size()+1);if(p.empty())return q;
 auto coord=[&](P2 a){return axis?a.y:a.x;};
 P2 a=p.back();double da=sign*(coord(a)-edge);
 for(P2 b:p){double db=sign*(coord(b)-edge);if((da>=0)!=(db>=0)){double t=da/(da-db);q.push_back({a.x+t*(b.x-a.x),a.y+t*(b.y-a.y)});}if(db>=0)q.push_back(b);a=b;da=db;}
 return q;
}
static double area_centroid(const Poly&p,P2&c){
 if(p.size()<3)return 0;double A=0,x=0,y=0;
 // shift origin for numerical stability, since polygons can be tiny.
 P2 o=p[0];for(size_t i=1;i+1<p.size();i++){P2 a={p[i].x-o.x,p[i].y-o.y},b={p[i+1].x-o.x,p[i+1].y-o.y};double z=a.x*b.y-a.y*b.x;A+=z;x+=z*(a.x+b.x);y+=z*(a.y+b.y);}
 if(std::abs(A)<1e-22)return 0;c={o.x+x/(3*A),o.y+y/(3*A)};return .5*std::abs(A);
}
extern "C" void beam(int n,const double*M,const double*N,const double*A,const double*source,double wallz,double xmin,double ymin,double step,int W,int H,double maxgrad,double*out,double*stats){
 // source [xmin,ymin,z,xmax,ymax].
 int bad=0;long long boxes=0,covered=0;double total=0;
 #pragma omp parallel for schedule(dynamic,8) reduction(+:bad,boxes,covered,total)
 for(int j=0;j<n;j++){
  V m={M[3*j],M[3*j+1],M[3*j+2]},nn={N[3*j],N[3*j+1],N[3*j+2]};Poly q;bool valid=true;
  for(P2 xy:Poly{{source[0],source[1]},{source[3],source[1]},{source[3],source[4]},{source[0],source[4]}}){
   V s=sub({xy.x,xy.y,source[2]},m),r=reflected(s,nn);
   if(dot(s,nn)<=0||s.z<=maxgrad*std::hypot(s.x,s.y)||r.z<=maxgrad*std::hypot(r.x,r.y)||r.z<=1e-8||wallz<=m.z){valid=false;break;}
   double f=(wallz-m.z)/r.z;q.push_back({m.x+f*r.x,m.y+f*r.y});
  }
  if(!valid){bad++;continue;}double lx=q[0].x,hx=lx,ly=q[0].y,hy=ly;for(auto v:q){lx=std::min(lx,v.x);hx=std::max(hx,v.x);ly=std::min(ly,v.y);hy=std::max(hy,v.y);}
  int x0=std::max(0,int(std::floor((lx-xmin)/step))),x1=std::min(W-1,int(std::floor((hx-xmin)/step)));
  int y0=std::max(0,int(std::floor((ly-ymin)/step))),y1=std::min(H-1,int(std::floor((hy-ymin)/step)));
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
   boxes++;double a=xmin+step*x,b=ymin+step*y;Poly v=clip(q,0,a,1);v=clip(v,0,a+step,-1);v=clip(v,1,b,1);v=clip(v,1,b+step,-1);P2 c;
   double ar=area_centroid(v,c);if(ar<=0)continue;covered++;
   V d=sub({c.x,c.y,wallz},m);double rr=dot(d,d),r=std::sqrt(rr),cm=std::max(0.,dot(nn,d)/r),cr=d.z/r;
   double power=A[j]*cm*cr/rr*ar;total+=power;
   #pragma omp atomic
   out[y*W+x]+=power/(step*step);
  }
 }
 stats[0]=bad;stats[1]=boxes;stats[2]=covered;stats[3]=total;
}
