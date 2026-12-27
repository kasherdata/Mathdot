#include "../../../modules/mathdot/mathdot_nearest_labels.h"
#include <cassert>
#include <chrono>
#include <iostream>
#include <queue>
#include <random>
#include <set>
#include <tuple>
#include <limits>
using namespace MathdotNearestLabels;
using I=int32_t; using D=int64_t;
void check(I n,std::vector<I> edges,std::vector<D> costs,std::vector<I> seeds,std::vector<I> labels,std::vector<D> initial,I k,bool bench=false) {
 std::vector<I> out(n*k);std::vector<D> dist(n*k);
 assert(valid_shape(n,costs.size(),seeds.size(),k)&&valid_inputs(n,edges.data(),costs.data(),costs.size(),seeds.data(),labels.data(),initial.data(),seeds.size()));
 auto start=std::chrono::steady_clock::now();
 run(n,edges.data(),costs.data(),costs.size(),seeds.data(),labels.data(),initial.data(),seeds.size(),k,out.data(),dist.data());
 auto mid=std::chrono::steady_clock::now();
 std::vector<std::vector<std::pair<I,D>>> adj(n);
 for(size_t i=0;i<costs.size();++i) adj[edges[2*i]].push_back({edges[2*i+1],costs[i]});
 std::vector<std::vector<std::pair<D,I>>> answer(n);
 std::set<I> unique(labels.begin(),labels.end());
 for(I label:unique){
  std::vector<D> dd(n,INT64_MAX);
  std::priority_queue<std::pair<D,I>,std::vector<std::pair<D,I>>,std::greater<std::pair<D,I>>> queue;
  for(size_t s=0;s<labels.size();++s) if(labels[s]==label&&initial[s]<dd[seeds[s]]) { dd[seeds[s]]=initial[s];queue.push({initial[s],seeds[s]});}
  while(!queue.empty()){auto [d,v]=queue.top();queue.pop();if(d!=dd[v])continue;for(auto [w,c]:adj[v])if(d+c<dd[w]) {dd[w]=d+c;queue.push({d+c,w});}}
  for(I v=0;v<n;v++) if(dd[v]!=INT64_MAX)answer[v].push_back({dd[v],label});
 }
 for(I v=0;v<n;v++){
  std::sort(answer[v].begin(),answer[v].end());
  for(I j=0;j<k;j++) {auto expected=j<int(answer[v].size())?answer[v][j]:std::pair<D,I>{-1,-1};if(expected!=std::pair<D,I>{dist[v*k+j],out[v*k+j]}){std::cerr<<"mismatch "<<v<<" "<<j<<"\n";abort();}}
 }
 if(bench){auto end=std::chrono::steady_clock::now();std::cout<<"benchmark N="<<n<<" E="<<costs.size()<<" B="<<unique.size()<<" K="<<k<<" candidate ms "<<std::chrono::duration<double,std::milli>(mid-start).count()<<" full ms "<<std::chrono::duration<double,std::milli>(end-mid).count()<<"\n";}
}
int main(){
 std::mt19937 rng(883);
 for(int i=0;i<12000;i++){I n=1+rng()%50,k=1+rng()%20;std::vector<I> e,s,l;std::vector<D> c,w;for(I v=0;v<n;v++)for(I u=0;u<n;u++)if(rng()%9==0){e.push_back(v);e.push_back(u);c.push_back(i%7==0?MAX_COST-rng()%12:rng()%10);}for(int j=rng()%40;j>0;j--){s.push_back(rng()%n);l.push_back(rng()%24);w.push_back(i%7==0?MAX_COST-rng()%12:rng()%10);}check(n,e,c,s,l,w,k);}
 std::cout<<"12000 randomized oracle checks passed\n";
 I w=64,h=32,z=16,n=w*h*z;std::vector<I> e,s,l;std::vector<D> c,d;
 for(I i=0;i<n;i++){for(I delta:{1,w,w*h}) {I next=i+delta;if(next>=n||(delta==1&&i%w==w-1)||(delta==w&&(i/w)%h==h-1))continue;e.insert(e.end(),{i,next,next,i});c.insert(c.end(),{1,1});}}
 for(I label=0;label<64;label++)for(int k=0;k<10;k++){s.push_back(rng()%n);l.push_back(label);d.push_back(0);}
 for(I k:{4,8,16})check(n,e,c,s,l,d,k,true);
}

