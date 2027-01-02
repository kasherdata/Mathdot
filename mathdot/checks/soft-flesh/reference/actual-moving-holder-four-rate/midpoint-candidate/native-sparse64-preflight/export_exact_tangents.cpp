// Diagnostic extraction of exact dense tangent at the initial Newton iterate
// of each independently accepted physical state. Does not evolve simulation.
#define main midpoint_oracle_entry_unused
#include "midpoint_firststep.cpp"
#undef main
#include <chrono>
using namespace midpoint_preflight;
template<class T> void put(std::ofstream &f,const std::vector<T>&v){f.write(reinterpret_cast<const char*>(v.data()),v.size()*sizeof(T));need(bool(f),"raw packet write");}
int main(int argc,char**argv){try{
 need(argc==5,"seed bounds actual accepted trajectory output prefix");
 A input=readbin(argv[1],3*DOF),bb=readbin(argv[2],652),trace=readbin(argv[3],120*3*DOF);
 A rest(input.begin(),input.begin()+DOF),x(input.begin()+DOF,input.begin()+2*DOF),v(input.begin()+2*DOF,input.end());Mid m(rest,bb);
 std::vector<std::set<unsigned>> structure(NF);
 for(unsigned i=0;i<NF;++i)structure[i].insert(i);
 for(const auto&t:m.p.t)for(auto a:t.id)for(unsigned i=0;i<3;++i){int row=m.ix[3*a+i];if(row<0)continue;for(auto b:t.id)for(unsigned j=0;j<3;++j){int col=m.ix[3*b+j];if(col>=0)structure[row].insert(col);}}
 for(unsigned a=0;a<NC;++a)for(unsigned b=0;b<NC;++b)if(m.Kcap.at(a,b)!=0.)for(unsigned k=0;k<2;++k)structure[m.ix[3*m.cap[a]+k]].insert(m.ix[3*m.cap[b]+k]);
 std::vector<uint32_t> rp{0},ci;for(const auto&s:structure){for(auto i:s)ci.push_back(i);rp.push_back(ci.size());}
 need(ci.size()==38954&&rp.size()==1135,"predeclared structural CSR pattern");
 std::string p=argv[4];std::ofstream idx(p+".index.bin",std::ios::binary),values(p+".values.bin",std::ios::binary),rhs(p+".rhs.bin",std::ios::binary),sol(p+".dense.bin",std::ios::binary);
 put(idx,rp);put(idx,ci);idx.close();std::cout<<std::setprecision(17);
 using clock=std::chrono::steady_clock;
 for(unsigned step=1;step<=120;++step){
  auto t0=clock::now();Dense H(NF);A r;need(m.evaluate(x,x,v,r,&H),"exact actual initial Newton tangent");auto t1=clock::now();
  A b=m.project(r);for(double &z:b)z=-z;
  A packed;packed.reserve(ci.size());for(unsigned i=0;i<NF;++i){unsigned k=rp[i];for(unsigned j=0;j<NF;++j){double z=H.at(i,j);if(k<rp[i+1]&&ci[k]==j){packed.push_back(z);++k;}else need(z==0.&&!std::signbit(z),"off pattern exact positive zero");}need(k==rp[i+1],"all row entries");}
  need(packed.size()==ci.size(),"exact CSR values");auto t2=clock::now();
  unsigned swaps=0;A d=solve(H,b,swaps);auto t3=clock::now();A e=H.mul(d);accum(e,b,-1.);double rr=maxabs(e)/std::max(maxabs(b),1e-12);need(rr<=1e-8,"dense original linear gate");
  A endpoint=x;for(unsigned i=0;i<NF;++i)endpoint[m.free[i]]+=d[i];auto off=(step-1)*3*DOF;need(std::memcmp(endpoint.data(),trace.data()+off,DOF*sizeof(double))==0,"exact represented endpoint equals actual linked");
  put(values,packed);put(rhs,b);put(sol,d);
  auto ms=[](auto a,auto b){return std::chrono::duration<double,std::milli>(b-a).count();};
  std::cout<<"step="<<step<<" assembly_ms="<<ms(t0,t1)<<" extract_ms="<<ms(t1,t2)<<" dense_ms="<<ms(t2,t3)<<" rel="<<rr<<" swaps="<<swaps<<" rhs_max="<<maxabs(b)<<"\n";
  x.assign(trace.begin()+off,trace.begin()+off+DOF);v.assign(trace.begin()+off+DOF,trace.begin()+off+2*DOF);
 }
 std::cout<<"EXACT_TANGENT_EXPORT PASS 120 matrices 1134 DOF 38954 entries each; original endpoint exact; diagnostic only\n";return 0;
 }catch(const std::exception&e){std::cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
