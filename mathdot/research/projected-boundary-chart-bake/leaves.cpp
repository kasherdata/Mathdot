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
int main(int argc,char**argv){if(argc!=3)return 2;ifstream f(argv[1],ios::binary);uint32_t n,i;f.read((char*)&n,4);f.read((char*)&i,4);nv=n;P.resize(n*3);N.resize(n*3);vector<unsigned>F(i);f.read((char*)P.data(),P.size()*4);f.read((char*)N.data(),N.size()*4);f.read((char*)F.data(),F.size()*4);assert(f);scale=meshopt_simplifyScale(P.data(),nv,12);auto leaf=splitmesh(F);vector<Node>nodes;vector<int>front;
 for(auto&t:leaf.t){front.push_back(nodes.size());nodes.push_back({t,t,{}});}

 ofstream o(argv[2]);o<<"[";
 for(size_t j=0;j<nodes.size();j++){if(j)o<<",";auto&r=nodes[j];float err=0;auto q=simplify(r.tri,max(12,int(r.tri.size()/8)*3),true,err);bool va=true,vb=true;auto a=border(r.source,va),b=border(q,vb);if(!va||!vb||a!=b)q=r.tri;o<<"{\"source\":";emit(o,r.source);o<<",\"tri\":";emit(o,q);o<<"}";}o<<"]";
}
