// Standalone, original research witness. Does not link or change Godot.
#include <algorithm>
#include <bit>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cmath>
#include <iostream>
#include <limits>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>
using U=uint64_t; using W=unsigned __int128;
constexpr U UM=std::numeric_limits<U>::max();
struct RNG{ U s; U next(){U z=(s+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
 U under(U n){if(!n)throw std::invalid_argument("zero bound");U threshold=(U(0)-n)%n;for(;;){U x=next();if(x>=threshold)return x%n;}}
};
// IEEE binary32 exact decode into odd significand times 2^exp. -0 allowed as zero.
struct Dy{U m;int e;};
std::optional<Dy> decode(float f) {
 uint32_t b=std::bit_cast<uint32_t>(f), exp=(b>>23)&255, frac=b&0x7fffff;
 if(exp==255||((b>>31)&&((b&0x7fffffff)!=0)))return {};
 if(exp==0&&frac==0)return Dy{0,0};
 U m=exp?((1u<<23)|frac):frac;int e=exp?int(exp)-150:-149;
 int z=std::countr_zero(m);return Dy{m>>z,e+z};
}
std::optional<U> units(Dy d,int e) {
 if(!d.m)return U(0);int s=d.e-e;if(s<0||s>=64||d.m>(UM>>s))return {};
 return d.m<<s;
}
struct Enc{std::vector<U> w;int e;U sum;};
std::optional<Enc> encode(const std::vector<float>& v) {
 if(v.empty())return {};
 int e=10000;std::vector<Dy> ds;for(float x:v){auto d=decode(x);if(!d)return {};ds.push_back(*d);if(d->m)e=std::min(e,d->e);}
 if(e==10000)e=0;Enc out{{},e,0};
 for(auto d:ds){auto u=units(d,e);if(!u||*u>UM-out.sum)return {};out.w.push_back(*u);out.sum+=*u;}
 return out;
}
int scan(const std::vector<U>& a,U t){for(size_t i=0;i<a.size();++i){if(t<a[i])return int(i);t-=a[i];}return -1;}
struct Fenwick{
 std::vector<U> w,tree;U sum=0;int e;
 Fenwick(const Enc& a):w(a.w),tree(w.size()+1,0),e(a.e){sum=a.sum;for(size_t i=1;i<tree.size();++i){tree[i]+=w[i-1];size_t j=i+(i&-i);if(j<tree.size())tree[j]+=tree[i];}}
 bool setUnits(size_t i,U u){if(i>=w.size()||u>UM-(sum-w[i]))return false;U old=w[i];for(size_t j=i+1;j<tree.size();j+=j&-j){if(u>=old)tree[j]+=u-old;else tree[j]-=old-u;}sum=sum-old+u;w[i]=u;return true;}
 bool setFloat(size_t i,float f){auto d=decode(f);if(!d)return false;auto u=units(*d,e);return u&&setUnits(i,*u);}
 int choose(U t)const{if(t>=sum||!sum)return -1;size_t i=0;size_t step=std::bit_floor(w.size());for(;step;step>>=1){size_t j=i+step;if(j<w.size()+1&&tree[j]<=t){i=j;t-=tree[j];}}return int(i);}
 int draw(RNG& r)const{return sum?choose(r.under(sum)):-1;}
};
struct Prefix{std::vector<U>w,p;U sum=0;Prefix(const Enc&a):w(a.w){rebuild();}
 void rebuild(){sum=0;p.resize(w.size());for(size_t i=0;i<w.size();i++){sum+=w[i];p[i]=sum;}}
 void set(size_t i,U x){w[i]=x;rebuild();}
 int choose(U t)const{return t<sum?int(std::upper_bound(p.begin(),p.end(),t)-p.begin()):-1;}
 int draw(RNG&r)const{return sum?choose(r.under(sum)):-1;}
};
struct Alias{std::vector<U>w,cut;std::vector<size_t>other;U sum=0;Alias(const Enc&a):w(a.w){rebuild();}
 void rebuild(){sum=0;for(U x:w)sum+=x;size_t n=w.size();cut.assign(n,sum);other.resize(n);for(size_t i=0;i<n;i++)other[i]=i;if(!sum)return;
 std::vector<W> q(n);std::vector<size_t> lo,hi;lo.reserve(n);hi.reserve(n);
 for(size_t i=0;i<n;i++){q[i]=W(w[i])*n;(q[i]<sum?lo:hi).push_back(i);}
 while(!lo.empty()&&!hi.empty()){size_t l=lo.back(),h=hi.back();lo.pop_back();hi.pop_back();cut[l]=U(q[l]);other[l]=h;q[h]-=W(sum)-q[l];(q[h]<sum?lo:hi).push_back(h);}
 // For exact integer input any remaining q is precisely sum.
 for(size_t i:lo)assert(q[i]==sum);for(size_t i:hi)assert(q[i]==sum);
 }
 void set(size_t i,U x){w[i]=x;rebuild();}
 int choose(size_t c,U t)const{return sum&&c<w.size()&&t<sum?int(t<cut[c]?c:other[c]):-1;}
 int draw(RNG&r)const{if(!sum)return -1;size_t c=r.under(w.size());U t=r.under(sum);return choose(c,t);}
};
struct Linear{std::vector<U>w;U sum;Linear(const Enc&a):w(a.w),sum(a.sum){}
 void set(size_t i,U x){sum=sum-w[i]+x;w[i]=x;}
 int draw(RNG&r)const{return sum?scan(w,r.under(sum)):-1;}
};
// Replicate arithmetic shape only; float random fraction from upper 24 bits, NOT actual PCG stream.
struct FloatLinear{std::vector<float>w;FloatLinear(const Enc&a){for(auto u:a.w)w.push_back(float(u));}
 void set(size_t i,U x){w[i]=float(x);}
 int draw(RNG&r)const{float sum=0;for(float x:w)sum+=x;float t=float(r.next()>>40)*0x1p-24f*sum;for(size_t i=0;i<w.size();++i){t-=w[i];if(t<0)return int(i);}for(size_t i=w.size();i-->0;)if(w[i]>0)return int(i);return -1;}
};
U checks=0;
void req(bool ok){++checks;if(!ok)throw std::runtime_error("check failed");}
int main(int argc,char**argv){
 if(argc>1&&std::string(argv[1])=="--dyadic-cases"){
  RNG gen{0x5f13aa76};
  for(int r=0;r<4000;r++){
   int fam=r%8,n=1+gen.under(16);std::vector<float> v;std::cout<<r<<"\t";
   for(int j=0;j<n;j++){
    uint32_t b=0;
    if(fam==0){b=uint32_t(gen.under(0x7f800000ULL));}
    if(fam==1){uint32_t e=100+r%50;b=(e<<23)|uint32_t(gen.under(1u<<23));}
    if(fam==2){uint32_t e=120+gen.under(40);b=(e<<23)|uint32_t(gen.under(1u<<23));}
    if(fam==3){b=j%2?1u:0x7f7fffff;}
    if(fam==4){b=j%3?0u:0x80000000u;}
    if(fam==5){b=uint32_t(gen.next());}
    if(fam==6){b=uint32_t(gen.under(1u<<23));}
    if(fam==7){b=(j%2?uint32_t(170+gen.under(18)):uint32_t(100+gen.under(18)))<<23;b|=uint32_t(gen.under(1u<<23));}
    if(j)std::cout<<",";std::cout<<b;v.push_back(std::bit_cast<float>(b));
   }
   auto a=encode(v);if(!a){std::cout<<"\trefuse\n";continue;}
   std::cout<<"\t"<<a->e<<"\t"<<a->sum<<"\t";for(size_t j=0;j<a->w.size();j++){if(j)std::cout<<",";std::cout<<a->w[j];}std::cout<<"\n";
  }return 0;
 }
 if(argc>1&&std::string(argv[1])=="--amort"){
 using Clock=std::chrono::steady_clock;
 std::cout<<"n,draws,instances,algorithm,rep,ms,checksum\n";
 for(int n:{16,64,256,4096,65536})for(int draws:{1,4,16,64,256}){
  int instances=n>=65536?8:n>=4096?64:512;
  Enc a{{},0,0};std::vector<float> raw;RNG gen{U(n*17+draws+51)};for(int i=0;i<n;i++){U x=gen.under(1024);raw.push_back(float(x));a.w.push_back(x);a.sum+=x;}
  for(int rep=0;rep<5;rep++){
   auto baseline=[&](){auto t0=Clock::now();U digest=0;for(int k=0;k<instances;k++){RNG rng{U(71+rep+k)};for(int j=0;j<draws;j++){float sum=0;for(float x:raw)sum+=x;float t=float(rng.next()>>40)*0x1p-24f*sum;int r=-1;for(int m=0;m<n;m++){t-=raw[m];if(t<0){r=m;break;}}if(r<0)for(int m=n-1;m>=0;m--)if(raw[m]>0){r=m;break;}digest+=U(r+1);}}double ms=std::chrono::duration<double,std::milli>(Clock::now()-t0).count();std::cout<<n<<","<<draws<<","<<instances<<",float_scan_shape,"<<rep<<","<<ms<<","<<digest<<"\n";};
   auto run=[&]<class T>(const char* name){auto t0=Clock::now();U digest=0;for(int k=0;k<instances;k++){
   auto enc=encode(raw);if(!enc)throw std::runtime_error("encode");T s(*enc);RNG r{U(71+rep+k)};for(int j=0;j<draws;j++)digest+=U(s.draw(r)+1);}
   double ms=std::chrono::duration<double,std::milli>(Clock::now()-t0).count();std::cout<<n<<","<<draws<<","<<instances<<","<<name<<","<<rep<<","<<ms<<","<<digest<<"\n";};
   if(rep%2==0){baseline();run.template operator()<Linear>("exact_scan");run.template operator()<Prefix>("exact_prefix");run.template operator()<Fenwick>("exact_fenwick");run.template operator()<Alias>("exact_alias");}
   else{run.template operator()<Alias>("exact_alias");run.template operator()<Fenwick>("exact_fenwick");run.template operator()<Prefix>("exact_prefix");run.template operator()<Linear>("exact_scan");baseline();}
  }
 }return 0;
 }
 RNG rng{0x581e9f42};
 // Exhaustive tiny integer weights and every exact ticket / alias slot.
 for(int n=1;n<=6;n++){int combos=1;for(int i=0;i<n;i++)combos*=4;for(int c=0;c<combos;c++){
  int k=c;Enc a{{},0,0};for(int i=0;i<n;i++){U x=k%4;k/=4;a.w.push_back(x);a.sum+=x;}
  Fenwick f(a);Prefix p(a);Alias al(a);
  if(!a.sum){req(f.draw(rng)==-1&&p.draw(rng)==-1&&al.draw(rng)==-1);continue;}
  for(U t=0;t<a.sum;t++)req(f.choose(t)==scan(a.w,t)&&p.choose(t)==scan(a.w,t));
  std::vector<U> count(n);for(int i=0;i<n;i++)for(U t=0;t<a.sum;t++){int j=al.choose(i,t);req(j>=0&&j<n);count[j]++;}
  for(int i=0;i<n;i++)req(count[i]==U(n)*a.w[i]);
 }}
 std::cout<<"tiny_checks "<<checks<<"\n";
 // Wide exact ticket boundaries, update parity, seed reproducibility.
 U start=checks;
 for(int rep=0;rep<1000;rep++){
  int n=1+rng.under(97);Enc a{{},0,0};for(int i=0;i<n;i++){U x=rng.under(1ULL<<44);a.sum+=x;a.w.push_back(x);}
  Fenwick f(a);Prefix p(a);for(int step=0;step<30;step++){
   size_t i=rng.under(n);U x=rng.under(1ULL<<44);req(f.setUnits(i,x));p.set(i,x);a.w[i]=x;
   req(f.sum==p.sum);
   if(f.sum){U t=rng.under(f.sum);req(f.choose(t)==scan(a.w,t)&&p.choose(t)==scan(a.w,t));}
   U acc=0;for(int j=0;j<n;j++){if(a.w[j]){req(f.choose(acc)==j);req(f.choose(acc+a.w[j]-1)==j);}acc+=a.w[j];}
  }
  RNG r1{U(rep)},r2{U(rep)};for(int j=0;j<16;j++)req(f.draw(r1)==p.draw(r2));Alias al(a);RNG z1{U(rep)},z2{U(rep)};for(int j=0;j<16;j++)req(al.draw(z1)==al.draw(z2));
 }
 std::cout<<"update_boundary_checks "<<checks-start<<"\n";
 start=checks;
 auto small=encode({0,0.25f,0.5f,1.5f});req(small&&small->e==-2&&small->sum==9);
 auto neg=encode({-0.0f,1.f});req(bool(neg));req(!encode({-1.f,1.f}));req(!encode({std::numeric_limits<float>::infinity()}));req(!encode({std::numeric_limits<float>::quiet_NaN()}));req(!encode({}));req(!encode({std::numeric_limits<float>::denorm_min(),std::numeric_limits<float>::max()}));
 auto wide=encode({std::numeric_limits<float>::denorm_min(),2*std::numeric_limits<float>::denorm_min()});req(wide&&wide->sum==3&&wide->e==-149);
 auto big=encode({std::numeric_limits<float>::max(),std::numeric_limits<float>::max()});req(big&&big->sum==33554430);
 auto z=encode({0.f,0.f});req(z&&z->sum==0);Fenwick f(*small);auto before=f.tree;req(!f.setFloat(1,0.125f)&&f.tree==before);req(!f.setFloat(1,-1.f)&&f.tree==before);req(!f.setFloat(1,std::numeric_limits<float>::infinity())&&f.tree==before);req(!f.setUnits(1,UM)&&f.tree==before);req(!f.setUnits(99,1)&&f.tree==before);
 Enc lim{{UM-1,1},0,UM};Fenwick full(lim);req(full.choose(UM-1)==1&&full.choose(UM-2)==0);req(!full.setUnits(1,2));req(full.sum==UM);req(full.setUnits(0,0));req(full.setUnits(1,0));req(full.draw(rng)==-1);
 // exact integer bounded total at near UINT64_MAX and alias wide product.
 Alias al(lim);req(al.sum==UM&&al.choose(0,UM-1)==0&&al.choose(1,UM-2)==0);
 std::cout<<"guards "<<checks-start<<" total_checks "<<checks<<"\n";
 // Bench all operations incl construction and updates, deterministic workloads and checksum.
 using Clock=std::chrono::steady_clock;
 std::cout<<"n,draws,update_every,algorithm,rep,ms,checksum\n";
 for(int n:{16,64,256,4096,65536})for(int update:{0,1,16,256}){
   int draws=n>=65536?4096:n>=4096?8192:32768;
   // Cap full alias rebuild on large, frequent workloads but record same draw count all methods.
   if(n>=65536&&update==1)draws=256;if(n>=65536&&update==16)draws=1024;
   Enc a{{},0,0};RNG gen{U(n*17+update+1)};for(int i=0;i<n;i++){U x=gen.under(1024);a.w.push_back(x);a.sum+=x;}
   std::vector<std::pair<size_t,U>> ups;for(int j=0;j<draws;j++)ups.emplace_back(gen.under(n),gen.under(1024));
   for(int rep=0;rep<5;rep++){
    auto run=[&]<class T>(const char* name){auto t0=Clock::now();T s(a);RNG r{U(0x51ab+rep)};U digest=0;for(int j=0;j<draws;j++){if(update&&j%update==0){if constexpr(std::is_same_v<T,Fenwick>){if(!s.setFloat(ups[j].first,float(ups[j].second)))throw std::runtime_error("update");}else s.set(ups[j].first,ups[j].second);}digest+=U(s.draw(r)+1);}double ms=std::chrono::duration<double,std::milli>(Clock::now()-t0).count();std::cout<<n<<","<<draws<<","<<update<<","<<name<<","<<rep<<","<<ms<<","<<digest<<"\n";};
    // alternate order, never use shared mutable state.
    if(rep%2==0){run.template operator()<FloatLinear>("float_scan_shape");run.template operator()<Linear>("exact_scan");run.template operator()<Prefix>("exact_prefix");run.template operator()<Fenwick>("exact_fenwick");run.template operator()<Alias>("exact_alias");}
    else{run.template operator()<Alias>("exact_alias");run.template operator()<Fenwick>("exact_fenwick");run.template operator()<Prefix>("exact_prefix");run.template operator()<Linear>("exact_scan");run.template operator()<FloatLinear>("float_scan_shape");}
   }
 }
}