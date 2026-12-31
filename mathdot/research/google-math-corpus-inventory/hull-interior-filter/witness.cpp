// Standalone source-faithful planar hull experiment; not Godot implementation.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <string>
#include <vector>
#include <limits>
using namespace std;
struct P {float x,y; bool operator<(const P& b)const{return x==b.x?y<b.y:x<b.x;} bool operator==(const P& b)const{return x==b.x&&y==b.y;}};
float cr(P o,P a,P b){return (a.x-o.x)*(b.y-o.y)-(a.y-o.y)*(b.x-o.x);}
bool lattice(P p){return isfinite(p.x)&&isfinite(p.y)&&fabs(p.x)<=1024&&fabs(p.y)<=1024&&trunc(p.x)==p.x&&trunc(p.y)==p.y;}
int64_t exact(P o,P a,P b){int64_t ax=(int64_t)a.x-(int64_t)o.x,ay=(int64_t)a.y-(int64_t)o.y,bx=(int64_t)b.x-(int64_t)o.x,by=(int64_t)b.y-(int64_t)o.y;return ax*by-ay*bx;}
template<class Orient> vector<P> chain(vector<P> a,Orient orient,bool presorted=false){size_t n=a.size();if(!presorted)sort(a.begin(),a.end());vector<P> H(2*n);int k=0;
for(int i=0;i<(int)n;i++){while(k>=2&&orient(H[k-2],H[k-1],a[i])<=0)k--;H[k++]=a[i];}
for(int i=(int)n-2,t=k+1;i>=0;i--){while(k>=t&&orient(H[k-2],H[k-1],a[i])<=0)k--;H[k++]=a[i];}H.resize(k);return H;}
struct Result {vector<P> h;size_t retained,peak_working_bytes;bool eligible;size_t checks;};
Result run(const vector<P>&v,int mode){
if(mode==0||mode==1){bool sorted=mode==1&&is_sorted(v.begin(),v.end());auto h=chain(v,cr,sorted);return{move(h),v.size(),3*v.size()*sizeof(P),true,0};}
for(P p:v)if(!lattice(p)){auto h=chain(v,cr);return{move(h),v.size(),3*v.size()*sizeof(P),false,0};}
if(v.size()<3){auto h=chain(v,cr);return{move(h),v.size(),3*v.size()*sizeof(P),false,0};}
bool sorted=is_sorted(v.begin(),v.end());if(mode==9&&sorted){auto h=chain(v,cr,true);return{move(h),v.size(),3*v.size()*sizeof(P),true,0};}
int d=mode==4?4:8;array<P,8> Q{};array<float,8> best{};best.fill(-numeric_limits<float>::infinity());
for(P p:v){array<float,8>x{p.x,p.y,-p.x,-p.y,p.x+p.y,p.x-p.y,-p.x+p.y,-p.x-p.y};for(int j=0;j<d;j++)if(x[j]>best[j]){best[j]=x[j];Q[j]=p;}}
vector<P> support(Q.begin(),Q.begin()+d);sort(support.begin(),support.end());support.erase(unique(support.begin(),support.end()),support.end());auto poly=chain(move(support),cr,true);
if(poly.size()<4){auto h=chain(v,cr,sorted);return{move(h),v.size(),3*v.size()*sizeof(P),false,0};}
auto inside=[&](P p,size_t &checks){for(size_t j=0;j+1<poly.size();j++){checks++;if(cr(poly[j],poly[j+1],p)<=0)return false;}return true;};
size_t checks=0;if(mode==9){size_t reject=0,n=min<size_t>(96,v.size());for(size_t i=0;i<n;i++)reject+=inside(v[(i*v.size())/n],checks);if(reject*100<n*65){auto h=chain(v,cr,sorted);return{move(h),v.size(),3*v.size()*sizeof(P)+poly.capacity()*sizeof(P),true,checks};}}
vector<P>a;a.reserve(v.size());for(P p:v)if(!inside(p,checks))a.push_back(p);
// move lowers peak: v original excluded from work buffers. capacity a = n, chain H capacity 2m
size_t retained=a.size(),mem=(a.capacity()+2*a.size()+poly.capacity())*sizeof(P);auto h=chain(move(a),cr,sorted);return{move(h),retained,mem,true,checks};}
vector<P> generate(string fam,int n,uint32_t seed){mt19937 rng(seed);uniform_int_distribution<int> U(-1000,1000);uniform_real_distribution<float> R(0,1);vector<P> v;v.reserve(n);for(int i=0;i<n;i++){float x=0,y=0;
if(fam=="disk"||fam=="sorted_disk"){float a=6.2831853f*R(rng),r=1000*sqrt(R(rng));x=round(r*cos(a));y=round(r*sin(a));}
else if(fam=="square"){x=U(rng);y=U(rng);}
else if(fam=="boundary"){int side=i%4;float u=U(rng);x=side==0?-1000:side==1?1000:u;y=side==2?-1000:side==3?1000:u;}
else if(fam=="circle"){float t=6.2831853f*R(rng);x=round(1000*cos(t));y=round(1000*sin(t));}
else if(fam=="line"){x=U(rng);y=x;}
else if(fam=="cluster"){x=(U(rng)/10);y=(U(rng)/10);}
else if(fam=="duplicates"){x=(i%4==0?0:i%4==1?1024:i%4==2?-1024:0);y=(i%4==0?1024:i%4==1?0:i%4==2?0:-1024);}
else if(fam=="float"){x=R(rng)*2-1;y=R(rng)*2-1;}
else if(fam=="near_collinear"){x=R(rng)*1000;y=x+0.00003f*R(rng);}
v.push_back({x,y});}
if(fam=="sorted_disk")sort(v.begin(),v.end());return v;}
volatile size_t sink=0;
int main(){
vector<string> fams={"disk","square","sorted_disk","boundary","circle","line","cluster","duplicates","float","near_collinear"};
array<int,5> modes{0,1,4,8,9};size_t exactCases=0,exactMismatch=0,semanticMismatch=0,refused=0;
for(int z=0;z<160;z++){for(auto f:fams){auto v=generate(f,1+(z%40)*7,18111+z);auto b=chain(v,cr);if(all_of(v.begin(),v.end(),lattice)){auto e=chain(v,exact);exactCases++;exactMismatch+=(b!=e);}
for(int m:modes){auto r=run(v,m);semanticMismatch+=(r.h!=b);refused+=!r.eligible;}}}
vector<vector<P>> special={{},{{0,0}},{{0,0},{0,0}},{{0,0},{1,1}},{{1,1},{1,1},{1,1}},{{-1024,-1024},{1024,1024},{-1024,1024},{1024,-1024},{0,0},{0,0}},{{0,0},{0,1},{0,2}},{{-1024,0},{1024,0},{1024,0},{0,0}}};
for(auto&v:special){auto b=chain(v,cr);auto e=chain(v,exact);exactCases++;exactMismatch+=b!=e;for(int m:modes)semanticMismatch+=run(v,m).h!=b;}
cout<<"CORRECTNESS "<<exactCases<<" "<<exactMismatch<<" "<<semanticMismatch<<" "<<refused<<"\n";
cout<<"family,n,mode,trial,ms,retained,working_bytes,eligible,checks\n";
for(auto f:fams)for(int n:{2000,20000,200000}){for(int trial=0;trial<7;trial++){auto v=generate(f,n,79123+trial);auto b=chain(v,cr);for(int o=0;o<5;o++){int m=modes[(o+trial)%5];auto t0=chrono::steady_clock::now();auto r=run(v,m);auto t1=chrono::steady_clock::now();if(r.h!=b){cerr<<"MISMATCH "<<f<<" "<<n<<" "<<m<<"\n";return 1;}sink+=r.h.size();double ms=chrono::duration<double,milli>(t1-t0).count();cout<<f<<","<<n<<","<<m<<","<<trial<<","<<ms<<","<<r.retained<<","<<r.peak_working_bytes<<","<<r.eligible<<","<<r.checks<<"\n";}}}
}
