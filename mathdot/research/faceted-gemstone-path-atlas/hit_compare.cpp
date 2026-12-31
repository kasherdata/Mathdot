#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <vector>
using V=std::array<double,3>;
using Ray=std::array<double,9>;
struct P{double x,y,z,b;};
struct E{double x,y,b;};
struct Out{double t;int j;};
struct Geo{int n,m,s,k;double ca,cb;std::vector<P> p;std::vector<int> ax;std::vector<E> ed;std::vector<uint8_t> good;std::vector<int8_t> tab;std::vector<Ray> rays;};
template<class T> void get(std::ifstream& f,T& x){f.read(reinterpret_cast<char*>(&x),sizeof(x));}
template<class T> void arr(std::ifstream& f,std::vector<T>& x,size_t n){x.resize(n);f.read(reinterpret_cast<char*>(x.data()),sizeof(T)*n);}
Geo load(char* path){std::ifstream f(path,std::ios::binary);Geo g;get(f,g.n);get(f,g.m);get(f,g.s);get(f,g.k);get(f,g.ca);get(f,g.cb);arr(f,g.p,g.n);arr(f,g.ax,2*g.n);
 std::vector<double> en,eb;arr(f,en,2*g.n*g.m);arr(f,eb,g.n*g.m);for(int i=0;i<g.n*g.m;i++)g.ed.push_back({en[2*i],en[2*i+1],eb[i]});
 arr(f,g.good,g.n);arr(f,g.tab,g.s*g.s);arr(f,g.rays,g.k);if(!f)throw std::runtime_error("input");return g;}
inline Out full(const Geo&g,const Ray&r){double best=std::numeric_limits<double>::infinity();int j=-1;
 for(int i=0;i<g.n;i++){auto p=g.p[i];double v=r[3]*p.x+r[4]*p.y+r[5]*p.z;if(v<=1e-10)continue;
 double u=-(r[0]*p.x+r[1]*p.y+r[2]*p.z+p.b);
 // strong division-avoiding min test; only divide when best tightens.
 if(u>1e-8*v&&u<best*v){best=u/v;j=i;}}
 return {best,j};}
inline V sphere(const Ray&r){double x=r[0],y=r[1],z=(r[2]+.23)/.68,dx=r[3],dy=r[4],dz=r[5]/.68;
 double a=dx*dx+dy*dy+dz*dz,b=x*dx+y*dy+z*dz,c=x*x+y*y+z*z-1;
 double t=std::max(0.,(-b+std::sqrt(std::max(0.,b*b-a*c)))/a);return {r[0]+t*dx,r[1]+t*dy,r[2]+t*r[5]};}
inline V ring(const Geo&g,const Ray&r){double z[5]={-.83,-.53,0.,.16,.36},rad[5]={.025,g.cb,1.,.84,g.ca},t=INFINITY;
 if(std::abs(r[5])>1e-30)for(int k:{0,4}){double q=(z[k]-r[2])/r[5],x=r[0]+q*r[3],y=r[1]+q*r[4];if(q>1e-8&&x*x+y*y<=rad[k]*rad[k]+1e-9)t=std::min(t,q);}
 double aa=r[3]*r[3]+r[4]*r[4],bb=r[0]*r[3]+r[1]*r[4],cc=r[0]*r[0]+r[1]*r[1];
 for(int i=0;i<4;i++){double s=(rad[i+1]-rad[i])/(z[i+1]-z[i]),r0=rad[i]+s*(r[2]-z[i]),dr=s*r[5],a=aa-dr*dr,b=2*(bb-r0*dr),c=cc-r0*r0,disc=b*b-4*a*c;if(disc<0)continue;
 double q=-.5*(b+std::copysign(std::sqrt(disc),b));
 double roots[3]={q/a,c/q,std::abs(a)<1e-10?-c/b:INFINITY};for(double u:roots){double zz=r[2]+u*r[5];if(u>1e-8&&std::isfinite(u)&&zz>=z[i]-1e-9&&zz<=z[i+1]+1e-9)t=std::min(t,u);}}
 if(!std::isfinite(t))return sphere(r);return {r[0]+t*r[3],r[1]+t*r[4],r[2]+t*r[5]};}
inline int lookup(const Geo&g,V p){double d=std::max(1e-30,std::abs(p[0])+std::abs(p[1])+std::abs(p[2]));double x=p[0]/d,y=p[1]/d,z=p[2]/d;
 if(z<0){double a=(1-std::abs(y))*(x<0?-1:1),b=(1-std::abs(x))*(y<0?-1:1);x=a;y=b;}
 int i=std::clamp(int((x+1)*.5*g.s),0,g.s-1),j=std::clamp(int((y+1)*.5*g.s),0,g.s-1);return g.tab[j*g.s+i];}
inline Out guarded(const Geo&g,const Ray&r,int method,int& accepted){if(r[6]<=0)return full(g,r);
 int j=lookup(g,method==1?sphere(r):ring(g,r));if(j<0||!g.good[j])return full(g,r);P p=g.p[j];double v=r[3]*p.x+r[4]*p.y+r[5]*p.z;if(v<=1e-10)return full(g,r);
 double t=-(r[0]*p.x+r[1]*p.y+r[2]*p.z+p.b)/v;if(!(t>1e-8&&std::isfinite(t)))return full(g,r);
 int a=g.ax[2*j],b=g.ax[2*j+1];double x=r[a]+t*r[a+3],y=r[b]+t*r[b+3];
 for(int i=0;i<g.m;i++){E e=g.ed[j*g.m+i];if(e.x*x+e.y*y+e.b<=1e-7)return full(g,r);}
 ++accepted;return {t,j};}
int main(int argc,char**argv){for(int f=1;f<argc;f++){Geo g=load(argv[f]);std::cout<<argv[f]<<" rays "<<g.k<<" planes "<<g.n<<"\n";
 int full_bad=0;double full_max=0;for(const auto&r:g.rays){Out a=full(g,r);full_bad+=a.j!=int(r[7]);full_max=std::max(full_max,std::abs(a.t-r[8]));}std::cout<<"full_vs_python_faces "<<full_bad<<" max_t "<<full_max<<"\n";
 for(int m=0;m<3;m++){int bad=0,accept=0;double max_t=0;for(const auto&r:g.rays){Out a=full(g,r),b=m?guarded(g,r,m,accept):full(g,r);bad+=a.j!=b.j;max_t=std::max(max_t,std::abs(a.t-b.t));}
 double best=1e30,sum=0;volatile double check=0.;for(int rep=0;rep<5;rep++){int count=0;auto t=std::chrono::steady_clock::now();double x=0.;for(int p=0;p<6;p++)for(const auto&r:g.rays){Out a=m?guarded(g,r,m,count):full(g,r);x+=a.t+a.j*.001;}auto end=std::chrono::steady_clock::now();check=x;double s=std::chrono::duration<double>(end-t).count();best=std::min(best,s);sum+=s;}
 std::cout<<"method "<<m<<" accepted "<<accept<<" face_mismatch "<<bad<<" max_t "<<max_t<<" best_sec "<<best<<" mean_sec "<<sum/5<<" checksum "<<check<<"\n";
 }}}
