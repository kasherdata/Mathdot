#include "gmres64_ilu0.h"
#include <fstream>
#include <iostream>
#include <iomanip>
#include <chrono>
#include <stdexcept>
#include <cstdint>
using namespace mdmp_sparse64;
template<class V> void rd(std::ifstream&f,std::vector<V>&v){f.read(reinterpret_cast<char*>(v.data()),v.size()*sizeof(V));if(!f)throw std::runtime_error("read");}
int main(int argc,char**argv){try{
 if(argc!=4)throw std::runtime_error("prefix nstates output");
 const int n=1134,nz=38954,ns=std::stoi(argv[2]);if(ns<1||ns>120)throw std::runtime_error("count");
 std::string p=argv[1];std::ifstream ids(p+".index.bin",std::ios::binary),val(p+".values.bin",std::ios::binary),rhs(p+".rhs.bin",std::ios::binary);
 std::ofstream out(argv[3],std::ios::binary|std::ios::trunc);
 std::vector<uint32_t>row(n+1),col(nz);rd(ids,row);rd(ids,col);if(ids.peek()!=EOF)throw std::runtime_error("index trailing");
 CSR a;a.n=n;a.row.assign(row.begin(),row.end());a.col.assign(col.begin(),col.end());a.value.resize(nz);
 std::vector<double>b(n),x;
 std::cout<<std::setprecision(17);
 for(int i=0;i<ns;++i){
  rd(val,a.value);rd(rhs,b);Stats st;auto t=std::chrono::steady_clock::now();bool ok=solve(a,b,x,st);auto t1=std::chrono::steady_clock::now();
  if(!ok||st.status!=Status::accepted||x.size()!=b.size()||st.residual_inf>st.limit){std::cerr<<"REFUSED row="<<i+1<<" status="<<status_name(st.status)<<" residual="<<st.residual_inf<<" limit="<<st.limit<<"\n";return 2;}
  out.write(reinterpret_cast<const char*>(x.data()),x.size()*sizeof(double));out.flush();if(!out)throw std::runtime_error("output");
  std::cout<<"row="<<i+1<<" iterations="<<st.iterations<<" cycles="<<st.cycles<<" matvecs="<<st.matvecs<<" prec="<<st.prec_solves<<" rel="<<st.residual_inf/std::max(st.rhs_inf,1e-12)<<" ms="<<std::chrono::duration<double,std::milli>(t1-t).count()<<"\n";
 }
 if(val.peek()!=EOF||rhs.peek()!=EOF)throw std::runtime_error("trailing packet");
 std::cout<<"ACTUAL_GMRES_FROZEN_PASS "<<ns<<"\n";return 0;
 }catch(const std::exception&e){std::cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
