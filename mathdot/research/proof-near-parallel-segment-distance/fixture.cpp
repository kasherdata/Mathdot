#include <cmath>
#include <algorithm>
#include <array>
#include <iostream>
#include <iomanip>
#include <map>
#include <string>
using V=std::array<double,3>;
V sub(V a,V b){return {a[0]-b[0],a[1]-b[1],a[2]-b[2]};}
V cross(V a,V b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
double cl(double x){return std::clamp(x,0.,1.);}
struct R{double s,t,local,f32,f64;};
R eval(V p0,V p1,V q0,V q1,int m){
V u=sub(p1,p0),v=sub(q1,q0),r=sub(p0,q0),n=cross(u,v);
double a=dot(u,u),b=dot(u,v),c=dot(v,v),d=dot(u,r),e=dot(v,r),det=dot(n,n),s=0,t=0;
auto obj=[&](double S,double T){ V z;for(int j=0;j<3;j++)z[j]=r[j]+S*u[j]-T*v[j];return dot(z,z);};
if(m==2&&a>0&&c>0&&det>0&&det<=1e-10*a*c){
double best=INFINITY;
auto tryc=[&](double S,double T){double z=obj(S,T);if(z<best){s=S;t=T;best=z;}};
tryc(0,cl(e/c));tryc(1,cl((b+e)/c));tryc(cl(-d/a),0);tryc(cl((b-d)/a),1);
double S=-dot(cross(r,v),n)/det,T=-dot(cross(r,u),n)/det;
if(S>=0&&S<=1&&T>=0&&T<=1)tryc(S,T);
}else if(a<=0&&c<=0){}else if(a<=0)t=cl(e/c);else if(c<=0)s=cl(-d/a);else{
if(det>1e-10*a*c||(m==1&&det>0))s=cl((b*e-c*d)/det);t=(b*s+e)/c;
if(t<0){t=0;s=cl(-d/a);}else if(t>1){t=1;s=cl((b-d)/a);}
}
V dif, dif32;
for(int j=0;j<3;j++){
dif[j]=((1-s)*p0[j]+s*p1[j])-((1-t)*q0[j]+t*q1[j]);
float S=s,T=t,P=(1-S)*float(p0[j])+S*float(p1[j]),Q=(1-T)*float(q0[j])+T*float(q1[j]);dif32[j]=float(P-Q);
}
return {s,t,std::sqrt(obj(s,t)),std::sqrt(dot(dif32,dif32)),std::sqrt(dot(dif,dif))};}
int main(){std::map<std::string,std::array<double,12>> stats;std::string k;V p0,p1,q0,q1;double sq;while(std::cin>>k){for(auto p:{&p0,&p1,&q0,&q1})for(auto&v:*p)std::cin>>v;std::cin>>sq;
auto&z=stats[k];for(int m=0;m<3;m++){R r=eval(p0,p1,q0,q1,m);double e=sq;z[m*4]=std::max(z[m*4],std::abs(r.local-e));z[m*4+1]=std::max(z[m*4+1],std::abs(r.f32-e));z[m*4+2]=std::max(z[m*4+2],std::abs(r.f64-e));z[m*4+3]+=(e==0&&r.local>1e-4);}}
std::cout<<std::setprecision(9);for(auto&[k,z]:stats){std::cout<<k;for(double v:z)std::cout<<" "<<v;std::cout<<"\n";} }
