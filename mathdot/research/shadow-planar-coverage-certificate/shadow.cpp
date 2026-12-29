// Exact integer planar coverage certificate + actual vendored simplifier, synthetic shadow maps.
// Not a native renderer or production code.
#include "meshoptimizer.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <iomanip>
#include <map>
#include <set>
#include <vector>
#include <limits>
#include <numeric>
struct P {int64_t x,y,z;bool operator==(const P&o)const{return x==o.x&&y==o.y&&z==o.z;}};
P sub(P a,P b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
P cross3(P a,P b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
int64_t dot(P a,P b){return a.x*b.x+a.y*b.y+a.z*b.z;}
int64_t orient(P a,P b,P c){return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);}
struct V {float p[3],n[3],color[3];};
struct Mesh {std::vector<P>p;std::vector<V>v;std::vector<unsigned>i;int N;};
constexpr double PI=3.14159265358979323846;
Mesh make(int N,int shape,int style){Mesh m;m.N=N;for(int y=0;y<=N;y++)for(int x=0;x<=N;x++){
 int z=style==2 ? (x+2*y)/1:0; // exact affine integer plane, scaled below.
 double u=double(x)/N,v=double(y)/N;
 double nx=style==1?.35*std::sin(7*PI*u)*std::cos(3*PI*v):0,ny=style==1?.3*std::cos(3*PI*u)*std::sin(5*PI*v):0,nz=std::sqrt(1-nx*nx-ny*ny);
 m.p.push_back({x,y,z});m.v.push_back({{float(2*u-1),float(2*v-1),float(double(z)/N*.25)},{float(nx),float(ny),float(nz)},{float(.5+.4*std::sin(6*PI*u)),float(.5+.4*std::cos(5*PI*v)),float(.5+.4*std::sin(3*PI*(u+v)))}});
 }
 auto included=[&](unsigned i){auto p=m.p[i];if(shape==1)return p.x+p.y<=N;if(shape==2)return p.x+p.y>=N/2&&p.x+p.y<=N+N/2;return true;};
 for(int y=0;y<N;y++)for(int x=0;x<N;x++){unsigned a=y*(N+1)+x,b=a+1,c=a+N+1,d=c+1; // diagonal b--c matches convex clipped lines.
 if(shape==3&&x>=N/3&&x<2*N/3&&y>=N/3&&y<2*N/3)continue; // hole
 if(shape==4&&x>=N/2&&y>=N/2)continue; // concave notch
 for(auto t:{std::array<unsigned,3>{a,b,c},std::array<unsigned,3>{b,d,c}})if(included(t[0])&&included(t[1])&&included(t[2]))m.i.insert(m.i.end(),t.begin(),t.end());
 }return m;}
struct Cert{bool ok=false;std::vector<unsigned>hull;int64_t area=0;};
std::vector<unsigned> hull(const Mesh&m,std::vector<unsigned>v){std::sort(v.begin(),v.end(),[&](auto a,auto b){const auto&x=m.p[a];const auto&y=m.p[b];return std::array<int64_t,2>{x.x,x.y}<std::array<int64_t,2>{y.x,y.y};});v.erase(std::unique(v.begin(),v.end(),[&](auto a,auto b){return m.p[a].x==m.p[b].x&&m.p[a].y==m.p[b].y;}),v.end());std::vector<unsigned>h;if(v.size()<3)return h;
 for(auto i:v){while(h.size()>=2&&orient(m.p[h[h.size()-2]],m.p[h.back()],m.p[i])<=0)h.pop_back();h.push_back(i);}size_t L=h.size();for(size_t k=v.size()-1;k>0;k--){auto i=v[k-1];while(h.size()>L&&orient(m.p[h[h.size()-2]],m.p[h.back()],m.p[i])<=0)h.pop_back();h.push_back(i);}h.pop_back();return h;}
Cert certify(const Mesh&m,const std::vector<unsigned>&idx){Cert r;if(idx.size()<3||idx.size()%3||idx.size()>100000)return r;std::set<unsigned>verts;std::map<std::pair<unsigned,unsigned>,std::pair<int,int>>edge; // count, directed sign
 P plane{0,0,0},origin{};bool first=true;
 for(size_t k=0;k<idx.size();k+=3){for(int j=0;j<3;j++)if(idx[k+j]>=m.p.size())return r;unsigned a=idx[k],b=idx[k+1],c=idx[k+2];int64_t o=orient(m.p[a],m.p[b],m.p[c]);if(o<=0)return r;r.area+=o;for(auto z:{a,b,c})verts.insert(z);
 if(first){plane=cross3(sub(m.p[b],m.p[a]),sub(m.p[c],m.p[a]));origin=m.p[a];first=false;}
 for(auto z:{a,b,c})if(dot(plane,sub(m.p[z],origin))!=0)return r;
 for(auto ab:{std::pair<unsigned,unsigned>{a,b},{b,c},{c,a}}){auto x=std::minmax(ab.first,ab.second);auto&e=edge[{x.first,x.second}];e.first++;e.second+=ab.first<ab.second?1:-1;if(e.first>2)return r;}
 }
 // Strict unique projected positions (already position-deduplicated shadow mesh in this fixture).
 std::set<std::pair<int64_t,int64_t>> projected;for(auto v:verts)if(!projected.insert({m.p[v].x,m.p[v].y}).second)return r;
 std::map<unsigned,unsigned>next,prev;for(auto [e,val]:edge){auto[a,b]=e;auto[n,s]=val;if(n==2){if(s!=0)return r;}else{if(std::abs(s)!=1)return r;if(s<0)std::swap(a,b);if(next.count(a)||prev.count(b))return r;next[a]=b;prev[b]=a;}}
 if(next.size()<3||next.size()!=prev.size())return r;std::vector<unsigned>cycle;unsigned start=next.begin()->first,p=start;do{if(cycle.size()>=next.size()||!next.count(p))return r;cycle.push_back(p);p=next[p];}while(p!=start);if(cycle.size()!=next.size())return r;
 auto H=hull(m,std::vector<unsigned>(verts.begin(),verts.end()));if(H.size()<3)return r;std::vector<unsigned>K;for(size_t j=0;j<cycle.size();j++){P a=m.p[cycle[(j+cycle.size()-1)%cycle.size()]],b=m.p[cycle[j]],c=m.p[cycle[(j+1)%cycle.size()]];auto o=orient(a,b,c);if(o<0)return r;if(o>0)K.push_back(cycle[j]);else if(dot(sub(b,a),sub(c,b))<=0)return r;}
 if(K.size()!=H.size())return r;auto it=std::find(K.begin(),K.end(),H[0]);if(it==K.end())return r;std::rotate(K.begin(),it,K.end());if(K!=H)return r;
 int64_t A=0;for(size_t j=0;j<H.size();j++){P a=m.p[H[j]],b=m.p[H[(j+1)%H.size()]];A+=a.x*b.y-a.y*b.x;}if(A!=r.area)return r;
 r.ok=true;r.hull=H;return r;}
std::vector<unsigned> fan(const Cert&c){std::vector<unsigned>v;for(size_t i=1;i+1<c.hull.size();i++)v.insert(v.end(),{c.hull[0],c.hull[i],c.hull[i+1]});return v;}
size_t uniq(const std::vector<unsigned>&idx){return std::set<unsigned>(idx.begin(),idx.end()).size();}
std::vector<std::vector<unsigned>> godot(const Mesh&m,int style){std::vector<float>a(m.v.size()*6);std::array<float,6>w{1,1,1,0,0,0};if(style==1)w[3]=w[4]=w[5]=1;for(size_t j=0;j<m.v.size();j++)for(int k=0;k<3;k++){a[j*6+k]=m.v[j].n[k];a[j*6+k+3]=m.v[j].color[k];}
 std::vector<std::vector<unsigned>> L{m.i};auto cur=m.i;float er=0;bool prune=true;while(cur.size()>24){std::vector<unsigned>v(cur.size());size_t target=std::max<size_t>((cur.size()/6)*3,12);float step=0;size_t n=meshopt_simplifyWithAttributes(v.data(),cur.data(),cur.size(),m.v[0].p,m.v.size(),sizeof(V),a.data(),6*sizeof(float),w.data(),6,nullptr,target,1,meshopt_SimplifySparse|meshopt_SimplifyLockBorder|(prune?meshopt_SimplifyPrune:0),&step);if(!n&&prune){prune=false;continue;}er=std::max(er*1.5f,step);if(!n||n>=cur.size()*.75||er>1)break;v.resize(n);L.push_back(v);cur=v;}return L;}
std::vector<unsigned> strong(const Mesh&m,const std::vector<unsigned>&idx,const Cert&c){std::vector<unsigned char>lock(m.v.size());for(auto i:c.hull)lock[i]=meshopt_SimplifyVertex_Lock;std::vector<unsigned>v(idx.size());float error=0;size_t n=meshopt_simplifyWithAttributes(v.data(),idx.data(),idx.size(),m.v[0].p,m.v.size(),sizeof(V),nullptr,0,nullptr,0,lock.data(),(c.hull.size()-2)*3,1e-5f,meshopt_SimplifySparse,&error);v.resize(n);return v;}
struct S{double x,y,z;};
struct Image{std::vector<double>z;int N;};
Image render(const Mesh&m,const std::vector<unsigned>&idx,int N,double yaw,double pitch,double shift,bool rounded,bool clampCross){
 Image out{std::vector<double>(N*N,-1),N};std::vector<S>sv;double cy=std::cos(yaw),sy=std::sin(yaw),cp=std::cos(pitch),sp=std::sin(pitch);
 for(auto v:m.v){double x=cy*v.p[0]-sy*v.p[2],zz=sy*v.p[0]+cy*v.p[2],y=cp*v.p[1]-sp*zz,z=sp*v.p[1]+cp*zz;double X=(x/3+.5)*N+shift,Y=(y/3+.5)*N-shift*.47,Z=(clampCross?.9999:.5)+z*.18;
 if(rounded){X=float(float(float(cy)*v.p[0]-float(sy)*v.p[2])/3.f+.5f)*float(N)+float(shift);float Z1=float(sy)*v.p[0]+float(cy)*v.p[2];Y=float(float(float(cp)*v.p[1]-float(sp)*Z1)/3.f+.5f)*float(N)-float(shift*.47);Z=float((clampCross?.9999f:.5f)+float((float(sp)*v.p[1]+float(cp)*Z1)*.18f));}
 if(clampCross)Z=std::min(Z,.9999);sv.push_back({X,Y,Z});}
 for(size_t k=0;k<idx.size();k+=3){auto a=sv[idx[k]],b=sv[idx[k+1]],c=sv[idx[k+2]];double den=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);if(den<=1e-13)continue;
 int x0=std::clamp(int(std::floor(std::min({a.x,b.x,c.x}))),0,N-1),x1=std::clamp(int(std::ceil(std::max({a.x,b.x,c.x}))),0,N-1),y0=std::clamp(int(std::floor(std::min({a.y,b.y,c.y}))),0,N-1),y1=std::clamp(int(std::ceil(std::max({a.y,b.y,c.y}))),0,N-1);
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){double p=x+.5,q=y+.5,A=((b.y-c.y)*(p-c.x)+(c.x-b.x)*(q-c.y))/den,B=((c.y-a.y)*(p-c.x)+(a.x-c.x)*(q-c.y))/den,C=1-A-B;if(A< -1e-10||B< -1e-10||C< -1e-10)continue;
 double d=A*a.z+B*b.z+C*c.z;out.z[y*N+x]=std::max(out.z[y*N+x],d);}
 }return out;}
struct Stats{uint64_t mask=0,covered=0,d16=0,d24=0,d32=0,receiver1=0,receiver4=0;double err=0;};
Stats compare(const Image&a,const Image&b){Stats s;for(size_t k=0;k<a.z.size();k++){double x=a.z[k],y=b.z[k];if((x<0)!=(y<0)){s.mask++;continue;}if(x<0)continue;s.covered++;s.err=std::max(s.err,std::abs(x-y));s.d16+=std::llround(x*65535)!=std::llround(y*65535);long long X=std::llround(x*16777215),Y=std::llround(y*16777215);s.d24+=X!=Y;s.d32+=float(x)!=float(y); // receiver near baseline compare, one and four code offsets
 for(long long d:{-1LL,1LL})s.receiver1+=(X+d<=X)!=(X+d<=Y);
 for(long long d:{-4LL,4LL})s.receiver4+=(X+d<=X)!=(X+d<=Y);
 }return s;}
void add(Stats&a,Stats b){a.mask+=b.mask;a.covered+=b.covered;a.d16+=b.d16;a.d24+=b.d24;a.d32+=b.d32;a.receiver1+=b.receiver1;a.receiver4+=b.receiver4;a.err=std::max(a.err,b.err);}
int main(){std::cout<<"N,shape,style,lod,old_tri,old_unique,hull,candidate_tri,candidate_unique,strong_tri,strong_unique,strong_cert,old_cert,ideal_mask,ideal_maxdepth,float_mask,float_maxdepth,float_D16,float_D24,float_D32,receiver1,receiver4,covered,clamp_maxdepth,clamp_D24\n";std::cout<<std::setprecision(12);
 for(int N:{8,16,32,64})for(int shape=0;shape<3;shape++)for(int style=0;style<3;style++){auto m=make(N,shape,style);auto L=godot(m,style);for(size_t l=0;l<L.size();l++){auto&old=L[l];auto c=certify(m,old);if(!c.ok){std::cout<<N<<","<<shape<<","<<style<<","<<l<<","<<old.size()/3<<","<<uniq(old)<<",0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0\n";continue;}auto v=fan(c),s=strong(m,old,c);bool strong_ok=certify(m,s).ok;auto sc=certify(m,s);if(strong_ok)strong_ok=sc.hull==c.hull&&sc.area==c.area;
 Stats ideal,rounded,clamp;for(auto view:{std::array<double,3>{.12,.27,.14},{.62,.21,.39},{1.03,-.41,.43},{.01,.02,.49999}}){for(int dim:{64,128}){add(ideal,compare(render(m,old,dim,view[0],view[1],view[2],false,false),render(m,v,dim,view[0],view[1],view[2],false,false)));add(rounded,compare(render(m,old,dim,view[0],view[1],view[2],true,false),render(m,v,dim,view[0],view[1],view[2],true,false)));}}
 add(clamp,compare(render(m,old,64,.62,.21,.39,false,true),render(m,v,64,.62,.21,.39,false,true)));
 std::cout<<N<<","<<shape<<","<<style<<","<<l<<","<<old.size()/3<<","<<uniq(old)<<","<<c.hull.size()<<","<<v.size()/3<<","<<uniq(v)<<","<<s.size()/3<<","<<uniq(s)<<","<<strong_ok<<","<<1<<","<<ideal.mask<<","<<ideal.err<<","<<rounded.mask<<","<<rounded.err<<","<<rounded.d16<<","<<rounded.d24<<","<<rounded.d32<<","<<rounded.receiver1<<","<<rounded.receiver4<<","<<rounded.covered<<","<<clamp.err<<","<<clamp.d24<<"\n";
 }}
 // Separate controls: holes, concave domain, nonplanar, overlapping duplicate, reversed winding, missing triangle and exact boundary-only rectangle.
 for(int k=0;k<8;k++){auto m=make(16,k==0?3:k==1?4:0,0);if(k==2)m.p[40].z=1;if(k==3)m.i.insert(m.i.end(),{m.i[0],m.i[1],m.i[2]});if(k==4)std::swap(m.i[1],m.i[2]);if(k==5)m.i.erase(m.i.begin()+150,m.i.begin()+153);if(k==6)m.i.insert(m.i.end(),{0,0,1});if(k==7)m.i={0,16,288,0,288,272};std::cerr<<"control "<<k<<" admitted "<<certify(m,m.i).ok<<"\n";}
}
