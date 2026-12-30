#include "meshopt/meshoptimizer.h"
#include <bits/stdc++.h>
using namespace std;
int main(int argc,char**argv){if(argc!=4)return 2;ifstream f(argv[1],ios::binary);uint32_t nv,ni;f.read((char*)&nv,4);f.read((char*)&ni,4);vector<float>p(nv*3),n(nv*3);vector<unsigned>idx(ni),out(ni);f.read((char*)p.data(),p.size()*4);f.read((char*)n.data(),n.size()*4);f.read((char*)idx.data(),ni*4);assert(f);float w[3]={1,1,1},error=0;size_t target=stoull(argv[2])*3;size_t z=meshopt_simplifyWithAttributes(out.data(),idx.data(),ni,p.data(),nv,12,n.data(),12,w,3,nullptr,target,1.0f,meshopt_SimplifySparse|meshopt_SimplifyLockBorder|meshopt_SimplifyPrune,&error);assert(z>0&&z%3==0);ofstream ofs(argv[3],ios::binary);ofs.write((char*)out.data(),z*4);cout<<z/3<<" "<<error<<"\n";}
