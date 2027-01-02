// Independent native dense action, physical work and geometry on the ordinary
// sparse direction for each frozen prior accepted state. No evolved trace.
#define main midpoint_oracle_entry_unused
#include "midpoint_firststep.cpp"
#undef main
using namespace midpoint_preflight;
int main(int argc,char**argv){try{
 need(argc==5,"seed bounds accepted actual trace direction");
 A input=readbin(argv[1],3*DOF),bb=readbin(argv[2],652),trace=readbin(argv[3],120*3*DOF),delta=readbin(argv[4],120*NF);
 A rest(input.begin(),input.begin()+DOF),x(input.begin()+DOF,input.begin()+2*DOF),v(input.begin()+2*DOF,input.end());Mid m(rest,bb);
 std::cout<<std::setprecision(17);
 double maxq=0,maxv=0,maxm=0,maxr=0,max_relative=0;
 for(unsigned step=1;step<=120;++step){
  A r;Dense H(NF);need(m.evaluate(x,x,v,r,&H),"exact initial feasible");A rf=m.project(r);
  A d(delta.begin()+(step-1)*NF,delta.begin()+step*NF);A lin=H.mul(d);accum(lin,rf);
  double rel=maxabs(lin)/std::max(maxabs(rf),1e-12);need(rel<=1e-8,"independent dense linear original gate");max_relative=std::max(rel,max_relative);
  A gm=H.mul(rf,true);need(dot(gm,d)<0.,"true merit descent");
  A q=x;for(unsigned k=0;k<NF;++k)q[m.free[k]]+=d[k];A rt;need(m.evaluate(q,x,v,rt,nullptr),"actual accepted candidate feasible");
  A pr=m.project(rt);double actual=dot(gm,m.project(sub(q,x)));need(actual<0.&&.5*dot(pr,pr)<=.5*dot(rf,rf)+1e-4*actual,"actual full step Armijo");
  double rn=maxabs(pr);need(rn<tolerance,"actual final residual within original gate");
  A vv=sub(q,x);for(unsigned i=0;i<DOF;++i)vv[i]=2.*vv[i]/dt-v[i];A qm=midpoint(x,q);
  m.geom(q);m.geom(qm);m.work(x,v,q,vv,rn);
  unsigned off=(step-1)*3*DOF;for(unsigned i=0;i<DOF;++i){maxq=std::max(maxq,std::abs(q[i]-trace[off+i]));maxv=std::max(maxv,std::abs(vv[i]-trace[off+DOF+i]));maxm=std::max(maxm,std::abs(qm[i]-trace[off+2*DOF+i]));}
  maxr=std::max(maxr,rn);
  need(maxq<=1e-5&&maxv<=.0005&&maxm<=1e-5,"frozen single-step candidate error");
  x.assign(trace.begin()+off,trace.begin()+off+DOF);v.assign(trace.begin()+off+DOF,trace.begin()+off+2*DOF);
 }
 std::cout<<"FROZEN_DIRECTION_PASS steps=120 maxq="<<maxq<<" maxv="<<maxv<<" maxmid="<<maxm<<" maxres="<<maxr<<" maxlin="<<max_relative<<"\n";return 0;
 }catch(const std::exception&e){std::cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
