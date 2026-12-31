#include "meshopt/meshoptimizer.h"
#include <bits/stdc++.h>
using namespace std;int main(int argc,char**argv){ifstream f(argv[1],ios::binary);uint32_t n;f.read((char*)&n,4);vector<array<uint16_t,4>>v(n),q(n);f.read((char*)v.data(),n*8);assert(f);vector<unsigned char>b(meshopt_encodeVertexBufferBound(n,8));size_t z=meshopt_encodeVertexBuffer(b.data(),b.size(),v.data(),n,8);assert(z>0);int r=meshopt_decodeVertexBuffer(q.data(),n,8,b.data(),z);assert(r==0&&q==v);cout<<z<<"\n";}
