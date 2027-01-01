#include "../break_graph.h"
#include <cassert>
#include <iostream>
#include <chrono>
#include <random>
int main(){
 std::mt19937 rng(2918);int checks=0;
 auto check=[&](bool b){++checks;assert(b);};
 for(int trial=0;trial<1000;++trial){
  int n=1+int(rng()%512);std::vector<int> off{0},edge;
  for(int i=0;i<n;++i){for(int j=0;j<3&&i;++j)if(rng()%3==0)edge.push_back(int(rng()%i));off.push_back(edge.size());}
  std::vector<uint8_t> state(n),oracle(n);int ev=int(rng()%n);oracle[ev]=1;
  bool changed=true;while(changed){changed=false;for(int i=0;i<n;++i)for(int j=off[i];j<off[i+1];++j)if(oracle[edge[j]]&&!oracle[i]){oracle[i]=1;changed=true;}}
  auto actual=mdbreak::propagate(off,edge,state,ev);check(actual==oracle);
  check(mdbreak::propagate(off,edge,actual,ev)==actual);
  check(mdbreak::propagate(off,edge,state,-1).empty());
  for(int i=0;i<n;++i)check(actual[i]<=1);
 }
 check(!mdbreak::valid({0,1},{0}));
 check(!mdbreak::valid({0,2},{0}));
 check(!mdbreak::valid({0,-1},{}));
 check(mdbreak::propagate({0,0},{},{2},0).empty());
 std::cout<<"checks="<<checks<<"\n";
}
