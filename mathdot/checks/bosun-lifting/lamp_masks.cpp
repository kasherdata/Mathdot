#include <algorithm>
#include <array>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <vector>
using namespace std;
struct V {double x,y,z;};
V operator+(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
V operator-(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
V operator*(V a,double s){return {a.x*s,a.y*s,a.z*s};}
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
struct Tri{V a,b,c;};
struct Lamp{V o,u,v; vector<array<double,2>> uv; vector<V> points;};
Lamp lamp(int k,bool tilted){Lamp l{{0,0,5},tilted?V{1,.12,.15}:V{1,0,0},tilted?V{-.1,1,.07}:V{0,1,0}, {},{}};int ny=k/8;for(int j=0;j<ny;j++)for(int i=0;i<8;i++){double x=2*(i+.5)/8-1,y=2*(j+.5)/ny-1;l.uv.push_back({x,y});l.points.push_back(l.o+l.u*x+l.v*y);}return l;}
constexpr double P_EPS=1e-12,B_EPS=1e-12,T_EPS=1e-9;
struct RayTri{V a,e1,e2; bool valid;};
struct MaskTri{V a,n; array<V,3> edge_d,edge_m; bool valid;};
vector<RayTri> prep_ray(const vector<Tri>& ts){vector<RayTri> r;r.reserve(ts.size());for(auto t:ts){V e1=t.b-t.a,e2=t.c-t.a,n=cross(e1,e2);r.push_back({t.a,e1,e2,dot(n,n)>1e-30});}return r;}
vector<MaskTri> prep_mask(const vector<Tri>& ts){vector<MaskTri> r;r.reserve(ts.size());for(auto t:ts){V n=cross(t.b-t.a,t.c-t.a);r.push_back({t.a,n,{t.b-t.a,t.c-t.b,t.a-t.c},{cross(t.a,t.b),cross(t.b,t.c),cross(t.c,t.a)},dot(n,n)>1e-30});}return r;}
bool hit_ray(V p,V d,const RayTri& t){if(!t.valid)return false;V h=cross(d,t.e2);double det=dot(t.e1,h);if(abs(det)<=P_EPS)return false;double inv=1/det;V s=p-t.a;double u=dot(s,h)*inv;if(u< -B_EPS || u>1+B_EPS)return false;V q=cross(s,t.e1);double v=dot(d,q)*inv;if(v< -B_EPS || u+v>1+B_EPS)return false;double z=dot(t.e2,q)*inv;return z>T_EPS&&z<1-T_EPS;}
uint64_t ray(const vector<RayTri>& ts,V p,const Lamp& l){uint64_t m=0;for(size_t j=0;j<l.points.size();j++){V d=l.points[j]-p;for(auto& t:ts){if(hit_ray(p,d,t)){m|=uint64_t{1}<<j;break;}}}return m;}
struct Linear{double c,x,y;double at(double u,double v)const{return c+x*u+y*v;}};
Linear lin(V p,V coeff,const Lamp& l,double extra){return {dot(l.o,coeff)+extra,dot(l.u,coeff),dot(l.v,coeff)};}
uint64_t mask(const vector<MaskTri>& ts,V p,const Lamp& l){uint64_t m=0,all=l.uv.size()==64?~uint64_t{0}:((uint64_t{1}<<l.uv.size())-1);
 for(auto& t:ts){if(!t.valid)continue;
  array<Linear,3> side;for(int e=0;e<3;e++){V c=t.edge_m[e]+cross(t.edge_d[e],p);side[e]=lin(p,c,l,-dot(p,t.edge_m[e]));}
  Linear den=lin(p,t.n,l,-dot(p,t.n));double num=dot(t.n,t.a-p);uint64_t left=all&~m;
  while(left){unsigned j=countr_zero(left);uint64_t bit=uint64_t{1}<<j;left&=left-1;auto [u,v]=l.uv[j];double d=den.at(u,v);if(abs(d)<=P_EPS)continue;double z=num/d;if(!(z>T_EPS&&z<1-T_EPS))continue;double a=side[0].at(u,v),b=side[1].at(u,v),c=side[2].at(u,v);double e=abs(d)*B_EPS;
   if((a>=-e&&b>=-e&&c>=-e)||(a<=e&&b<=e&&c<=e))m|=bit;
  }if(m==all)break;
 }return m;}
void rect(vector<Tri>& ts,V c,double x,double y){V a=c+V{-x,-y,0},b=c+V{x,-y,0},d=c+V{-x,y,0},e=c+V{x,y,0};ts.push_back({a,b,e});ts.push_back({a,e,d});}
vector<Tri> scene(string kind,int n,uint64_t seed){mt19937_64 g(seed);uniform_real_distribution<double> u(-1,1);vector<Tri> ts;ts.reserve(n+2);
 if(kind=="box"){ // top, bottom, four sides; subsequent boxes mostly farther from view
  while((int)ts.size()<n){double x=ts.empty()?0:4+u(g)*3,y=ts.empty()?0:u(g)*4,z=1.3+u(g)*.5,s=.25+abs(u(g))*.3;V a{x-s,y-s,z},b{x+s,y-s,z},c{x+s,y+s,z},d{x-s,y+s,z},A=a+V{0,0,.6},B=b+V{0,0,.6},C=c+V{0,0,.6},D=d+V{0,0,.6};for(auto t:vector<Tri>{{a,b,c},{a,c,d},{A,B,C},{A,C,D},{a,b,B},{a,B,A},{b,c,C},{b,C,B},{c,d,D},{c,D,C},{d,a,A},{d,A,D}})ts.push_back(t);}
 }else if(kind=="fence"){for(int i=0;(int)ts.size()<n;i++){V c{(i%25-12)*.17,u(g)*.4,2.3+u(g)*.1};rect(ts,c,.035,1.3);}}
 else if(kind=="leaf"){while((int)ts.size()<n){V c{u(g)*2,u(g)*2,1.2+1.1*(1+u(g))};V a=c+V{.09,.02,.03},b=c+V{-.06,.04,-.04},d=c+V{.01,-.10,.05};ts.push_back({a,b,d});}}
 else {while((int)ts.size()<n){V c{u(g)*.4,u(g)*.4,1.8+u(g)*.8};rect(ts,c,.35,.3);}}
 ts.resize(n);return ts;}
vector<V> shades(uint64_t seed,int n){mt19937_64 g(seed);uniform_real_distribution<double> u(-1,1);vector<V> ps;for(int i=0;i<n;i++)ps.push_back({u(g)*2,u(g)*2,.05*u(g)});return ps;}
uint64_t check_case(string name,const vector<Tri>& ts,V p,const Lamp& l,bool expect_zero=false,bool want_some=false){auto a=ray(prep_ray(ts),p,l),b=mask(prep_mask(ts),p,l);cout<<"CASE "<<name<<" "<<hex<<a<<" "<<b<<dec<<" mismatch "<<popcount(a^b)<<"\n";if(expect_zero&&a!=0)throw runtime_error("expected miss "+name);if(want_some&&a==0)throw runtime_error("expected hit "+name);return popcount(a^b);}
volatile uint64_t sink;
template<class Prep,class Eval> pair<double,vector<uint64_t>> trial(const vector<Tri>& ts,const vector<V>& ps,const Lamp& l,Prep prep,Eval eval){auto start=chrono::steady_clock::now();auto g=prep(ts);vector<uint64_t> out;out.reserve(ps.size());for(V p:ps)out.push_back(eval(g,p,l));double ms=chrono::duration<double,milli>(chrono::steady_clock::now()-start).count();sink=out.back();return {ms,out};}
int main(){cout<<fixed<<setprecision(4);uint64_t seed=0x5a17b29d;auto l=lamp(64,false);V p{0,0,0};vector<Tri> front;rect(front,{0,0,2.5},.3,.3);uint64_t errors=0;errors+=check_case("front",front,p,l,false,true);auto overlap=front;overlap.insert(overlap.end(),front.begin(),front.end());errors+=check_case("overlap_duplicate",overlap,p,l,false,true);if(ray(prep_ray(front),p,l)!=ray(prep_ray(overlap),p,l))throw runtime_error("duplicate changed union");vector<Tri> behind;rect(behind,{0,0,6},2,2);errors+=check_case("beyond_lamp",behind,p,l,true);vector<Tri> below;rect(below,{0,0,-1},2,2);errors+=check_case("behind_receiver",below,p,l,true);vector<Tri> end;rect(end,{0,0,5},2,2);errors+=check_case("lamp_endpoint",end,p,l,true);vector<Tri> start;rect(start,{0,0,0},2,2);errors+=check_case("receiver_endpoint",start,p,l,true);
 errors+=check_case("degenerate",{{{0,0,2},{1,1,2},{2,2,2}}},p,l,true);
 errors+=check_case("parallel_plane",{{{0,0,1},{0,0,3},{0,1,2}}},p,l,true);
 // A triangle whose edge meets an exact fixed spot at half-distance.
 auto q=l.points[9];V e=q*.5;errors+=check_case("grazing_edge",{{e,e+V{.25,0,0},e+V{0,.25,0}}},p,l,false,true);
 // Slanted thin triangle near the grazing boundary, opposite winding and nonaxis lamp.
 errors+=check_case("reversed",{{front[0].a,front[0].c,front[0].b},front[1]},p,l,false,true);
 cout<<"SEED "<<seed<<" CASE_ERRORS "<<errors<<"\n";
 if(errors)return 3;
 auto ps=shades(seed^0xafe0,24);uint64_t mismatches=0,total=0;
 for(int k:{32,64})for(string kind:{"box","fence","leaf","overlap"})for(int n:{10,100,1000,10000}){
  auto lt=lamp(k,true);auto ts=scene(kind,n,seed+uint64_t(n)*31+uint64_t(k)*7+kind.size());
  vector<double> r,m;int mismatch=0;double visible=0;vector<uint64_t> last;
  for(int rep=0;rep<3;rep++){
   pair<double,vector<uint64_t>> a,b;
   if(rep%2==0){a=trial(ts,ps,lt,prep_ray,ray);b=trial(ts,ps,lt,prep_mask,mask);}else{b=trial(ts,ps,lt,prep_mask,mask);a=trial(ts,ps,lt,prep_ray,ray);}
   r.push_back(a.first);m.push_back(b.first);
   for(size_t i=0;i<ps.size();i++){mismatch+=popcount(a.second[i]^b.second[i]);if(rep==0)visible+=1-double(popcount(a.second[i]))/k;}
  }sort(r.begin(),r.end());sort(m.begin(),m.end());mismatches+=mismatch;total+=uint64_t(k)*ps.size()*3;
  cout<<"BENCH "<<kind<<" "<<n<<" "<<k<<" ray_ms "<<r[1]<<" mask_ms "<<m[1]<<" ratio "<<r[1]/m[1]<<" mismatch "<<mismatch<<" visible "<<visible/ps.size()<<"\n";
 }
 cout<<"TOTAL_BITS "<<total<<" MISMATCH "<<mismatches<<"\n";return mismatches?4:0;
}

