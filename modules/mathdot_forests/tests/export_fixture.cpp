// SPDX-License-Identifier: MIT
#include "../forest_core.h"
#include <fstream>
#include <string>
using namespace md_forest;
template<class T>void write(std::ofstream&f,T x){f.write(reinterpret_cast<const char*>(&x),sizeof(T));}
void vec(std::ofstream&f,V v){for(double x:{v.x,v.y,v.z})write(f,float(x));}
int main(int argc,char**argv){if(argc!=2)return 1;std::string dir=argv[1];double heights[]={7,8,7,5,8,6,2};for(int k=0;k<7;k++){auto t=generate(k,1234,heights[k]);std::ofstream f(dir+"/tree"+std::to_string(k)+".bin",std::ios::binary);write(f,uint32_t(t.tris.size()));vec(f,t.center);write(f,float(t.radius));for(auto&tri:t.tris){write(f,uint8_t(tri.leaf));write(f,uint8_t(tri.lod));for(auto&v:tri.a){vec(f,v.p);vec(f,v.n);vec(f,v.c);write(f,float(v.wind));write(f,float(v.id));vec(f,v.anchor);}}auto a=atlas(t,64);write(f,uint32_t(a.width));write(f,uint32_t(a.height));f.write((char*)a.rgba.data(),a.rgba.size());f.write((char*)a.normal.data(),a.normal.size());} }
