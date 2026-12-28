#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <thread>
#include <vector>
struct Header {uint32_t of,on,in,nn;float v,a2,gv,pad;};
struct Outer {float hv0,hv1,nl0,nl1,phi,K,p0,p1;};
struct Inner {float t,w;};
static_assert(sizeof(Header)==32 && sizeof(Outer)==32 && sizeof(Inner)==8);
template<class T> std::vector<T> read(const std::filesystem::path& p) {
 std::ifstream f(p,std::ios::binary|std::ios::ate);
 if(!f) throw std::runtime_error("input open");
 auto size=f.tellg(); if(size<0 || size%sizeof(T)) throw std::runtime_error("invalid size");
 std::vector<T> vec(static_cast<size_t>(size)/sizeof(T));
 f.seekg(0);if(!f.read(reinterpret_cast<char*>(vec.data()),static_cast<std::streamsize>(size))) throw std::runtime_error("read");
 return vec;
}
template<class T> void compute(const Header& h,const Outer* o,const Inner* g,T& A,T& B){
 const T v=h.v,a2=h.a2,gv=h.gv;A=0;B=0;
 for(unsigned j=0;j<h.on;j++){const auto& n=o[h.of+j];const T phi=n.phi,K=n.K;
  if(!(phi>0 && K>0))continue;
  for(unsigned k=0;k<h.nn;k++){const auto& w=g[h.in+k];const T cp=std::cos(phi*T(w.t));
   const T hv=T(n.hv1)*cp+T(n.hv0),nl=T(n.nl1)*cp+T(n.nl0);
   if(!(hv>0&&nl>0))continue;
   const T gl=std::sqrt(std::max(T(0),a2+(1-a2)*nl*nl));
   const T q=K*T(w.w)*(nl*hv/(nl*gv+v*gl));
   const T f=1-std::min(T(1),hv),f2=f*f,fc=f2*f2*f;
   A+=q*(1-fc);B+=q*fc;
  }
 }
}
template<class T> void run(const char* name,int workers,const std::vector<Header>& h,const std::vector<Outer>& o,const std::vector<Inner>& g,const std::vector<double>& f,const std::vector<double>& q){
 std::vector<T> result(h.size()*2);std::cout<<"{\"name\":\""<<name<<"\",\"workers\":"<<workers<<",\"ms\":[";
 for(int r=0;r<5;r++){auto t=std::chrono::steady_clock::now();std::vector<std::thread> ts;auto work=[&](size_t s,size_t e){for(size_t i=s;i<e;i++)compute(h[i],o.data(),g.data(),result[2*i],result[2*i+1]);};
 if(workers==1)work(0,h.size());else{for(int w=0;w<workers;w++)ts.emplace_back(work,h.size()*w/workers,h.size()*(w+1)/workers);for(auto& th:ts)th.join();}
 auto ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();if(r)std::cout<<",";std::cout<<ms;}
 double fm=0,qm=0,peak=0;
 for(size_t i=0;i<result.size();i++){const double a=result[i];if(!std::isfinite(a)||a<0)throw std::runtime_error("invalid result");fm=std::max(fm,std::abs(a-f[i]));qm=std::max(qm,std::abs(a-q[i]));}
 for(size_t i=0;i<h.size();i++)peak=std::max(peak,double(result[2*i])+double(result[2*i+1]));
 std::cout<<"],\"max_finite\":"<<fm<<",\"max_oracle\":"<<qm<<",\"peak_energy\":"<<peak<<"}\n";
}
int main(int argc,char**argv){try{if(argc!=2)throw std::runtime_error("fixed fixture path required");
 const std::filesystem::path p(argv[1]);auto h=read<Header>(p/"case_headers.bin");auto o=read<Outer>(p/"outer_nodes.bin");auto g=read<Inner>(p/"inner_nodes.bin");auto f=read<double>(p/"finite_ref64.bin");auto q=read<double>(p/"converged_ref64.bin");
 if(h.size()!=1165||f.size()!=2330||q.size()!=2330)throw std::runtime_error("fixed sizes");
 for(auto c:h)if(!c.on||!c.nn||uint64_t(c.on)*c.nn>4096||uint64_t(c.of)+c.on>o.size()||uint64_t(c.in)+c.nn>g.size()||!(c.v>0&&c.v<=1&&c.a2>0&&c.a2<=1&&c.gv>0))throw std::runtime_error("case range");
 std::cout<<std::setprecision(12);run<double>("CPU64",1,h,o,g,f,q);run<double>("CPU64",4,h,o,g,f,q);run<float>("CPU32-serial-per-case",1,h,o,g,f,q);run<float>("CPU32-serial-per-case",4,h,o,g,f,q);return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}}
