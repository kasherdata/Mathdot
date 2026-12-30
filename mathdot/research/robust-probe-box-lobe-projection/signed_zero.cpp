#include <array>
#include <cmath>
#include <algorithm>
#include <limits>
#include <cassert>
#include <iostream>
using V=std::array<float,3>;
float dot(V a,V b){float s=0;for(int i=0;i<3;i++)s+=a[i]*b[i];return s;}
bool finite(V a){for(float x:a)if(!std::isfinite(x))return false;return true;}
V baseline(V p,V e,V d,V o){float n=std::sqrt(dot(d,d));V w{},t{};for(int i=0;i<3;i++){w[i]=d[i]/n;t[i]=((w[i]>0?e[i]:-e[i])-p[i])/w[i];}float z=std::fmin(t[0],std::fmin(t[1],t[2]));V q{};for(int i=0;i<3;i++)q[i]=p[i]+w[i]*z-o[i];return q;}
V guarded(V p,V e,V d,V o){float M=std::max({std::abs(d[0]),std::abs(d[1]),std::abs(d[2])});V w{},q{};float t=std::numeric_limits<float>::infinity();int k=-1;for(int i=0;i<3;i++){w[i]=d[i]/M;if(w[i]==0)continue;float z=(e[i]-(w[i]>0?p[i]:-p[i]))/std::abs(w[i]);if(z<t){t=z;k=i;}}assert(k>=0&&std::isfinite(t));for(int i=0;i<3;i++)q[i]=(i==k?(w[i]>0?e[i]:-e[i]):p[i]+w[i]*t)-o[i];return q;}
int main(){int invalid=0,ok=0,n=0;V p{.25f,-.5f,.75f},e{2,3,4},o{.1f,.2f,.3f};for(int axis=0;axis<3;axis++)for(int si:{-1,1})for(int bits=0;bits<8;bits++){V d{};for(int i=0;i<3;i++)d[i]=(bits&(1<<i))?-0.0f:0.0f;d[axis]=float(si);V a=baseline(p,e,d,o),b=guarded(p,e,d,o);n++;invalid+=!finite(a);ok+=finite(b);float expected=si*e[axis]-o[axis];assert(b[axis]==expected);for(int j=0;j<3;j++)if(j!=axis)assert(b[j]==p[j]-o[j]);}
std::cout<<"cases "<<n<<" original_invalid "<<invalid<<" guarded_finite "<<ok<<"\n";assert(invalid==36&&ok==48);
}
