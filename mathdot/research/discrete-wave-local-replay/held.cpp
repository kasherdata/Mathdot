#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <random>
#include <vector>
using namespace std;using C=chrono::steady_clock;
struct P{int x,y,w;float d;};using F=vector<float>;using H=vector<F>;using I=pair<int,int>;
float op(float u,float p,float l,float r,float d,float t){return 1.99f*u-.99f*p+.2f*((l+r+d+t)-4.f*u);}
void dense(F&p,F&c,int N){for(int y=1;y<N-1;y++)for(int x=1;x<N-1;x++){int i=y*N+x;p[i]=op(c[i],p[i],c[i-1],c[i+1],c[i+N],c[i-N]);}swap(p,c);}
void edit(F&c,int N,const vector<P>&ps){for(auto p:ps)for(int y=p.y;y<=min(N-2,p.y+p.w);y++)for(int x=p.x;x<=min(N-2,p.x+p.w);x++)c[y*N+x]+=p.d;}
H cache(int N,int T){mt19937 g(N+T);uniform_real_distribution<float>u(-.1,.1);H h(2,F(N*N));for(auto &v:h)for(int y=1;y<N-1;y++)for(int x=1;x<N-1;x++)v[y*N+x]=u(g);auto p=h[0],c=h[1];for(int k=1;k<=T;k++){dense(p,c,N);h.push_back(c);}return h;}
F full(int N,int T,const H&h,const vector<P>&ps,H*trace=nullptr){auto p=h[0],c=h[1];edit(c,N,ps);if(trace)trace->push_back(c);for(int k=1;k<=T;k++){dense(p,c,N);if(trace)trace->push_back(c);}return c;}
F partial(int N,int T,const H&h,const vector<P>&ps,bool diamond,long long*count=nullptr,H*trace=nullptr){
 F a(N*N),b(N*N);vector<int>sa(N*N,-2),sb(N*N,-2);
 for(auto p:ps)for(int y=p.y;y<=min(N-2,p.y+p.w);y++)for(int x=p.x;x<=min(N-2,p.x+p.w);x++){int i=y*N+x;if(sb[i]!=0){b[i]=h[1][i];sb[i]=0;}b[i]+=p.d;}
 auto materialize=[&](int k){auto v=h[k+1];for(int i=0;i<N*N;i++)if(sb[i]==k)v[i]=b[i];return v;};
 if(trace)trace->push_back(materialize(0));long long total=0;vector<I> row;
 for(int k=1;k<=T;k++){const auto &bc=h[k],&bp=h[k-1];auto get=[&](int i){return sb[i]==k-1?b[i]:bc[i];};
 for(int y=1;y<N-1;y++){row.clear();for(auto p:ps){int dy=max({p.y-y,y-min(N-2,p.y+p.w),0});if(dy>k)continue;int dx=diamond?k-dy:k;row.push_back({max(1,p.x-dx),min(N-2,p.x+p.w+dx)});}sort(row.begin(),row.end());int m=0;for(auto v:row){if(m&&v.first<=row[m-1].second+1)row[m-1].second=max(row[m-1].second,v.second);else row[m++]=v;}row.resize(m);
 for(auto v:row){total+=v.second-v.first+1;for(int x=v.first;x<=v.second;x++){int i=y*N+x;float pre=k>=2&&sa[i]==k-2?a[i]:bp[i];a[i]=op(get(i),pre,get(i-1),get(i+1),get(i+N),get(i-N));sa[i]=k;}}}
 swap(a,b);swap(sa,sb);if(trace)trace->push_back(materialize(k));}
 if(count)*count=total;return materialize(T);
}
int main(){volatile float sink=0;printf("N,T,seed,profile,n,eligible,fullcells,boxcells,diacells,diffs,maxerr,cacheMiB,cachems,fullms,boxms,diams\n");
 for(int N:{128,256,512})for(int T:{8,32}){auto st=C::now();auto h=cache(N,T);double ctime=chrono::duration<double,milli>(C::now()-st).count();for(int seed:{1729,2261}){mt19937 g(seed+N+T);
 for(int j=0;j<6;j++){vector<P> ps;int n=j==0?1:j==1?4:j==2?16:j==3?64:j==4?4:1;for(int i=0;i<n;i++){int x=2+g()%(N-5),y=2+g()%(N-5),w=j==5?N/4:j==0?0:2;if(j==4){x=2+i%2;y=2+i/2;}if(j==5)x=y=N/3;ps.push_back({x,y,w,i%2?-.3f:.3f});}H ref,a,b;long long cb=0,cd=0,err=0;float mx=0;full(N,T,h,ps,&ref);partial(N,T,h,ps,false,&cb,&a);partial(N,T,h,ps,true,&cd,&b);for(int k=0;k<=T;k++)for(int i=0;i<N*N;i++)for(float v:{a[k][i],b[k][i]}){float z=ref[k][i];if(memcmp(&v,&z,4)){err++;mx=max(mx,abs(v-z));}}
 long long est=0;for(auto p:ps)for(int k=1;k<=T;k++)est+=(long long)(p.w+1+2*k)*(p.w+1+2*k);bool eligible=N>=256&&n<=4&&est*40<=(long long)T*(N-2)*(N-2);vector<double> ts[3];int reps=9;for(int r=0;r<reps;r++){array<int,3> order=r%2?array<int,3>{2,1,0}:array<int,3>{0,1,2};for(int k:order){auto t=C::now();auto o=k==0?full(N,T,h,ps):partial(N,T,h,ps,k==2);ts[k].push_back(chrono::duration<double,milli>(C::now()-t).count());sink+=o[(r*129)%o.size()];}}
 for(auto &v:ts)sort(v.begin(),v.end());printf("%d,%d,%d,%d,%d,%d,%lld,%lld,%lld,%lld,%.9g,%.3f,%.3f,%.5f,%.5f,%.5f\n",N,T,seed,j,n,eligible,(long long)T*(N-2)*(N-2),cb,cd,err,mx,double(T+2)*N*N*4/1048576,ctime,ts[0][reps/2],ts[1][reps/2],ts[2][reps/2]);if(err)return 2;}}}
 fprintf(stderr,"sink=%g\n",sink);}
