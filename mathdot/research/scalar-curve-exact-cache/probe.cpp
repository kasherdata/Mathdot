#include <array>
#include <cmath>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <algorithm>
#include <vector>
#include <map>
#include <string>
struct P{float x,y,l,r;};struct Row{std::string fam;std::vector<P>p;std::vector<float>q;};
int idx(const std::vector<P>&p,float x){int l=0,h=p.size()-1;while(h-l>1){int m=(l+h)/2;if(p[m].x<x&&p[m+1].x<x)l=m;else if(p[m].x>x)h=m;else return m;}return x>p[h].x?h:l;}
float source(const std::vector<P>&p,float x){int i=idx(p,x);if(i==int(p.size())-1)return p[i].y;auto a=p[i],b=p[i+1];float t=x-a.x;if(i==0&&t<=0)return a.y;float d=b.x-a.x;if(std::abs(d)<1e-5f)return b.y;t/=d;d/=3.f;float c=a.y+d*a.r,e=b.y-d*b.l,s=1-t,s2=s*s,t2=t*t;return a.y*s2*s+c*s2*t*3+e*s*t2*3+b.y*t2*t;}
double ref(const std::vector<P>&p,float x){int i=idx(p,x);if(i==int(p.size())-1)return p[i].y;auto a=p[i],b=p[i+1];double t=double(x)-a.x;if(i==0&&t<=0)return a.y;double d=double(b.x)-a.x;if(d<1e-5)return b.y;t/=d;double c=a.y+d*a.r/3,e=b.y-d*b.l/3,s=1-t;return a.y*s*s*s+3*c*s*s*t+3*e*s*t*t+b.y*t*t*t;}
struct Seg{double a,iv,c0,c1,c2,c3;std::vector<float> samples;double bound;};
struct Cache{std::vector<Seg>s;std::array<int,64> bucket;std::vector<float>b100,b1000;bool ok=false;};
double poly(const Seg&s,double t){return ((s.c3*t+s.c2)*t+s.c1)*t+s.c0;}
Cache make(const Row&r,bool full=true){auto&p=r.p;Cache c;for(size_t i=1;i<p.size();i++)if(double(p[i].x)-p[i-1].x<=1e-5)return c;c.ok=true;
 for(size_t i=0;i+1<p.size();i++){auto a=p[i],b=p[i+1];double d=double(b.x)-a.x,u=a.y+d*a.r/3,v=b.y-d*b.l/3;Seg s{a.x,1/d,a.y,3*(u-a.y),3*(a.y-2*u+v),double(b.y)-a.y+3*(u-v),{},0};
 // exact real cubic curvature bound: max |p''| on t∈[0,1], use uniform subintervals.
 double M=std::max(std::abs(2*s.c2),std::abs(2*s.c2+6*s.c3));int n=std::max(1,int(std::ceil(std::sqrt(M/(8*.001)))));s.bound=M/(8.*n*n);if(full){s.samples.resize(n+1);for(int j=0;j<=n;j++)s.samples[j]=float(poly(s,double(j)/n));}c.s.push_back(std::move(s));}
 for(int i=0;i<64;i++){int l=idx(p,float(i)/64),h=idx(p,float(i+1)/64);c.bucket[i]=l==h?l:-1;}
 if(full)for(auto*v:{&c.b100,&c.b1000}){int n=(v==&c.b100)?100:1000;v->resize(n);for(int i=0;i<n;i++)(*v)[i]=i==0?p[0].y:i==n-1?p.back().y:source(p,float(i)/(n-1));}return c;
}
double cached(const Row&r,const Cache&c,float x,bool bucket,bool lut){auto&p=r.p;if(x<=p.front().x)return p.front().y;if(x>=p.back().x)return p.back().y;int i=bucket?c.bucket[std::min(63,int(x*64))]:-1;if(i<0)i=idx(p,x);auto&s=c.s[i];double t=(double(x)-s.a)*s.iv;if(!lut)return poly(s,t);auto&v=s.samples;double z=t*(v.size()-1);int j=std::clamp(int(z),0,int(v.size())-2);return v[j]+(double(v[j+1])-v[j])*(z-j);}
double baked(const std::vector<float>&v,float x){float z=x*(v.size()-1);if(z<=0)return v.front();if(z>=v.size()-1)return v.back();int j=int(z);return v[j]+(v[j+1]-v[j])*(z-j);}
int main(){std::ifstream f("cases.txt");std::vector<Row> rows;Row r;int n,m;while(f>>r.fam>>n>>m){r.p.resize(n);r.q.resize(m);for(auto&v:r.p)f>>v.x>>v.y>>v.l>>v.r;for(auto&x:r.q)f>>x;rows.push_back(r);}std::vector<Cache> cs;for(auto&r:rows)cs.push_back(make(r));std::map<std::string,std::array<double,9>> stats;for(size_t i=0;i<rows.size();i++){auto&r=rows[i];auto&c=cs[i];auto&s=stats[r.fam];s[0]++;if(!c.ok){s[1]++;continue;}s[2]+=r.q.size();for(auto&v:c.s){s[7]+=v.samples.size();s[8]=std::max(s[8],v.bound);}for(auto x:r.q){double e=ref(r.p,x);s[3]=std::max(s[3],std::abs(cached(r,c,x,true,false)-e));s[4]=std::max(s[4],std::abs(cached(r,c,x,true,true)-e));s[5]=std::max(s[5],std::abs(baked(c.b100,x)-e));s[6]=std::max(s[6],std::abs(baked(c.b1000,x)-e));}}for(auto[f,v]:stats){std::cout<<"stats "<<f;for(auto x:v)std::cout<<" "<<x;std::cout<<"\n";}
 volatile double sink=0;for(int rep=0;rep<7;rep++)for(int k=0;k<6;k++){int mode=(k+rep)%6;auto t=std::chrono::steady_clock::now();double sum=0;for(int j=0;j<100;j++)for(size_t i=0;i<rows.size();i++){auto&r=rows[i];auto&c=cs[i];if(!c.ok)continue;for(auto x:r.q)sum+= mode==0?source(r.p,x):mode==1?ref(r.p,x):mode==2?cached(r,c,x,false,false):mode==3?cached(r,c,x,true,false):mode==4?cached(r,c,x,true,true):baked(c.b100,x);}sink=sink+sum;std::cout<<"timing "<<mode<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()<<"\n";}std::cout<<"sink "<<sink<<"\n";

 for(int reuse:{1,4,16,128})for(int rep=0;rep<5;rep++)for(int k=0;k<2;k++){int mode=(k+rep)%2;auto t=std::chrono::steady_clock::now();double sum=0;for(int j=0;j<100;j++)for(size_t i=0;i<rows.size();i++){auto&r=rows[i];if(!cs[i].ok)continue;Cache c;if(mode)c=make(r,false);for(int q=0;q<reuse;q++)sum+=mode?cached(r,c,r.q[q],true,false):source(r.p,r.q[q]);}sink=sink+sum;std::cout<<"cold "<<reuse<<" "<<mode<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()<<"\n";}std::cout<<"cold_sink "<<sink<<"\n";
}
