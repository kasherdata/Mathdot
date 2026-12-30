#include "meshopt/meshoptimizer.h"
#include <bits/stdc++.h>
using namespace std;
vector<float>P,N;size_t nv;float scale;
using Edge=pair<unsigned,unsigned>;
map<Edge,int> border(const vector<unsigned>&t,bool&valid){map<Edge,pair<int,int>>e;for(size_t i=0;i<t.size();i+=3)for(int k=0;k<3;k++){unsigned a=t[i+k],b=t[i+(k+1)%3];if(a==b)valid=false;auto&v=e[minmax(a,b)];v.first++;v.second+=a<b?1:-1;}map<Edge,int> b;for(auto[x,v]:e){if(v.first==1)b[x]=v.second;else if(v.first!=2||v.second!=0)valid=false;}return b;}
struct Parts{vector<vector<unsigned>>t;size_t refs=0,tri_bytes=0;};
Parts splitmesh(const vector<unsigned>&tri){size_t bound=meshopt_buildMeshletsBound(tri.size(),64,126);vector<meshopt_Meshlet>ml(bound);vector<unsigned>v(bound*64);vector<unsigned char>t(bound*126*3+4);size_t count=meshopt_buildMeshlets(ml.data(),v.data(),t.data(),tri.data(),tri.size(),P.data(),nv,12,64,126,.35f);assert(count);Parts out;for(size_t i=0;i<count;i++){auto m=ml[i];out.refs+=m.vertex_count;out.tri_bytes+=(m.triangle_count*3+3)&~size_t(3);vector<unsigned>a(m.triangle_count*3);for(size_t j=0;j<a.size();j++)a[j]=v[m.vertex_offset+t[m.triangle_offset+j]];out.t.push_back(move(a));}return out;}
struct Node{vector<unsigned>source,tri;vector<int>children;float err=0;bool fallback=false;};
vector<unsigned> simplify(const vector<unsigned>&t,int target,bool lock,float&error){vector<unsigned>out(t.size());float w[3]={1,1,1};unsigned opts=meshopt_SimplifySparse|(lock?meshopt_SimplifyLockBorder:0);size_t n=meshopt_simplifyWithAttributes(out.data(),t.data(),t.size(),P.data(),nv,12,N.data(),12,w,3,nullptr,target,1.0f,opts,&error);if(!n)return t;out.resize(n);return out;}
void emit(ostream&o,const vector<unsigned>&t){o<<"[";for(size_t i=0;i<t.size();i++){if(i)o<<",";o<<t[i];}o<<"]";}
void emitmeshlets(ostream&o,const Parts&m){o<<"[";for(size_t j=0;j<m.t.size();j++){if(j)o<<",";auto&t=m.t[j];set<unsigned>u(t.begin(),t.end());auto b=meshopt_computeClusterBounds(t.data(),t.size(),P.data(),nv,12);o<<"{\"tri\":";emit(o,t);o<<",\"refs\":"<<u.size()<<",\"tri_bytes\":"<<((t.size()+3)&~size_t(3))<<",\"sphere\":["<<b.center[0]<<","<<b.center[1]<<","<<b.center[2]<<","<<b.radius<<"]}";}o<<"]";}
int main(int argc,char**argv){if(argc!=3)return 2;ifstream f(argv[1],ios::binary);uint32_t n,i;f.read((char*)&n,4);f.read((char*)&i,4);nv=n;P.resize(n*3);N.resize(n*3);vector<unsigned>F(i);f.read((char*)P.data(),P.size()*4);f.read((char*)N.data(),N.size()*4);f.read((char*)F.data(),F.size()*4);assert(f);scale=meshopt_simplifyScale(P.data(),nv,12);auto leaf=splitmesh(F);vector<Node>nodes;vector<int>front;
 for(auto&t:leaf.t){front.push_back(nodes.size());nodes.push_back({t,t,{}});}
 int levels=0,fall=0;
 while(front.size()>1){vector<unsigned> all,counts;for(int j:front){auto&t=nodes[j].source;counts.push_back(t.size());all.insert(all.end(),t.begin(),t.end());}
  vector<unsigned> part(front.size());size_t groups=meshopt_partitionClusters(part.data(),all.data(),all.size(),counts.data(),front.size(),P.data(),nv,12,6);
  if(groups>=front.size()){groups=1;fill(part.begin(),part.end(),0);}vector<vector<int>>g(groups);for(size_t k=0;k<front.size();k++)g[part[k]].push_back(front[k]);
  vector<int>next;for(auto&ch:g){if(ch.empty())continue;if(ch.size()==1){next.push_back(ch[0]);continue;}Node r;r.children=ch;vector<unsigned>uniontri;float prior=0;
   for(int j:ch){auto&s=nodes[j];r.source.insert(r.source.end(),s.source.begin(),s.source.end());uniontri.insert(uniontri.end(),s.tri.begin(),s.tri.end());prior=max(prior,s.err);}
   float err=0;r.tri=simplify(uniontri,max(12,int(uniontri.size()/6)*3),true,err);bool va=true,vb=true;auto a=border(r.source,va),b=border(r.tri,vb);
   if(!va||!vb||a!=b){r.tri=uniontri;r.fallback=true;fall++;err=0;vb=true;assert(border(r.tri,vb)==a&&vb&&va);}
   r.err=prior+err*scale;next.push_back(nodes.size());nodes.push_back(move(r));}
  if(next.size()>=front.size())abort();front=move(next);levels++;
 }
 ofstream o(argv[2]);o<<setprecision(9);o<<"{\"root\":"<<front[0]<<",\"levels\":"<<levels<<",\"fallback\":"<<fall<<",\"nodes\":[";
 for(size_t j=0;j<nodes.size();j++){if(j)o<<",";auto&r=nodes[j];auto m=splitmesh(r.tri);meshopt_Bounds b{};if(r.source.size()/3<=126)b=meshopt_computeClusterBounds(r.source.data(),r.source.size(),P.data(),nv,12);else{vector<unsigned>u=r.source;sort(u.begin(),u.end());u.erase(unique(u.begin(),u.end()),u.end());vector<float>v;for(auto ix:u)v.insert(v.end(),P.begin()+3*ix,P.begin()+3*ix+3);b=meshopt_computeSphereBounds(v.data(),u.size(),12,nullptr,0);b.cone_cutoff=1;}o<<"{\"children\":[";for(size_t k=0;k<r.children.size();k++){if(k)o<<",";o<<r.children[k];}o<<"],\"tri\":";emit(o,r.tri);o<<",\"source_tris\":"<<r.source.size()/3<<",\"heuristic\":"<<r.err<<",\"fallback\":"<<(r.fallback?"true":"false")<<",\"meshlets\":"<<m.t.size()<<",\"refs\":"<<m.refs<<",\"tri_bytes\":"<<m.tri_bytes<<",\"sphere\":["<<b.center[0]<<","<<b.center[1]<<","<<b.center[2]<<","<<b.radius<<"],\"cone\":["<<b.cone_apex[0]<<","<<b.cone_apex[1]<<","<<b.cone_apex[2]<<","<<b.cone_axis[0]<<","<<b.cone_axis[1]<<","<<b.cone_axis[2]<<","<<b.cone_cutoff<<"],\"meshlet_data\":";emitmeshlets(o,m);o<<"}";}
 o<<"],\"lods\":[";vector<unsigned>t=F;float prior=0;int z=0;while(t.size()>24){if(z++)o<<",";auto m=splitmesh(t);o<<"{\"tri\":";emit(o,t);o<<",\"meshlets\":"<<m.t.size()<<",\"refs\":"<<m.refs<<",\"tri_bytes\":"<<m.tri_bytes<<",\"heuristic\":"<<prior<<",\"meshlet_data\":";emitmeshlets(o,m);o<<"}";float e=0;auto q=simplify(t,max(12,int(t.size()/6)*3),false,e);if(q.size()>=t.size()*.75)break;prior=max(prior*1.5f,e*scale);t=move(q);}
 o<<"]}";cerr<<"leaves "<<leaf.t.size()<<" nodes "<<nodes.size()<<" levels "<<levels<<" root triangles "<<nodes[front[0]].tri.size()/3<<" fallback "<<fall<<"\n";
}
