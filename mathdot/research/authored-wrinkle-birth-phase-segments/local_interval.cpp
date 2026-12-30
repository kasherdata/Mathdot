#include <bits/stdc++.h>
using namespace std;constexpr double PI=3.14159265358979323846,R=.077,BODY=.067;
struct I{double l,u;};struct Box{I s,v,t;int depth;};using Grid=array<array<double,48>,65>;
double dn(double x){return nextafter(x,-INFINITY);} double up(double x){return nextafter(x,INFINITY);}I P(double x){return{x,x};}
I add(I a,I b){return{dn(a.l+b.l),up(a.u+b.u)};}I sub(I a,I b){return{dn(a.l-b.u),up(a.u-b.l)};}
I mul(I a,I b){double z[4]={a.l*b.l,a.l*b.u,a.u*b.l,a.u*b.u};return{dn(*min_element(z,z+4)),up(*max_element(z,z+4))};}
I divi(I a,I b){assert(b.l>0);return mul(a,{dn(1/b.u),up(1/b.l)});}
I sq(I a){if(a.l<=0&&a.u>=0)return{0,up(max(a.l*a.l,a.u*a.u))};return{dn(min(a.l*a.l,a.u*a.u)),up(max(a.l*a.l,a.u*a.u))};}
I clip01(I a){return{clamp(a.l,0.,1.),clamp(a.u,0.,1.)};}
I join(I a,I b){return{min(a.l,b.l),max(a.u,b.u)};}
I trigpoint(double x,bool sinp){
 // Rigorous Taylor remainder for |x|<=8; degree49 (sine), degree48(cosine), omitted remainder <2^-48.
 assert(abs(x)<=8.);I z=P(x),xx=sq(z),term=sinp?z:P(1),out=term;
 for(int k=1;k<=24;k++){int a=sinp?2*k:2*k-1,b=sinp?2*k+1:2*k;term=divi(mul(P(-1),mul(term,xx)),P(double(a*b)));out=add(out,term);}
 return {max(-1.,dn(out.l-0x1p-48)),min(1.,up(out.u+0x1p-48))};
}
bool intersect(I a,I b){return a.l<=b.u&&b.l<=a.u;}
I si2(I x){I a=sq(trigpoint(x.l,true)),b=sq(trigpoint(x.u,true));I z=join(a,b);I p={dn(PI),up(PI)};
 for(int k=-4;k<=4;k++){if(intersect(x,mul(P(k),p)))z.l=0;if(intersect(x,mul(P(k+.5),p)))z.u=1;}
 return clip01(z);
}
I cosr(I x){I z=join(trigpoint(x.l,false),trigpoint(x.u,false));I p={dn(PI),up(PI)};for(int k=-4;k<=4;k++){if(intersect(x,mul(P(2*k),p)))z.u=1;if(intersect(x,mul(P(2*k+1),p)))z.l=-1;}return z;}
I sm(double t,double a,double b){if(t<=a)return P(0);if(t>=b)return P(1);I u=clip01(divi(sub(P(t),P(a)),sub(P(b),P(a))));return clip01(mul(mul(sq(u),u),add(P(10),mul(u,add(P(-15),mul(P(6),u))))));}
int wrap(int x){return(x%48+48)%48;}
double get(const Grid&C,int i,int j){return C[clamp(i,0,64)][wrap(j)];}
array<I,4> basis(I f){I f2=sq(f),f3=mul(f2,f),om=sub(P(1),f);return{divi(mul(sq(om),om),P(6)),divi(add(add(mul(P(3),f3),mul(P(-6),f2)),P(4)),P(6)),divi(add(add(add(mul(P(-3),f3),mul(P(3),f2)),mul(P(3),f)),P(1)),P(6)),divi(f3,P(6))};}
I ux(I u){return mul(u,P(64));}I vy(I v){return divi(mul(v,P(48)),P(2*PI));}
I eval(const Grid&C,double u,double v){I x=ux(P(u)),y=vy(P(v));I out{1e9,-1e9};for(int i=floor(x.l);i<=floor(x.u);i++)for(int j=floor(y.l);j<=floor(y.u);j++){I a=clip01(sub(x,P(i))),b=clip01(sub(y,P(j)));auto A=basis(a),B=basis(b);I z=P(0);for(int p=0;p<4;p++)for(int q=0;q<4;q++)z=add(z,mul(mul(A[p],B[q]),P(get(C,i+p-1,j+q-1))));out=join(out,z);}return out;}
double maxabs(I a){return max(abs(a.l),abs(a.u));}
I frange(const Grid&C,I u,I v){
 I x=ux(u),y=vy(v);int i0=floor(x.l)-1,i1=floor(x.u)+2,j0=floor(y.l)-1,j1=floor(y.u)+2;double l=1e9,h=-1e9,du=0,dv=0;double scale=divi(P(48),P(2*PI)).u;
 for(int i=i0;i<=i1;i++)for(int j=j0;j<=j1;j++){double zz=get(C,i,j);l=min(l,zz);h=max(h,zz);if(i<i1)du=max(du,up(maxabs(sub(P(get(C,i+1,j)),P(zz)))*64));if(j<j1)dv=max(dv,up(maxabs(sub(P(get(C,i,j+1)),P(zz)))*scale));}
 double um=(u.l+u.u)/2,vm=(v.l+v.u)/2;I center=eval(C,um,vm);double ru=max(up(um-u.l),up(u.u-um)),rv=max(up(vm-v.l),up(v.u-vm));double d=up(up(du*ru)+up(dv*rv));
 return {max(l,dn(center.l-d)),min(h,up(center.u+d))};
}
I p0range(I t){auto f=[](double t){return clip01(mul(sm(t,.04,.27),sub(P(1),sm(t,.78,1))));};I a=f(t.l),b=f(t.u);I out=join(a,b);if(t.l<=.78&&t.u>=.27)out.u=1;return out;}
I p1range(I t){return{sm(t.l,.25,.49).l,sm(t.u,.25,.49).u};}
I weight0(Box x){I s={sub(P(1),sm(x.s.u,.42,.58)).l,sub(P(1),sm(x.s.l,.42,.58)).u};return clip01(mul(s,p0range(x.t)));}
I weight1(Box x){I s={sm(x.s.l,.42,.58).l,sm(x.s.u,.42,.58).u};return clip01(mul(s,p1range(x.t)));}
double lower(const array<Grid,2>&C,Box x){
 I ss=si2(mul(P(PI),x.s));I gg=add(P(.72),mul(P(.28),cosr(sub(x.v,P(.4)))));I z=mul(ss,gg);I w[2]={weight0(x),weight1(x)},f[2];
 for(int j=0;j<2;j++){I a=mul(P(j==0?.19:-.16),x.t);I u=clip01(sub(x.s,mul(a,z)));f[j]=frange(C[j],u,x.v);}
 double val=dn(dn(f[0].l*w[0].l)+dn(f[1].l*w[1].l)),left=max(0.,up(up(1-w[0].l)-w[1].l));int a=f[0].l<=f[1].l?0:1;
 for(int j:{a,1-a})if(f[j].l<0){double cu=up(w[j].u-w[j].l),cl=max(0.,dn(w[j].u-w[j].l));double inc=min(left,cu);val=dn(val+dn(inc*f[j].l));left=max(0.,up(left-cl));}
 I cv=si2(add(sub(x.v,P(.45)),P(PI/2))); // represented PI/2 shift differs tiny from true pi/2; enclose via true pi interval below.
 cv=sq(cosr(sub(x.v,P(.45))));
 double A=mul(mul(add(P(.25),mul(P(.75),x.t)),ss),add(P(.65),mul(P(.35),cv))).u;
 return dn(dn(R-BODY)+dn(min(0.,val)*A));
}
pair<Box,Box> split(Box x,int axis){Box a=x,b=x;auto p=axis==0?&a.s:axis==1?&a.v:&a.t;auto q=axis==0?&b.s:axis==1?&b.v:&b.t;double mid=(p->l+p->u)/2;p->u=mid;q->l=mid;a.depth=b.depth=x.depth+1;return{a,b};}
int main(int argc,char**argv){ifstream f(argv[1],ios::binary);array<Grid,2>C;f.read((char*)C.data(),sizeof(C));assert(f);queue<Box>todo;todo.push({{0,1},{0,2*PI},{0,1},0});long long cert=0,visited=0,unresolved=0;double lowergap=1,unresgap=1;int maxdepth=0;
 while(!todo.empty()){Box x=todo.front();todo.pop();maxdepth=max(maxdepth,x.depth);visited++;double l=lower(C,x);if(l>1.5e-4){cert++;lowergap=min(lowergap,l);continue;}if(x.depth>=38||visited>2000000){unresolved++;unresgap=min(unresgap,l);continue;}double w[3]={x.s.u-x.s.l,.14*(x.v.u-x.v.l),.45*(x.t.u-x.t.l)};auto kids=split(x,max_element(w,w+3)-w);todo.push(kids.first);todo.push(kids.second);}
 cout<<setprecision(15)<<"visited "<<visited<<" certified "<<cert<<" unresolved "<<unresolved<<" maxdepth "<<maxdepth<<" min_cert_clearance "<<lowergap<<" min_unresolved "<<unresgap<<" pending "<<todo.size()<<"\n";
}
