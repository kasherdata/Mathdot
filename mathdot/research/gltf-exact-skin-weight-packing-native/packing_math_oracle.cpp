#include "mathdot_skin_weight_quantization.h"
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
using namespace MathdotGLTFSkinQuantization;
int main(){
 uint64_t pairs=0,random_cases=0,bad=0,refuse=0;int ids[8]={0,1,2,3,4,5,6,7};
 for(uint32_t i=0;i<=65535;++i){
  uint16_t c[4]={uint16_t(i),uint16_t(65535-i),0,0};
  float out[4];uint16_t r[4];
  if(!encode_for_direct_pack(c,4,out)||!exact_grid_codes(out,ids,4,r)) {++bad;continue;}
  for(int j=0;j<4;j++)bad+=r[j]!=c[j];
  ++pairs;
 }
 uint32_t state=0x7934AC1u;
 auto rnd=[&](){state=state*1664525U+1013904223U;return state;};
 for(int n:{4,8})for(uint32_t D:{255u,65535u})for(int trial=0;trial<4096;trial++){
  std::array<uint32_t,9> cuts{};cuts[n]=D;for(int i=1;i<n;i++)cuts[i]=rnd()%(D+1);
  std::sort(cuts.begin(),cuts.begin()+n+1);
  float raw[8]={},norm[8]={},packed[8]={};uint16_t expect[8]={},got[8]={};
  volatile float sum=0;
  for(int i=0;i<n;i++){raw[i]=float(double(cuts[i+1]-cuts[i])/D);sum=sum+raw[i];}
  for(int i=0;i<n;i++)norm[i]=raw[i]/sum;
  if(!original_integer_codes(raw,n,D,expect)||!exact_grid_codes(norm,ids,n,got)||!encode_for_direct_pack(got,n,packed)){++refuse;continue;}
  uint32_t total=0;
  for(int i=0;i<n;i++){bad+=got[i]!=expect[i];total+=got[i];}
  bad+=total!=65535;random_cases++;
 }
 std::cout<<"{\"pairs\":"<<pairs<<",\"random_cases\":"<<random_cases<<",\"refused\":"<<refuse<<",\"mismatches\":"<<bad<<"}\n";
 return bad||refuse?1:0;
}
