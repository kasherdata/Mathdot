// Isolated arithmetic cost witness. Precomputed group IDs; not a native engine benchmark.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <random>
#include <vector>
template<class T> struct V {
 T x=0,y=0,z=0;
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator*(T s)const{return{x*s,y*s,z*s};}
 V operator/(T s)const{return{x/s,y/s,z/s};}
 T l2()const{return x*x+y*y+z*z;}
 V cross(V b)const{return{y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 bool finite()const{return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z);}
 T maxabs()const{return std::max(std::abs(x),std::max(std::abs(y),std::abs(z)));}
 V normal()const{if(!finite())return{};T l=l2();return l==0?V{}:*this/std::sqrt(l);}
};
using F=V<float>;using D=V<double>;
static D wide(F a){return {a.x,a.y,a.z};}
struct Face{F p[3];int g[3];bool flip=false;};
struct Mesh{std::vector<Face> faces;size_t groups=0;};
struct Result{std::vector<F> n;size_t marked=0,repairs=0,refused=0;};
static F normal(F raw){return raw.normal();}
static bool valid(F n){return n.finite()&&std::abs(n.l2()-1.f)<1e-3f;}
static D contribution(const Face&f,int i,bool& refuse,double& magnitude){
 D a=wide(f.p[(i+1)%3])-wide(f.p[i]),b=wide(f.p[(i+2)%3])-wide(f.p[i]);
 double den=a.l2()*b.l2();D c=a.cross(b);
 if(!f.flip)c=c*-1.;
 if(den<=0||c.l2()==0||!std::isfinite(den)){refuse=true;return{};}
 // Conservative modeling guard (not the outward certificate): near-collinear triangles left alone.
 if(c.l2()/den<0x1p-24)refuse=true;
 D v=c/den; magnitude+=std::sqrt(v.l2());return v;
}
template<bool Guard> static Result run(const Mesh&m){
 std::vector<F> sum(m.groups);
 std::vector<uint8_t> risk;
 if constexpr(Guard)risk.resize(m.groups);
 for(auto &f:m.faces){
    F raw=(f.p[0]-f.p[2]).cross(f.p[0]-f.p[1]);
    if(f.flip) raw=(f.p[2]-f.p[0]).cross(f.p[2]-f.p[1]);
    F n=normal(raw);
    bool suspect=false;
    if constexpr(Guard){float cs=raw.l2();suspect=!(cs>=0x1p-100f&&cs<=0x1p100f);}
    for(int i=0;i<3;i++){
       F a=f.p[(i+1)%3]-f.p[i], b=f.p[(i+2)%3]-f.p[i];
       double lens=(double)a.l2()*b.l2();
       F weighted=lens>0.?n*(float)(std::sqrt(a.cross(b).l2())/lens):F{};
       sum[f.g[i]]=sum[f.g[i]]+weighted;
       if constexpr(Guard){float scale=a.maxabs();suspect|=!(scale>=0x1p-24f&&scale<=0x1p24f);}
    }
    if constexpr(Guard){if(suspect)for(int i=0;i<3;i++)risk[f.g[i]]=1;}
 }
 Result out;out.n.resize(m.groups);
 for(size_t i=0;i<m.groups;i++){
    out.n[i]=sum[i].normal();
    if constexpr(Guard){if(!valid(out.n[i])&&(!sum[i].finite()||sum[i].x!=0.f||sum[i].y!=0.f||sum[i].z!=0.f))risk[i]=1;out.marked+=risk[i];}
 }
 if constexpr(!Guard)return out;
 if(!out.marked)return out;
 std::vector<D> ds(m.groups);std::vector<double> mag(m.groups);
 std::vector<uint8_t> uncertain(m.groups);
 // Entire marked group, not just its flagged face.
 for(auto &f:m.faces)for(int i=0;i<3;i++)if(risk[f.g[i]]){
    int k=f.g[i];bool b=uncertain[k];ds[k]=ds[k]+contribution(f,i,b,mag[k]);uncertain[k]=b;
 }
 for(size_t k=0;k<m.groups;k++)if(risk[k]){
    double l=std::sqrt(ds[k].l2());
    if(uncertain[k]||!(l>0.)||!(mag[k]>0.)||l/mag[k]<1e-6){out.refused++;continue;}
    D v=ds[k]/l;F q{(float)v.x,(float)v.y,(float)v.z};
    if(!valid(out.n[k])||(out.n[k]-q).l2()>1e-6f){out.n[k]=q;out.repairs++;}
 }
 return out;
}
static Mesh build(int n,int type){
 Mesh m;m.faces.reserve(n*6);m.groups=n*7;
 if(type==4){m.groups=3;float t=0x1p-24f;for(int j=0;j<65536;j++)m.faces.push_back(Face{{F{},F{t,0,0},F{0,t,0}},{0,1,2},false});return m;}
 std::mt19937 gen(721);std::uniform_real_distribution<float> rnd(-.2f,.2f);
 for(int j=0;j<n;j++){
    float s=std::ldexp(1.f,(j%17)-8);
    if(type==2)s=std::ldexp(1.f,(j%2)?40:-40);
    F p[6];for(int k=0;k<6;k++){float a=k*1.04719755f;p[k]={s*std::cos(a),s*std::sin(a),s*rnd(gen)};}
    for(int k=0;k<6;k++){
       Face f{{F{},p[k],p[(k+1)%6]},{j*7,j*7+1+k,j*7+1+(k+1)%6},bool(j&1)};
       if(type==1&&j%1000==0&&k==0){ // tiny distinct orthogonal face shares center only
          float t=0x1p-40f;f.p[1]={0,0,t};f.p[2]={t,0,0};
          f.g[1]=int(m.groups++);f.g[2]=int(m.groups++);
       }
       m.faces.push_back(f);
    }
    if(type==3&&j%1000==0){
       int g=int(m.groups);m.groups+=3; F o{},x{1,0,0},y{0,1,0};
       m.faces.push_back(Face{{o,x,y},{g,g+1,g+2},false});
       m.faces.push_back(Face{{o,y,x},{g,g+2,g+1},false});
    }
 }
 return m;
}
static std::vector<F> reference(const Mesh&m){
 std::vector<D>s(m.groups);std::vector<double>mag(m.groups);
 for(auto&f:m.faces)for(int i=0;i<3;i++){bool b=false;s[f.g[i]]=s[f.g[i]]+contribution(f,i,b,mag[f.g[i]]);}
 std::vector<F> out(m.groups);
 for(size_t i=0;i<m.groups;i++){D n=s[i].normal();out[i]={(float)n.x,(float)n.y,(float)n.z};}
 return out;
}
volatile double sink=0;
template<bool G> static double time_one(const Mesh&m){
 auto t=std::chrono::steady_clock::now();Result r=run<G>(m);auto e=std::chrono::steady_clock::now();
 sink=sink+r.n[m.groups/2].z;return std::chrono::duration<double,std::milli>(e-t).count();
}
int main(){
 for(int type=0;type<5;type++){
    Mesh m=build(40000,type);auto a=run<false>(m),b=run<true>(m);auto ref=reference(m);
    size_t diff=0,aerr=0,berr=0,newerr=0;
    for(size_t k=0;k<m.groups;k++){
        diff+=std::memcmp(&a.n[k],&b.n[k],sizeof(F))!=0;
        bool aa=(a.n[k]-ref[k]).l2()>1e-6f,bb=(b.n[k]-ref[k]).l2()>1e-6f;
        aerr+=aa;berr+=bb;newerr+=bb&&!aa;
    }
    std::vector<double>x,y;
    for(int j=0;j<9;j++){if(j&1){y.push_back(time_one<true>(m));x.push_back(time_one<false>(m));}else{x.push_back(time_one<false>(m));y.push_back(time_one<true>(m));}}
    std::sort(x.begin(),x.end());std::sort(y.begin(),y.end());
    std::cout<<"type="<<type<<" faces="<<m.faces.size()<<" groups="<<m.groups<<" marked="<<b.marked<<" repairs="<<b.repairs<<" refused="<<b.refused<<" bitdiff="<<diff<<" olderr="<<aerr<<" newerr="<<berr<<" regression="<<newerr<<" old_ms="<<x[4]<<" guard_ms="<<y[4]<<" ratio="<<y[4]/x[4]<<"\n";
 }
}
