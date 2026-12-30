// sampled two-way surface distance and shading normal difference
#include <cstdio>
#include <vector>
#include <cmath>
#include <random>
#include <algorithm>
using namespace std;struct V{double x,y,z;};V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}V operator*(V a,double s){return{a.x*s,a.y*s,a.z*s};}double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cr(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
struct M{vector<V>p,n;vector<int>t;vector<V>c;vector<double>r;};
M rd(char*s){FILE*f=fopen(s,"rb");int h[2];fread(h,4,2,f);M m;vector<float>a(h[0]*3);auto g=[&](vector<V>&o){fread(a.data(),4,h[0]*3,f);for(int i=0;i<h[0];i++)o.push_back({a[i*3],a[i*3+1],a[i*3+2]});};g(m.p);g(m.n);fseek(f,h[0]*8,SEEK_CUR);m.t.resize(h[1]*3);fread(m.t.data(),4,h[1]*3,f);fclose(f);
 for(int i=0;i<h[1];i++){V A=m.p[m.t[i*3]],B=m.p[m.t[i*3+1]],C=m.p[m.t[i*3+2]];V c=(A+B+C)*(1/3.);m.c.push_back(c);m.r.push_back(sqrt(max({dot(A-c,A-c),dot(B-c,B-c),dot(C-c,C-c)})));}return m;}
double pt(V p,V a,V b,V c,double*w){V ab=b-a,ac=c-a,ap=p-a;double d1=dot(ab,ap),d2=dot(ac,ap);double u,v;if(d1<=0&&d2<=0){u=v=0;goto e;}{V bp=p-b;double d3=dot(ab,bp),d4=dot(ac,bp);if(d3>=0&&d4<=d3){u=1;v=0;goto e;}double vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0){u=d1/(d1-d3);v=0;goto e;}V cp=p-c;double d5=dot(ab,cp),d6=dot(ac,cp);if(d6>=0&&d5<=d6){u=0;v=1;goto e;}double vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0){u=0;v=d2/(d2-d6);goto e;}double va=d3*d6-d5*d4;if(va<=0&&d4-d3>=0&&d5-d6>=0){v=(d4-d3)/((d4-d3)+(d5-d6));u=1-v;goto e;}double s=va+vb+vc;if(s==0){u=v=0;goto e;}u=vb/s;v=vc/s;}e:V q=a+ab*u+ac*v-p;w[0]=1-u-v;w[1]=u;w[2]=v;return sqrt(dot(q,q));}
int main(int c,char**v){M A=rd(v[1]);for(int k=2;k<c;k++){M B=rd(v[k]);if(B.r.empty())continue;double res[2]={0,0},p95=0,rms=0,nm=0;for(int d=0;d<2;d++){M&S=d?B:A,&T=d?A:B;int ns=6000;mt19937 g(7);vector<double>cu;double s=0;for(size_t i=0;i<S.t.size()/3;i++){V x=cr(S.p[S.t[i*3+1]]-S.p[S.t[i*3]],S.p[S.t[i*3+2]]-S.p[S.t[i*3]]);s+=sqrt(dot(x,x));cu.push_back(s);}
 vector<V>P,Nn;uniform_real_distribution<double>U(0,1);for(int i=0;i<ns;i++){int t=min<int>(lower_bound(cu.begin(),cu.end(),U(g)*s)-cu.begin(),cu.size()-1);double a=U(g),b=U(g);if(a+b>1){a=1-a;b=1-b;}auto L=[&](vector<V>&q){return q[S.t[t*3]]*(1-a-b)+q[S.t[t*3+1]]*a+q[S.t[t*3+2]]*b;};P.push_back(L(S.p));Nn.push_back(L(S.n));}
 vector<double>D(ns),AN(ns);
#pragma omp parallel for schedule(dynamic,64)
 for(int i=0;i<ns;i++){double b=1e9,bw[3]={1,0,0};int bt=0;for(size_t t=0;t<T.r.size();t++){V q=P[i]-T.c[t];double lim=b+T.r[t];if(dot(q,q)>lim*lim)continue;double w[3];double x=pt(P[i],T.p[T.t[t*3]],T.p[T.t[t*3+1]],T.p[T.t[t*3+2]],w);if(x<b){b=x;bt=t;copy(w,w+3,bw);}}D[i]=b;V n=T.n[T.t[bt*3]]*bw[0]+T.n[T.t[bt*3+1]]*bw[1]+T.n[T.t[bt*3+2]]*bw[2];V x=cr(n,Nn[i]);AN[i]=atan2(sqrt(dot(x,x)),dot(n,Nn[i]))*57.29578;}
 res[d]=*max_element(D.begin(),D.end());if(!d){for(double x:D)rms+=x*x/ns;sort(AN.begin(),AN.end());p95=AN[ns*.95];nm=AN[ns/2];}}
 printf("{\"mesh\":\"%s\",\"tris\":%zu,\"max_mm\":%.4f,\"rms_mm\":%.4f,\"normal_p95\":%.2f,\"normal_med\":%.2f}\n",v[k],B.r.size(),max(res[0],res[1])*1e3,sqrt(rms)*1e3,p95,nm);fflush(stdout);}}
