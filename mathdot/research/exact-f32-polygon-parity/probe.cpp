#include <array>
#include <bit>
#include <cmath>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <algorithm>
#include <vector>
#include <map>
#include <string>
#include <limits>
using V=std::array<float,2>;
struct Q{V p;bool ref;};struct S{std::string fam;std::vector<V>v;std::vector<Q>q;};
bool box(V a,V b,V p){return p[0]>=std::min(a[0],b[0])&&p[0]<=std::max(a[0],b[0])&&p[1]>=std::min(a[1],b[1])&&p[1]<=std::max(a[1],b[1]);}
int sign(double a){return (a>0)-(a<0);}
int direct(V a,V b,V p){return sign((double(b[0])-a[0])*(double(p[1])-a[1])-(double(b[1])-a[1])*(double(p[0])-a[0]));}
uint64_t uncertain=0; uint64_t local_uncertain=0;
int exact(V a,V b,V p){
 // Six original coordinate products: exact for stored IEEE F32 in F64 (48 bits, bounded exponent).
 double terms[6]={double(a[0])*b[1],double(b[0])*p[1],double(p[0])*a[1],-double(a[1])*b[0],-double(b[1])*p[0],-double(p[1])*a[0]};
 double s=0,m=0;for(double t:terms){s+=t;m+=std::abs(t);}
 // 5 effective additions, conservative gamma6 bound with computed sum(abs). No fast math/FMA contraction.
 if(std::abs(s)>16*std::numeric_limits<double>::epsilon()*m)return sign(s);
 uncertain++;
 // Independently implemented error-free TwoSum accumulation in increasing-magnitude expansion.
 double exp[7]={};int n=0;
 for(double t:terms){double q=t,out[7];int k=0;for(int i=0;i<n;i++){double x=q+exp[i],bv=x-q,av=x-bv,br=exp[i]-bv,ar=q-av,y=ar+br;if(y!=0)out[k++]=y;q=x;}if(q!=0||k==0)out[k++]=q;n=k;for(int j=0;j<n;j++)exp[j]=out[j];}
 return sign(exp[n-1]);
}
int local_exact(V a,V b,V p){
 double l=(double(b[0])-a[0])*(double(p[1])-a[1]),r=(double(b[1])-a[1])*(double(p[0])-a[0]),d=l-r;
 // Standard orient2d first filter (Shewchuk); use more conservative 8*epsilon64
 // times sumabs rather than deriving a tighter constant.
 if(std::abs(d)>8*std::numeric_limits<double>::epsilon()*(std::abs(l)+std::abs(r)))return sign(d);
 local_uncertain++;return exact(a,b,p);
}
template<int Exact>bool classify(const std::vector<V>&v,V p){
 if(v.size()<3)return false;bool inside=false;
 for(size_t i=0;i<v.size();i++){V a=v[i],b=v[(i+1)%v.size()];
 if(p==a)return true;
 if(a[1]==b[1]){if(p[1]==a[1]&&box(a,b,p))return true;continue;}
 bool straddle=(a[1]>p[1])!=(b[1]>p[1]);if(!straddle&&!box(a,b,p))continue;
 int o=Exact==2?local_exact(a,b,p):Exact==1?exact(a,b,p):direct(a,b,p);
 if(!o&&box(a,b,p))return true;
 if(straddle&&((o>0)==(b[1]>a[1]))&&o!=0)inside=!inside;
 }return inside;
}
bool legacy_seg(V a,V b,V p,V q,V& res){
 V B={b[0]-a[0],b[1]-a[1]},C={p[0]-a[0],p[1]-a[1]},D={q[0]-a[0],q[1]-a[1]};float len=B[0]*B[0]+B[1]*B[1];if(len<=0)return false;V bn={B[0]/len,B[1]/len};
 C={C[0]*bn[0]+C[1]*bn[1],C[1]*bn[0]-C[0]*bn[1]};D={D[0]*bn[0]+D[1]*bn[1],D[1]*bn[0]-D[0]*bn[1]};float eps=1e-5f;
 if((C[1]<-eps&&D[1]<-eps)||(C[1]>eps&&D[1]>eps))return false;
 auto eq=[&](float x,float y){if(x==y)return true;float tol=eps*std::abs(x);if(tol<eps)tol=eps;return std::abs(x-y)<tol;};
 if(eq(C[1],D[1]))return false;float t=D[0]+(C[0]-D[0])*D[1]/(D[1]-C[1]);if(t<0||t>1)return false;res={a[0]+B[0]*t,a[1]+B[1]*t};return true;
}
bool legacy(const std::vector<V>&v,V p){if(v.size()<3)return false;V hi={-1e20f,-1e20f},lo={1e20f,1e20f};for(auto a:v)for(int j=0;j<2;j++){hi[j]=std::max(hi[j],a[j]);lo[j]=std::min(lo[j],a[j]);}hi[0]+=(hi[0]-lo[0])*1.221313f;hi[1]+=(hi[1]-lo[1])*1.512312f;int n=0;float eps=1e-5f;auto eq=[&](float x,float y){if(x==y)return true;float tol=eps*std::abs(x);if(tol<eps)tol=eps;return std::abs(x-y)<tol;};
 for(size_t i=0;i<v.size();i++){V r;if(legacy_seg(v[i],v[(i+1)%v.size()],p,hi,r)){n++;if(eq(r[0],p[0])&&eq(r[1],p[1]))return true;}}return n&1;
}
int main(){std::ifstream f("cases.txt");std::vector<S> sets;S s;int n,m;auto dec=[&]{uint32_t u;f>>u;return std::bit_cast<float>(u);};while(f>>s.fam>>n>>m){s.v.resize(n);s.q.resize(m);for(auto&v:s.v)for(auto&x:v)x=dec();for(auto&q:s.q){for(auto&x:q.p)x=dec();int ok;f>>ok;q.ref=ok;}sets.push_back(s);}
 using F=bool(*)(const std::vector<V>&,V);std::array<std::pair<const char*,F>,4> funcs={{{"legacy",legacy},{"widened",classify<0>},{"adaptive_exact",classify<1>},{"local_adaptive",classify<2>}}};
 for(auto[name,fn]:funcs){std::map<std::string,std::array<uint64_t,5>> stat;for(auto&s:sets)for(auto&q:s.q){auto&c=stat[s.fam];auto prev=uncertain,prevloc=local_uncertain;bool v=fn(s.v,q.p);c[0]++;c[1]+=v&&!q.ref;c[2]+=!v&&q.ref;c[3]+=uncertain-prev;c[4]+=local_uncertain-prevloc;}for(auto[f,c]:stat)std::cout<<"stats "<<name<<" "<<f<<" "<<c[0]<<" "<<c[1]<<" "<<c[2]<<" "<<c[3]<<" "<<c[4]<<"\n";}
 std::vector<S> regular;for(auto&s:sets)if(s.fam=="random"||s.fam=="square"||s.fam=="concave")regular.push_back(s);volatile uint64_t sink=0;for(int rep=0;rep<7;rep++)for(int k=0;k<4;k++){auto[name,fn]=funcs[(k+rep)%4];auto t=std::chrono::steady_clock::now();uint64_t cs=0;for(int j=0;j<100;j++)for(auto&s:regular)for(auto&q:s.q)cs+=fn(s.v,q.p);sink=sink+cs;std::cout<<"timing "<<name<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()<<"\n";}std::cout<<"sink "<<sink<<"\n";
}
