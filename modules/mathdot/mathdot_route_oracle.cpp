#include "mathdot_route_oracle.h"
#include "core/object/class_db.h"

using namespace mathdot_route;
void MathdotRouteOracle::_bind_methods(){
 ClassDB::bind_method(D_METHOD("configure","node_count","from","to","costs","landmarks"), &MathdotRouteOracle::configure);
 ClassDB::bind_method(D_METHOD("set_snapshot","base_costs","extra_from","extra_to","extra_costs"), &MathdotRouteOracle::set_snapshot,DEFVAL(PackedInt32Array()),DEFVAL(PackedInt32Array()),DEFVAL(PackedInt64Array()));
 ClassDB::bind_method(D_METHOD("find_path","from","to"), &MathdotRouteOracle::find_path);
}
bool MathdotRouteOracle::configure(int32_t n,const PackedInt32Array &from,const PackedInt32Array &to,const PackedInt64Array &costs,const PackedInt32Array &landmarks){
 if(n<1||n>MAX_N||from.size()>MAX_E||from.size()!=to.size()||from.size()!=costs.size()||landmarks.size()>MAX_K)return false;
 std::vector<Edge> e; e.reserve(from.size());
 for(int i=0;i<from.size();i++)e.push_back({from[i],to[i],costs[i]});
 std::vector<int> ls;for(int i=0;i<landmarks.size();i++)ls.push_back(landmarks[i]);
 return oracle.configure(n,e,ls);
}
bool MathdotRouteOracle::set_snapshot(const PackedInt64Array &costs,const PackedInt32Array &from,const PackedInt32Array &to,const PackedInt64Array &extra){
 if(costs.size()!=oracle.edge_count()||from.size()>MAX_E-oracle.edge_count()||from.size()!=to.size()||from.size()!=extra.size())return false;
 std::vector<I> c; c.reserve(costs.size());for(int i=0;i<costs.size();i++)c.push_back(costs[i]);
 std::vector<Edge> e; e.reserve(from.size());for(int i=0;i<from.size();i++)e.push_back({from[i],to[i],extra[i]});
 return oracle.set_snapshot(c,e);
}
Dictionary MathdotRouteOracle::find_path(int32_t from,int32_t to)const{
 Dictionary result;
 if(from<0||from>=oracle.node_count()||to<0||to>=oracle.node_count()){
  result["valid"]=false;return result;
 }
 mathdot_route::Result r=oracle.find(from,to);PackedInt32Array path,edges;
 path.resize(r.nodes.size());edges.resize(r.edges.size());
 for(int i=0;i<int(r.nodes.size());i++)path.set(i,r.nodes[i]);
 for(int i=0;i<int(r.edges.size());i++)edges.set(i,r.edges[i]);
 result["valid"]=true;result["reachable"]=r.reachable;result["cost"]=r.cost;
 result["nodes"]=path;result["edge_ids"]=edges;result["settled"]=r.settled;result["accelerated"]=r.accelerated;return result;
}
