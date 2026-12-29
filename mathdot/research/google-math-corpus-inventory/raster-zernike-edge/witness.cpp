// Isolated scalar raster Zernike study, no engine implementation.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <complex>
#include <cstdint>
#include <iostream>
#include <iomanip>
#include <limits>
#include <string>
#include <vector>
#include <random>
using namespace std;
constexpr int D=8; // suite for timings, high-order selected separately
struct Mode {int n,m;};
const vector<Mode> suite{{0,0},{1,1},{2,0},{2,2},{4,0},{4,2},{4,4},{8,0},{8,4},{8,8},{12,0},{12,6},{12,12}};
const vector<Mode> stress{{16,0},{16,8},{24,0},{24,4},{32,0},{32,8},{40,0},{40,4},{48,0},{48,12}};
struct Img{int N;vector<int> p;int at(int x,int y)const{return (x<0||y<0||x>=N||y>=N)?0:p[y*N+x];}};
Img generate(int N,string f,int seed){mt19937 r(seed);Img I{N,vector<int>(N*N)};for(int j=0;j<N;j++)for(int i=0;i<N;i++){double x=(2.*i+1-N)/N,y=(2.*j+1-N)/N;int a=0;
if(f=="rectangle")a=abs(x-.12)<.55&&abs(y+.07)<.76?255:0;
else if(f=="ellipse")a=(x-.12)*(x-.12)/.66/.66+(y+.08)*(y+.08)/.82/.82<1?255:0;
else if(f=="ring")a=x*x+y*y<.9*.9&&x*x+y*y>.4*.4?255:0;
else if(f=="cutout")a=(x*x+y*y<.8*.8&&!(x>.05&&y<.4))||((x+.7)*(x+.7)+(y-.65)*(y-.65)<.12*.12)?255:0;
else if(f=="checker")a=(i+j)%2?255:0;
else if(f=="noise")a=(r()%2)?255:0;
else if(f=="alpha")a=min(255,max(0,int(127+90*sin(6*x+2*y)+35*cos(13*y-3*x))));
else if(f=="single")a=i==N-2&&j==N-3?255:0;
else if(f=="full")a=255;
I.p[j*N+i]=a;}return I;}
template<class T> T pw(T x,int p){T y=1;while(p){if(p&1)y*=x;x*=x;p>>=1;}return y;}
template<class T>T coord(int i,int N){return T(7)*(T(2)*i-N)/(T(10)*N);}
long double binom(int n,int k){if(k<0||k>n)return 0;k=min(k,n-k);long double b=1;for(int i=1;i<=k;i++)b=b*(n-k+i)/i;return b;}
template<class T> vector<T> radial(Mode m){int k=(m.n-m.m)/2;vector<T> c(k+1);for(int s=0;s<=k;s++){int j=k-s;c[j]=T((s%2?-1:1)*binom(m.n-s,s)*binom(m.n-2*s,k-s));}return c;}
template<class T> vector<vector<complex<T>>> cart(Mode m){auto c=radial<T>(m);vector<vector<complex<T>>> v(m.n+1,vector<complex<T>>(m.n+1));for(int k=0;k<(int)c.size();k++)for(int j=0;j<=m.m;j++)for(int t=0;t<=k;t++){int px=m.m-j+2*(k-t),py=j+2*t;complex<T> phase[4]={{1,0},{0,-1},{-1,0},{0,1}};v[px][py]+=c[k]*T(binom(m.m,j)*binom(k,t))*phase[j%4];}return v;}
template<class T>vector<vector<T>> weights(int N,int d){vector<vector<T>> W(N,vector<T>(d+1));for(int i=0;i<N;i++)for(int k=0;k<=d;k++){T a=coord<T>(i,N),b=coord<T>(i+1,N);W[i][k]=(pw(b,k+1)-pw(a,k+1))/(k+1);}return W;}
template<class T>vector<complex<T>> fromM(const vector<Mode>& modes,const vector<vector<T>>& M){vector<complex<T>> out;for(auto m:modes){auto C=cart<T>(m);complex<T> z=0;for(int i=0;i<=m.n;i++)for(int j=0;j<=m.n-i;j++)z+=C[i][j]*M[i][j];out.push_back(z);}return out;}
template<class T>vector<complex<T>> direct(const Img&I,const vector<Mode>& modes){int d=modes.back().n,N=I.N;auto w=weights<T>(N,d);vector<vector<T>> M(d+1,vector<T>(d+1));for(int y=0;y<N;y++)for(int x=0;x<N;x++)if(I.at(x,y))for(int p=0;p<=d;p++)for(int q=0;q<=d-p;q++)M[p][q]+=T(I.at(x,y))/255*w[x][p]*w[y][q];return fromM(modes,M);}
template<class T>vector<complex<T>> runs(const Img&I,const vector<Mode>& modes){int d=modes.back().n,N=I.N;auto w=weights<T>(N,d);vector<vector<T>> pref(N+1,vector<T>(d+1));for(int i=0;i<=N;i++)for(int p=0;p<=d;p++)pref[i][p]=pw(coord<T>(i,N),p+1)/(p+1);
vector<vector<T>>M(d+1,vector<T>(d+1));
for(int y=0;y<N;y++){vector<T> row(d+1);for(int x=0;x<N;){int z=x+1,a=I.at(x,y);while(z<N&&I.at(z,y)==a)z++;if(a)for(int p=0;p<=d;p++)row[p]+=(pref[z][p]-pref[x][p])*T(a)/255;x=z;}for(int p=0;p<=d;p++)for(int q=0;q<=d-p;q++)M[p][q]+=row[p]*w[y][q];}return fromM(modes,M);}
struct Edge{int x0,y0,x1,y1,w;};
vector<Edge> edges(const Img&I){int N=I.N;vector<Edge>E;for(int y=0;y<=N;y++)for(int x=0;x<N;){int d=I.at(x,y)-I.at(x,y-1),z=x+1;while(z<N&&I.at(z,y)-I.at(z,y-1)==d)z++;if(d)E.push_back({x,y,z,y,d});x=z;}for(int x=0;x<=N;x++)for(int y=0;y<N;){int d=I.at(x-1,y)-I.at(x,y),z=y+1;while(z<N&&I.at(x-1,z)-I.at(x,z)==d)z++;if(d)E.push_back({x,y,x,z,d});y=z;}return E;}
template<class T>vector<pair<T,T>> gauss(int n){vector<pair<T,T>> q;for(int i=0;i<n;i++){T z=cos(acos(T(-1))*(T(i)+T(.75))/(T(n)+T(.5))),dp;for(int k=0;k<50;k++){T p0=1,p1=z;for(int j=2;j<=n;j++){T p=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p;}dp=n*(z*p1-p0)/(z*z-1);T nz=z-p1/dp;if(abs(nz-z)<numeric_limits<T>::epsilon()*8){z=nz;break;}z=nz;}q.push_back({(z+1)/2,1/((1-z*z)*dp*dp)});}return q;}
template<class T> vector<complex<T>> edgemom(const Img&I,const vector<Mode>&modes,size_t& count){auto E=edges(I);count=E.size();vector<complex<T>> out;for(auto m:modes){auto c=radial<T>(m);for(int k=0;k<(int)c.size();k++)c[k]/=(m.m+2*k+2);auto Q=gauss<T>((m.n+2)/2);complex<T> accum=0,comp=0;for(Edge e:E){T x=coord<T>(e.x0,I.N),y=coord<T>(e.y0,I.N),dx=coord<T>(e.x1,I.N)-x,dy=coord<T>(e.y1,I.N)-y;T cross=(x*dy-y*dx)*T(e.w)/255;if(cross==0)continue;for(auto[t,w]:Q){T X=x+t*dx,Y=y+t*dy,R=X*X+Y*Y,p=c.back();for(int k=(int)c.size()-2;k>=0;k--)p=p*R+c[k];complex<T> z=complex<T>(X,-Y),zp=1;for(int i=0;i<m.m;i++)zp*=z;auto term=zp*(p*w*cross),diff=term-comp,ans=accum+diff;comp=(ans-accum)-diff;accum=ans;}}out.push_back(accum);}return out;}
template<class T>double maxerr(const vector<complex<T>>&a,const vector<complex<long double>>&b){double v=0;for(size_t i=0;i<a.size();i++)v=max(v,double(abs(complex<long double>(a[i].real(),a[i].imag())-b[i])));return v;}
template<class T>vector<complex<T>> pixelCenter(const Img&I,const vector<Mode>&modes){vector<complex<T>>out;int N=I.N;T h=T(1.4)/N;for(auto m:modes){auto c=radial<T>(m);complex<T> sum=0;for(int y=0;y<N;y++)for(int x=0;x<N;x++)if(I.at(x,y)){T X=(coord<T>(x,N)+coord<T>(x+1,N))/2,Y=(coord<T>(y,N)+coord<T>(y+1,N))/2,R=X*X+Y*Y,p=c.back();for(int k=int(c.size())-2;k>=0;k--)p=p*R+c[k];complex<T> z(X,-Y),zp=1;for(int i=0;i<m.m;i++)zp*=z;sum+=zp*(p*T(I.at(x,y))/255*h*h);}out.push_back(sum);}return out;}
int main(){cout<<setprecision(17);vector<string> fs={"rectangle","ellipse","ring","cutout","checker","noise","alpha","single","full"};cout<<"family,N,trial,method,ms,segments,error_vs_long_double_run\n";for(auto f:fs)for(int N:{32,128,512})for(int t=0;t<5;t++){auto I=generate(N,f,991+t);auto ref=runs<long double>(I,suite);for(int k=0;k<3;k++){int mode=(k+t)%3;size_t E=0;auto start=chrono::steady_clock::now();auto a=mode==0?runs<double>(I,suite):mode==1?edgemom<double>(I,suite,E):direct<double>(I,suite);double ms=chrono::duration<double,milli>(chrono::steady_clock::now()-start).count();cout<<f<<","<<N<<","<<t<<","<<mode<<","<<ms<<","<<E<<","<<maxerr(a,ref)<<"\n";}auto P=pixelCenter<double>(I,suite);cout<<f<<","<<N<<","<<t<<",3,0,0,"<<maxerr(P,ref)<<"\n";}
cout<<"HIGH_ORDER\n";for(auto f:fs){auto I=generate(32,f,7);size_t E=0;auto a=runs<double>(I,stress);auto b=edgemom<double>(I,stress,E);auto c=runs<long double>(I,stress);auto d=edgemom<long double>(I,stress,E);for(size_t i=0;i<stress.size();i++)cout<<f<<","<<stress[i].n<<","<<stress[i].m<<","<<a[i].real()<<","<<a[i].imag()<<","<<b[i].real()<<","<<b[i].imag()<<","<<c[i].real()<<","<<c[i].imag()<<","<<d[i].real()<<","<<d[i].imag()<<"\n";cout<<"MASK,"<<f<<",";for(int v:I.p)cout<<v<<";";cout<<"\n";}
}
