#include <array>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <cmath>
#include <numeric>
#include <climits>
using V=std::array<int,3>;using Q=std::array<int,8>;using Pose=std::array<V,8>;
constexpr int D=1009,S=65535;
uint32_t state=0x5b6b1c23;uint32_t rnd(){state^=state<<13;state^=state>>17;state^=state<<5;return state;}int range(int a,int b){return a+int(rnd()%uint32_t(b-a+1));}
struct Score{int64_t sum=0,peak=0;};
int64_t point(const Q&w,const Q&q,const Pose&p,int n){int64_t v[3]{};for(int i=0;i<n;i++){int64_t e=int64_t(q[i])*D-int64_t(w[i])*S;for(int j=0;j<3;j++)v[j]+=e*p[i][j];}return v[0]*v[0]+v[1]*v[1]+v[2]*v[2];}
Score score(const Q&w,const Q&q,const std::vector<Pose>&p,int n){Score s;for(const auto&x:p){int64_t e=point(w,q,x,n);s.sum+=e;s.peak=std::max(s.peak,e);}return s;}
bool better(Score a,Score b){return a.peak<b.peak||(a.peak==b.peak&&a.sum<b.sum);}
Q native(const Q&w,int n){Q q{};for(int i=0;i<n;i++)q[i]=int(float(w[i])/D*S);return q;}
Q floor_codes(const Q&w,int n){Q q{};for(int i=0;i<n;i++)q[i]=w[i]*S/D;return q;}
Q largest(const Q&w,int n){Q q=floor_codes(w,n);std::array<int,8> ids{};std::iota(ids.begin(),ids.end(),0);std::stable_sort(ids.begin(),ids.begin()+n,[&](int a,int b){return (w[a]*S%D)>(w[b]*S%D);});int need=S-std::accumulate(q.begin(),q.end(),0);for(int k=0;k<need;k++)q[ids[k]]++;return q;}
Q pose_opt(const Q&w,int n,const std::vector<Pose>&poses,Q best,uint64_t&count){Q f=floor_codes(w,n);int need=S-std::accumulate(f.begin(),f.end(),0);Score b=score(w,best,poses,n);for(int mask=0;mask<(1<<n);mask++){if(__builtin_popcount(unsigned(mask))!=need)continue;Q q=f;bool ok=true;for(int i=0;i<n;i++)if(mask&(1<<i)){if(w[i]*S%D==0){ok=false;break;}q[i]++;}if(!ok)continue;count++;Score s=score(w,q,poses,n);if(better(s,b)){best=q;b=s;}}return best;}
void wide_rec(const Q&w,int n,const std::vector<Pose>&p,const Q&f,int i,int left,Q&q,Q&best,Score&b,uint64_t&count){if(i==n){if(left==0){count++;Score s=score(w,q,p,n);if(better(s,b)){best=q;b=s;}}return;}int minv=w[i]==0?0:std::max(0,f[i]-1),maxv=w[i]==0?0:std::min(S,f[i]+2);if(i==n-1){minv=std::max(minv,left);maxv=std::min(maxv,left);}for(int k=minv;k<=maxv;k++){q[i]=k;wide_rec(w,n,p,f,i+1,left-k,q,best,b,count);}}
Q gen_weights(int n,int family){Q w{};if(family==0){w[0]=D;return w;}std::array<int,9> cut{};cut[n]=D;for(int i=1;i<n;i++)cut[i]=range(0,D);std::sort(cut.begin(),cut.begin()+n+1);for(int i=0;i<n;i++)w[i]=cut[i+1]-cut[i];return w;}
Pose gen_pose(int n,int family,int index){Pose p{};V common{range(-9000,9000),range(-9000,9000),range(-9000,9000)};for(int i=0;i<n;i++)for(int k=0;k<3;k++){int v=family==1?common[k]:family==2?common[k]+range(-100,100):family==3?common[k]+range(-800,800):family==4?range(-1000,1000):family==5?common[k]+(i*100*(index%3-1))+range(-100,100):common[k]+range(-400,400);p[i][k]=4*v;}return p;} // coordinate units quarter-mm; division below four is exact for mixtures
void printq(Q q,int n){std::cout<<"[";for(int i=0;i<n;i++){if(i)std::cout<<",";std::cout<<q[i];}std::cout<<"]";}
int main(){std::cout.precision(17);std::cout<<"family,n,tests,selected,pointwise,train_native,train_lr,train_opt,train_guard,hull_lr,hull_guard,out_lr,out_guard,out_worse,wide_better,wide_count,bound_miss,code_fail,choices,deficit\n";for(int family=0;family<7;family++)for(int n:{4,8}){int tests=0,sel=0,pw=0,ow=0,wb=0,miss=0,cf=0;uint64_t count=0,wcount=0;long double sn=0,sl=0,so=0,sg=0,hl=0,hg=0,ol=0,og=0;int64_t deficit=0;
for(int k=0;k<200;k++){Q w=gen_weights(n,family),q0=native(w,n),ql=largest(w,n);std::vector<Pose> train,hull,out;for(int j=0;j<8;j++)train.push_back(gen_pose(n,family,j));for(int j=0;j<8;j++){int u=range(0,7),v=range(0,7),t=range(1,3);Pose p{};for(int i=0;i<n;i++)for(int h=0;h<3;h++)p[i][h]=((4-t)*train[u][i][h]+t*train[v][i][h])/4;hull.push_back(p);out.push_back(gen_pose(n,4,j));}
Q qo=pose_opt(w,n,train,ql,count);Score a=score(w,q0,train,n),b=score(w,ql,train,n),c=score(w,qo,train,n);bool use=c.peak<b.peak&&c.sum<=b.sum;Q qg=use?qo:ql;if(use){sel++;bool all=true;for(auto&p:train)if(point(w,qo,p,n)>point(w,ql,p,n))all=false;if(all)pw++;}
Score g=score(w,qg,train,n),h1=score(w,ql,hull,n),h2=score(w,qg,hull,n),o1=score(w,ql,out,n),o2=score(w,qg,out,n);if(h2.peak>g.peak)miss++;if(o2.sum>o1.sum)ow++;if(k<8){Q tmp{},best=qo;Score z=c;wide_rec(w,n,train,floor_codes(w,n),0,S,tmp,best,z,wcount);if(better(z,c))wb++;}
for(Q q:{ql,qo,qg}){if(std::accumulate(q.begin(),q.end(),0)!=S)cf++;for(int i=0;i<n;i++)if(q[i]<0||q[i]>S||(w[i]==0&&q[i]!=0))cf++;}
sn+=a.sum;sl+=b.sum;so+=c.sum;sg+=g.sum;hl+=h1.sum;hg+=h2.sum;ol+=o1.sum;og+=o2.sum;deficit+=S-std::accumulate(q0.begin(),q0.end(),0);tests++;}
std::cout<<family<<","<<n<<","<<tests<<","<<sel<<","<<pw<<","<<sn<<","<<sl<<","<<so<<","<<sg<<","<<hl<<","<<hg<<","<<ol<<","<<og<<","<<ow<<","<<wb<<","<<wcount<<","<<miss<<","<<cf<<","<<count<<","<<deficit<<"\n";}
int bad=0;for(int q=0;q<=S;q++)if(int(float(q)/S*S)!=q)bad++;std::cerr<<"Reencode float32 q/65535 bad="<<bad<<"\n";
}

