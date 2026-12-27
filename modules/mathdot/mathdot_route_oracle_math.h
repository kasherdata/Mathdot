#pragma once
#include <algorithm>
#include <cstdint>
#include <cstddef>
#include <functional>
#include <queue>
#include <tuple>
#include <utility>
#include <vector>

namespace mathdot_route {
using I = int64_t;
constexpr I INF = I(1) << 60;
constexpr int MAX_N=65536, MAX_E=1000000, MAX_K=8, MAX_PORTALS=16;
constexpr I MAX_COST=1000000000;
struct Edge { int from, to; I cost; };
struct Arc { int to, edge; I cost; };
using Graph=std::vector<std::vector<Arc>>;
using Queue=std::priority_queue<std::tuple<I,I,int>,std::vector<std::tuple<I,I,int>>,std::greater<std::tuple<I,I,int>>>;
struct Result { bool reachable=false; I cost=-1; int settled=0; bool accelerated=false; std::vector<int> nodes, edges; };
inline bool valid_edge(const Edge &e,int n) { return e.from>=0 && e.from<n && e.to>=0 && e.to<n && e.cost>=0 && e.cost<=MAX_COST; }
inline Graph make_graph(int n,const std::vector<Edge>&e,bool reverse=false) {
 Graph g(n);
 for(int i=0;i<int(e.size());++i) if(e[i].cost>=0) {
  int a=reverse?e[i].to:e[i].from,b=reverse?e[i].from:e[i].to;
  g[a].push_back({b,i,e[i].cost});
 }
 return g;
}
inline std::vector<I> distances(const Graph &g,int s) {
 std::vector<I>d(g.size(),INF); Queue q; d[s]=0;q.emplace(0,0,s);
 while(!q.empty()) {
  auto [f,neg,u]=q.top();q.pop(); if(f!=d[u])continue;
  for(const Arc&a:g[u]) if(d[u]+a.cost<d[a.to]) {d[a.to]=d[u]+a.cost;q.emplace(d[a.to],-d[a.to],a.to);}
 }return d;
}
class Oracle {
 int n=0;
 std::vector<Edge> base, cheap;
 Graph live;
 std::vector<std::vector<I>> potentials, entries, transitions;
 bool accelerated=false;
 I h0(int x,int t)const {
  I h=0;for(const auto&p:potentials)h=std::max(h,p[x]-p[t]);return h;
 }
 std::vector<I> closure(int t)const {
  int m=int(cheap.size());std::vector<I> r(m);std::vector<bool> done(m);
  for(int i=0;i<m;i++)r[i]=cheap[i].cost+h0(cheap[i].to,t);
  for(int k=0;k<m;k++) {int at=-1;for(int i=0;i<m;i++)if(!done[i]&&(at<0||r[i]<r[at]))at=i;
   done[at]=true;for(int j=0;j<m;j++)r[j]=std::min(r[j],transitions[j][at]+r[at]);
  }return r;
 }
public:
 bool configure(int count,const std::vector<Edge>& edges,const std::vector<int>& landmarks) {
  if(count<1||count>MAX_N||edges.size()>MAX_E||landmarks.size()>MAX_K)return false;
  for(const auto&e:edges)if(!valid_edge(e,count))return false;
  for(int l:landmarks)if(l<0||l>=count)return false;
  Graph g=make_graph(count,edges),rev=make_graph(count,edges,true);
  std::vector<std::vector<I>> p;
  for(int l:landmarks)for(int direction=0;direction<2;direction++) {
   auto d=distances(direction?rev:g,l);I cap=0;
   for(I x:d)if(x!=INF)cap=std::max(cap,x);
   for(I&x:d)x=(direction?1:-1)*std::min(x,cap);
   p.push_back(std::move(d));
  }
  n=count;base=edges;live=std::move(g);potentials=std::move(p);cheap.clear();entries.clear();transitions.clear();accelerated=!potentials.empty();
  return true;
 }
 int node_count()const{return n;}
 int edge_count()const{return int(base.size());}
 // costs are in original edge order; -1 disables. Extra edges follow base IDs.
 // Snapshot replaces rather than modifies the previous snapshot.
 bool set_snapshot(const std::vector<I>& costs,const std::vector<Edge>& extras) {
  if(!n||costs.size()!=base.size()||extras.size()+base.size()>MAX_E)return false;
  auto next=base;std::vector<Edge> q;
  for(std::size_t i=0;i<costs.size();i++){I c=costs[i];if(c< -1||c>MAX_COST)return false;next[i].cost=c;if(c>=0&&c<base[i].cost)q.push_back(next[i]);}
  for(const auto&e:extras){if(!valid_edge(e,n))return false;next.push_back(e);q.push_back(e);}
  Graph g=make_graph(n,next);
  bool accel=!potentials.empty()&&q.size()<=MAX_PORTALS;
  std::vector<std::vector<I>> a,t;
  if(accel){
   int m=int(q.size());a.resize(m);t.resize(m);
   for(int i=0;i<m;i++) {a[i].resize(n);t[i].resize(m);
    for(int x=0;x<n;x++)a[i][x]=h0(x,q[i].from);
    for(int j=0;j<m;j++)t[i][j]=q[i].cost+h0(q[i].to,q[j].from);
   }
  } else q.clear();
  live=std::move(g);cheap=std::move(q);entries=std::move(a);transitions=std::move(t);accelerated=accel;
  return true;
 }
 // No partial paths; edge IDs disambiguate parallel arcs.
 Result find(int s,int t)const {
  Result out;if(s<0||s>=n||t<0||t>=n)return out;
  out.accelerated=accelerated;auto r=closure(t);
  auto h=[&](int x){if(!accelerated)return I(0);I v=h0(x,t);for(std::size_t i=0;i<r.size();i++)v=std::min(v,entries[i][x]+r[i]);return v;};
  std::vector<I>d(n,INF);std::vector<int> prev(n,-1),edge(n,-1);Queue q;d[s]=0;q.emplace(h(s),0,s);
  while(!q.empty()){
   auto [f,neg,u]=q.top();q.pop();I c=-neg;if(c!=d[u])continue;
   ++out.settled;if(u==t){
    out.reachable=true;out.cost=c;
    for(int x=t;x!=s;x=prev[x]){out.nodes.push_back(x);out.edges.push_back(edge[x]);}
    out.nodes.push_back(s);std::reverse(out.nodes.begin(),out.nodes.end());std::reverse(out.edges.begin(),out.edges.end());return out;
   }
   for(const Arc&a:live[u])if(c+a.cost<d[a.to]){d[a.to]=c+a.cost;prev[a.to]=u;edge[a.to]=a.edge;q.emplace(d[a.to]+h(a.to),-d[a.to],a.to);}
  }return out;
 }
};
}
