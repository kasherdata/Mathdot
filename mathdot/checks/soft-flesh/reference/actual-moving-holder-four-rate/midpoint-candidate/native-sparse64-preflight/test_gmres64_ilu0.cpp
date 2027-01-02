#include "gmres64_ilu0.h"
#include <cassert>
#include <cstring>
#include <iostream>
#include <limits>
#include <vector>
using namespace mdmp_sparse64;
static std::size_t checks=0;
static void need(bool p){++checks;if(!p){std::cerr<<"check "<<checks<<" failed\n";std::abort();}}
static std::vector<double> mv(const CSR& a,const std::vector<double>& x){
  std::vector<double> b(a.n);
  for(int i=0;i<a.n;++i){long double z=0;for(int k=a.row[i];k<a.row[i+1];++k)z+=static_cast<long double>(a.value[k])*x[a.col[k]];b[i]=static_cast<double>(z);}
  return b;
}
static void verify(const CSR& a,const std::vector<double>& b, const std::vector<double>& x, const mdmp_sparse64::Stats& s) {
  const auto ax=mv(a,x);double r=0;
  for(int i=0;i<a.n;++i)r=std::max(r,std::abs(ax[i]-b[i]));
  need(r<=s.limit);need(s.iterations<=512&&s.cycles<=8);
}
static CSR grid(int w,int h){
  CSR a;a.n=w*h;a.row={0};
  for(int i=0;i<a.n;++i){
    std::vector<std::pair<int,double>> p;
    if(i>=w)p.emplace_back(i-w,-.6);
    if(i%w!=0)p.emplace_back(i-1,-1.1);
    p.emplace_back(i,4.2+0.01*(i%9));
    if(i%w!=w-1)p.emplace_back(i+1,-1.4);
    if(i<a.n-w)p.emplace_back(i+w,-.9);
    std::sort(p.begin(),p.end());
    for(auto r:p){a.col.push_back(r.first);a.value.push_back(r.second);}
    a.row.push_back(static_cast<int>(a.col.size()));
  }
  return a;
}
int main(){
  std::vector<double> x={99},out; mdmp_sparse64::Stats s,t;
  CSR a{2,{0,2,4},{0,1,0,1},{2,3,1,4}};
  const std::vector<double> exact={2,-1};auto b=mv(a,exact);
  need(solve(a,b,x,s));verify(a,b,x,s);need(s.iterations==1);
  need(std::abs(x[0]-exact[0])<1e-14&&std::abs(x[1]-exact[1])<1e-14);
  need(solve(a,b,out,t));need(x==out&&s.iterations==t.iterations&&s.residual_inf==t.residual_inf);
  // Known no-fill and no dropping, including exact structural zero slot.
  CSR p{3,{0,2,4,7},{0,2,0,1,0,1,2},{4,2,1,3,0,2,5}};
  std::vector<int> diag;std::vector<double> lu;
  need(validate(p,std::vector<double>(3),diag)==Status::accepted);
  need(factor_ilu0(p,diag,lu)==Status::accepted);
  need(lu.size()==p.value.size()&&p.value[4]==0&&lu[4]==0);
  need(lu[2]==.25&&lu[6]==5.0); // (1,2) fill intentionally excluded; no downstream fake fill.
  const auto g=grid(21,27);std::vector<double> gx(g.n);
  for(int i=0;i<g.n;++i)gx[i]=std::sin(i*.16)+.2*std::cos(i*.37);
  const auto gb=mv(g,gx);
  need(solve(g,gb,x,s));verify(g,gb,x,s);need(s.iterations>1);
  need(solve(g,gb,out,t));need(x==out&&s.residual_inf==t.residual_inf&&s.iterations==t.iterations);
  int gi=s.iterations;
  auto bad=[&](CSR m,std::vector<double> y,Status why){
    x={111.,222.};need(!solve(m,y,x,s));need(s.status==why);need(x==std::vector<double>({111.,222.}));
  };
  bad(CSR{2,{0,2,4},{1,0,0,1},{2,3,1,4}},b,Status::malformed);
  bad(CSR{2,{0,2,4},{0,0,0,1},{2,3,1,4}},b,Status::malformed);
  bad(CSR{2,{0,1,3},{1,0,1},{2,3,4}},b,Status::malformed);
  bad(CSR{2,{0,2,4},{0,1,0,1},{0,1,1,1}},b,Status::ilu_zero_pivot); // invertible but requires pivot: intentionally refused.
  bad(CSR{2,{0,2,4},{0,1,0,1},{1,1,1,1}},b,Status::ilu_zero_pivot);
  bad(CSR{2,{0,2,4},{0,1,0,1},{1,1,std::numeric_limits<double>::infinity(),1}},b,Status::nonfinite);
  bad(a,{std::numeric_limits<double>::quiet_NaN(),1},Status::nonfinite);
  bad(CSR{2,{0,2,4},{0,1,0,1},{1e-300,1e300,1e300,1}},b,Status::ilu_nonfinite);
  need(solve(a,{0,0},x,s));need(x==std::vector<double>({0.,0.})&&s.iterations==0);
  std::cout<<"GMRES64_ILU0_CONTROLS PASS checks="<<checks<<" nonsymmetric_grid_iterations="<<gi<<"\n";
}
