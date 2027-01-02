#define main midpoint_oracle_entry_unused
#include "midpoint_firststep.cpp"
#undef main
using namespace midpoint_preflight;
template<class T> void put(std::ofstream&f,const std::vector<T>&v){f.write(reinterpret_cast<const char*>(v.data()),v.size()*sizeof(T));need(bool(f),"write");}
int main(int argc,char**argv){try{
 need(argc==5,"seed bounds actual linked trace output prefix");
 A input=readbin(argv[1],3*DOF),bb=readbin(argv[2],652),trace=readbin(argv[3],120*3*DOF);
 A rest(input.begin(),input.begin()+DOF);Mid m(rest,bb);
 std::vector<std::set<unsigned>> structure(NF);
 for(unsigned i=0;i<NF;++i)structure[i].insert(i);
 for(const auto&t:m.p.t)for(auto a:t.id)for(unsigned i=0;i<3;++i){int row=m.ix[3*a+i];if(row<0)continue;for(auto b:t.id)for(unsigned j=0;j<3;++j){int col=m.ix[3*b+j];if(col>=0)structure[row].insert(col);}}
 for(unsigned a=0;a<NC;++a)for(unsigned b=0;b<NC;++b)if(m.Kcap.at(a,b)!=0.)for(unsigned k=0;k<2;++k)structure[m.ix[3*m.cap[a]+k]].insert(m.ix[3*m.cap[b]+k]);
 std::vector<uint32_t> rp{0},ci;for(const auto&s:structure){for(auto i:s)ci.push_back(i);rp.push_back(ci.size());}need(ci.size()==38954,"exact pattern");
 std::string o=argv[4];std::ofstream ix(o+".index.bin",std::ios::binary),va(o+".values.bin",std::ios::binary),rh(o+".rhs.bin",std::ios::binary),so(o+".dense.bin",std::ios::binary);put(ix,rp);put(ix,ci);ix.close();std::cout<<std::setprecision(17);
 for(unsigned k:{1,30,60,90,120}){
  const unsigned off=(k-1)*3*DOF;
  A q(trace.begin()+off,trace.begin()+off+DOF),x,v;
  if(k==1){x.assign(input.begin()+DOF,input.begin()+2*DOF);v.assign(input.begin()+2*DOF,input.end());}
  else{x.assign(trace.begin()+off-3*DOF,trace.begin()+off-2*DOF);v.assign(trace.begin()+off-2*DOF,trace.begin()+off-DOF);}
  Dense H(NF);A r;need(m.evaluate(q,x,v,r,&H),"accepted endpoint nonzero trial tangent");double skew=0.;for(unsigned i=0;i<NF;++i)for(unsigned j=0;j<NF;++j)skew=std::max(skew,std::abs(H.at(i,j)-H.at(j,i)));
  need(skew>1e-7&&maxabs(sub(q,x))>0.,"genuinely nonsymmetric actual endpoint");
  if(k==1)m.fd(q,x,v);
  A packed;for(unsigned i=0;i<NF;++i){unsigned t=rp[i];for(unsigned j=0;j<NF;++j){double z=H.at(i,j);if(t<rp[i+1]&&ci[t]==j){packed.push_back(z);++t;}else need(z==0.&&!std::signbit(z),"offpattern exact +zero");}need(t==rp[i+1],"sorted pattern");}
  A b=m.project(r);for(double&z:b)z=-z;
  for(unsigned mode=0;mode<2;++mode){
   if(mode==1)for(unsigned i=0;i<NF;++i)b[i]=double(int((i*173+119)%257)-128)/128.;
   unsigned swaps=0;A d=solve(H,b,swaps);A e=H.mul(d);accum(e,b,-1.);double rel=maxabs(e)/std::max(maxabs(b),1e-12);need(rel<=1e-8,"dense original action");
   put(va,packed);put(rh,b);put(so,d);
   std::cout<<"step="<<k<<" mode="<<mode<<" skew="<<skew<<" maxinc="<<maxabs(sub(q,x))<<" dense_rel="<<rel<<"\n";
  }
 }
 std::cout<<"NONSYMMETRIC_CONTROLS PASS 5 actual nonzero trial tangents,10 RHS; diagnostic only\n";return 0;
 }catch(const std::exception&e){std::cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
