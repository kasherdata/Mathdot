#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <deque>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
using U=uint32_t; using W=uint64_t; using V=std::vector<double>; using I=std::vector<U>;
using Clock=std::chrono::steady_clock;
static constexpr double EPS=1e-4, REF=1e-11, SLACK=1e-10;
static double us(Clock::time_point t){return std::chrono::duration<double,std::micro>(Clock::now()-t).count();}
static void require(bool ok,const char* what){if(!ok)throw std::runtime_error(what);}
struct Graph{U n,e; V m,w; I row,col; double max_degree_ratio=0;};
template<class T> static std::vector<T> readvec(std::ifstream& f,size_t n){std::vector<T> x(n);if(n) require(bool(f.read(reinterpret_cast<char*>(x.data()),std::streamsize(n*sizeof(T)))),"truncated graph");return x;}
static Graph load(const std::string& path){
 uint16_t endian=1;require(*reinterpret_cast<uint8_t*>(&endian)==1&&sizeof(double)==8&&std::numeric_limits<double>::is_iec559,"little-endian IEEE754 required");
 std::ifstream f(path,std::ios::binary);require(bool(f),"open graph failed");auto h=readvec<U>(f,2);Graph g{};g.n=h[0];g.e=h[1];require(g.n>0,"empty graph");
 g.m=readvec<double>(f,g.n);g.row=readvec<U>(f,size_t(g.n)+1);g.col=readvec<U>(f,g.e);g.w=readvec<double>(f,g.e);char extra;require(!f.get(extra),"extra bytes in graph");
 require(g.row.front()==0&&g.row.back()==g.e,"bad CSR bounds");std::vector<std::pair<U,double>> temp;
 for(U i=0;i<g.n;i++){require(g.m[i]>0&&std::isfinite(g.m[i]),"bad mass");require(g.row[i]<=g.row[i+1]&&g.row[i+1]<=g.e,"bad CSR row");temp.clear();double degree=0;
  for(U k=g.row[i];k<g.row[i+1];k++){require(g.col[k]<g.n&&g.col[k]!=i,"bad neighbor/self-loop");require(g.w[k]>0&&std::isfinite(g.w[k]),"edge weights must be finite positive (omit zero edges)");temp.emplace_back(g.col[k],g.w[k]);degree+=g.w[k];}
  std::sort(temp.begin(),temp.end());for(size_t z=0;z<temp.size();z++){require(z==0||temp[z-1].first!=temp[z].first,"duplicate directed edge");U k=g.row[i]+U(z);g.col[k]=temp[z].first;g.w[k]=temp[z].second;}
  double ratio=degree/g.m[i];require(std::isfinite(ratio),"degree/mass overflow");g.max_degree_ratio=std::max(g.max_degree_ratio,ratio);
 }
 for(U i=0;i<g.n;i++)for(U k=g.row[i];k<g.row[i+1];k++){U j=g.col[k];auto begin=g.col.begin()+g.row[j], end=g.col.begin()+g.row[j+1];auto p=std::lower_bound(begin,end,i);require(p!=end&&*p==i,"missing reverse edge");require(g.w[size_t(p-g.col.begin())]==g.w[k],"asymmetric weights");}
 return g;
}
struct Sys{const Graph& g;V d,w;double tau=0,rho=0;explicit Sys(const Graph& a,double target):g(a),d(a.m),w(a.w){
 tau=g.max_degree_ratio>0?(target/(1-target))/g.max_degree_ratio:0;require(std::isfinite(tau)&&tau>=0,"tau overflow");for(auto& z:w){z*=tau;require(std::isfinite(z),"scaled weight overflow");}
 for(U i=0;i<g.n;i++){double s=0;for(U k=g.row[i];k<g.row[i+1];k++)s+=w[k];d[i]+=s;require(std::isfinite(d[i])&&d[i]>0,"bad diagonal");rho=std::max(rho,s/d[i]);}
 }};
static void ax(const Sys& s,const V& x,V& y){auto& g=s.g;for(U i=0;i<g.n;i++){double z=g.m[i]*x[i];for(U k=g.row[i];k<g.row[i+1];k++)z+=s.w[k]*(x[i]-x[g.col[k]]);y[i]=z;}}
static double dot(const V& a,const V& b){double z=0;for(size_t i=0;i<a.size();i++) z+=a[i]*b[i];return z;}
static double norm(const Graph& g,const V& r){double z=0;for(U i=0;i<g.n;i++){double q=std::abs(r[i])/g.m[i];if(!std::isfinite(q))return std::numeric_limits<double>::infinity();z=std::max(z,q);}return z;}
static double audit(const Sys& s,const V& b,const V& x,V& a){ax(s,x,a);for(U i=0;i<s.g.n;i++)a[i]=b[i]-a[i];return norm(s.g,a);}
static double diff(const V& a,const V& b){double z=0;for(size_t i=0;i<a.size();i++){double q=std::abs(a[i]-b[i]);if(!std::isfinite(q))return std::numeric_limits<double>::infinity();z=std::max(z,q);}return z;}
struct Result{V x;W work=0,push_work=0,updates=0;double r=0;bool local=false;std::string reason="pcg";};
static Result pcg(const Sys& s,const V& b,double tol){auto& g=s.g;V x(g.n,0),r=b,z(g.n),p(g.n),a(g.n);W work=0;for(U i=0;i<g.n;i++)p[i]=z[i]=r[i]/s.d[i];double rz=dot(r,z);
 for(int k=0;k<4000;k++){
  if(norm(g,r)<=tol*.98){double actual=audit(s,b,x,a);work+=g.e;if(actual<=tol){Result out;out.x=std::move(x);out.work=work;out.r=actual;out.updates=k;return out;}
   r=a;for(U i=0;i<g.n;i++)p[i]=z[i]=r[i]/s.d[i];rz=dot(r,z);
  }
  ax(s,p,a);work+=g.e;double pa=dot(p,a);require(pa>0&&std::isfinite(pa)&&rz>0&&std::isfinite(rz),"PCG broken");double alpha=rz/pa;
  for(U i=0;i<g.n;i++){x[i]+=alpha*p[i];r[i]-=alpha*a[i];z[i]=r[i]/s.d[i];}
  double nrz=dot(r,z);require(std::isfinite(nrz)&&nrz>=0,"PCG invalid residual");double beta=nrz/rz;for(U i=0;i<g.n;i++)p[i]=z[i]+beta*p[i];rz=nrz;
 }
 throw std::runtime_error("PCG iteration cap");
}
static Result push(const Sys& s,const V& b,double tol,bool force=false,W sweeps=4){auto& g=s.g;W cap=sweeps*W(g.e),work=0,updates=0;auto reject=[&](const char* why){Result a;a.reason=why;a.work=a.push_work=work;a.updates=updates;return a;};
 if(!force&&s.rho>.98)return reject("rho");I support;for(U i=0;i<g.n;i++)if(b[i]!=0){support.push_back(i);if(!force&&support.size()>std::min<size_t>(8,g.n/8))return reject("support");}
 if(!force&&support.size()>1){std::vector<uint8_t> seen(g.n,255),pending(g.n,0);for(U i:support)pending[i]=1;size_t left=support.size()-1;U first=support.front();pending[first]=0;seen[first]=0;std::deque<U> q{first};
  while(!q.empty()&&left){U i=q.front();q.pop_front();if(seen[i]==6)continue;W degree=W(g.row[i+1]-g.row[i]);if(work+degree+g.e>cap)return reject("budget");work+=degree;
   for(U k=g.row[i];k<g.row[i+1];k++){U j=g.col[k];if(seen[j]==255){seen[j]=uint8_t(seen[i]+1);if(pending[j]){pending[j]=0;left--;}q.push_back(j);}}
  }if(left)return reject("locality");
 }
 V x(g.n,0),r=b;std::vector<uint8_t> queued(g.n,0);std::deque<U> q;double threshold=.95*tol;auto enqueue=[&](U j){if(!queued[j]&&std::abs(r[j])/g.m[j]>threshold){queued[j]=1;q.push_back(j);}};
 for(U i:support)enqueue(i);while(!q.empty()){U i=q.front();q.pop_front();queued[i]=0;if(std::abs(r[i])/g.m[i]<=threshold)continue;W degree=W(g.row[i+1]-g.row[i]);if(work+degree+g.e>cap)return reject("budget");
  double d=r[i]/s.d[i];if(!std::isfinite(d))return reject("audit");x[i]+=d;r[i]=0;updates++;work+=degree;
  for(U k=g.row[i];k<g.row[i+1];k++){U j=g.col[k];r[j]+=s.w[k]*d;enqueue(j);}
 }
 V a(g.n);double actual=audit(s,b,x,a);work+=g.e;if(!(actual<=tol))return reject("audit");Result out;out.x=std::move(x);out.work=out.push_work=work;out.updates=updates;out.r=actual;out.local=true;out.reason="accepted";return out;
}
static Result hybrid(const Sys& s,const V& b){Result a=push(s,b,EPS);if(a.local)return a;Result p=pcg(s,b,EPS);p.work+=a.work;p.push_work=a.work;p.reason=a.reason;return p;}
struct RNG{U v;explicit RNG(U s):v(s?s:1){} U next(){v^=v<<13;v^=v>>17;v^=v<<5;return v;}double unit(){return double(next())/4294967296.0;} double value(){double x=2*unit()-1;return x==0?.25:x;}};
static V fixture(const Graph& g,int fam,U seed){RNG rng(seed+7919U*U(fam+1));V b(g.n,0);U start=rng.next()%g.n;
 if(fam==0||fam==4){b[start]=g.m[start];}
 else if(fam==1||fam==5){I candidates{start};std::vector<uint8_t> depth(g.n,255);depth[start]=0;for(size_t h=0;h<candidates.size();h++){U i=candidates[h];if(depth[i]==3)continue;for(U k=g.row[i];k<g.row[i+1];k++){U j=g.col[k];if(depth[j]==255){depth[j]=uint8_t(depth[i]+1);candidates.push_back(j);}}}size_t n=std::min<size_t>(fam==5?12:7,candidates.size());for(size_t k=0;k<n;k++){size_t j=k+(rng.next()%(candidates.size()-k));std::swap(candidates[k],candidates[j]);U i=candidates[k];b[i]=g.m[i]*rng.value();}}
 else if(fam==2||fam==6){I pool(g.n);for(U i=0;i<g.n;i++)pool[i]=i;size_t n=std::min<size_t>(fam==6?8:20,g.n);for(size_t k=0;k<n;k++){size_t j=k+(rng.next()%(pool.size()-k));std::swap(pool[k],pool[j]);U i=pool[k];b[i]=g.m[i]*rng.value();}}
 else for(U i=0;i<g.n;i++)b[i]=g.m[i]*rng.value();return b;
}
struct Timed{Result r;double micros;}; static Timed timed(const Sys& s,const V& b,bool useHybrid){auto t=Clock::now();Result q=useHybrid?hybrid(s,b):pcg(s,b,EPS);double dt=us(t);return {std::move(q),dt};}
static double quant(V a,double q){if(a.empty())return 0;std::sort(a.begin(),a.end());return a[std::max<size_t>(1,size_t(std::ceil(q*a.size())))-1];}
static void times(const char* key,const V& v){std::cout<<"\""<<key<<"\":{\"n\":"<<v.size()<<",\"p50_us\":"<<quant(v,.5)<<",\"p95_us\":"<<quant(v,.95)<<"}";}
static bool good(const Result& r,const Result& ref){double e=diff(r.x,ref.x);return r.r<=EPS&&ref.r<=REF&&e<=r.r+ref.r+SLACK&&e<=EPS+REF+SLACK;}
int main(int argc,char**argv){try{require(argc>=2&&argc<=5,"usage: bench graph.bin [seeds=12] [reps=4] [seed_offset=0]");int seeds=argc>2?std::stoi(argv[2]):12,reps=argc>3?std::stoi(argv[3]):4;int offset=argc>4?std::stoi(argv[4]):0;require(offset>=0&&offset<=10000000,"bad seed offset");require(seeds>0&&seeds<=1000&&reps>0&&reps<=100,"bad seeds/reps");auto t=Clock::now();Graph g=load(argv[1]);double input_us=us(t);int violations=0;std::cout<<std::setprecision(12)<<"{\"N\":"<<g.n<<",\"directedE\":"<<g.e<<",\"input_validate_us\":"<<input_us<<",\"max_degree_mass\":"<<g.max_degree_ratio<<",\"seeds\":"<<seeds<<",\"reps\":"<<reps<<",\"seed_offset\":"<<offset<<",\"eps\":"<<EPS<<",\"ref_tol\":"<<REF<<",\"families\":[";
 const char* names[]={"point","cluster","distributed","dense","stiff","cluster12","sparse8"};double targets[]={.45,.80,.90,.80,.995,.8,.9};
 for(int fam=0;fam<7;fam++){if(fam)std::cout<<",";t=Clock::now();Sys s(g,targets[fam]);double setup_us=us(t),fixture_us=0;V ptime,htime,pa,ha,pf,hf;W pw=0,hw=0,lw=0;int accepted=0;std::map<std::string,int> reasons;double maxP=0,maxH=0,maxRef=0,maxPE=0,maxHE=0;
  {V warm=fixture(g,fam,U(offset));(void)timed(s,warm,false);(void)timed(s,warm,true);}
  for(int seed=1;seed<=seeds;seed++){t=Clock::now();V b=fixture(g,fam,U(seed+offset));fixture_us+=us(t);Result ref=pcg(s,b,REF);maxRef=std::max(maxRef,ref.r);std::string first;W firstP=0,firstH=0;
   for(int rep=0;rep<reps;rep++){Timed p,h;if((seed+rep)%2){h=timed(s,b,true);p=timed(s,b,false);}else{p=timed(s,b,false);h=timed(s,b,true);}ptime.push_back(p.micros);htime.push_back(h.micros);if(h.r.local){pa.push_back(p.micros);ha.push_back(h.micros);}else{pf.push_back(p.micros);hf.push_back(h.micros);}if(!good(p.r,ref)||!good(h.r,ref))violations++;
    maxP=std::max(maxP,p.r.r);maxH=std::max(maxH,h.r.r);maxPE=std::max(maxPE,diff(p.r.x,ref.x));maxHE=std::max(maxHE,diff(h.r.x,ref.x));
    if(rep==0){first=h.r.reason;firstP=p.r.work;firstH=h.r.work;pw+=p.r.work;hw+=h.r.work;lw+=h.r.push_work;reasons[first]++;accepted+=h.r.local?1:0;}else if(first!=h.r.reason||firstP!=p.r.work||firstH!=h.r.work)violations++;
   }
  }
  std::cout<<"{\"name\":\""<<names[fam]<<"\",\"tau\":"<<s.tau<<",\"rho\":"<<s.rho<<",\"shared_system_setup_us\":"<<setup_us<<",\"rhs_total_setup_us\":"<<fixture_us<<",\"accepted\":"<<accepted<<",\"tested\":"<<seeds<<",\"reasons\":{";bool comma=false;for(auto& kv:reasons){if(comma)std::cout<<",";comma=true;std::cout<<"\""<<kv.first<<"\":"<<kv.second;}std::cout<<"},\"pcg_edge_work\":"<<pw<<",\"hybrid_edge_work\":"<<hw<<",\"push_edge_work_including_discard\":"<<lw<<",\"hybrid_work_ratio\":"<<(pw?double(hw)/double(pw):0)<<",\"max_pcg_residual\":"<<maxP<<",\"max_hybrid_residual\":"<<maxH<<",\"max_ref_residual\":"<<maxRef<<",\"max_pcg_error\":"<<maxPE<<",\"max_hybrid_error\":"<<maxHE<<",";times("pcg",ptime);std::cout<<",";times("hybrid",htime);std::cout<<",";times("pcg_on_accepted",pa);std::cout<<",";times("local_on_accepted",ha);std::cout<<",";times("pcg_on_fallback",pf);std::cout<<",";times("hybrid_on_fallback",hf);std::cout<<"}";
 }
 Sys control(g,.8);V constant=g.m,ones(g.n,1),a(g.n);auto p=timed(control,constant,false),h=timed(control,constant,true);t=Clock::now();Result forced=push(control,constant,EPS,true,8);double forced_us=us(t);double pe=diff(p.r.x,ones),he=diff(h.r.x,ones);if(pe>p.r.r+SLACK||he>h.r.r+SLACK||h.r.local)violations++;
 double fe=forced.local?diff(forced.x,ones):0;if(forced.local&&fe>forced.r+SLACK)violations++;V deliberately_bad=ones;deliberately_bad[0]+=.001;double bad_r=audit(control,constant,deliberately_bad,a);if(!(bad_r>EPS))violations++;
 std::cout<<"],\"constant_dense_control\":{\"pcg_us\":"<<p.micros<<",\"hybrid_us\":"<<h.micros<<",\"pcg_work\":"<<p.r.work<<",\"hybrid_work\":"<<h.r.work<<",\"gate_reason\":\""<<h.r.reason<<"\",\"pcg_error\":"<<pe<<",\"hybrid_error\":"<<he<<",\"forced_8sweep_accepted\":"<<(forced.local?"true":"false")<<",\"forced_reason\":\""<<forced.reason<<"\",\"forced_us\":"<<forced_us<<",\"forced_work\":"<<forced.work<<",\"forced_error_if_accepted\":"<<fe<<",\"deliberately_bad_residual\":"<<bad_r<<"},\"violations\":"<<violations<<"}\n";return violations?2:0;
 }catch(const std::exception& e){std::cerr<<"BENCH FAILED: "<<e.what()<<"\n";return 1;}}
