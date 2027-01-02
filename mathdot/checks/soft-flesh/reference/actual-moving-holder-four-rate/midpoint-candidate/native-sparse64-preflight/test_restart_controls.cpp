// Additional synthetic restart/cap tests. No real tangent or timing claims.
#include "gmres64_ilu0.h"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <utility>
using namespace mdmp_sparse64;
static CSR laplace(int w,bool periodic) {
  CSR a;a.n=w*w;a.row={0};
  for(int i=0;i<a.n;++i){
    int x=i%w,z=i/w;
    std::vector<std::pair<int,double>> row{{i,4}};
    auto add=[&](int xx,int zz){
      if(periodic){xx=(xx+w)%w;zz=(zz+w)%w;}
      if(xx>=0&&xx<w&&zz>=0&&zz<w)row.emplace_back(zz*w+xx,-1.);
    };
    add(x-1,z);add(x+1,z);add(x,z-1);add(x,z+1);
    std::sort(row.begin(),row.end());
    for(auto v:row){a.col.push_back(v.first);a.value.push_back(v.second);}
    a.row.push_back(static_cast<int>(a.value.size()));
  }
  return a;
}
int main(){
  auto a=laplace(80,false);
  std::vector<double> b(a.n,1.),x;Stats s;
  bool ok=solve(a,b,x,s);
  std::cout<<"restart control "<<status_name(s.status)<<" i="<<s.iterations<<" cycles="<<s.cycles<<" r="<<s.residual_inf<<"\n";
  if(!ok||s.iterations<=64||s.cycles<2||s.iterations>512)return 1;
  double err=0;
  for(int i=0;i<a.n;++i){long double r=b[i];for(int k=a.row[i];k<a.row[i+1];++k)r-=static_cast<long double>(a.value[k])*x[a.col[k]];err=std::max(err,std::abs(static_cast<double>(r)));}
  if(err>s.limit)return 2;
  auto p=laplace(8,true);
  b.assign(p.n,1.);x={17,22};ok=solve(p,b,x,s);
  std::cout<<"singular incompatible control "<<status_name(s.status)<<" i="<<s.iterations<<" cycles="<<s.cycles<<" r="<<s.residual_inf<<"\n";
  if(ok||s.status!=Status::cap_reached||s.cycles!=8||s.iterations!=512||x!=std::vector<double>({17,22}))return 3;
}
