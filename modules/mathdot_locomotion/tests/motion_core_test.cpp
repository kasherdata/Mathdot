// SPDX-License-Identifier: MIT
#include "../motion_core.h"
#include <cstdio>
#include <random>
#include <chrono>
#include <algorithm>
using namespace md_motion;
static Result brute(const std::vector<Feature> &rows,const std::vector<uint8_t> &flags,const Feature &sc,const Feature &q,const GroupWeights &w,int required=-1){
 Result out;
 for(size_t i=0;i<rows.size();++i){
  if(!(flags[i]&1))continue;
  if(required>=0&&(!(flags[i]&32)||((flags[i]>>3)&3)!=required))continue;
  double c=0;
  for(int d=0;d<DIM;++d){
   const double inv=1.0/sc[d],a=rows[i][d]*inv,b=q[d]*inv,x=a-b;
   c+=w[d<9?0:d<18?1:2]*x*x;
  }
  ++out.rows;
  if(c<out.cost||(c==out.cost&&(out.row<0||int(i)<out.row))){out.cost=c;out.row=int(i);}
 }
 return out;
}
int main(){
 int checks=0,fail=0;auto check=[&](bool c){++checks;if(!c)++fail;};
 std::mt19937 rng(7551);std::uniform_real_distribution<double> u(-1,1);
 int queries=0;double max_cost=0;long long checked_rows=0,full_rows=0;
 for(int count:{1,2,17,63,255,1024,4096,16384}){
  std::vector<Feature> rows(count);std::vector<uint8_t> flags(count);Feature sc;
  for(int d=0;d<DIM;++d)sc[d]=.1+std::abs(u(rng))*2;
  for(int i=0;i<count;++i){flags[i]=uint8_t((i%5?1:0)|(i%7==0?2:0)|(i%2?4:0)|32|((i%4)<<3));for(int d=0;d<DIM;++d)rows[i][d]=u(rng);}
  if(count>2){rows[2]=rows[1];flags[1]|=1;flags[2]|=1;}
  Index index;check(index.build(rows,sc,flags));
  for(int qn=0;qn<1000;++qn){
   Feature q;
   for(int d=0;d<DIM;++d)q[d]=u(rng)*1.5;
   GroupWeights w={std::abs(u(rng))*20,std::abs(u(rng))*20,std::abs(u(rng))*20};
   if(qn%5==0)w[0]=0;
   if(qn%11==0)w[1]=0;
   if(qn%13==0)w[2]=0;
   if(qn%19==0)w={0,0,0};
   if(qn%23==0&&count>2)q=rows[1];
   int required=qn%3==0?int(qn%4):-1;
   Result a=index.search(q,w,required),b=brute(rows,flags,sc,q,w,required);
   ++queries;check(a.row==b.row);check(a.cost==b.cost);
   if(a.row>=0)max_cost=std::max(max_cost,std::abs(a.cost-b.cost));
   checked_rows+=a.rows;full_rows+=b.rows;
  }
 }
 // Zero eligible rows, filtered duplicate, invalid configuration and query.
 Feature sc;sc.fill(1);std::vector<Feature> rows(3);
 for(auto &r:rows)r.fill(0);
 Index empty;check(empty.build(rows,sc,{0,2,4}));check(empty.search(rows[0],{1,1,1}).row==-1);
 Index one;check(one.build(rows,sc,{0,1,1}));check(one.search(rows[0],{0,0,0}).row==1);check(one.search(rows[0],{1,1,1}).row==1);
 check(one.search(rows[0],{-1,0,0}).row==-1);
 Feature invalid=rows[0];invalid[4]=std::numeric_limits<double>::quiet_NaN();check(one.search(invalid,{1,1,1}).row==-1);
 Index bad;Feature zero=sc;zero[0]=0;check(!bad.build(rows,zero,{1,1,1}));check(!bad.build(rows,sc,{1,64,1}));
 // Coherent clip sample trajectories (not actual game data) and high-dimensional adverse distribution.
 std::vector<Feature> structured(16000),random_rows(16000);
 std::vector<uint8_t> valid(16000,1);
 for(int i=0;i<16000;++i)for(int d=0;d<DIM;++d){
  double phase=(i%400)*.015,cluster=i/400;
  structured[i][d]=std::sin(phase*(1+.03*d)+d*.33)+cluster*.14*(d%3==0?1:-1);
  random_rows[i][d]=u(rng);
 }
 Index structured_index,random_index;check(structured_index.build(structured,sc,valid));check(random_index.build(random_rows,sc,valid));
 const std::array<std::pair<const char*,Index*>,2> cases={{{"structured",&structured_index},{"random",&random_index}}};
 for(auto pair:cases){
  const auto &data=pair.second==&structured_index?structured:random_rows;
  long long count_rows=0;double digest=0;
  std::vector<Feature> samples(100);
  for(int q=0;q<100;++q){samples[q]=data[(q*313)%data.size()];for(double &v:samples[q])v+=u(rng)*.04;}
  auto start=std::chrono::steady_clock::now();
  for(const auto &q:samples){auto r=brute(data,valid,sc,q,{1,1,3});digest+=r.cost;}
  double brute_ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()/samples.size();
  for(int actors:{1,10,50}){
   start=std::chrono::steady_clock::now();
   for(int f=0;f<100;++f)for(int a=0;a<actors;++a){auto r=pair.second->search(samples[(f+a)%100],{1,1,3});count_rows+=r.rows;digest+=r.cost;}
   double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()/100;
   std::printf("%s 16000 rows actors=%d index batch ms/frame %.6f brute one query %.6f checksum %.5f\n",pair.first,actors,ms,brute_ms,digest);
  }
  std::printf("%s mean visited rows %.3f of16000\n",pair.first,double(count_rows)/(6100.0));
 }
 // Adversarial genuinely unrelated queries in full 24-D database.
 long long adverse_rows=0;auto adverse_start=std::chrono::steady_clock::now();
 for(int i=0;i<100;++i){Feature q;for(double &x:q)x=u(rng)*2;Result a=random_index.search(q,{1,1,1}),b=brute(random_rows,valid,sc,q,{1,1,1});check(a.row==b.row&&a.cost==b.cost);adverse_rows+=a.rows;}
 std::printf("unrelated 16000-row queries mean visited %.2f /16000, measured combined index+brute ms/query %.6f\n",double(adverse_rows)/100,std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-adverse_start).count()/100);
 std::printf("exact queries %d cost discrepancy %.9g visited rows %lld complete rows %lld\nCHECKS %d FAILURES %d\n",queries,max_cost,checked_rows,full_rows,checks,fail);
 return fail?1:0;
}

