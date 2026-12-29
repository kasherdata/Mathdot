// Standalone native C++ fixture, NOT linked Mathdot. C++17.
#include <array>
#include <algorithm>
#include <cmath>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <iomanip>
#include <random>
#include <vector>
#include <limits>
#include <type_traits>
template<class T> using V=std::array<T,3>;
template<class T> using M=std::array<V<T>,3>;
template<class T> V<T> add(V<T>a,V<T>b){return {a[0]+b[0],a[1]+b[1],a[2]+b[2]};}
template<class T> V<T> sub(V<T>a,V<T>b){return {a[0]-b[0],a[1]-b[1],a[2]-b[2]};}
template<class T> V<T> scale(V<T>a,T s){return {a[0]*s,a[1]*s,a[2]*s};}
template<class T> V<T> had(V<T>a,V<T>b){return {a[0]*b[0],a[1]*b[1],a[2]*b[2]};}
template<class T> T dot(V<T>a,V<T>b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
template<class T> T len(V<T>a){return std::sqrt(dot(a,a));}
template<class T> M<T> ident(){return {{{1,0,0},{0,1,0},{0,0,1}}};}
template<class T> M<T> transpose(M<T>a){M<T>r{};for(int i=0;i<3;i++)for(int j=0;j<3;j++)r[i][j]=a[j][i];return r;}
template<class T> V<T> mv(M<T>a,V<T>b){return {dot(a[0],b),dot(a[1],b),dot(a[2],b)};}
template<class T> M<T> mm(M<T>a,M<T>b){M<T>r{};b=transpose(b);for(int i=0;i<3;i++)for(int j=0;j<3;j++)r[i][j]=dot(a[i],b[j]);return r;}
template<class T> V<T> axis(int k){V<T>v{};v[k]=1;return v;}
template<class T> M<T> ortho(M<T>a){a=transpose(a);a[0]=scale(a[0],T(1)/len(a[0]));a[1]=sub(a[1],scale(a[0],dot(a[0],a[1])));a[1]=scale(a[1],T(1)/len(a[1]));a[2]=sub(sub(a[2],scale(a[0],dot(a[0],a[2]))),scale(a[1],dot(a[1],a[2])));a[2]=scale(a[2],T(1)/len(a[2]));return transpose(a);}
template<class T> M<T> spin(V<T>v,T angle){T n=len(v);if(n==0)return ident<T>();v=scale(v,T(1)/n);T x=v[0],y=v[1],z=v[2],c=std::cos(angle),s=std::sin(angle),t=1-c;return {{{c+x*x*t,x*y*t-z*s,x*z*t+y*s},{y*x*t+z*s,c+y*y*t,y*z*t-x*s},{z*x*t-y*s,z*y*t+x*s,c+z*z*t}}};}
template<class T> struct Input {M<T> axes;V<T>D,omega,bias;T dt;bool enabled=true,rigid=true,locked=false;};
template<class T> struct Output {bool applied=false,fast=false;M<T> rotation{},turned{};V<T> omega{};};
template<class T> bool approx(T a,T b){return a==b||std::abs(a-b)<std::max(T(1e-5),T(1e-5)*std::abs(a));}
template<class T> bool sameGate(const Input<T>&x){return x.enabled&&x.rigid&&!x.locked&&x.D[0]>0&&x.D[1]>0&&x.D[2]>0&&!(approx(x.D[0],x.D[1])&&approx(x.D[1],x.D[2]));}
template<class T> int unique(const Input<T>&x){if(!sameGate(x)||x.bias[0]!=0||x.bias[1]!=0||x.bias[2]!=0||!std::isfinite(x.dt))return -1;for(int i=0;i<3;i++)if(x.D[(i+1)%3]==x.D[(i+2)%3]&&x.D[i]!=x.D[(i+1)%3])return i;return -1;}
template<class T> Output<T> run(const Input<T>&x,bool hybrid){Output<T>out;if(!sameGate(x))return out;M<T>R=ortho(x.axes),RT=transpose(R);V<T>I={T(1)/x.D[0],T(1)/x.D[1],T(1)/x.D[2]},L=mv(R,had(mv(RT,x.omega),I)),m=had(mv(RT,add(x.omega,x.bias)),I);M<T>turned=R;
int k=hybrid?unique(x):-1;
if(k>=0){T a=x.D[(k+1)%3],b=x.D[k],p=m[(k+1)%3]*m[(k+1)%3]+m[(k+2)%3]*m[(k+2)%3],all=dot(m,m);if(std::abs(a-b)<=T(.001)*std::max(a,b)||!(all>0)||p<=T(1e-6)*all)k=-1;}
if(k>=0){T a=x.D[(k+1)%3],c=x.D[k];turned=mm(mm(spin(L,a*len(L)*x.dt),R),spin(axis<T>(k),(c-a)*m[k]*x.dt));out.fast=true;}
else {const int order[]={0,1,2,1,0};for(int i=0;i<5;i++){int j=order[i];M<T>s=spin(axis<T>(j),m[j]*x.D[j]*x.dt*(i==2?T(1):T(.5)));turned=mm(turned,s);m=mv(transpose(s),m);}}
turned=ortho(turned);out.applied=true;out.turned=turned;out.rotation=mm(turned,RT);out.omega=mv(turned,had(mv(transpose(turned),L),x.D));return out;}
template<class T> double angle(M<T>a,M<T>b){auto r=mm(transpose(a),b);double s=std::hypot(double(r[2][1]-r[1][2]),double(r[0][2]-r[2][0]),double(r[1][0]-r[0][1]))/2;double c=(double(r[0][0])+r[1][1]+r[2][2]-1)/2;return std::atan2(s,c);}
template<class T> double energy(M<T>R,V<T>w,V<T>D){auto b=mv(transpose(R),w);return double(b[0])*b[0]/D[0]/2+double(b[1])*b[1]/D[1]/2+double(b[2])*b[2]/D[2]/2;}
template<class T> V<T> momentum(M<T>R,V<T>w,V<T>D){return mv(R,had(mv(transpose(R),w),V<T>{T(1)/D[0],T(1)/D[1],T(1)/D[2]}));}
template<class T> M<double> castM(M<T>a){M<double>b{};for(int i=0;i<3;i++)for(int j=0;j<3;j++)b[i][j]=double(a[i][j]);return b;}
template<class T> V<double> castV(V<T>a){return {double(a[0]),double(a[1]),double(a[2])};}
M<double> madd(M<double>a,M<double>b,double h){for(int i=0;i<3;i++)for(int j=0;j<3;j++)a[i][j]+=h*b[i][j];return a;}
M<double> rhs(M<double>R,V<double>L,V<double>D){auto w=mv(R,had(mv(transpose(R),L),D));M<double>X={{{0,-w[2],w[1]},{w[2],0,-w[0]},{-w[1],w[0],0}}};return mm(X,R);}
M<double> reference(M<double>R,V<double>L,V<double>D,double dt){int n=std::max(16,int(std::ceil(std::abs(dt)*len(L)*std::max({D[0],D[1],D[2]})/.001)));double h=dt/n;for(int i=0;i<n;i++){auto a=rhs(R,L,D),b=rhs(madd(R,a,h/2),L,D),c=rhs(madd(R,b,h/2),L,D),d=rhs(madd(R,c,h),L,D);R=madd(madd(madd(madd(R,a,h/6),b,h/3),c,h/3),d,h/6);R=ortho(R);}return R;}
template<class T> void check(bool v,const char*msg){if(!v){std::cerr<<"FAIL "<<msg<<"\n";std::exit(2);}}
template<class T> void suite(const char*label){std::mt19937 gen(0x9a62);std::uniform_real_distribution<double>u(0,1);auto r=[&](){return u(gen);};
std::vector<Input<T>> accepted,mixed;
for(int family=0;family<7;family++){int n=0,refused=0;double oneS=0,oneF=0,longS=0,longF=0,eS=0,eF=0,Lerr=0;
for(int i=0;i<180;i++){int k=gen()%3;T a=T(.1+3*r()),b=T(.1+4*r());V<T>D={a,a,a};if(family==2)b=a*T(1+1e-4*r());if(family==3)b=a*T(5+25*r());D[k]=b;if(family==5)D[(k+1)%3]=a*T(1.0001);if(family==6)D={a,a,a};M<T>R=spin(V<T>{T(r()),T(r()),T(r())},T(6*r()));V<T>L={T(2*r()-1),T(2*r()-1),T(2*r()-1)};T dt=T(1.0/60);if(family==1){L=scale(L,T(20+30*r()));dt=T(.01+.02*r());}if(family==4)L=scale(mv(R,axis<T>(k)),T(1+10*r()));Input<T>x{R,D,mv(R,had(mv(transpose(R),L),D)),{},dt};auto s=run(x,false),f=run(x,true);mixed.push_back(x);
if(!f.fast){refused++;check<T>(s.applied==f.applied,"fallback applied");if(s.applied)check<T>(s.turned==f.turned&&s.omega==f.omega&&s.rotation==f.rotation,"fallback exact");continue;}
accepted.push_back(x);n++;auto R0=ortho(castM(ortho(x.axes)));auto d0=castV(x.D),omega0=castV(x.omega);auto L0=momentum(R0,omega0,d0);auto truth=reference(R0,L0,d0,double(dt));oneS=std::max(oneS,angle(castM(s.turned),truth));oneF=std::max(oneF,angle(castM(f.turned),truth));double e0=energy(ortho(x.axes),x.omega,x.D);auto xS=x,xF=x;
for(int j=0;j<120;j++){auto os=run(xS,false),of=run(xF,true);check<T>(of.applied,"unexpected source gate change");xS.axes=os.turned;xS.omega=os.omega;xF.axes=of.turned;xF.omega=of.omega;eS=std::max(eS,std::abs(energy(os.turned,os.omega,D)-e0)/std::max(e0,1e-30));eF=std::max(eF,std::abs(energy(of.turned,of.omega,D)-e0)/std::max(e0,1e-30));auto lm=momentum(of.turned,of.omega,D);Lerr=std::max(Lerr,double(len(sub(lm,L)))/std::max(double(len(L)),1e-30));}
auto longTruth=reference(R0,L0,d0,double(dt)*120);longS=std::max(longS,angle(castM(xS.axes),longTruth));longF=std::max(longF,angle(castM(xF.axes),longTruth));}
if(n){check<T>(oneF<=(std::is_same<T,float>::value?1e-5:1e-10),"one-step precision");check<T>(longF<=(std::is_same<T,float>::value?.02:1e-8),"long precision");check<T>(eF<=(std::is_same<T,float>::value?.001:1e-10),"energy residual");check<T>(longF<=longS+1e-7,"orientation family regression");check<T>(eF<=eS+1e-7,"energy family regression");}std::cout<<label<<",family,"<<family<<","<<n<<","<<refused<<","<<oneS<<","<<oneF<<","<<longS<<","<<longF<<","<<eS<<","<<eF<<","<<Lerr<<"\n";}
Input<T>control{ident<T>(),{1,1,2},{1,2,3},{},T(.1)};for(int flag=0;flag<5;flag++){auto x=control;if(flag==0)x.enabled=false;if(flag==1)x.rigid=false;if(flag==2)x.locked=true;if(flag==3)x.bias[0]=T(.01);if(flag==4)x.D={1,1,T(1.000001)};auto s=run(x,false),f=run(x,true);check<T>(!f.fast&&f.applied==s.applied&&(!s.applied||(s.turned==f.turned&&s.omega==f.omega)),"preserve flags");}
for(int mode=0;mode<2;mode++){auto&cases=mode?mixed:accepted;auto bench=[&](bool hybrid){volatile double sum=0;auto start=std::chrono::steady_clock::now();for(int j=0;j<30;j++)for(auto&x:cases){auto o=run(x,hybrid);if(o.applied)sum+=o.omega[0]+o.rotation[0][0];}auto end=std::chrono::steady_clock::now();return std::chrono::duration<double,std::micro>(end-start).count();};bench(false);bench(true);for(int trial=0;trial<7;trial++){double a,b;if(trial%2){b=bench(true);a=bench(false);}else{a=bench(false);b=bench(true);}std::cout<<label<<",timing,"<<mode<<","<<trial<<","<<cases.size()<<","<<a<<","<<b<<"\n";}}
}
int main(){std::cout<<std::setprecision(12);std::cout<<"type,family,id,accepted,refused,one_split,one_exact,long_split,long_exact,energy_split,energy_exact,momentum_exact\n";suite<double>("f64");suite<float>("f32");}
