// Paired frozen-state complete CPU solver steps, not a native engine timing.
#include "evolve_gmres_defs.inc"
int main(int argc,char**argv){try{
 need(argc==4,"seed bounds actual accepted trace");A input=readbin(argv[1],3*DOF),bb=readbin(argv[2],652),trace=readbin(argv[3],120*3*DOF);
 A rest(input.begin(),input.begin()+DOF);Mid m(rest,bb);auto p0=std::chrono::steady_clock::now();FrozenPattern p(m);auto p1=std::chrono::steady_clock::now();auto ms=[](auto a,auto b){return std::chrono::duration<double,std::milli>(b-a).count();};std::cout<<std::setprecision(17)<<"symbolic_pattern_ms="<<ms(p0,p1)<<"\n";
 auto run=[&](int rep,unsigned k,bool sparse){A x,v;unsigned off=(k-1)*3*DOF;if(k==1){x.assign(input.begin()+DOF,input.begin()+2*DOF);v.assign(input.begin()+2*DOF,input.end());}else{x.assign(trace.begin()+off-3*DOF,trace.begin()+off-2*DOF);v.assign(trace.begin()+off-2*DOF,trace.begin()+off-DOF);}
  A q,vv;auto t=std::chrono::steady_clock::now();if(sparse){Stat st;sparse_step(m,p,x,v,q,vv,st);need(st.its==1&&st.backs==0,"same one step");}else{auto d=m.step(x,v);need(d.iterations==1&&d.backtracks==0,"dense path");q=std::move(d.q);vv=std::move(d.v);}auto t1=std::chrono::steady_clock::now();
  double eq=0.,ev=0.;for(unsigned i=0;i<DOF;++i){eq=std::max(eq,std::abs(q[i]-trace[off+i]));ev=std::max(ev,std::abs(vv[i]-trace[off+DOF+i]));}need(eq<=1e-5&&ev<=.0005,"frozen control empirical gate");
  std::cout<<"PAIR rep="<<rep<<" step="<<k<<" backend="<<(sparse?"gmres":"dense")<<" total_ms="<<ms(t,t1)<<" qerr="<<eq<<" verr="<<ev<<"\n";
 };
 // warmup pair unmeasured; with the same exact test states afterwards.
 run(-1,1,false);run(-1,1,true);
 for(int r=0;r<9;++r)for(unsigned k=1;k<=111;k+=10){bool sparse_first=(r%2)!=0;run(r,k,sparse_first);run(r,k,!sparse_first);}
 std::cout<<"PAIRED_FROZEN_FULL_STEP_PASS 108 pairs (not standalone full trajectory timing or native engine)\n";return 0;
 }catch(const std::exception&e){std::cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
