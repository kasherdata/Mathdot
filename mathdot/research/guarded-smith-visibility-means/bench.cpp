#include <cmath>
#include <algorithm>
#include <vector>
#include <iostream>
#include <chrono>
#include <cstdint>
struct S{float l,v,a;};
float chord(float l,float v,float a){ return (1-a)*2*l*v+a*(l+v); }
float rmsmin(float l,float v,float a){float p=l*v,x=l+v,a2=a*a;return std::min((1-a)*2*p+a*x,x*std::sqrt(a2+(1-a2)*p));}
float newton(float l,float v,float a){float p=l*v,x=l+v,a2=a*a,k=a*(1-a),b=(1-a)*(1-a),d=a2+k*x+b*p;return ((1-a)*2*p+a*x)-k*p*(a*(2-x)+(1-a)*(x-2*p))/d;}
float exact2(float l,float v,float a){float a2=a*a,b=1-a2;return l*std::sqrt(a2+b*v*v)+v*std::sqrt(a2+b*l*l);}
float both(float l,float v,float a){return std::min(rmsmin(l,v,a),newton(l,v,a));}
template<float(*F)(float,float,float)> double bench(const std::vector<S>&x){volatile double sink=0;auto t=std::chrono::steady_clock::now();for(int j=0;j<15;j++){double s=0;for(auto q:x)s+=.5f/F(q.l,q.v,q.a);sink=sink+s;}auto e=std::chrono::steady_clock::now();if(!std::isfinite(sink))std::cerr<<"invalid";return std::chrono::duration<double,std::nano>(e-t).count()/(x.size()*15);}
int main(){std::vector<S>x;uint32_t z=4781;auto rand=[&](){z=1664525*z+1013904223;return (float)(z>>8)/(1u<<24);};for(int i=0;i<500000;i++){float l=.0001f+.9999f*rand(),v=.0001f+.9999f*rand(),r=.001f+.999f*rand();x.push_back({l,v,r*r});}for(int j=0;j<7;j++){double a,b,c,d,e;if(j%2){e=bench<both>(x);d=bench<exact2>(x);c=bench<newton>(x);b=bench<rmsmin>(x);a=bench<chord>(x);}else{a=bench<chord>(x);b=bench<rmsmin>(x);c=bench<newton>(x);d=bench<exact2>(x);e=bench<both>(x);}std::cout<<a<<" "<<b<<" "<<c<<" "<<d<<" "<<e<<"\n";}}

