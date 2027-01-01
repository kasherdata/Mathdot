#include <array>
#include <bit>
#include <cmath>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#include <map>
#include <sstream>
#include <algorithm>
#include <limits>
using V=std::array<float,3>;
float legacy(V a,V b){
 float x=a[1]*b[2]-a[2]*b[1],y=a[2]*b[0]-a[0]*b[2],z=a[0]*b[1]-a[1]*b[0];
 return std::atan2(std::sqrt(x*x+y*y+z*z),a[0]*b[0]+a[1]*b[1]+a[2]*b[2]);
}
bool finite_direction(V a){return std::isfinite(a[0])&&std::isfinite(a[1])&&std::isfinite(a[2])&&(a[0]!=0||a[1]!=0||a[2]!=0);}
float wide(V a,V b){
 if(!finite_direction(a)||!finite_direction(b))return legacy(a,b);
 double x=double(a[1])*b[2]-double(a[2])*b[1],y=double(a[2])*b[0]-double(a[0])*b[2],z=double(a[0])*b[1]-double(a[1])*b[0];
 return float(std::atan2(std::sqrt(x*x+y*y+z*z),double(a[0])*b[0]+double(a[1])*b[1]+double(a[2])*b[2]));
}
float scaled(V a,V b){
 auto s=[](V v){float m=std::max({std::abs(v[0]),std::abs(v[1]),std::abs(v[2])});int e=std::ilogb(m);for(auto &x:v)x=std::scalbn(x,-e);return v;};
 if(!finite_direction(a)||!finite_direction(b))return legacy(a,b);
 return legacy(s(a),s(b));
}
float hypot_wide(V a,V b){
 if(!finite_direction(a)||!finite_direction(b))return legacy(a,b);
 double x=double(a[1])*b[2]-double(a[2])*b[1],y=double(a[2])*b[0]-double(a[0])*b[2],z=double(a[0])*b[1]-double(a[1])*b[0];
 return float(std::atan2(std::hypot(x,y,z),double(a[0])*b[0]+double(a[1])*b[1]+double(a[2])*b[2]));
}

bool safe_component(float v){uint32_t a=std::bit_cast<uint32_t>(v)&0x7fffffffu;return ((a-0x3b800000u)<=0x4e800000u-0x3b800000u)||(a==0);}
bool strict_ok(V a,V b){return safe_component(a[0])&safe_component(a[1])&safe_component(a[2])&safe_component(b[0])&safe_component(b[1])&safe_component(b[2]);}
float strict_gate(V a,V b){return strict_ok(a,b)?legacy(a,b):wide(a,b);}
bool safe_result(float s,float d){uint32_t u=std::bit_cast<uint32_t>(s),v=std::bit_cast<uint32_t>(d)&0x7fffffffu;return ((u-0x00800000u)<=0x7f7fffffu-0x00800000u)&(v<0x7f800000u);}
bool risk_ok(V a,V b){float x=a[1]*b[2]-a[2]*b[1],y=a[2]*b[0]-a[0]*b[2],z=a[0]*b[1]-a[1]*b[0];return safe_result(x*x+y*y+z*z,a[0]*b[0]+a[1]*b[1]+a[2]*b[2]);}
float risk_gate(V a,V b){
 float x=a[1]*b[2]-a[2]*b[1],y=a[2]*b[0]-a[0]*b[2],z=a[0]*b[1]-a[1]*b[0];
 float s=x*x+y*y+z*z,d=a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
 if(safe_result(s,d))return std::atan2(std::sqrt(s),d);
 return wide(a,b);
}
struct Row{std::string fam;V a,b;float ref;};
struct Stats{int n=0,invalid=0,wrong=0,nonbit=0;double max_abs=0;};
int main(){
 std::ifstream in("cases.csv");std::string line;std::vector<Row> rows;while(std::getline(in,line)){
 std::istringstream ss(line);Row r;std::getline(ss,r.fam,',');std::string s;auto dec=[&]{std::getline(ss,s,',');return std::bit_cast<float>(uint32_t(std::stoul(s)));};
 for(auto&x:r.a)x=dec();for(auto&x:r.b)x=dec();r.ref=dec();rows.push_back(r);}
 using F=float(*)(V,V);std::array<std::pair<const char*,F>,4> funcs={{{"legacy",legacy},{"wide",wide},{"strict_gate",strict_gate},{"risk_gate",risk_gate}}};
 for(auto [name,fn]:funcs){std::map<std::string,Stats> stats;for(auto r:rows){float v=fn(r.a,r.b);if(r.fam=="control"){std::cout<<"control "<<name<<" "<<std::bit_cast<uint32_t>(v)<<" "<<std::isfinite(v)<<" "<<std::isnan(v)<<"\n";continue;}auto&s=stats[r.fam];s.n++;if(!std::isfinite(v)){s.invalid++;continue;}double e=std::abs(double(v)-r.ref);s.max_abs=std::max(s.max_abs,e);s.wrong+=e>2e-6;s.nonbit+=v!=r.ref;}for(auto r:rows)if(r.fam=="cancellation-control")std::cout<<"cancellation "<<name<<" "<<fn(r.a,r.b)<<" "<<r.ref<<"\n";for(auto [fam,s]:stats)std::cout<<"stats "<<name<<" "<<fam<<" "<<s.n<<" "<<s.invalid<<" "<<s.wrong<<" "<<s.nonbit<<" "<<s.max_abs<<"\n";}
 std::map<std::string,std::array<int,4>> gates;for(auto&r:rows)if(r.fam!="control"){auto&v=gates[r.fam];v[0]++;v[1]+=strict_ok(r.a,r.b);v[2]+=risk_ok(r.a,r.b);v[3]+=risk_ok(r.a,r.b)&&std::bit_cast<uint32_t>(risk_gate(r.a,r.b))!=std::bit_cast<uint32_t>(legacy(r.a,r.b));}for(auto [fam,v]:gates)std::cout<<"gate "<<fam<<" "<<v[0]<<" "<<v[1]<<" "<<v[2]<<" "<<v[3]<<"\n";
 std::vector<Row> ordinary;for(auto&r:rows)if(r.fam=="ordinary"||r.fam=="unit")ordinary.push_back(r);
 volatile double sink=0;for(int rep=0;rep<7;rep++)for(int k=0;k<4;k++){auto [name,fn]=funcs[(k+rep)%4];double sum=0;auto t=std::chrono::steady_clock::now();for(int n=0;n<1000;n++)for(auto&r:ordinary)sum+=fn(r.a,r.b);auto ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();sink=sink+sum;std::cout<<"timing "<<name<<" "<<rep<<" "<<ms<<"\n";}std::cout<<"sink "<<sink<<"\n";
}
