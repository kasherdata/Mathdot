#include "meshopt/meshoptimizer.h"
#include <bits/stdc++.h>
using namespace std;
int main(int argc,char**argv){ifstream f(argv[1],ios::binary);uint32_t nv,n;f.read((char*)&nv,4);f.read((char*)&n,4);vector<unsigned>idx(n),back(n);f.read((char*)idx.data(),n*4);vector<unsigned char>b(meshopt_encodeIndexBufferBound(n,nv));size_t z=meshopt_encodeIndexBuffer(b.data(),b.size(),idx.data(),n);assert(z&&meshopt_decodeIndexBuffer(back.data(),n,4,b.data(),z)==0);for(unsigned i=0;i<n;i+=3){int k=0;while(k<3&&idx[i+k]!=back[i])k++;assert(k<3&&idx[i+(k+1)%3]==back[i+1]&&idx[i+(k+2)%3]==back[i+2]);}cout<<z<<"\n";}
