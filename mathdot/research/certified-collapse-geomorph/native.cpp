#include "meshopt/meshoptimizer.h"
#include <bits/stdc++.h>
using namespace std;vector<vector<unsigned>> passes;void md_observe_pass(const unsigned* a,size_t n){passes.emplace_back(a,a+n);}
int main(int argc,char**argv){if(argc!=5)return 2;ifstream f(argv[1],ios::binary);uint32_t n,m;f.read((char*)&n,4);f.read((char*)&m,4);vector<float>P(n*3),A(n*8);vector<unsigned>F(m),out(m);f.read((char*)P.data(),P.size()*4);f.read((char*)A.data(),A.size()*4);f.read((char*)F.data(),m*4);assert(f);
 float weights[8]={1,1,1,.7f,.7f,.35f,.35f,.35f};float err=0;unsigned flags=0; // intentionally no Sparse/Prune/Solve: unchanged original vertex ID space.
 auto z=meshopt_simplifyWithAttributes(out.data(),F.data(),m,P.data(),n,12,A.data(),32,weights,8,nullptr,atoi(argv[3])*3,1.f,flags,&err);assert(z>0);out.resize(z);ofstream o(argv[2],ios::binary);uint32_t count=z,nn=passes.size();o.write((char*)&count,4);o.write((char*)&err,4);o.write((char*)out.data(),z*4);ofstream q(argv[4],ios::binary);q.write((char*)&nn,4);q.write((char*)&n,4);for(auto&x:passes){assert(x.size()==n);q.write((char*)x.data(),n*4);}cerr<<argv[1]<<" fine "<<m/3<<" coarse "<<z/3<<" passes "<<nn<<" native_error "<<err<<"\n";}
