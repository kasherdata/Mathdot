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
using W=std::array<float,4>;template<class T>using V=std::array<T,3>;using Tet=std::array<V<float>,4>;
template<class T>V<T> sub(V<float>a,V<float>b){return {T(a[0])-T(b[0]),T(a[1])-T(b[1]),T(a[2])-T(b[2])};}
template<class T>V<T> cross(V<T>a,V<T>b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
template<class T>T dot(V<T>a,V<T>b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
template<class T>W source(const Tet&t,V<float> p){auto u=sub<T>(p,t[0]),v=sub<T>(p,t[1]),a=sub<T>(t[1],t[0]),b=sub<T>(t[2],t[0]),c=sub<T>(t[3],t[0]),d=sub<T>(t[2],t[1]),e=sub<T>(t[3],t[1]);T inv=T(1)/dot(a,cross(b,c));return {float(dot(v,cross(e,d))*inv),float(dot(u,cross(b,c))*inv),float(dot(u,cross(c,a))*inv),float(dot(u,cross(a,b))*inv)};}
struct Map{V<float> origin;std::array<V<double>,3>B;bool valid=false;double cond=0,res=0;};
Map dual(const Tet&t){
 Map m;m.origin=t[0];auto a=sub<double>(t[1],t[0]),b=sub<double>(t[2],t[0]),c=sub<double>(t[3],t[0]);double D=dot(a,cross(b,c));if(D==0||!std::isfinite(D))return m;
 m.B={cross(b,c),cross(c,a),cross(a,b)};for(auto&r:m.B)for(auto&x:r)x/=D;m.valid=true;return m;
}
Map pivot(const Tet&t){
 Map m;m.origin=t[0];auto a=sub<double>(t[1],t[0]),b=sub<double>(t[2],t[0]),c=sub<double>(t[3],t[0]);double M[3][6]={{a[0],b[0],c[0],1,0,0},{a[1],b[1],c[1],0,1,0},{a[2],b[2],c[2],0,0,1}};
 for(int j=0;j<3;j++){int k=j;for(int i=j+1;i<3;i++)if(std::abs(M[i][j])>std::abs(M[k][j]))k=i;if(M[k][j]==0||!std::isfinite(M[k][j]))return m;for(int l=0;l<6;l++)std::swap(M[j][l],M[k][l]);double d=M[j][j];for(int l=0;l<6;l++)M[j][l]/=d;for(int i=0;i<3;i++)if(i!=j){double q=M[i][j];for(int l=0;l<6;l++)M[i][l]-=q*M[j][l];}}
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)m.B[i][j]=M[i][j+3];m.valid=true;return m;
}
W eval(const Map&m,V<float>p){if(!m.valid)return {NAN,NAN,NAN,NAN};auto r=sub<double>(p,m.origin);double x=dot(m.B[0],r),y=dot(m.B[1],r),z=dot(m.B[2],r);return {float(1-x-y-z),float(x),float(y),float(z)};}
// Gate estimates normwise condition and residual; empirical QA, not rigorous floating-point certificate.
bool check(Map&m,const Tet&t){
 if(!m.valid)return false;std::array<V<double>,3>A={sub<double>(t[1],t[0]),sub<double>(t[2],t[0]),sub<double>(t[3],t[0])};
 double na=0,nb=0,r=0;for(int i=0;i<3;i++){double a=0,b=0,e=0;for(int j=0;j<3;j++){a+=std::abs(A[j][i]);b+=std::abs(m.B[i][j]);e+=std::abs(dot(m.B[i],A[j])-(i==j));}na=std::max(na,a);nb=std::max(nb,b);r=std::max(r,e);}m.cond=na*nb;m.res=r;
 return std::isfinite(m.cond)&&std::isfinite(r)&&m.cond*std::numeric_limits<double>::epsilon()*64<=1e-6&&r<=1e-6;
}
struct Query{V<float>p;bool valid;W ref;};struct Set{std::string fam;Tet t;std::vector<Query>q;};
float sumclamp(W w){float s=0;for(auto x:w)s+=std::clamp(x,0.f,1.f);return s;}
float blend(W w){float s=0;for(int i=0;i<4;i++)s+=std::clamp(w[i],0.f,1.f)*std::array<float,4>{.2f,1.7f,.4f,.8f}[i];return s;}
double blend36(W w){float r[36]={};for(int i=0;i<4;i++){float c=std::clamp(w[i],0.f,1.f);for(int k=0;k<36;k++){float sh=float(((i+1)*31+(k+1)*13)%97)*.03125f;r[k]+=sh*c;}}double z=0;for(auto v:r)z+=v;return z;}
struct Stats{int n=0,deg=0,invalid=0,wrong=0,refused=0,degfalse=0;double maxw=0,maxcl=0,maxblend=0;};
int main(){
 std::ifstream f("cases.txt");std::vector<Set> sets;Set s;int n;auto dec=[&]{uint32_t u;f>>u;return std::bit_cast<float>(u);};while(f>>s.fam>>n){for(auto&v:s.t)for(auto&x:v)x=dec();s.q.resize(n);for(auto&r:s.q){for(auto&x:r.p)x=dec();int ok;f>>ok;r.valid=ok;for(auto&x:r.ref)x=dec();}sets.push_back(s);}
 for(int mode=0;mode<5;mode++){std::map<std::string,Stats> stats;for(auto&s:sets){Map m=mode==3?pivot(s.t):dual(s.t);bool ok=mode==4?check(m,s.t):m.valid;for(auto&q:s.q){auto& st=stats[s.fam];st.n++;if(!q.valid)st.deg++;W w=mode==0?source<float>(s.t,q.p):mode==1?source<double>(s.t,q.p):mode==4&&!ok?eval(pivot(s.t),q.p):eval(m,q.p);if(mode==4&&!ok)st.refused++;bool finite=true;for(auto x:w)finite&=std::isfinite(x);if(!q.valid){st.degfalse+=finite;continue;}if(!finite){st.invalid++;continue;}double e=0;for(int i=0;i<4;i++)e=std::max(e,std::abs(double(w[i])-q.ref[i]));st.maxw=std::max(st.maxw,e);st.wrong+=e>1e-5;st.maxcl=std::max(st.maxcl,std::abs(double(sumclamp(w))-sumclamp(q.ref)));st.maxblend=std::max(st.maxblend,std::abs(double(blend(w))-blend(q.ref)));}}for(auto[f,st]:stats)std::cout<<"stats "<<mode<<" "<<f<<" "<<st.n<<" "<<st.deg<<" "<<st.invalid<<" "<<st.wrong<<" "<<st.refused<<" "<<st.degfalse<<" "<<st.maxw<<" "<<st.maxcl<<" "<<st.maxblend<<"\n";}
 std::vector<Set> regular;for(auto&s:sets)if(s.fam=="regular")regular.push_back(s);volatile double sink=0;for(int rep=0;rep<7;rep++)for(int k=0;k<5;k++){int mode=(k+rep)%5;auto t=std::chrono::steady_clock::now();double cs=0;for(int j=0;j<500;j++)for(auto&s:regular){Map m;if(mode>=2)m=mode==3?pivot(s.t):dual(s.t);bool ok=true;if(mode==4)ok=check(m,s.t);for(auto&q:s.q){W w=mode==0?source<float>(s.t,q.p):mode==1?source<double>(s.t,q.p):mode==4&&!ok?eval(pivot(s.t),q.p):eval(m,q.p);cs+=blend(w);}}sink=sink+cs;std::cout<<"timing "<<mode<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()<<"\n";}std::cout<<"sink "<<sink<<"\n";

 // Full 9 Color (36 scalar channels) blend with actual clamp and vertex-major accumulation.
 std::vector<Map> duals,pivots;for(auto&s:regular){duals.push_back(dual(s.t));pivots.push_back(pivot(s.t));}
 for(int reuse: {1,4,16})for(int rep=0;rep<5;rep++)for(int k=0;k<6;k++){
  int mode=(k+rep)%6;auto t=std::chrono::steady_clock::now();double cs=0;
  for(int j=0;j<150;j++)for(size_t i=0;i<regular.size();i++){auto&s=regular[i];Map m;bool ok=true;if(mode==2||mode==3||mode==4){m=mode==3?pivot(s.t):dual(s.t);if(mode==4)ok=check(m,s.t);}for(int q=0;q<reuse;q++){auto&r=s.q[q];W w=mode==0?source<float>(s.t,r.p):mode==1?source<double>(s.t,r.p):mode==5?eval(pivots[i],r.p):mode==4&&!ok?eval(pivot(s.t),r.p):eval(m,r.p);cs+=blend36(w);}}
 sink=sink+cs;std::cout<<"full "<<reuse<<" "<<mode<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()<<"\n";
 }
 // Stale basis control: preserve exact query on old vertex while new tetra changes edge.
 Tet base={V<float>{0,0,0},V<float>{1,0,0},V<float>{0,1,0},V<float>{0,0,1}};auto cached=dual(base);base[1]={2,0,0};auto old=eval(cached,{1,0,0}),fresh=eval(dual(base),{1,0,0});std::cout<<"stale "<<old[0]<<" "<<old[1]<<" "<<fresh[0]<<" "<<fresh[1]<<"\n";
 std::cout<<"full_sink "<<sink<<"\n";
}
