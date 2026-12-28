#include "ggx_lut.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <thread>
#include <vector>
constexpr int W=32,H=32,N=2048;
constexpr double PI=3.1415926535897932384626433832795;
double radical(uint32_t i){uint32_t b=0;for(int k=0;k<32;++k){b=(b<<1)|(i&1);i>>=1;}return double(b)/4294967296.0;}
template<class T> std::vector<T> calculate(const std::vector<Sample<T>>&q,unsigned jobs){
 std::vector<T> ref(2*W*H);std::vector<std::thread> pool;
 for(unsigned j=0;j<jobs;++j)pool.emplace_back([&,j]{for(unsigned i=j;i<W*H;i+=jobs){auto r=ggx_lut((T(i%W)+T(.5))/W,(T(i/W)+T(.5))/H,q.data(),N);ref[2*i]=r.a;ref[2*i+1]=r.b;}});for(auto&a:pool)a.join();return ref;
}
int main(){static_assert(sizeof(float)==4&&sizeof(double)==8&&std::numeric_limits<float>::is_iec559);uint32_t one=1;if(*reinterpret_cast<unsigned char*>(&one)!=1)return 2;
 auto t=std::chrono::steady_clock::now();std::vector<Sample<double>> q;std::vector<Sample<float>> q32;std::vector<float> input;
 for(int i=0;i<N;++i){double p=2*PI*radical(i);Sample<double>s{(i+.5)/N,std::cos(p),std::sin(p)};q.push_back(s);q32.push_back({float(s.u),float(s.c),float(s.s)});input.push_back(float(s.u));input.push_back(float(s.c));input.push_back(float(s.s));}
 auto prepared=std::chrono::steady_clock::now();unsigned jobs=std::max(1u,std::min(4u,std::thread::hardware_concurrency()));
 auto ref=calculate(q,jobs);auto computed=std::chrono::steady_clock::now();auto ms=[](auto a,auto b){return std::chrono::duration<double,std::milli>(b-a).count();};
 for(double v:ref)if(!std::isfinite(v)||v<0||v>1.01)return 3;
 std::ofstream a("samples.bin",std::ios::binary),b("ref64.bin",std::ios::binary);a.write(reinterpret_cast<const char*>(input.data()),input.size()*sizeof(float));b.write(reinterpret_cast<const char*>(ref.data()),ref.size()*sizeof(double));a.close();b.close();if(!a||!b)return 4;
 auto now=std::chrono::steady_clock::now();
 std::cout<<std::setprecision(10)<<"REFERENCE_RESULT width=32 height=32 samples=2048 threads="<<jobs<<" sample_setup_ms="<<ms(t,prepared)<<" cpu64_ms="<<ms(prepared,computed)<<" total_ms="<<ms(t,now)<<"\n";
 for(int rep=0;rep<4;++rep){auto a0=std::chrono::steady_clock::now();auto r=calculate(q32,jobs);auto a1=std::chrono::steady_clock::now();double maxe=0;for(std::size_t i=0;i<r.size();++i){if(!std::isfinite(r[i]))return 5;maxe=std::max(maxe,std::abs(double(r[i])-ref[i]));}std::cout<<"CPU32 repeat="<<rep<<" ms="<<ms(a0,a1)<<" max_abs="<<maxe<<"\n";}
 return 0;
}
