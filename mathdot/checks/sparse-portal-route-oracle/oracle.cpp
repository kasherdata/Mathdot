#include "../../../modules/mathdot/mathdot_route_oracle_math.h"
#include <cassert>
#include <iostream>
#include <random>
using namespace mathdot_route;
int main(){
 std::mt19937 rng(7718);
 auto rnd=[&](int n){return int(rng()%n);};
 int comparisons=0;
 for(int trial=0;trial<500;trial++){
  int n=6+rnd(28);std::vector<Edge> e,extra;
  for(int u=0;u<n;u++)for(int v=0;v<n;v++)if(u!=v&&rnd(10)<2)e.push_back({u,v,rnd(20)});
  Oracle o;assert(o.configure(n,e,{0,1,2,3}));
  std::vector<I> costs;for(auto a:e)costs.push_back(rnd(8)==0?-1:rnd(30));
  for(int i=0;i<trial%21;i++)extra.push_back({rnd(n),rnd(n),rnd(10)});
  assert(o.set_snapshot(costs,extra));
  auto live=e;for(std::size_t i=0;i<e.size();i++)live[i].cost=costs[i];live.insert(live.end(),extra.begin(),extra.end());
  for(int query=0;query<12;query++){
   int s=rnd(n),t=rnd(n);std::vector<I>d(n,INF);d[s]=0;
   for(int k=0;k<n-1;k++)for(auto a:live)if(a.cost>=0&&d[a.from]!=INF)d[a.to]=std::min(d[a.to],d[a.from]+a.cost);
   Result r=o.find(s,t);
   assert(r.reachable==(d[t]!=INF));if(r.reachable){assert(r.cost==d[t]);assert(r.nodes.front()==s&&r.nodes.back()==t);assert(r.nodes.size()==r.edges.size()+1);I sum=0;
    for(std::size_t j=0;j<r.edges.size();j++){auto a=live[r.edges[j]];assert(a.from==r.nodes[j]&&a.to==r.nodes[j+1]&&a.cost>=0);sum+=a.cost;}
    assert(sum==r.cost);
   } comparisons++;
  }
  auto before=o.find(0,1);assert(!o.set_snapshot(costs,{{n,0,0}}));auto after=o.find(0,1);assert(before.cost==after.cost);
 }
 Oracle o;assert(o.configure(2,{{0,1,10}},{0,1}));std::vector<Edge> many(17,{0,1,0});
 assert(o.set_snapshot({10},many));auto r=o.find(0,1);assert(r.cost==0&&!r.accelerated);
 std::cout<<comparisons<<" Bellman-Ford comparisons passed\n";
}
