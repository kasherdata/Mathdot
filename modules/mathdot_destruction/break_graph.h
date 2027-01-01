// SPDX-License-Identifier: MIT
#pragma once
#include <vector>
#include <cstdint>
namespace mdbreak {
// Game-authoring prerequisite DAG, not a load or material model.
inline bool valid(const std::vector<int> &offset,const std::vector<int> &edges) {
 if(offset.empty() || offset.size()>513 || edges.size()>4096 || offset[0]!=0 || offset.back()!=int(edges.size()))return false;
 for(int i=0;i+1<int(offset.size());++i){
  if(offset[i]<0||offset[i+1]<offset[i]||offset[i+1]>int(edges.size()))return false;
  for(int j=offset[i];j<offset[i+1];++j)if(edges[j]<0||edges[j]>=i)return false;
 }
 return true;
}
inline std::vector<uint8_t> propagate(const std::vector<int>&offset,const std::vector<int>&edges,const std::vector<uint8_t>&released,int event) {
 if(!valid(offset,edges)||released.size()+1!=offset.size()||event<0||event>=int(released.size()))return {};
 std::vector<uint8_t> result=released;
 for(auto b:result)if(b>1)return {};
 result[event]=1;
 for(int i=0;i<int(result.size());++i)for(int j=offset[i];j<offset[i+1];++j)if(result[edges[j]])result[i]=1;
 return result;
}
}
