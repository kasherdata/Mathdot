#define main midpoint_oracle_entry_unused
#include "midpoint_firststep.cpp"
#undef main
using namespace midpoint_preflight;
int main(int argc,char**argv){try{
 need(argc==5,"seed bounds actual trace directions");A input=readbin(argv[1],3*DOF),bb=readbin(argv[2],652),trace=readbin(argv[3],120*3*DOF),sol=readbin(argv[4],10*NF);
 A rest(input.begin(),input.begin()+DOF);Mid m(rest,bb);unsigned z=0;double worst=0;
 for(unsigned k:{1,30,60,90,120}){
  unsigned off=(k-1)*3*DOF;A q(trace.begin()+off,trace.begin()+off+DOF),x,v;
  if(k==1){x.assign(input.begin()+DOF,input.begin()+2*DOF);v.assign(input.begin()+2*DOF,input.end());}
  else{x.assign(trace.begin()+off-3*DOF,trace.begin()+off-2*DOF);v.assign(trace.begin()+off-2*DOF,trace.begin()+off-DOF);}
  Dense H(NF);A r;need(m.evaluate(q,x,v,r,&H),"actual endpoint");
  A b=m.project(r);for(double&u:b)u=-u;
  for(unsigned mode=0;mode<2;++mode){
   if(mode)for(unsigned i=0;i<NF;++i)b[i]=double(int((i*173+119)%257)-128)/128.;
   A d(sol.begin()+z*NF,sol.begin()+(z+1)*NF);++z;A e=H.mul(d);accum(e,b,-1.);
   double rel=maxabs(e)/std::max(maxabs(b),1e-12);need(rel<=1e-8,"original dense nonzero trial linear residual");worst=std::max(worst,rel);
  }
 }
 std::cout<<std::setprecision(17)<<"DENSE_NONSYM_ACTION_PASS n="<<z<<" maxrel="<<worst<<"\n";return 0;
 }catch(const std::exception&e){std::cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
