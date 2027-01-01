#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <limits>
#include <algorithm>
#include <cfenv>
using V=std::array<float,3>;
using U=uint32_t;
float legacy(V a,V b){float x=a[1]*b[2]-a[2]*b[1],y=a[2]*b[0]-a[0]*b[2],z=a[0]*b[1]-a[1]*b[0];return std::atan2(std::sqrt(x*x+y*y+z*z),a[0]*b[0]+a[1]*b[1]+a[2]*b[2]);}
bool finite_direction(V a){return std::isfinite(a[0])&&std::isfinite(a[1])&&std::isfinite(a[2])&&(a[0]!=0||a[1]!=0||a[2]!=0);}
float wide(V a,V b){if(!finite_direction(a)||!finite_direction(b))return legacy(a,b);double x=double(a[1])*b[2]-double(a[2])*b[1],y=double(a[2])*b[0]-double(a[0])*b[2],z=double(a[0])*b[1]-double(a[1])*b[0];return float(std::atan2(std::sqrt(x*x+y*y+z*z),double(a[0])*b[0]+double(a[1])*b[1]+double(a[2])*b[2]));}
bool safe_component(float v){U a=std::bit_cast<U>(v)&0x7fffffffu;return ((a-0x3b800000u)<=0x4e800000u-0x3b800000u)||(a==0);}
bool strict_ok(V a,V b){return safe_component(a[0])&safe_component(a[1])&safe_component(a[2])&safe_component(b[0])&safe_component(b[1])&safe_component(b[2]);}
float strict_gate(V a,V b){return strict_ok(a,b)?legacy(a,b):wide(a,b);}
bool safe_result(float s,float d){U u=std::bit_cast<U>(s),v=std::bit_cast<U>(d)&0x7fffffffu;return ((u-0x00800000u)<=0x7f7fffffu-0x00800000u)&(v<0x7f800000u);}
bool risk_ok(V a,V b){float x=a[1]*b[2]-a[2]*b[1],y=a[2]*b[0]-a[0]*b[2],z=a[0]*b[1]-a[1]*b[0];return safe_result(x*x+y*y+z*z,a[0]*b[0]+a[1]*b[1]+a[2]*b[2]);}
float risk_gate(V a,V b){float x=a[1]*b[2]-a[2]*b[1],y=a[2]*b[0]-a[0]*b[2],z=a[0]*b[1]-a[1]*b[0];float s=x*x+y*y+z*z,d=a[0]*b[0]+a[1]*b[1]+a[2]*b[2];if(safe_result(s,d))return std::atan2(std::sqrt(s),d);return wide(a,b);}
struct Stats{uint64_t n=0,accepted=0,strict=0,legacy_nonfinite=0,legacy_bad=0,risk_bad=0,wide_bad=0,strict_bad=0,risk_nonfinite=0,strict_nonfinite=0,wide_nonfinite=0,accepted_bitdiff=0,strict_accepted_bitdiff=0,changed=0,unsupported=0,unsupported_bitdiff=0,unsupported_classdiff=0,unsupported_finite_bitdiff=0,both_nan_payload_diff=0,risk_worse=0;double maxerr=0,maxwide=0,maxstrict=0,maxaccepted=0,maxrelative=0;std::array<U,8> w{},wr{};};
void showrow(const std::array<U,8>&r){for(auto u:r)std::cout<<u<<",";}
int main(int argc,char**argv){
 std::ifstream in(argv[1],std::ios::binary);std::array<U,8> r;std::map<U,Stats> st;
 while(in.read((char*)r.data(),sizeof(r))){
  V a={std::bit_cast<float>(r[0]),std::bit_cast<float>(r[1]),std::bit_cast<float>(r[2])},b={std::bit_cast<float>(r[3]),std::bit_cast<float>(r[4]),std::bit_cast<float>(r[5])};
  auto &t=st[r[7]];t.n++;
  float l=legacy(a,b),w=wide(a,b),q=risk_gate(a,b),g=strict_gate(a,b);bool ok=risk_ok(a,b),sk=strict_ok(a,b);
  if(!finite_direction(a)||!finite_direction(b)){t.unsupported++;bool diff=std::bit_cast<U>(q)!=std::bit_cast<U>(l);t.unsupported_bitdiff+=diff;t.unsupported_classdiff+=(std::isnan(q)!=std::isnan(l)||std::isfinite(q)!=std::isfinite(l));t.unsupported_finite_bitdiff+=diff&&std::isfinite(q)&&std::isfinite(l);t.both_nan_payload_diff+=diff&&std::isnan(q)&&std::isnan(l);continue;}
  float ref=std::bit_cast<float>(r[6]);double el=std::abs(double(l)-ref),eq=std::abs(double(q)-ref),ew=std::abs(double(w)-ref),eg=std::abs(double(g)-ref);
  t.accepted+=ok;t.strict+=sk;t.accepted_bitdiff+=ok&&std::bit_cast<U>(q)!=std::bit_cast<U>(l);t.strict_accepted_bitdiff+=sk&&std::bit_cast<U>(g)!=std::bit_cast<U>(l);t.changed+=std::bit_cast<U>(q)!=std::bit_cast<U>(l);
  t.legacy_nonfinite+=!std::isfinite(l);t.legacy_bad+=el>2e-6;t.risk_nonfinite+=!std::isfinite(q);t.risk_bad+=eq>2e-6;t.wide_nonfinite+=!std::isfinite(w);t.wide_bad+=ew>2e-6;t.strict_nonfinite+=!std::isfinite(g);t.strict_bad+=eg>2e-6;t.risk_worse+=std::isfinite(l)&&std::isfinite(q)&&eq>el+1e-12;
  if(eq>t.maxerr){t.maxerr=eq;t.w=r;}
  t.maxwide=std::max(t.maxwide,ew);t.maxstrict=std::max(t.maxstrict,eg);
  if(ok)t.maxaccepted=std::max(t.maxaccepted,eq);
  if(ok&&ref>0&&ref<.001f&&eq/ref>t.maxrelative){t.maxrelative=eq/ref;t.wr=r;}
 }
 for(auto &[fam,t]:st){std::cout<<"fam="<<fam<<" n="<<t.n<<" accepted="<<t.accepted<<" strict="<<t.strict<<" legacy_nonfinite="<<t.legacy_nonfinite<<" legacy_bad="<<t.legacy_bad<<" risk_nonfinite="<<t.risk_nonfinite<<" risk_bad="<<t.risk_bad<<" strict_nonfinite="<<t.strict_nonfinite<<" strict_bad="<<t.strict_bad<<" wide_nonfinite="<<t.wide_nonfinite<<" wide_bad="<<t.wide_bad<<" accepted_bitdiff="<<t.accepted_bitdiff<<" strict_accepted_bitdiff="<<t.strict_accepted_bitdiff<<" changed="<<t.changed<<" risk_worse="<<t.risk_worse<<" maxerr="<<t.maxerr<<" maxwide="<<t.maxwide<<" maxstrict="<<t.maxstrict<<" maxaccepted="<<t.maxaccepted<<" maxrelative="<<t.maxrelative<<" unsupported="<<t.unsupported<<" unsupported_bitdiff="<<t.unsupported_bitdiff<<" unsupported_classdiff="<<t.unsupported_classdiff<<" unsupported_finite_bitdiff="<<t.unsupported_finite_bitdiff<<" nan_payload_diff="<<t.both_nan_payload_diff<<" witness=";showrow(t.w);std::cout<<" relative_witness=";showrow(t.wr);std::cout<<"\n";}
}
