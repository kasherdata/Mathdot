#include <cstdio>
#include <cmath>
#include <random>
#include <vector>
#include <chrono>
#include <algorithm>
struct V{float x,y,z;V operator+(V a)const{return{x+a.x,y+a.y,z+a.z};}V operator-(V a)const{return{x-a.x,y-a.y,z-a.z};}V operator*(float f)const{return{x*f,y*f,z*f};}};
V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V unit(V a){return a*(1/sqrtf(dot(a,a)));}
struct Q{float bu,bv,du,dv,m,h,mu,mv;};
static const V A={1,.2,.1},B={.8f,1,-.3f};static const V n=unit(cross(A,B));
static const V u=cross(B,n)*(1/dot(A,cross(B,n))),v=cross(n,A)*(1/dot(A,cross(B,n)));
static const V d0=u*3+v*.5f,d1=v*.33f;
V direct(Q q){float x=q.bu+q.m*3*q.du+q.h*q.mu,y=q.bv+q.m*(.5f*q.du+.33f*q.dv)+q.h*q.mv;return unit(cross(A+n*x,B+n*y));}
V precomp(Q q){V g=u*(q.bu+q.h*q.mu)+v*(q.bv+q.h*q.mv)+(d0*q.du+d1*q.dv)*q.m;return unit(n-g);}
V baseline(Q q){V g=u*q.bu+v*q.bv+(d0*q.du+d1*q.dv)*q.m;return unit(n-g);}
int main(){
 std::mt19937 gen(9091);std::uniform_real_distribution<float> r(-1,1),m(0,1);std::vector<Q> a(1000000);
 for(auto &q:a)q={r(gen)*.4f,r(gen)*.4f,r(gen)*.5f,r(gen)*.4f,m(gen),r(gen)*.04f,r(gen)*4,r(gen)*4};
 double maxe=0;for(auto q:a){V x=direct(q),y=precomp(q);maxe=std::max(maxe,(double)atan2f(sqrtf(dot(cross(x,y),cross(x,y))),dot(x,y)));}
 volatile float sink=0;double total[3]={};
 for(int j=0;j<6;j++)for(int i=0;i<3;i++){int k=(i+j)%3;auto t=std::chrono::steady_clock::now();for(auto q:a){V z=k==0?direct(q):k==1?precomp(q):baseline(q);sink=sink+z.z;}total[k]+=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();}
 printf("1M paired precomputed chart angular max %.9g; direct %.4f ms precomputed %.4f ms no-product %.4f ms\n",maxe,total[0]/6,total[1]/6,total[2]/6);
}
