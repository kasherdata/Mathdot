#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <iomanip>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <vector>
using I=long long;const I INF=1LL<<55;
struct P{std::array<I,3> x;int g;};
I cost(const P&a,const P&b){I c=0;for(int i=0;i<3;i++){I d=a.x[i]-b.x[i];c+=d*d;}return c;}
struct Count{I costs=0,relax=0,constraints=0;};
struct Assign{I cost=0;std::vector<int> match;std::vector<I> u,v;};
Assign hungarian(const std::vector<P>& A,const std::vector<P>& B,Count& w){
 int n=A.size();if(n!=(int)B.size()||n==0)throw std::runtime_error("shape");
 std::vector<std::vector<I>> C(n,std::vector<I>(n));for(int i=0;i<n;i++)for(int j=0;j<n;j++){C[i][j]=cost(A[i],B[j]);w.costs++;}
 std::vector<I> u(n+1),v(n+1);std::vector<int> p(n+1),way(n+1);
 for(int i=1;i<=n;i++){p[0]=i;int j0=0;std::vector<I> minv(n+1,INF);std::vector<char> used(n+1);
  do{used[j0]=1;int i0=p[j0],j1=0;I delta=INF;
   for(int j=1;j<=n;j++)if(!used[j]){I cur=C[i0-1][j-1]-u[i0]-v[j];w.relax++;if(cur<minv[j]){minv[j]=cur;way[j]=j0;}if(minv[j]<delta){delta=minv[j];j1=j;}}
   for(int j=0;j<=n;j++)if(used[j]){u[p[j]]+=delta;v[j]-=delta;}else minv[j]-=delta;
   j0=j1;
  }while(p[j0]!=0);
  do{int j1=way[j0];p[j0]=p[j1];j0=j1;}while(j0);
 }
 Assign a;a.match.resize(n);a.u.assign(u.begin()+1,u.end());a.v.assign(v.begin()+1,v.end());
 for(int j=1;j<=n;j++)a.match[p[j]-1]=j-1;
 for(int i=0;i<n;i++)a.cost+=C[i][a.match[i]];
 return a;
}
struct Box{std::array<I,3> lo,hi;I maxDual;};
Box box(const std::vector<P>& X,const std::vector<int>& idx,const std::vector<I>& d){
 Box b{{INF,INF,INF},{-INF,-INF,-INF},-INF};for(int i:idx){for(int k=0;k<3;k++){b.lo[k]=std::min(b.lo[k],X[i].x[k]);b.hi[k]=std::max(b.hi[k],X[i].x[k]);}b.maxDual=std::max(b.maxDual,d[i]);}return b;
}
I lower(const Box&a,const Box&b){I d=0;for(int k=0;k<3;k++){I x=std::max({I(0),a.lo[k]-b.hi[k],b.lo[k]-a.hi[k]});d+=x*x;}return d-a.maxDual-b.maxDual;}
bool shifts(const std::vector<std::vector<I>>& c,std::vector<I>& shift,Count& w){
 int g=c.size();shift.assign(g,0);
 for(int iter=0;iter<g;iter++){bool changed=false;
  for(int i=0;i<g;i++)for(int j=0;j<g;j++)if(i!=j){w.constraints++;if(shift[i]>shift[j]+c[i][j]){shift[i]=shift[j]+c[i][j];changed=true;}}
  if(!changed)return true;
 }return false;
}
struct Candidate{Assign a;int mode;}; // 0 immediate dense, 1 box certificate, 2 exact cross certificate, 3 dense fallback after failed blocks
Candidate candidate(const std::vector<P>& A,const std::vector<P>& B,int g,Count& w){
 int n=A.size();std::vector<std::vector<int>> ai(g),bi(g);for(int i=0;i<n;i++){ai[A[i].g].push_back(i);bi[B[i].g].push_back(i);}
 for(int k=0;k<g;k++)if(ai[k].empty()||ai[k].size()!=bi[k].size())return{hungarian(A,B,w),0};
 Assign ans;ans.match.resize(n);ans.u.resize(n);ans.v.resize(n);
 for(int k=0;k<g;k++){std::vector<P>X,Y;for(int i:ai[k])X.push_back(A[i]);for(int i:bi[k])Y.push_back(B[i]);auto a=hungarian(X,Y,w);ans.cost+=a.cost;
  for(size_t i=0;i<X.size();i++){ans.match[ai[k][i]]=bi[k][a.match[i]];ans.u[ai[k][i]]=a.u[i];ans.v[bi[k][i]]=a.v[i];}}
 std::vector<Box> ab,bb;for(int k=0;k<g;k++){ab.push_back(box(A,ai[k],ans.u));bb.push_back(box(B,bi[k],ans.v));}
 std::vector<std::vector<I>> c(g,std::vector<I>(g));for(int i=0;i<g;i++)for(int j=0;j<g;j++)if(i!=j)c[i][j]=lower(ab[i],bb[j]);
 std::vector<I> s;int mode=1;
 if(!shifts(c,s,w)){
  mode=2;
  // Conservative bound failed. Refine exact cross-block minima. All costs explicit; no omitted inequalities.
  for(int i=0;i<g;i++)for(int j=0;j<g;j++)if(i!=j){I m=INF;for(int a:ai[i])for(int b:bi[j]){m=std::min(m,cost(A[a],B[b])-ans.u[a]-ans.v[b]);w.costs++;}c[i][j]=m;}
  if(!shifts(c,s,w))return{hungarian(A,B,w),3};
 }
 for(int i=0;i<n;i++){ans.u[i]+=s[A[i].g];ans.v[i]-=s[B[i].g];}
 return{ans,mode};
}
struct Normalized{std::vector<P>B;std::array<I,3>d;};
Normalized normalize(const std::vector<P>& A,const std::vector<P>& B){Normalized o{B,{}};I n=A.size();for(int k=0;k<3;k++){I s=0;for(auto x:A)s-=x.x[k];for(auto x:B)s+=x.x[k];o.d[k]=s/n;for(auto &x:o.B)x.x[k]-=o.d[k];}return o;}
void restore(Assign& z,const std::vector<P>& A,const Normalized& o){I d2=0;for(I x:o.d)d2+=x*x;z.cost=0;for(size_t i=0;i<A.size();i++){I row=0,col=d2;for(int k=0;k<3;k++){row-=2*o.d[k]*A[i].x[k];col+=2*o.d[k]*o.B[i].x[k];}z.u[i]+=row;z.v[i]+=col;}for(size_t i=0;i<A.size();i++)z.cost+=z.u[i]+z.v[i];}
Assign centered_dense(const std::vector<P>& A,const std::vector<P>& B,Count& w){auto o=normalize(A,B);auto z=hungarian(A,o.B,w);restore(z,A,o);return z;}
bool preflight(const std::vector<P>& A,const std::vector<P>& B,int g,Count& w){
 int n=A.size();std::vector<std::vector<int>> ai(g),bi(g);std::vector<I> zero(n,0);for(int i=0;i<n;i++){ai[A[i].g].push_back(i);bi[B[i].g].push_back(i);}
 for(int k=0;k<g;k++)if(ai[k].empty()||ai[k].size()!=bi[k].size())return false;
 std::vector<Box> ab,bb;for(int k=0;k<g;k++){ab.push_back(box(A,ai[k],zero));bb.push_back(box(B,bi[k],zero));}
 I maxWithin=0,minCross=INF;
 for(int i=0;i<g;i++)for(int j=0;j<g;j++){
  w.constraints++;
  if(i==j){I s=0;for(int k=0;k<3;k++){I d=std::max(std::abs(ab[i].lo[k]-bb[j].hi[k]),std::abs(ab[i].hi[k]-bb[j].lo[k]));s+=d*d;}maxWithin=std::max(maxWithin,s);}
  else minCross=std::min(minCross,lower(ab[i],bb[j]));
 }
 return minCross>maxWithin;
}
Candidate centered_candidate(const std::vector<P>& A,const std::vector<P>& B,int g,Count& w){auto o=normalize(A,B);auto z=preflight(A,o.B,g,w)?candidate(A,o.B,g,w):Candidate{hungarian(A,o.B,w),0};restore(z.a,A,o);return z;}
bool verify(const std::vector<P>& A,const std::vector<P>& B,const Assign& z){
 int n=A.size();std::vector<int> seen(n);I primal=0,dual=0;
 for(int i=0;i<n;i++){int j=z.match[i];if(j<0||j>=n||seen[j]++)return false;primal+=cost(A[i],B[j]);dual+=z.u[i]+z.v[i];
  for(int k=0;k<n;k++)if(z.u[i]+z.v[k]>cost(A[i],B[k]))return false;
 }return primal==dual&&primal==z.cost;
}
struct RNG{uint32_t x;uint32_t next(){x^=x<<13;x^=x>>17;x^=x<<5;return x;}I integer(int n){return I(next()%uint32_t(n));}};
std::pair<std::vector<P>,std::vector<P>> make(int seed,int n,int g,int fam){
 RNG r{uint32_t(seed)};std::vector<P>A,B;
 if(fam==6){int per=n/g;for(int i=0;i<n;i++){int k=i/per;I x=I(i)*4+r.integer(2),y=I(i)*4+(n/2)+r.integer(2);A.push_back({{x,0,0},k});B.push_back({{y,0,0},k});}for(int i=n-1;i>0;i--){int j=r.integer(i+1);std::swap(B[i],B[j]);}return{A,B};}
 int spacing=fam==0?400:fam==1?82:fam==2?18:fam==3?400:fam==4?400:fam==7?400:110,jitter=fam==0?30:fam==1?43:fam==2?80:30;
 for(int i=0;i<n;i++){int k=i%g;std::array<I,3> center{spacing*(k%4),spacing*(k/4),I(0)},x,y;
  for(int j=0;j<3;j++){x[j]=center[j]+r.integer(2*jitter+1)-jitter;y[j]=x[j]+r.integer(2*jitter+1)-jitter;}
  if(fam==5){y[0]+=k%2?75:-75;} if(fam==7){y[0]+=1000;y[1]-=1200;y[2]+=300;}
  int tag=fam==3?(k+1)%g:k;A.push_back({x,k});B.push_back({y,tag});}
 if(fam==4)B[0].g=1;
 for(int i=n-1;i>0;i--){int j=r.integer(i+1);std::swap(B[i],B[j]);}
 return{A,B};
}
I brute(const std::vector<P>& A,const std::vector<P>& B){std::vector<int> p(A.size());std::iota(p.begin(),p.end(),0);I best=INF;do{I s=0;for(size_t i=0;i<p.size();i++)s+=cost(A[i],B[p[i]]);best=std::min(best,s);}while(std::next_permutation(p.begin(),p.end()));return best;}
int main(){
 for(int i=1;i<=20;i++){auto [A,B]=make(i*197,8,2,i%8);Count w,z;auto a=centered_dense(A,B,w);auto b=centered_candidate(A,B,2,z);if(a.cost!=brute(A,B)||a.cost!=b.a.cost||!verify(A,B,a)||!verify(A,B,b.a))return 2;}
 std::cout<<std::setprecision(10)<<"{\"tiny_brute\":20,\"rows\":[";
 bool first=true;long long checks=0;
 for(int fam=0;fam<8;fam++)for(int n:{64,128,256}){
  std::array<int,4> modes{};Count dw{},cw{};double td=0,tc=0;I checksum=0;
  for(int seed=1;seed<=24;seed++){auto [A,B]=make((seed+101)*1823+fam*79,n,8,fam);Count d{},c{};Assign a;Candidate b;double ad=0,ac=0;
   auto measureD=[&](){auto t=std::chrono::steady_clock::now();a=centered_dense(A,B,d);ad=std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-t).count();};
   auto measureC=[&](){auto t=std::chrono::steady_clock::now();b=centered_candidate(A,B,8,c);ac=std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-t).count();};
   if(seed%2){measureD();measureC();}else{measureC();measureD();}
   if(a.cost!=b.a.cost||!verify(A,B,a)||!verify(A,B,b.a))return 3;
   checks++;modes[b.mode]++;checksum+=a.cost;td+=ad;tc+=ac;dw.costs+=d.costs;dw.relax+=d.relax;cw.costs+=c.costs;cw.relax+=c.relax;cw.constraints+=c.constraints;
  }
  if(!first){std::cout<<",";}first=false;std::cout<<"{\"family\":"<<fam<<",\"n\":"<<n<<",\"modes\":["<<modes[0]<<","<<modes[1]<<","<<modes[2]<<","<<modes[3]<<"],\"dense_costs\":"<<dw.costs<<",\"candidate_costs\":"<<cw.costs<<",\"dense_relax\":"<<dw.relax<<",\"candidate_relax\":"<<cw.relax<<",\"constraints\":"<<cw.constraints<<",\"dense_us\":"<<td<<",\"candidate_us\":"<<tc<<",\"checksum\":"<<checksum<<"}";
 }std::cout<<"],\"checks\":"<<checks<<"}\n";
}
