#include <bits/stdc++.h>
using namespace std;constexpr double PI=3.14159265358979323846,R=.077,BODY=.067;
struct I{double l,u;};struct Box{I s,v,t;int depth;};
using Grid=array<array<double,48>,65>;
double sm(double t,double a,double b){double u=clamp((t-a)/(b-a),0.,1.);return u*u*u*(10+u*(-15+6*u));}
I si2(I x){double l=min(pow(sin(x.l),2),pow(sin(x.u),2)),u=max(pow(sin(x.l),2),pow(sin(x.u),2));if(ceil(x.l/PI)<=floor(x.u/PI))l=0;if(ceil((x.l-PI/2)/PI)<=floor((x.u-PI/2)/PI))u=1;return{l,u};}
I cosr(I x){double l=min(cos(x.l),cos(x.u)),u=max(cos(x.l),cos(x.u));if(ceil((x.l-PI)/(2*PI))<=floor((x.u-PI)/(2*PI)))l=-1;if(ceil(x.l/(2*PI))<=floor(x.u/(2*PI)))u=1;return{l,u};}
I mul(I a,I b){double z[4]={a.l*b.l,a.l*b.u,a.u*b.l,a.u*b.u};return{*min_element(z,z+4),*max_element(z,z+4)};}
int wrap(int x){return(x%48+48)%48;}
double get(const Grid&C,int i,int j){return C[clamp(i,0,64)][wrap(j)];}
array<double,4> basis(double f){return{pow(1-f,3)/6,(3*f*f*f-6*f*f+4)/6,(-3*f*f*f+3*f*f+3*f+1)/6,f*f*f/6};}
double eval(const Grid&C,double u,double v){double x=u*64,y=v*48/(2*PI);int i=floor(x),j=floor(y);auto A=basis(x-i),B=basis(y-j);double z=0;for(int p=0;p<4;p++)for(int q=0;q<4;q++)z+=A[p]*B[q]*get(C,i+p-1,j+q-1);return z;}
I frange(const Grid&C,I u,I v){
 int i0=floor(u.l*64)-1,i1=floor(u.u*64)+2,j0=floor(v.l*48/(2*PI))-1,j1=floor(v.u*48/(2*PI))+2;
 double l=1e9,h=-1e9,du=0,dv=0;
 for(int i=i0;i<=i1;i++)for(int j=j0;j<=j1;j++){double x=get(C,i,j);l=min(l,x);h=max(h,x);if(i<i1)du=max(du,abs(get(C,i+1,j)-x)*64);if(j<j1)dv=max(dv,abs(get(C,i,j+1)-x)*48/(2*PI));}
 double mid=eval(C,(u.l+u.u)/2,(v.l+v.u)/2),d=du*(u.u-u.l)/2+dv*(v.u-v.l)/2;
 return {max(l,mid-d),min(h,mid+d)};
}
I p0range(I t){auto f=[](double t){return sm(t,.04,.27)*(1-sm(t,.78,1));};double a=f(t.l),b=f(t.u),lo=min(a,b),hi=max(a,b);if(t.l<=.78&&t.u>=.27)hi=1;return{lo,hi};}
I p1range(I t){return{sm(t.l,.25,.49),sm(t.u,.25,.49)};}
I weight0(Box x){I s={1-sm(x.s.u,.42,.58),1-sm(x.s.l,.42,.58)};return mul(s,p0range(x.t));}
I weight1(Box x){I s={sm(x.s.l,.42,.58),sm(x.s.u,.42,.58)};return mul(s,p1range(x.t));}
double lower(const array<Grid,2>&C,Box x){
 I ss=si2({PI*x.s.l,PI*x.s.u});I gg=cosr({x.v.l-.4,x.v.u-.4});gg={.72+.28*gg.l,.72+.28*gg.u};
 I z=mul(ss,gg);I w[2]={weight0(x),weight1(x)};I f[2];
 for(int j=0;j<2;j++){I a=j==0?I{.19*x.t.l,.19*x.t.u}:I{-.16*x.t.u,-.16*x.t.l};I p=mul(a,z);I u={max(0.,x.s.l-p.u),min(1.,x.s.u-p.l)};f[j]=frange(C[j],u,x.v);}
 // Min linear objective over component bounds and simplex sum<=1 (nonnegative).
 double val=f[0].l*w[0].l+f[1].l*w[1].l,left=max(0.,1-w[0].l-w[1].l);int a=f[0].l<=f[1].l?0:1;
 for(int j:{a,1-a})if(f[j].l<0){double z=min(left,w[j].u-w[j].l);val+=z*f[j].l;left-=z;}
 I cv=si2({x.v.l-.45+PI/2,x.v.u-.45+PI/2});double amp=(.25+.75*x.t.u)*ss.u*(.65+.35*cv.u);
 return R-BODY+min(0.,val)*amp;
}
double point(const array<Grid,2>&C,Box x){double s=(x.s.l+x.s.u)/2,v=(x.v.l+x.v.u)/2,t=(x.t.l+x.t.u)/2;double p0=sm(t,.04,.27)*(1-sm(t,.78,1)),p1=sm(t,.25,.49),chi=sm(s,.42,.58);double g=sin(PI*s)*sin(PI*s)*(.72+.28*cos(v-.4));double amp=(.25+.75*t)*sin(PI*s)*sin(PI*s)*(.65+.35*cos(v-.45)*cos(v-.45));return R-BODY+amp*(p0*(1-chi)*eval(C[0],s-.19*t*g,v)+p1*chi*eval(C[1],s+.16*t*g,v));}
pair<Box,Box> split(Box x,int axis){Box a=x,b=x;auto p=axis==0?&a.s:axis==1?&a.v:&a.t;auto q=axis==0?&b.s:axis==1?&b.v:&b.t;double mid=(p->l+p->u)/2;p->u=mid;q->l=mid;a.depth=b.depth=x.depth+1;return{a,b};}
int main(int argc,char**argv){ifstream f(argv[1],ios::binary);array<Grid,2>C;f.read((char*)C.data(),sizeof(C));assert(f);vector<Box>todo{{{0,1},{0,2*PI},{0,1},0}};long long cert=0,visited=0,unresolved=0;double lowergap=1,minpoint=1,unresgap=1;int maxdepth=0;bool witness=false;
 while(!todo.empty()){Box x=todo.back();todo.pop_back();maxdepth=max(maxdepth,x.depth);visited++;if(visited%200000==0)cerr<<"progress "<<visited<<" pending "<<todo.size()<<" depth "<<x.depth<<" unresolved "<<unresolved<<"\n";double l=lower(C,x);if(l>1.5e-4){cert++;lowergap=min(lowergap,l);continue;}double p=point(C,x);minpoint=min(minpoint,p);if(p< -1e-8){witness=true;break;}if(x.depth>=36||visited>2000000){unresolved++;unresgap=min(unresgap,l);continue;}
  // Balanced axis refinement by normalized expected derivative magnitude.
  double w[3]={x.s.u-x.s.l,.14*(x.v.u-x.v.l),.45*(x.t.u-x.t.l)};int best=max_element(w,w+3)-w;auto kids=split(x,best);
  todo.push_back(kids.first);todo.push_back(kids.second);
 }
 cout<<setprecision(15)<<"visited "<<visited<<" certified "<<cert<<" unresolved "<<unresolved<<" maxdepth "<<maxdepth<<" min_cert_clearance "<<lowergap<<" min_unresolved "<<unresgap<<" min_midpoint "<<minpoint<<" witness "<<witness<<" pending "<<todo.size()<<"\n";
}
