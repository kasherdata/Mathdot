#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <random>
#include <chrono>
#include <vector>
using namespace std;
template<class T>struct V{T x,y,z;V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}V operator*(T s)const{return{x*s,y*s,z*s};}};
template<class T>T dot(V<T>a,V<T>b){return a.x*b.x+a.y*b.y+a.z*b.z;}
template<class T>V<T> cross(V<T>a,V<T>b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
template<class T>T len(V<T>a){return sqrt(dot(a,a));}
template<class T>V<T> unit(V<T>a){T l=len(a);return l>0?a*(1/l):V<T>{0,0,0};}
template<class T,class U>V<T> cast(V<U>a){return{T(a.x),T(a.y),T(a.z)};}
template<class T>struct Q{V<T>v;T w;bool ok;};
template<class T>Q<T> normalize(Q<T>q){T l=sqrt(dot(q.v,q.v)+q.w*q.w);if(!(l>0))return{{0,0,0},1,false};return{q.v*(1/l),q.w/l,q.ok};}
template<class T>V<T> apply(Q<T>q,V<T>v){return v+cross(q.v,cross(q.v,v)+v*q.w)*T(2);}
template<class T>Q<T> old(V<T>a,V<T>b){auto k=unit(cross(a,b));if(dot(k,k)==0)return{{0,0,0},1,true};T d=clamp(dot(a,b),T(-1),T(1)),h=acos(d)*T(.5);return{k*sin(h),cos(h),true};}
template<class T>Q<T> godotq(V<T>a,V<T>b){a=unit(a);b=unit(b);T d=dot(a,b);T cutoff=sizeof(T)==4?T(.99999975):T(.999999999999999);if(abs(d)>cutoff){if(d>=0)return{{0,0,0},1,true};V<T> seed=abs(a.x)<abs(a.y)?V<T>{1,0,0}:V<T>{0,1,0};return{unit(cross(a,seed)),0,true};}T s=sqrt((1+d)*2);return normalize(Q<T>{cross(a,b)*(1/s),s*.5,true});}
template<class T>Q<T> stable(V<T>a,V<T>b,V<T>up,bool allowanti,int mode){T na=len(a),nb=len(b);if(!(isfinite(na)&&isfinite(nb)&&abs(na-1)<.001&&abs(nb-1)<.001))return{{0,0,0},1,false};
 auto raw=cross(a,b);T klen=len(raw),d=dot(a,b)/(na*nb),s=klen/(na*nb);d=clamp(d,T(-1),T(1));if(klen==0){if(d>=0)return{{0,0,0},1,true};if(!allowanti)return{{0,0,0},1,false};auto axis=up-a*(dot(up,a)/dot(a,a));T ax=len(axis);if(!(isfinite(ax)&&ax>.001))return{{0,0,0},1,false};return{axis*(1/ax),0,true};}
 auto axis=raw*(1/klen);if(mode==0){T h=atan2(s,d)*T(.5);return normalize(Q<T>{axis*sin(h),cos(h),true});}
 if(mode==1)return normalize(Q<T>{raw*(1/(na*nb)),1+d,true});
 T h=hypot(s,d);s/=h;d/=h;T qw,qv;if(d>=0){qw=sqrt((1+d)*T(.5));qv=s/(2*qw);}else {qv=sqrt((1-d)*T(.5));qw=s/(2*qv);}return normalize(Q<T>{axis*qv,qw,true});
}
struct Input{V<float>a,b,up;int k;};
int main(){mt19937_64 gen(193781);uniform_real_distribution<double>U(-1,1);auto vec=[&](){return V<double>{U(gen),U(gen),U(gen)};};vector<Input>all;
for(int k=0;k<12;k++)for(int i=0;i<10000;i++){auto a=unit(vec());auto z=unit(cross(a,vec()));auto up=unit(cross(a,z));double th=k==0?(U(gen)+1)*1.57:k==1?1e-3:k==2?1e-5:k==3?1e-7:k==4?1e-9:k==5?0:k==6?3.141592653589793-1e-3:k==7?3.141592653589793-1e-5:k==8?3.141592653589793-1e-7:k==9?3.141592653589793-1e-9:3.141592653589793;auto aa=unit(cast<float>(a));auto bb=unit(cast<float>(a*cos(th)+z*sin(th)));if(k==5)bb=aa;if(k>=10)bb=aa*(-1.f);if(k==11&&i%2==0)aa=aa*1.01f;all.push_back({aa,bb,cast<float>(up),k});}
printf("type,n,eligible,refused,old_map_max,q_map_max,naive_map_max,atan_map_max,stable_map_max,old_up_max,q_up_max,naive_up_max,atan_up_max,stable_up_max,stable_orth_max\n");
for(int k=0;k<12;k++){int eligible=0,refused=0;double em[5]={},eu[5]={},ort=0;for(auto x:all)if(x.k==k){auto a=cast<double>(x.a),b=cast<double>(x.b),u=cast<double>(x.up);auto ref=stable(cast<long double>(a),cast<long double>(b),cast<long double>(u),true,0);auto S=stable(a,b,u,true,2);if(!S.ok){refused++;continue;}eligible++;auto O=old(x.a,x.b),G=godotq(x.a,x.b);auto N=stable(a,b,u,true,1),A=stable(a,b,u,true,0);auto ar=unit(a),br=unit(b),ur=unit(u-ar*dot(u,ar));auto upref=cast<double>(apply(ref,cast<long double>(ur)));array<V<double>,5> ma={cast<double>(apply(O,cast<float>(ar))),cast<double>(apply(G,cast<float>(ar))),apply(N,ar),apply(A,ar),apply(S,ar)},ua={cast<double>(apply(O,cast<float>(ur))),cast<double>(apply(G,cast<float>(ur))),apply(N,ur),apply(A,ur),apply(S,ur)};
for(int j=0;j<5;j++){em[j]=max(em[j],len(ma[j]-br));eu[j]=max(eu[j],len(ua[j]-upref));}ort=max(ort,max(abs(dot(ma[4],ua[4])),max(abs(len(ma[4])-1),abs(len(ua[4])-1))));}
printf("%d,10000,%d,%d,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g\n",k,eligible,refused,em[0],em[1],em[2],em[3],em[4],eu[0],eu[1],eu[2],eu[3],eu[4],ort);}
volatile double sink=0;for(int m=0;m<5;m++){auto start=chrono::steady_clock::now();for(int j=0;j<10;j++)for(auto x:all){if(x.k>=10)continue;V<double> a=cast<double>(x.a),b=cast<double>(x.b),u=cast<double>(x.up);V<double>o;if(m==0)o=cast<double>(apply(old(x.a,x.b),x.up));else if(m==1)o=cast<double>(apply(godotq(x.a,x.b),x.up));else o=apply(stable(a,b,u,true,m==2?1:m==3?0:2),u);sink+=o.x;}printf("mode%d %.4fms\n",m,chrono::duration<double,milli>(chrono::steady_clock::now()-start).count());}fprintf(stderr,"sink=%g\n",sink);}
