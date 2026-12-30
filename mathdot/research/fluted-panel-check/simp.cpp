// meshoptimizer from Mathdot's own thirdparty folder, same weights as Godot's importer, chosen triangle count, border locked or free
#include "meshoptimizer.h"
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <cstring>
#include <map>
#include <array>
#include <cmath>
using namespace std;
float gw=1;
int main(int c,char**v){FILE*f=fopen(v[1],"rb");int h[2];fread(h,4,2,f);int nv=h[0],nt=h[1];vector<float>p(nv*3),n(nv*3),uv(nv*2);vector<unsigned>ix(nt*3);
 fread(p.data(),4,nv*3,f);fread(n.data(),4,nv*3,f);fread(uv.data(),4,nv*2,f);fread(ix.data(),4,nt*3,f);fclose(f);
 bool lock=atoi(v[3]);bool weld=atoi(v[4]); if(getenv("GEO"))gw=0; vector<unsigned> r=ix;
 if(weld){map<array<float,6>,unsigned>m;vector<unsigned>w(nv);for(int i=0;i<nv;i++){array<float,6>k={p[i*3],p[i*3+1],p[i*3+2],roundf(n[i*3]*100),roundf(n[i*3+1]*100),roundf(n[i*3+2]*100)};w[i]=m.emplace(k,i).first->second;}for(auto&i:r)i=w[i];}
 float wt[3]={gw,gw,gw};
 for(int a=5;a<c;a++){size_t b=atoi(v[a])*3;vector<unsigned>o(r.size());float e=0;
  size_t k=meshopt_simplifyWithAttributes(o.data(),r.data(),r.size(),p.data(),nv,12,n.data(),12,wt,3,nullptr,b,1.f,(lock?meshopt_SimplifyLockBorder:0)|meshopt_SimplifyPrune,&e);
  char q[300];snprintf(q,300,"%s%s.bin",v[2],v[a]);FILE*g=fopen(q,"wb");int H[2]={nv,(int)k/3};fwrite(H,4,2,g);fwrite(p.data(),4,nv*3,g);fwrite(n.data(),4,nv*3,g);fwrite(uv.data(),4,nv*2,g);fwrite(o.data(),4,k,g);fclose(g);printf("%s %zu tris err %g\n",q,k/3,e*meshopt_simplifyScale(p.data(),nv,12));}}
