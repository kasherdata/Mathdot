#include <array>
#include <bit>
#include <cmath>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <string>
#include <algorithm>
using R=std::array<float,2>;
struct Row{std::string fam;float A,B,n;};
R legacy(Row r){float f=-r.B/(-1.f-r.A),d=f-r.n;return {-(f+r.n)/d,-2.f*r.n*f/d};}
R direct(Row r){double k=double(r.A)+1,f=double(r.B)/k,n=r.n;if(k==0)return{-1.f,-2*r.n};return {float(-(f+n)/(f-n)),float(-2*n*f/(f-n))};}
R hom(Row r){double k=double(r.A)+1,b=r.B,n=r.n,d=b-n*k;return {float(-(b+n*k)/d),float(-2*n*b/d)};}
R reciprocal(Row r){double ratio=double(r.n)*(double(r.A)+1)/r.B;return {float(-(1+ratio)/(1-ratio)),float(-2*double(r.n)/(1-ratio))};}
R narrow(Row r){auto v=legacy(r);if(std::isfinite(v[0])&&std::isfinite(v[1]))return v;
 // optimistic scalar lower bound; full actual canonical matrix guard on fallback not benchmarked.
 if(!(std::isfinite(r.A)&&std::isfinite(r.B)&&std::isfinite(r.n)&&r.A<=-1.f&&r.A>=-33554432.f&&r.B<0.f&&r.n>0.f&&double(r.B)-double(r.n)*(double(r.A)+1)<0))return v;
 auto a=hom(r);if(std::isfinite(a[0])&&std::isfinite(a[1]))return a;return v;
}
int main(){std::ifstream f("timing.txt");std::vector<Row> rows;Row r;uint32_t a,b,n;while(f>>r.fam>>a>>b>>n){r.A=std::bit_cast<float>(a);r.B=std::bit_cast<float>(b);r.n=std::bit_cast<float>(n);rows.push_back(r);}
 using F=R(*)(Row);std::array<std::pair<const char*,F>,5> fs={{{"legacy",legacy},{"narrow",narrow},{"homogeneous",hom},{"direct",direct},{"reciprocal",reciprocal}}};volatile double sink=0;
 for(int rep=0;rep<7;rep++)for(int j=0;j<5;j++){auto[name,fn]=fs[(rep+j)%5];auto start=std::chrono::steady_clock::now();double cs=0;for(int k=0;k<5000;k++)for(auto r:rows){auto v=fn(r);cs+=v[0]+v[1];}sink=sink+cs;std::cout<<name<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()<<"\n";}std::cout<<"sink "<<sink<<"\n";
}
