#pragma once
#include "outfit_core.h"
#include <cfenv>
#include <limits>
#include <numeric>
#include <set>
#include <string>
#if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__ > 0)
#error "Outfit QA needs IEEE finite/rounding semantics, not fast-math"
#endif
namespace mathdot_outfit_stage2 {
using mathdot_outfit::V3;
using mathdot_outfit::Tri;
using mathdot_outfit::bounded;
using mathdot_outfit::valid_face;
using Triangle = std::array<V3,3>;
constexpr size_t MAX_VERTICES=250000, MAX_FACES=200000, MAX_LAYERS=8;
constexpr double FLOOR=1e-300;
// Every interval operation encloses the exact operation on represented inputs.
// Inflate rounded near-zero operations to a normal floor to avoid relying on subnormals.
inline double dn(double x){return std::abs(x)<FLOOR ? -FLOOR : std::nextafter(x,-std::numeric_limits<double>::infinity());}
inline double up(double x){return std::abs(x)<FLOOR ? FLOOR : std::nextafter(x,std::numeric_limits<double>::infinity());}
struct I { double lo=0,hi=0; I()=default; explicit I(double x):lo(x),hi(x){} I(double a,double b):lo(a),hi(b){} bool zero()const{return lo==0&&hi==0;} };
inline I neg(I a){return {-a.hi,-a.lo};}
inline I add(I a,I b){if(a.zero())return b;if(b.zero())return a;if(a.lo==a.hi&&b.lo==b.hi&&a.lo==-b.lo)return I(0);return {dn(a.lo+b.lo),up(a.hi+b.hi)};}
inline I sub(I a,I b){return add(a,neg(b));}
inline I mul(I a,I b){if(a.zero()||b.zero())return I(0);if(a.lo==1&&a.hi==1)return b;if(b.lo==1&&b.hi==1)return a;double p[]={a.lo*b.lo,a.lo*b.hi,a.hi*b.lo,a.hi*b.hi};return{dn(*std::min_element(p,p+4)),up(*std::max_element(p,p+4))};}
inline I sq(I a){double hi=std::max(a.lo*a.lo,a.hi*a.hi);double low=(a.lo<=0&&a.hi>=0)?0:std::max(0.,dn(std::min(a.lo*a.lo,a.hi*a.hi)));return{low,std::max(0.,up(hi))};}
// 2 denotes indeterminate; zero only when exactly established.
inline int sign(I a){return a.lo>0?1:a.hi<0?-1:a.zero()?0:2;}
struct IV{I x,y,z;};
inline IV iv(V3 p){return{I(p.x),I(p.y),I(p.z)};}
inline IV add(IV a,IV b){return{add(a.x,b.x),add(a.y,b.y),add(a.z,b.z)};}
inline IV sub(IV a,IV b){return{sub(a.x,b.x),sub(a.y,b.y),sub(a.z,b.z)};}
inline IV mul(IV a,I b){return{mul(a.x,b),mul(a.y,b),mul(a.z,b)};}
inline I dot(IV a,IV b){return add(add(mul(a.x,b.x),mul(a.y,b.y)),mul(a.z,b.z));}
inline I norm2(IV a){return add(add(sq(a.x),sq(a.y)),sq(a.z));}
inline IV cross(IV a,IV b){return{sub(mul(a.y,b.z),mul(a.z,b.y)),sub(mul(a.z,b.x),mul(a.x,b.z)),sub(mul(a.x,b.y),mul(a.y,b.x))};}
inline IV d(V3 a,V3 b){return sub(iv(a),iv(b));}
inline bool same(V3 a,V3 b){return a.x==b.x&&a.y==b.y&&a.z==b.z;}
inline double comp(V3 p,int k){return k==0?p.x:k==1?p.y:p.z;}
inline bool strict(int s){return s==1||s==-1;}
inline bool opposite(int a,int b){return strict(a)&&strict(b)&&a==-b;}
inline bool all_same_strict(int a,int b,int c){return strict(a)&&a==b&&b==c;}
inline bool mixed_strict(int a,int b,int c){return (a==1||b==1||c==1)&&(a==-1||b==-1||c==-1);}
inline int orient(V3 a,V3 b,V3 c,V3 p){return sign(dot(cross(d(b,a),d(c,a)),d(p,a)));}
inline int orient2(V3 a,V3 b,V3 c,int drop){
 int i=(drop+1)%3,j=(drop+2)%3;
 I bi=sub(I(comp(b,i)),I(comp(a,i))),bj=sub(I(comp(b,j)),I(comp(a,j)));
 I ci=sub(I(comp(c,i)),I(comp(a,i))),cj=sub(I(comp(c,j)),I(comp(a,j)));
 return sign(sub(mul(bi,cj),mul(bj,ci)));
}
inline bool numeric_environment(){return std::numeric_limits<double>::is_iec559&&std::fegetround()==FE_TONEAREST;}
inline bool valid_triangle(const Triangle&t){if(!bounded(t[0])||!bounded(t[1])||!bounded(t[2]))return false;return norm2(cross(d(t[1],t[0]),d(t[2],t[0]))).lo>1e-24;}
inline bool separated_axis(IV axis,const Triangle&a,const Triangle&b,double gap){I n=norm2(axis);if(!(n.hi>0)||!std::isfinite(n.hi))return false;
 double alo=std::numeric_limits<double>::infinity(), ahi=-alo,blo=alo,bhi=-alo;for(int k=0;k<3;k++){I x=dot(axis,d(a[k],a[0])),y=dot(axis,d(b[k],a[0]));alo=std::min(alo,x.lo);ahi=std::max(ahi,x.hi);blo=std::min(blo,y.lo);bhi=std::max(bhi,y.hi);}double g=std::max(sub(I(blo),I(ahi)).lo,sub(I(alo),I(bhi)).lo);return g>0&&sq(I(g)).lo>mul(sq(I(gap)),n).hi;}
inline bool cert_separated(const Triangle&a,const Triangle&b,double gap){for(V3 axis: {V3{1,0,0},V3{0,1,0},V3{0,0,1}})if(separated_axis(iv(axis),a,b,gap))return true;
 IV ea[3],eb[3];for(int k=0;k<3;k++){ea[k]=d(a[(k+1)%3],a[k]);eb[k]=d(b[(k+1)%3],b[k]);}IV na=cross(ea[0],ea[1]),nb=cross(eb[0],eb[1]);if(separated_axis(na,a,b,gap)||separated_axis(nb,a,b,gap))return true;
 for(int k=0;k<3;k++){if(separated_axis(cross(na,ea[k]),a,b,gap)||separated_axis(cross(nb,eb[k]),a,b,gap))return true;for(int j=0;j<3;j++)if(separated_axis(cross(ea[k],eb[j]),a,b,gap))return true;}return false;}
// Proper edge-face crossing, or a mathematically safe miss. Boundary/indeterminate cases are not guessed.
enum class Hit { MISS, PROPER, UNKNOWN };
inline Hit segment_hit(V3 p,V3 q,const Triangle&t){Triangle line={p,q,p};if(cert_separated(line,t,0))return Hit::MISS;int a=orient(t[0],t[1],t[2],p),b=orient(t[0],t[1],t[2],q);if(strict(a)&&a==b)return Hit::MISS;if(!opposite(a,b))return Hit::UNKNOWN;int x=orient(p,q,t[0],t[1]),y=orient(p,q,t[1],t[2]),z=orient(p,q,t[2],t[0]);if(all_same_strict(x,y,z))return Hit::PROPER;if(mixed_strict(x,y,z))return Hit::MISS;return Hit::UNKNOWN;}
inline bool same_axis_plane(const Triangle&a,const Triangle&b,int k){double v=comp(a[0],k);for(int j=0;j<3;j++)if(comp(a[j],k)!=v||comp(b[j],k)!=v)return false;return true;}
inline bool axis_segment_contains(V3 a,V3 b,V3 p){int dir=-1;for(int k=0;k<3;k++){if(comp(a,k)!=comp(b,k)){if(dir!=-1)return false;dir=k;}else if(comp(p,k)!=comp(a,k))return false;}return dir!=-1&&comp(p,dir)>=std::min(comp(a,dir),comp(b,dir))&&comp(p,dir)<=std::max(comp(a,dir),comp(b,dir));}
inline bool strict_inside2(const Triangle&t,V3 p,int k){return all_same_strict(orient2(t[0],t[1],p,k),orient2(t[1],t[2],p,k),orient2(t[2],t[0],p,k));}
inline bool proven_contact(const Triangle&a,const Triangle&b){for(int i=0;i<3;i++)for(int j=0;j<3;j++)if(same(a[i],b[j]))return true;for(int i=0;i<3;i++){if(segment_hit(a[i],a[(i+1)%3],b)==Hit::PROPER||segment_hit(b[i],b[(i+1)%3],a)==Hit::PROPER)return true;}
 for(int k=0;k<3;k++)if(same_axis_plane(a,b,k)){for(int i=0;i<3;i++){if(strict_inside2(a,b[i],k)||strict_inside2(b,a[i],k))return true;for(int j=0;j<3;j++){V3 p=a[i],q=a[(i+1)%3],r=b[j],s=b[(j+1)%3];if(opposite(orient2(p,q,r,k),orient2(p,q,s,k))&&opposite(orient2(r,s,p,k),orient2(r,s,q,k)))return true;if(axis_segment_contains(p,q,r)||axis_segment_contains(p,q,s)||axis_segment_contains(r,s,p)||axis_segment_contains(r,s,q))return true;}}}
 return false;}
// An upper distance witness uses a point exactly in a segment/triangle, even though
// the selected interpolation parameter is just an ordinary closest-point heuristic.
inline IV segment_point(V3 a,V3 b,double t){return add(iv(a),mul(d(b,a),I(t)));}
inline bool witness_close(IV a,IV b,double gap){return gap>0&&norm2(sub(a,b)).hi<sq(I(gap)).lo;}
inline bool point_edge_close(V3 p,V3 a,V3 b,double gap){V3 u=b-a;double den=u.dot(u);if(!(den>0))return false;double t=std::clamp((p-a).dot(u)/den,0.,1.);return witness_close(iv(p),segment_point(a,b,t),gap);}
inline bool point_tri_close(V3 p,const Triangle&t,double gap){for(int k=0;k<3;k++)if(point_edge_close(p,t[k],t[(k+1)%3],gap))return true;V3 u=t[1]-t[0],v=t[2]-t[0],w=p-t[0];double a=u.dot(u),b=u.dot(v),c=v.dot(v),r=w.dot(u),s=w.dot(v),den=a*c-b*b;if(!(den>0))return false;double x=(r*c-s*b)/den,y=(s*a-r*b)/den;if(!std::isfinite(x)||!std::isfinite(y)||x<0||y<0||add(I(x),I(y)).hi>1)return false;IV q=add(add(iv(t[0]),mul(d(t[1],t[0]),I(x))),mul(d(t[2],t[0]),I(y)));return witness_close(iv(p),q,gap);}
inline bool edge_edge_close(V3 a,V3 b,V3 p,V3 q,double gap){V3 u=b-a,v=q-p,w=a-p;double aa=u.dot(u),bb=u.dot(v),cc=v.dot(v),dd=u.dot(w),ee=v.dot(w),den=aa*cc-bb*bb;if(!(den>0))return false;double s=(bb*ee-cc*dd)/den,t=(aa*ee-bb*dd)/den;if(!std::isfinite(s)||!std::isfinite(t)||s<0||s>1||t<0||t>1)return false;return witness_close(segment_point(a,b,s),segment_point(p,q,t),gap);}
enum class Pair { CLEAR, CONTACT, TOO_CLOSE, UNKNOWN, ADJACENT_OK };
inline Pair assess_pair(const Triangle&a,const Triangle&b,double gap){if(!std::isfinite(gap)||gap<0||gap>.1||!valid_triangle(a)||!valid_triangle(b)||!numeric_environment())return Pair::UNKNOWN;if(cert_separated(a,b,gap))return Pair::CLEAR;if(proven_contact(a,b))return Pair::CONTACT;if(gap>0){for(int i=0;i<3;i++){if(point_tri_close(a[i],b,gap)||point_tri_close(b[i],a,gap))return Pair::TOO_CLOSE;for(int j=0;j<3;j++)if(edge_edge_close(a[i],a[(i+1)%3],b[j],b[(j+1)%3],gap))return Pair::TOO_CLOSE;}}return Pair::UNKNOWN;}
inline Pair adjacent_pair(const Triangle&a,const Triangle&b,Tri ia,Tri ib){int shared[3],n=0,aa[2]={},bb[2]={},an=0,bn=0;for(int i=0;i<3;i++){bool hit=false;for(int j=0;j<3;j++)if(ia[i]==ib[j]){hit=true;shared[n++]=i;if(!same(a[i],b[j]))return Pair::UNKNOWN;break;}if(!hit&&an<2)aa[an++]=i;}for(int j=0;j<3;j++){bool hit=false;for(int i=0;i<3;i++)if(ib[j]==ia[i])hit=true;if(!hit&&bn<2)bb[bn++]=j;}
 if(n==3)return Pair::CONTACT;
 if(n==0)return Pair::UNKNOWN;
 if(n==2){V3 p=a[shared[0]],q=a[shared[1]],r=a[aa[0]],s=b[bb[0]];if(strict(orient(a[0],a[1],a[2],s)))return Pair::ADJACENT_OK;for(int k=0;k<3;k++){int x=orient2(p,q,r,k),y=orient2(p,q,s,k);if(opposite(x,y))return Pair::ADJACENT_OK;if(strict(x)&&x==y&&same_axis_plane(a,b,k))return Pair::CONTACT;}return Pair::UNKNOWN;}
 V3 p=a[shared[0]],u=a[aa[0]]-p,v=a[aa[1]]-p,w=b[bb[0]]-p,z=b[bb[1]]-p;V3 axes[]={V3{1,0,0},V3{0,1,0},V3{0,0,1},u-w,u-z,v-w,v-z,u+v-w-z};for(V3 axis:axes){int x=sign(dot(iv(axis),d(a[aa[0]],p))),y=sign(dot(iv(axis),d(a[aa[1]],p))),r=sign(dot(iv(axis),d(b[bb[0]],p))),s=sign(dot(iv(axis),d(b[bb[1]],p)));if(strict(x)&&x==y&&r==s&&opposite(x,r))return Pair::ADJACENT_OK;}
 // Closest-point convex-hull witness proposal for strict cone separation.
 // Existence requires an axis with positive projection on all four rays
 // (two reflected). If their hull excludes zero, the closest point lies
 // on a vertex, edge or triangular face. These approximate candidates are
 // never trusted without the same strict outward interval predicates.
 auto accepts=[&](V3 axis){
  if(!axis.finite())return false;
  int ap=sign(dot(iv(axis),d(a[aa[0]],p))),aq=sign(dot(iv(axis),d(a[aa[1]],p)));
  int bp=sign(dot(iv(axis),d(b[bb[0]],p))),bq=sign(dot(iv(axis),d(b[bb[1]],p)));
  return strict(ap)&&ap==aq&&bp==bq&&opposite(ap,bp);
 };
 V3 rays[]={u,v,w*(-1),z*(-1)};
 for(V3 &ray:rays){double len=ray.norm();if(!(len>0)||!std::isfinite(len))return Pair::UNKNOWN;ray=ray*(1/len);}
 for(V3 ray:rays)if(accepts(ray))return Pair::ADJACENT_OK;
 for(int i=0;i<4;i++)for(int j=i+1;j<4;j++){
  V3 x=rays[i],e=rays[j]-x;double den=e.dot(e);
  if(den>0){double t=std::clamp(-x.dot(e)/den,0.,1.);if(accepts(x+e*t))return Pair::ADJACENT_OK;}
  for(int k=j+1;k<4;k++){
   V3 f=rays[k]-x;double aa0=e.dot(e),bb0=e.dot(f),cc0=f.dot(f),rr=-x.dot(e),ss=-x.dot(f),det0=aa0*cc0-bb0*bb0;
   if(det0>0){double a0=(rr*cc0-ss*bb0)/det0,b0=(ss*aa0-rr*bb0)/det0;
    if(a0>=0&&b0>=0&&a0+b0<=1&&accepts(x+e*a0+f*b0))return Pair::ADJACENT_OK;
   }
  }
 }
 for(int x=-2;x<=2;x++)for(int y=-2;y<=2;y++)for(int zz=-2;zz<=2;zz++){if(x==0&&y==0&&zz==0)continue;V3 axis={double(x),double(y),double(zz)};int ap=sign(dot(iv(axis),d(a[aa[0]],p))),aq=sign(dot(iv(axis),d(a[aa[1]],p))),bp=sign(dot(iv(axis),d(b[bb[0]],p))),bq=sign(dot(iv(axis),d(b[bb[1]],p)));if(strict(ap)&&ap==aq&&bp==bq&&opposite(ap,bp))return Pair::ADJACENT_OK;}
 return Pair::UNKNOWN;}
struct Box { V3 low,high; };
inline Box box(const Triangle&t){Box b{t[0],t[0]};for(V3 p:t){b.low={std::min(b.low.x,p.x),std::min(b.low.y,p.y),std::min(b.low.z,p.z)};b.high={std::max(b.high.x,p.x),std::max(b.high.y,p.y),std::max(b.high.z,p.z)};}return b;}
inline Box merge(Box a,Box b){return {{std::min(a.low.x,b.low.x),std::min(a.low.y,b.low.y),std::min(a.low.z,b.low.z)},{std::max(a.high.x,b.high.x),std::max(a.high.y,b.high.y),std::max(a.high.z,b.high.z)}};}
inline bool box_disjoint(Box a,Box b,double gap){for(int k=0;k<3;k++)if(sub(I(comp(b.low,k)),I(comp(a.high,k))).lo>gap||sub(I(comp(a.low,k)),I(comp(b.high,k))).lo>gap)return true;return false;}
struct Mesh { std::vector<V3> vertices;std::vector<Tri> faces;std::vector<int> canonical_ids; };
struct Node { Box bounds;int lo=0,hi=0,left=-1,right=-1;bool leaf()const{return left<0;} };
struct Prepared {
 const Mesh *mesh=nullptr;std::vector<int> ids,order;std::vector<Tri> canonical;std::vector<Box> boxes;std::vector<Node> nodes;
 Triangle face(int f)const{Tri t=mesh->faces[f];return{mesh->vertices[t[0]],mesh->vertices[t[1]],mesh->vertices[t[2]]};}
 int tree(int lo,int hi){Box b=boxes[order[lo]];for(int i=lo+1;i<hi;i++)b=merge(b,boxes[order[i]]);int n=int(nodes.size());nodes.push_back({b,lo,hi,-1,-1});if(hi-lo<=8)return n;V3 e=b.high-b.low;int k=e.x>=e.y&&e.x>=e.z?0:e.y>=e.z?1:2;int mid=lo+(hi-lo)/2;
 std::nth_element(order.begin()+lo,order.begin()+mid,order.begin()+hi,[&](int a,int c){double x=comp(boxes[a].low,k)+comp(boxes[a].high,k),y=comp(boxes[c].low,k)+comp(boxes[c].high,k);return x!=y?x<y:a<c;});int l=tree(lo,mid),r=tree(mid,hi);nodes[n].left=l;nodes[n].right=r;return n;}
 bool prepare(const Mesh&m){mesh=&m;size_t n=m.vertices.size(),nf=m.faces.size();if(!numeric_environment()||n<3||n>MAX_VERTICES||nf==0||nf>MAX_FACES||(!m.canonical_ids.empty()&&m.canonical_ids.size()!=n))return false;ids.resize(n);std::vector<int> first(n,-1);std::vector<bool> used(n,false);for(size_t j=0;j<n;j++){if(!bounded(m.vertices[j]))return false;int id=m.canonical_ids.empty()?int(j):m.canonical_ids[j];if(id<0||size_t(id)>=n)return false;ids[j]=id;if(first[id]>=0&&!same(m.vertices[j],m.vertices[first[id]]))return false;first[id]=int(j);}canonical.reserve(nf);boxes.reserve(nf);
 for(size_t i=0;i<nf;i++){Tri t=m.faces[i];if(!valid_face(t,n)||!valid_triangle(face(int(i))))return false;Tri c={ids[t[0]],ids[t[1]],ids[t[2]]};if(c[0]==c[1]||c[1]==c[2]||c[0]==c[2])return false;for(int k:t)used[k]=true;canonical.push_back(c);boxes.push_back(box(face(int(i))));}for(bool u:used)if(!u)return false;order.resize(nf);std::iota(order.begin(),order.end(),0);nodes.reserve(nf*2);tree(0,int(nf));return true;}
};
struct Chart {int body_face=-1,region=-1;std::array<V3,3> bary;std::array<double,3> offset={};};
struct Layer {Mesh mesh;std::vector<Chart> charts;};
struct Options {double body_gap=.001,layer_gap=.001,self_gap=0,chart_gap=.001,match_tolerance=.0003;uint64_t max_pairs=2000000,max_nodes=8000000,max_ray_tests=2000000;};
struct Issue {int mesh_a=-1,mesh_b=-1,face_a=-1,face_b=-1;Pair outcome=Pair::UNKNOWN;};
struct Report {bool ok=false,body_closed=false,exterior_checked=false,paired_chart_gap_certified=false,orientation_checked=false,budget_exhausted=false;const char *reason="not run";uint64_t leaf_pair_visits=0,pair_tests=0,node_visits=0,ray_tests=0,box_pruned=0,clear_pairs=0,adjacent_pairs=0,contact_pairs=0,close_pairs=0,unknown_pairs=0,chart_pairs=0,exterior_components=0;std::vector<Issue> issues;};
inline bool gap_valid(double g){return std::isfinite(g)&&g>=0&&g<=.1;}
inline bool valid_options(const Options&o){return gap_valid(o.body_gap)&&gap_valid(o.layer_gap)&&gap_valid(o.self_gap)&&gap_valid(o.chart_gap)&&std::isfinite(o.match_tolerance)&&o.match_tolerance>=1e-7&&o.match_tolerance<=.001&&o.max_pairs>0&&o.max_pairs<=2000000&&o.max_nodes>0&&o.max_nodes<=8000000&&o.max_ray_tests>0&&o.max_ray_tests<=2000000;}
inline bool tick(uint64_t&c,uint64_t limit,Report&r){if(c>=limit){r.budget_exhausted=true;return false;}++c;return true;}
inline bool share_id(Tri a,Tri b){for(int i:a)for(int j:b)if(i==j)return true;return false;}
inline bool record(Report&r,int la,int lb,int i,int j,Pair p){switch(p){case Pair::CLEAR:++r.clear_pairs;return true;case Pair::ADJACENT_OK:++r.adjacent_pairs;return true;case Pair::CONTACT:++r.contact_pairs;break;case Pair::TOO_CLOSE:++r.close_pairs;break;default:++r.unknown_pairs;break;}if(r.issues.size()<32)r.issues.push_back({la,lb,i,j,p});return false;}
inline bool scan(const Prepared&a,const Prepared&b,bool self,double gap,Report&r,const Options&o,int la,int lb){bool ok=true;std::vector<std::pair<int,int>> todo={{0,0}};while(!todo.empty()){auto ij=todo.back();todo.pop_back();if(!tick(r.node_visits,o.max_nodes,r))return false;const Node&x=a.nodes[ij.first],&y=b.nodes[ij.second];if(box_disjoint(x.bounds,y.bounds,gap)){++r.box_pruned;continue;}
 if(self&&ij.first==ij.second&&!x.leaf()){todo.push_back({x.left,x.left});todo.push_back({x.left,x.right});todo.push_back({x.right,x.right});continue;}
 if(x.leaf()&&y.leaf()){for(int i=x.lo;i<x.hi;i++)for(int j=y.lo;j<y.hi;j++){if(self&&ij.first==ij.second&&j<=i)continue;if(!tick(r.leaf_pair_visits,o.max_pairs,r))return false;int af=a.order[i],bf=b.order[j];if(box_disjoint(a.boxes[af],b.boxes[bf],gap)){++r.box_pruned;continue;}++r.pair_tests;Triangle at=a.face(af),bt=b.face(bf);Pair p=self&&share_id(a.canonical[af],b.canonical[bf])?adjacent_pair(at,bt,a.canonical[af],b.canonical[bf]):assess_pair(at,bt,gap);if(!record(r,la,lb,af,bf,p))ok=false;}continue;}
 if(!x.leaf()&&(y.leaf()||x.hi-x.lo>=y.hi-y.lo)){todo.push_back({x.left,ij.second});todo.push_back({x.right,ij.second});}else{todo.push_back({ij.first,y.left});todo.push_back({ij.first,y.right});}}
 return ok;}
// A closed simple shell requires self QA separately. This checks topology and outward orientation.
inline bool shell_topology(const Prepared&p){using Edge=std::pair<int,int>;struct Inc{int f,k;bool forward;};std::map<Edge,std::vector<Inc>> edges;std::map<int,std::vector<int>> incident;int nf=int(p.canonical.size());std::vector<Tri> adj(nf,Tri{-1,-1,-1});
 for(int f=0;f<nf;f++){Tri t=p.canonical[f];for(int k=0;k<3;k++){int a=t[k],b=t[(k+1)%3];incident[a].push_back(f);auto&v=edges[{std::min(a,b),std::max(a,b)}];v.push_back({f,k,a<b});if(v.size()>2)return false;}}
 for(const auto&e:edges){const auto&v=e.second;if(v.size()!=2||v[0].forward==v[1].forward)return false;adj[v[0].f][v[0].k]=v[1].f;adj[v[1].f][v[1].k]=v[0].f;}
 std::vector<bool> seen(nf,false);std::vector<int> queue={0};seen[0]=true;for(size_t i=0;i<queue.size();i++)for(int j:adj[queue[i]])if(!seen[j]){seen[j]=true;queue.push_back(j);}if(queue.size()!=size_t(nf))return false;
 std::vector<int> stamp(nf,-1);int token=0;for(const auto&link:incident){int v=link.first;++token;queue={link.second.front()};stamp[queue[0]]=token;for(size_t i=0;i<queue.size();i++){int f=queue[i];Tri t=p.canonical[f];for(int k=0;k<3;k++)if(t[k]==v||t[(k+1)%3]==v){int j=adj[f][k];if(stamp[j]!=token){stamp[j]=token;queue.push_back(j);}}}if(queue.size()!=link.second.size())return false;}
 V3 base=p.mesh->vertices[0];I volume(0);for(int f=0;f<nf;f++){Triangle t=p.face(f);volume=add(volume,dot(d(t[0],base),cross(d(t[1],base),d(t[2],base))));}return volume.hi<0; // Godot clockwise outward winding.
}
enum class Side { OUTSIDE,INSIDE,UNKNOWN };
inline Side point_side(const Prepared&shell,V3 p,Report&r,const Options&o){Box bounds=shell.nodes[0].bounds;for(int k=0;k<3;k++)if(comp(p,k)<comp(bounds.low,k)||comp(p,k)>comp(bounds.high,k))return Side::OUTSIDE;double extent=std::max({std::abs(bounds.low.x),std::abs(bounds.low.y),std::abs(bounds.low.z),std::abs(bounds.high.x),std::abs(bounds.high.y),std::abs(bounds.high.z),std::abs(p.x),std::abs(p.y),std::abs(p.z),1.});
 // Deterministic non-axis directions; a ray through a boundary or ambiguous predicate is discarded.
 const V3 directions[]={ {1,.173,.379},{-1,.293,.157},{.337,1,.191},{.271,-1,.419},{.113,.311,1},{.199,.431,-1},{1,-.383,.271},{-1,-.153,.397},{.419,1,-.187},{.127,-1,-.373},{-.311,.239,1},{-.397,-.113,-1} };
 for(V3 dir:directions){V3 q=p+dir*(4*extent+4);Box ray=box(Triangle{p,q,p});bool outside=false;for(int k=0;k<3;k++)outside|=comp(q,k)<comp(bounds.low,k)||comp(q,k)>comp(bounds.high,k);if(!outside)continue;int hits=0;bool good=true;std::vector<int> todo={0};while(!todo.empty()&&good){int i=todo.back();todo.pop_back();if(!tick(r.node_visits,o.max_nodes,r))return Side::UNKNOWN;const Node&n=shell.nodes[i];if(box_disjoint(ray,n.bounds,0))continue;if(!n.leaf()){todo.push_back(n.left);todo.push_back(n.right);continue;}for(int k=n.lo;k<n.hi;k++){int f=shell.order[k];if(box_disjoint(ray,shell.boxes[f],0))continue;if(!tick(r.ray_tests,o.max_ray_tests,r))return Side::UNKNOWN;Hit h=segment_hit(p,q,shell.face(f));if(h==Hit::UNKNOWN){good=false;break;}if(h==Hit::PROPER)++hits;}}if(good)return hits%2?Side::INSIDE:Side::OUTSIDE;}
 return Side::UNKNOWN;}
// Check one witness per connected garment component, only AFTER certified disjointness from body.
inline bool exterior_components(const Prepared&body,const Prepared&layer,Report&r,const Options&o){int nf=int(layer.canonical.size());std::vector<int> parent(nf),first(layer.mesh->vertices.size(),-1);std::iota(parent.begin(),parent.end(),0);auto find=[&](int a){while(parent[a]!=a){parent[a]=parent[parent[a]];a=parent[a];}return a;};for(int f=0;f<nf;f++)for(int id:layer.canonical[f]){if(first[id]>=0){int x=find(f),y=find(first[id]);if(x!=y)parent[x]=y;}else first[id]=f;}std::vector<bool> seen(nf,false);for(int f=0;f<nf;f++){int k=find(f);if(seen[k])continue;seen[k]=true;Side side=point_side(body,layer.face(f)[0],r,o);if(side!=Side::OUTSIDE)return false;++r.exterior_components;}return true;}
inline bool chart_valid(const Mesh&body,const std::vector<int>&regions,const Chart&c,const Triangle&t,double tolerance){if(c.body_face<0||size_t(c.body_face)>=body.faces.size()||c.region<0||regions[c.body_face]!=c.region)return false;Tri f=body.faces[c.body_face];mathdot_outfit::Frame frame;if(!mathdot_outfit::make_frame(body.vertices,f,frame))return false;Triangle base={body.vertices[f[0]],body.vertices[f[1]],body.vertices[f[2]]};Triangle nominal;
 for(int j=0;j<3;j++){V3 b=c.bary[j];double sum=b.x+b.y+b.z,h=c.offset[j];if(!b.finite()||std::min({b.x,b.y,b.z})<0||std::max({b.x,b.y,b.z})>1||std::abs(sum-1)>1e-6||!std::isfinite(h)||h<0||h>.75)return false;nominal[j]=(base[0]*b.x+base[1]*b.y+base[2]*b.z)*(1/sum);V3 expected=nominal[j]+frame.z*h;if((t[j]-expected).norm()>tolerance)return false;}
 IV n=cross(d(base[2],base[0]),d(base[1],base[0]));return dot(cross(d(nominal[2],nominal[0]),d(nominal[1],nominal[0])),n).lo>0&&dot(cross(d(t[2],t[0]),d(t[1],t[0])),n).lo>0;}
inline bool same_chart(const Chart&a,const Chart&b){if(a.body_face!=b.body_face||a.region!=b.region)return false;for(int k=0;k<3;k++)if(!same(a.bary[k],b.bary[k]))return false;return true;}
inline bool chart_order(const Mesh&body,const Chart&a,const Chart&b,const Triangle&inner,const Triangle&outer,double gap){if(!same_chart(a,b))return false;Tri f=body.faces[a.body_face];IV n=cross(d(body.vertices[f[2]],body.vertices[f[0]]),d(body.vertices[f[1]],body.vertices[f[0]]));I rhs=mul(sq(I(gap)),norm2(n));for(int j=0;j<3;j++){if(!(b.offset[j]>a.offset[j]))return false;I v=dot(n,d(outer[j],inner[j]));if(!(v.lo>0&&sq(I(v.lo)).lo>rhs.hi))return false;}return true;}
inline Report audit_rest(const Mesh&body,const std::vector<int>&regions,const std::vector<Layer>&layers,const Options&o=Options(),bool require_layer_charts=true){Report r;if(!valid_options(o)||layers.empty()||layers.size()>MAX_LAYERS||regions.size()!=body.faces.size()){r.reason="invalid QA options, layer count, or body regions";return r;}for(int x:regions)if(x<0){r.reason="invalid body region";return r;}Prepared pb;if(!pb.prepare(body)){r.reason="invalid or degenerate body geometry/seam";return r;}std::vector<Prepared> pl(layers.size());size_t nv=0,nf=0;for(size_t i=0;i<layers.size();i++){if(layers[i].mesh.vertices.size()>MAX_VERTICES-nv||layers[i].mesh.faces.size()>MAX_FACES-nf||!pl[i].prepare(layers[i].mesh)){r.reason="invalid or bounded garment geometry/seam";return r;}nv+=layers[i].mesh.vertices.size();nf+=layers[i].mesh.faces.size();}if(!shell_topology(pb)){r.reason="body must be outward-oriented one-component closed two-manifold";return r;}if(!scan(pb,pb,true,0,r,o,-1,-1)){r.reason="body self contact or unresolved body shell";return r;}r.body_closed=true;
 bool clean=true;for(size_t i=0;i<layers.size();i++){if(!scan(pl[i],pl[i],true,o.self_gap,r,o,int(i),int(i)))clean=false;if(r.budget_exhausted){r.reason="QA work budget exhausted";return r;}if(!scan(pb,pl[i],false,o.body_gap,r,o,-1,int(i)))clean=false;if(r.budget_exhausted){r.reason="QA work budget exhausted";return r;}for(size_t j=0;j<i;j++){if(!scan(pl[j],pl[i],false,o.layer_gap,r,o,int(j),int(i)))clean=false;if(r.budget_exhausted){r.reason="QA work budget exhausted";return r;}}}if(!clean){r.reason="contact, too-close, or uncertain pair prevents rest QA";return r;}
 for(const Prepared&p:pl){if(!exterior_components(pb,p,r,o)){r.reason="garment component embedded in body or exterior unresolved";return r;}}
 r.exterior_checked=true;
 bool any_chart=false;for(const Layer&l:layers)any_chart|=!l.charts.empty();if((layers.size()>1&&require_layer_charts)||any_chart){for(size_t i=0;i<layers.size();i++){if(layers[i].charts.size()!=layers[i].mesh.faces.size()){r.reason="explicit chart required for each ordered layer face";return r;}for(size_t f=0;f<layers[i].charts.size();f++)if(!chart_valid(body,regions,layers[i].charts[f],pl[i].face(int(f)),o.match_tolerance)){r.reason="invalid represented same-chart anchor, region or orientation";return r;}}r.orientation_checked=true;
 for(size_t i=1;i<layers.size();i++){if(layers[i-1].charts.size()!=layers[i].charts.size()){r.reason="different layer chart topology unsupported";return r;}for(size_t f=0;f<layers[i].charts.size();f++){if(!chart_order(body,layers[i-1].charts[f],layers[i].charts[f],pl[i-1].face(int(f)),pl[i].face(int(f)),o.chart_gap)){r.reason="same-chart paired vertex-normal gap not certified";return r;}++r.chart_pairs;}}r.paired_chart_gap_certified=layers.size()>1;}
 r.ok=true;r.reason="";return r;}
} // namespace mathdot_outfit_stage2
