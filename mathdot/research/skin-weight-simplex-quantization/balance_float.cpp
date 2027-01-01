#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
using W=std::array<float,8>;using Q=std::array<int,8>;
constexpr int S=65535;
bool balance(const W&w,int n,Q&q){q={};if(n!=4&&n!=8)return false;double sum=0;for(int i=0;i<n;i++){if(!std::isfinite(w[i])||w[i]<0||w[i]>1)return false;sum+=double(w[i]);}if(!(sum>0)||std::abs(sum-1)>1e-5)return false;std::array<double,8> f{};std::array<int,8> idx{};int k=0,used=0;for(int i=0;i<n;i++)if(w[i]>0){double x=double(w[i])/sum*S;q[i]=int(std::floor(x));f[i]=x-q[i];used+=q[i];idx[k++]=i;}int left=S-used;if(left<0||left>k)return false;std::stable_sort(idx.begin(),idx.begin()+k,[&](int a,int b){return f[a]>f[b];});for(int i=0;i<left;i++)q[idx[i]]++;return true;}
uint32_t s=0xc78123ab;uint32_t rnd(){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
int main(){int pass=0,refused=0,fail=0,oracle_miss=0,identity=0;for(int n:{4,8})for(int k=0;k<20000;k++){W w{};double total=0;for(int i=0;i<n;i++){if(k%6==0)w[i]=i==0?1:std::numeric_limits<float>::denorm_min();else if(k%6==1)w[i]=i==0?1:0;else if(k%6==2)w[i]=float(rnd()%3);else w[i]=float(rnd()%1000000);total+=w[i];}if(total==0){w[0]=1;total=1;}for(int i=0;i<n;i++)w[i]=float(double(w[i])/total);Q q;if(!balance(w,n,q)){fail++;continue;}pass++;int sum=0;for(int i=0;i<n;i++){sum+=q[i];if(q[i]<0||q[i]>S||(w[i]==0&&q[i]!=0)||int(float(q[i])/S*S)!=q[i])fail++;}if(sum!=S)fail++;double wsum=0;for(int i=0;i<n;i++)wsum+=w[i];std::array<long double,8> x{};Q base{};int bs=0;for(int i=0;i<n;i++){x[i]=static_cast<long double>(w[i])*S/wsum;base[i]=int(std::floor(x[i]));bs+=base[i];}long double best=1e100,got=0;for(int i=0;i<n;i++)got+=(x[i]-q[i])*(x[i]-q[i]);for(int m=0;m<(1<<n);m++){if(__builtin_popcount(unsigned(m))!=S-bs)continue;bool ok=true;long double v=0;for(int i=0;i<n;i++){if((m&(1<<i))&&x[i]==base[i])ok=false;long double e=x[i]-base[i]-((m>>i)&1);v+=e*e;}if(ok)best=std::min(best,v);}if(got>best+1e-8L)oracle_miss++;if(k%6==1&&q[0]==65535)identity++;}
for(int k=0;k<6;k++){W bad{};if(k==0)bad[0]=std::numeric_limits<float>::quiet_NaN();if(k==1)bad[0]=std::numeric_limits<float>::infinity();if(k==2)bad[0]=-.1f;if(k==3)bad[0]=.9f;if(k==4){bad[0]=.6f;bad[1]=.6f;}if(k==5)bad[0]=2;Q q;if(!balance(bad,4,q))refused++;else fail++;}
std::cout<<"float cases="<<pass<<" failures="<<fail<<" oracle_miss="<<oracle_miss<<" invalid_refused="<<refused<<" single_bone_identity="<<identity<<"\n";return fail||oracle_miss?1:0;}

