#include <array>
#include <bit>
#include <cmath>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <algorithm>
#include <vector>
#include <map>
#include <string>
#include <limits>
using V=std::array<float,9>;
template<class T>using M=std::array<T,9>;
template<class T>M<T> convert(V a){M<T> b;for(int i=0;i<9;i++)b[i]=a[i];return b;}
template<class T>M<T> cof(M<T>a){return{a[4]*a[8]-a[5]*a[7],a[2]*a[7]-a[1]*a[8],a[1]*a[5]-a[2]*a[4],a[5]*a[6]-a[3]*a[8],a[0]*a[8]-a[2]*a[6],a[2]*a[3]-a[0]*a[5],a[3]*a[7]-a[4]*a[6],a[1]*a[6]-a[0]*a[7],a[0]*a[4]-a[1]*a[3]};}
V invalid(){V a;a.fill(NAN);return a;}
template<class T>V direct(V src){auto a=convert<T>(src),c=cof(a);T d=a[0]*c[0]+a[1]*c[3]+a[2]*c[6];if constexpr(std::is_same_v<T,float>){if(d==0)return src;}T s=T(1)/d;V b;for(int i=0;i<9;i++)b[i]=float(c[i]*s);return b;}
V pivot(V src,bool balance){
 double a[3][6]{};double row[3]={1,1,1},col[3]={1,1,1};
 if(balance){for(int i=0;i<3;i++){double m=0;for(int j=0;j<3;j++)m=std::max(m,std::abs(double(src[i*3+j])));if(m==0)return invalid();row[i]=std::ldexp(1.,-std::ilogb(m));}
 for(int j=0;j<3;j++){double m=0;for(int i=0;i<3;i++)m=std::max(m,std::abs(double(src[i*3+j])*row[i]));if(m==0)return invalid();col[j]=std::ldexp(1.,-std::ilogb(m));}}
 for(int i=0;i<3;i++)for(int j=0;j<3;j++){a[i][j]=double(src[i*3+j])*row[i]*col[j];a[i][j+3]=i==j;}
 for(int j=0;j<3;j++){int k=j;for(int i=j+1;i<3;i++)if(std::abs(a[i][j])>std::abs(a[k][j]))k=i;if(a[k][j]==0||!std::isfinite(a[k][j]))return invalid();for(int i=0;i<6;i++)std::swap(a[k][i],a[j][i]);double d=a[j][j];for(int i=0;i<6;i++)a[j][i]/=d;for(int i=0;i<3;i++)if(i!=j){double q=a[i][j];for(int l=0;l<6;l++)a[i][l]-=q*a[j][l];}}
 V b;for(int i=0;i<3;i++)for(int j=0;j<3;j++)b[i*3+j]=float(col[i]*a[i][j+3]*row[j]);return b;
}
double exact_det(V src){
 auto a=convert<double>(src);
 const int triples[6][3]={{0,4,8},{1,5,6},{2,3,7},{2,4,6},{1,3,8},{0,5,7}};
 double e[13]{};int n=0;
 auto add=[&](double t){double out[13],q=t;int k=0;for(int i=0;i<n;i++){double x=q+e[i],bv=x-q,av=x-bv,br=e[i]-bv,ar=q-av,y=ar+br;if(y!=0)out[k++]=y;q=x;}if(q!=0||k==0)out[k++]=q;n=k;for(int i=0;i<n;i++)e[i]=out[i];};
 for(int i=0;i<6;i++){auto t=triples[i];double p=a[t[0]]*a[t[1]],z=a[t[2]]*(i<3?1:-1);double x=p*z,y=std::fma(p,z,-x);add(y);add(x);}
 double d=0;for(int i=0;i<n;i++)d+=e[i];return d;
}
uint64_t exact_fallback=0;
V adaptive(V src){auto a=convert<double>(src);const int trip[6][3]={{0,4,8},{1,5,6},{2,3,7},{2,4,6},{1,3,8},{0,5,7}};double d=0,m=0;for(int i=0;i<6;i++){auto t=trip[i];double z=a[t[0]]*a[t[1]]*a[t[2]]*(i<3?1:-1);d+=z;m+=std::abs(z);}double err=16*std::numeric_limits<double>::epsilon()*m;/* require relative uncertainty <=2^-26, else exact determinant */if(!(std::abs(d)>err && err<=std::ldexp(std::abs(d)-err,-26))){exact_fallback++;d=exact_det(src);}if(d==0)return invalid();auto c=cof(a);V b;for(int i=0;i<9;i++)b[i]=float(c[i]/d);return b;}
V exact(V a){double d=exact_det(a);if(d==0)return invalid();auto c=cof(convert<double>(a));V b;for(int i=0;i<9;i++)b[i]=float(c[i]/d);return b;}
bool finite(V a){for(auto x:a)if(!std::isfinite(x))return false;return true;}
double residual(V a,V b){double m=0;for(int i=0;i<3;i++){double s=0;for(int j=0;j<3;j++){double x=0;for(int k=0;k<3;k++)x+=double(a[i*3+k])*b[k*3+j];s+=std::abs(x-(i==j));}m=std::max(m,s);}return m;}
struct Row{std::string fam;V a,b;int status;};
int main(){std::ifstream f("cases.txt");std::vector<Row> rows;Row r;auto dec=[&]{uint32_t u;f>>u;return std::bit_cast<float>(u);};while(f>>r.fam){for(auto&x:r.a)x=dec();f>>r.status;for(auto&x:r.b)x=dec();rows.push_back(r);}
 using F=V(*)(V);std::array<std::pair<const char*,F>,6> fs={{{"source_f32",direct<float>},{"adj_f64",direct<double>},{"pivot",[](V a){return pivot(a,false);}},{"equilibrated",[](V a){return pivot(a,true);}},{"exact_det",exact},{"adaptive",adaptive}}};
 for(auto[name,fn]:fs){std::map<std::string,std::array<double,10>> stat;for(auto&r:rows){auto&c=stat[r.fam];auto prev=exact_fallback;V b=fn(r.a);c[9]+=exact_fallback-prev;c[0]++;c[1]+=r.status==0;c[2]+=r.status==2;if(r.status!=1){c[3]+=finite(b);continue;}if(!finite(b)){c[4]++;continue;}double er=0,den=0;bool bitsdiff=false;for(int i=0;i<9;i++){er=std::max(er,std::abs(double(b[i])-r.b[i]));den=std::max(den,std::abs(double(r.b[i])));bitsdiff|=b[i]!=r.b[i];}er/=std::max(den,1e-300);c[5]+=er>1e-5;c[6]+=bitsdiff;c[7]=std::max(c[7],er);c[8]=std::max(c[8],residual(r.a,b));}for(auto[f,c]:stat){std::cout<<"stats "<<name<<" "<<f;for(auto x:c)std::cout<<" "<<x;std::cout<<"\n";}}
 std::vector<Row> regular;for(auto&r:rows)if(r.fam=="ordinary")regular.push_back(r);volatile double sink=0;for(int rep=0;rep<7;rep++)for(int j=0;j<6;j++){auto[name,fn]=fs[(rep+j)%6];auto t=std::chrono::steady_clock::now();double cs=0;for(int k=0;k<1000;k++)for(auto&r:regular){auto a=fn(r.a);cs+=a[0];}sink=sink+cs;std::cout<<"timing "<<name<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()<<"\n";}std::cout<<"sink "<<sink<<"\n";
}
