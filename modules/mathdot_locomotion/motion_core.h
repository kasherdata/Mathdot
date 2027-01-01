// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <numeric>
#include <vector>
namespace md_motion {
constexpr int DIM=24, LEAF=16, MAX_ROWS=32768;
using Feature=std::array<double,DIM>;
using GroupWeights=std::array<double,3>;
inline int group(int d){return d<9?0:d<18?1:2;}
struct Result{int row=-1;double cost=std::numeric_limits<double>::infinity();int nodes=0,rows=0;};
class Index {
 struct Node {Feature lo{},hi{};int first=0,last=0,left=-1,right=-1;};
 std::vector<Feature> values;
 std::vector<int> ids;
 std::vector<uint8_t> row_flags;
 std::vector<Node> nodes;
 Feature inv{};
 int build_node(int begin,int end){
  Node n;n.first=begin;n.last=end;n.lo.fill(std::numeric_limits<double>::infinity());n.hi.fill(-std::numeric_limits<double>::infinity());
  for(int i=begin;i<end;++i)for(int d=0;d<DIM;++d){double x=values[ids[i]][d];n.lo[d]=std::min(n.lo[d],x);n.hi[d]=std::max(n.hi[d],x);}
  int axis=0;for(int d=1;d<DIM;++d)if(n.hi[d]-n.lo[d]>n.hi[axis]-n.lo[axis])axis=d;
  int k=int(nodes.size());nodes.push_back(n);
  if(end-begin>LEAF){
   int mid=(begin+end)/2;
   std::nth_element(ids.begin()+begin,ids.begin()+mid,ids.begin()+end,[&](int a,int b){double x=values[a][axis],y=values[b][axis];return x<y||(x==y&&a<b);});
   int a=build_node(begin,mid),b=build_node(mid,end);nodes[k].left=a;nodes[k].right=b;
  }
  return k;
 }
 static double score(const Feature &a,const Feature &b,const GroupWeights &w){
  double sum=0;
  for(int d=0;d<DIM;++d){double x=a[d]-b[d];sum+=w[group(d)]*x*x;}
  return sum;
 }
 double bound(const Node &n,const Feature &q,const GroupWeights &w)const{
  double sum=0;
  for(int d=0;d<DIM;++d){double x=q[d]<n.lo[d]?n.lo[d]-q[d]:q[d]>n.hi[d]?q[d]-n.hi[d]:0;sum+=w[group(d)]*x*x;}
  return sum;
 }
 void visit(int k,const Feature &q,const GroupWeights &w,int required,Result &r)const{
  const Node &n=nodes[k];++r.nodes;
  double lower=bound(n,q,w);
  // Strict prune and conservative tolerance for roundoff; equal-cost ties must be visited.
  if(r.row>=0&&lower>r.cost+1e-12*(1+std::abs(r.cost)))return;
  if(n.left<0){
   for(int i=n.first;i<n.last;++i){int id=ids[i];if(required>=0&&(!(row_flags[id]&32)||((row_flags[id]>>3)&3)!=required))continue;double c=score(values[id],q,w);++r.rows;if(c<r.cost||(c==r.cost&&(r.row<0||id<r.row))){r.cost=c;r.row=id;}}
  }else{
   double a=bound(nodes[n.left],q,w),b=bound(nodes[n.right],q,w);
   if(a<=b){visit(n.left,q,w,required,r);visit(n.right,q,w,required,r);}else{visit(n.right,q,w,required,r);visit(n.left,q,w,required,r);}
  }
 }
public:
 bool build(const std::vector<Feature> &raw,const Feature &scale,const std::vector<uint8_t> &flags){
  if(raw.empty()||raw.size()>MAX_ROWS||raw.size()!=flags.size())return false;
  for(int d=0;d<DIM;++d){if(!std::isfinite(scale[d])||scale[d]<1e-6||scale[d]>1e6)return false;inv[d]=1.0/scale[d];}
  values.resize(raw.size());row_flags=flags;ids.clear();nodes.clear();
  ids.reserve(raw.size());
  for(size_t i=0;i<raw.size();++i){
   if(flags[i]>63)return false;
   for(int d=0;d<DIM;++d){if(!std::isfinite(raw[i][d])||std::abs(raw[i][d])>1e4)return false;values[i][d]=raw[i][d]*inv[d];}
   if(flags[i]&1)ids.push_back(int(i));
  }
  if(!ids.empty()){nodes.reserve(ids.size()/4+2);build_node(0,int(ids.size()));}
  return true;
 }
 bool normalize(Feature &q)const{
  for(int d=0;d<DIM;++d){if(!std::isfinite(q[d])||std::abs(q[d])>1e4)return false;q[d]*=inv[d];}return true;
 }
 static bool valid_weights(const GroupWeights &w){for(double v:w)if(!std::isfinite(v)||v<0||v>100)return false;return true;}
 Result search(Feature q,const GroupWeights &w,int required=-1)const{
  Result r;if(nodes.empty()||!valid_weights(w)||required< -1||required>3||!normalize(q))return r;
  visit(0,q,w,required,r);return r;
 }
 size_t eligible_count()const{return ids.size();}
 size_t row_count()const{return values.size();}
};
}

