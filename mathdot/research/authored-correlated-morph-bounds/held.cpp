#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <limits>
#include <random>
#include <vector>
#include <chrono>
using namespace std;
struct Map{int control,sign;};
struct Mesh{int V,K,G,M;bool normalized;vector<int> group;vector<Map> map;vector<float> base,shape;};
struct Bounds{array<long double,3> lo{INFINITY,INFINITY,INFINITY},hi{-INFINITY,-INFINITY,-INFINITY};void add(int a,long double l,long double h){lo[a]=min(lo[a],l);hi[a]=max(hi[a],h);}};
long double delta(const Mesh&m,int i,int j){return (long double)m.shape[j*m.V*3+i]-(m.normalized?m.base[i]:0);}
long double padding(const Mesh&m,int i){long double S=fabsl(m.base[i])*(m.normalized?1+m.M:1);for(int j=0;j<m.M;j++)S+=fabsl(m.shape[j*m.V*3+i]);long double u=0x1p-24L,n=2*m.M+6;return S*n*u/(1-n*u)+32*(m.M+1)*numeric_limits<float>::min();}
bool validate(const Mesh&m,const vector<float>&w){if((int)w.size()!=m.M)return false;vector<float> q(m.K,-1);for(int j=0;j<m.M;j++){if(!isfinite(w[j]))return false;int k=m.map[j].control;float v=w[j]*m.map[j].sign;if(!(v>=0&&v<=1))return false;if(q[k]<0)q[k]=v;else if(q[k]!=v)return false;}vector<double>s(m.G);for(int k=0;k<m.K;k++){if(q[k]<0)return false;if(q[k]>0.0001f)s[m.group[k]]+=q[k];}for(auto v:s)if(v>1)return false;return true;}
Bounds support(const Mesh&m,bool pad,bool independent=false){Bounds b;vector<long double> coef(m.K),lo(m.G),hi(m.G);for(int i=0;i<m.V*3;i++){long double l=m.base[i],h=l;fill(coef.begin(),coef.end(),0);for(int j=0;j<m.M;j++){auto z=delta(m,i,j)*m.map[j].sign;if(independent){l+=min(0.L,z);h+=max(0.L,z);}else coef[m.map[j].control]+=z;}
 if(!independent){fill(lo.begin(),lo.end(),0);fill(hi.begin(),hi.end(),0);for(int k=0;k<m.K;k++){int g=m.group[k];lo[g]=min(lo[g],coef[k]);hi[g]=max(hi[g],coef[k]);}for(int g=0;g<m.G;g++){l+=lo[g];h+=hi[g];}}long double p=pad?padding(m,i):0;b.add(i%3,l-p,h+p);}return b;}
vector<vector<int>> corners(const Mesh&m){vector<vector<int>> c(1,vector<int>(m.K,0));for(int g=0;g<m.G;g++){auto old=c;for(int k=0;k<m.K;k++)if(m.group[k]==g)for(auto v:old){v[k]=1;c.push_back(v);}}return c;}
Bounds brute(const Mesh&m){Bounds b;auto c=corners(m);for(auto&q:c)for(int i=0;i<m.V*3;i++){long double p=m.base[i];for(int j=0;j<m.M;j++)p+=delta(m,i,j)*m.map[j].sign*q[m.map[j].control];b.add(i%3,p,p);}return b;}
Bounds raw_union(const Mesh&m){Bounds b;for(int i=0;i<m.V*3;i++){b.add(i%3,m.base[i],m.base[i]);for(int j=0;j<m.M;j++)b.add(i%3,m.shape[j*m.V*3+i],m.shape[j*m.V*3+i]);}return b;}
float shader(const Mesh&m,int i,const vector<float>&w){float sum=0,total=0;for(int j=0;j<m.M;j++)if(abs(w[j])>0.0001f){sum+=m.shape[j*m.V*3+i]*w[j];total+=w[j];}float v=m.base[i];if(m.normalized)v=(1-total)*v;return v+sum;}
bool inside(const Bounds&b,int axis,long double v){return v>=b.lo[axis]&&v<=b.hi[axis];}
Bounds encode(const Bounds&b){Bounds o;for(int i=0;i<3;i++){float lo=float(b.lo[i]);if(lo>b.lo[i])lo=nextafterf(lo,-INFINITY);float hi=float(b.hi[i]);if(hi<b.hi[i])hi=nextafterf(hi,INFINITY);float size=hi-lo;while(lo+size<hi)size=nextafterf(size,INFINITY);o.lo[i]=lo;o.hi[i]=lo+size;}return o;}
long double volume(const Bounds&b){long double v=1;for(int i=0;i<3;i++)v*=b.hi[i]-b.lo[i];return v;}
Mesh generate(int V,int profile,int seed){mt19937 g(seed);uniform_real_distribution<float>U(-1,1);auto r=[&](){return U(g);};Mesh m;m.V=V;m.K=profile==4?6:profile==7?12:8;m.G=profile==4?1:profile==7?6:4;m.normalized=profile==4||profile==5;m.M=m.K*(profile==0||profile==4?1:3);m.group.resize(m.K);for(int k=0;k<m.K;k++)m.group[k]=profile==4?0:k/2;
 for(int j=0;j<m.M;j++)m.map.push_back({j%m.K,profile==5&&(j/m.K)%2?-1:1});
 m.base.resize(V*3);m.shape.resize(m.M*V*3);for(int i=0;i<V*3;i++){float p=r()*.5f;if(profile==6)p+=10000;m.base[i]=p;vector<float>d(m.K);for(auto&z:d)z=r()*.3f;
 for(int j=0;j<m.M;j++){int k=j%m.K,l=j/m.K;float v=profile==1?((l==0?1:l==1?-.95f:-.05f)*d[k]+r()*.002f):profile==2?d[k]*(.8f+.2f*r()):profile==6?r()*.0001f:r()*.3f;m.shape[j*V*3+i]=m.normalized?p+v:v;}}return m;}
int main(){mt19937 g(88371);uniform_real_distribution<float>U(0,1);printf("profile,cases,corner_count,oracle_error,shader_samples,violations,encoded_fail,legacy_fail_cases,invalid_accepted,volume_ratio,greedy_ms,brute_ms\n");
volatile long double sink=0;for(int prof=0;prof<8;prof++){long double err=0,vr=0;long long checks=0,fail=0,encfail=0;int legacy=0,bad=0,cc=0;double tm=0,tb=0;
for(int c=0;c<20;c++){auto m=generate(prof==7?64:256,prof,12192+c*47+prof*907);cc=corners(m).size();auto b=support(m,false),p=support(m,true),q=brute(m),ind=support(m,true,true),raw=raw_union(m),e=encode(p);for(int a=0;a<3;a++){err=max(err,max(fabsl(b.lo[a]-q.lo[a]),fabsl(b.hi[a]-q.hi[a])));encfail+=e.lo[a]>p.lo[a]||e.hi[a]<p.hi[a];}vr+=volume(e)/volume(encode(ind));bool oldbad=false;
auto allcorners=corners(m);for(int s=0;s<250+cc;s++){vector<float> q(m.K);for(int gr=0;gr<m.G;gr++){float rem=1;for(int k=0;k<m.K;k++)if(m.group[k]==gr){float a=s%7==0?(s%14==0?0.0001f:nextafterf(0.0001f,INFINITY)):U(g)*rem;a=min(rem,a);while(double(a)>double(rem))a=nextafterf(a,0);q[k]=a;double after=double(rem)-a;rem=float(after);if(rem>after)rem=nextafterf(rem,0);}}
if(s<cc)for(int k=0;k<m.K;k++)q[k]=allcorners[s][k];vector<float>w(m.M);for(int j=0;j<m.M;j++)w[j]=q[m.map[j].control]*m.map[j].sign;if(!validate(m,w)){printf("unexpected validation refusal\n");return 3;}for(int i=0;i<m.V*3;i++){float f=shader(m,i,w);checks++;fail+=!inside(p,i%3,f);encfail+=!inside(e,i%3,f);oldbad|=!inside(raw,i%3,f);}
if(s==0){auto badw=w;badw[0]=NAN;bad+=validate(m,badw);badw=w;badw[0]=2;bad+=validate(m,badw);if(m.M>m.K){badw=w;badw[m.K]+=0.1f;bad+=validate(m,badw);}badw=w;for(int z=0;z<m.M;z++)badw[z]=m.group[m.map[z].control]==0?.75f*m.map[z].sign:0;bad+=validate(m,badw);badw=w;badw[0]=-.1f*m.map[0].sign;bad+=validate(m,badw);}}
legacy+=oldbad;
}
auto m=generate(prof==7?256:2048,prof,24599+prof);for(int k=0;k<4;k++){auto start=chrono::steady_clock::now();auto a=support(m,true);tm+=chrono::duration<double,milli>(chrono::steady_clock::now()-start).count();sink+=a.lo[0];start=chrono::steady_clock::now();auto b=brute(m);tb+=chrono::duration<double,milli>(chrono::steady_clock::now()-start).count();sink+=b.lo[0];}
printf("%d,20,%d,%.12Lg,%lld,%lld,%lld,%d,%d,%.9Lg,%.4f,%.4f\n",prof,cc,err,checks,fail,encfail,legacy,bad,vr/20,tm/4,tb/4);if(err>1e-10L||fail||encfail||bad)return 2;}fprintf(stderr,"sink=%Lg\n",sink);}
