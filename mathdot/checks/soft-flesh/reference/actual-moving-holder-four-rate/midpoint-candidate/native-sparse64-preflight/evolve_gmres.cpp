// Isolated candidate path; exact original dense assembly and checks retained.
// This is not direct sparse assembly or a production solver.
#define main midpoint_oracle_entry_unused
#include "midpoint_firststep.cpp"
#undef main
#include "gmres64_ilu0.h"
#include <chrono>
using namespace midpoint_preflight;
struct FrozenPattern {
 mdmp_sparse64::CSR a;
 explicit FrozenPattern(const Mid&m){
  a.n=NF;std::vector<std::set<unsigned>> rows(NF);for(unsigned i=0;i<NF;++i)rows[i].insert(i);
  for(const auto&t:m.p.t)for(auto u:t.id)for(unsigned i=0;i<3;++i){int row=m.ix[3*u+i];if(row<0)continue;for(auto v:t.id)for(unsigned j=0;j<3;++j){int col=m.ix[3*v+j];if(col>=0)rows[row].insert(col);}}
  for(unsigned i=0;i<NC;++i)for(unsigned j=0;j<NC;++j)if(m.Kcap.at(i,j)!=0.)for(unsigned k=0;k<2;++k)rows[m.ix[3*m.cap[i]+k]].insert(m.ix[3*m.cap[j]+k]);
  a.row.push_back(0);for(auto&s:rows){for(auto j:s)a.col.push_back(j);a.row.push_back(a.col.size());}need(a.col.size()==38954,"exact structural pattern");a.value.resize(a.col.size());
 }
 void fill(const Dense&H){
  for(unsigned i=0;i<NF;++i){int k=a.row[i];for(unsigned j=0;j<NF;++j){double z=H.at(i,j);if(k<a.row[i+1]&&a.col[k]==int(j)){a.value[k++]=z;}else need(z==0.&&!std::signbit(z),"strict offpattern +zero");}need(k==a.row[i+1],"exact row fill");}
 }
};
struct Stat {unsigned its=0,backs=0,evals=0,linear=0,cycles=0;double res=0,linear_rel=0;};
void sparse_step(const Mid&m,FrozenPattern&p,const A&x,const A&v,A&q,A&vv,Stat&st){
 q=x;
 for(unsigned it=0;it<40;++it){
  A r;Dense H(NF);need(m.evaluate(q,x,v,r,&H),"initial midpoint feasibility");++st.evals;A rf=m.project(r);st.res=maxabs(rf);
  if(st.res<tolerance){st.its=it;vv=sub(q,x);for(unsigned k=0;k<DOF;++k)vv[k]=2.*vv[k]/dt-v[k];m.geom(q);m.geom(midpoint(x,q));m.work(x,v,q,vv,st.res);return;}
  A minus=rf;for(double&z:minus)z=-z;p.fill(H);A d;mdmp_sparse64::Stats gs;
  need(mdmp_sparse64::solve(p.a,minus,d,gs),"fixed GMRES/ILU0 refused");st.linear+=gs.iterations;st.cycles+=gs.cycles;
  A lin=H.mul(d);accum(lin,rf);double err=maxabs(lin);st.linear_rel=std::max(st.linear_rel,err/std::max(st.res,1e-12));
  need(err<=1e-8*std::max(st.res,1e-12),"independent exact dense strict linear residual");
  A gmerit=H.mul(rf,true);need(dot(gmerit,d)<0.,"true merit descent");double merit=.5*dot(rf,rf),alpha=1.;bool accept=false;
  for(unsigned ls=0;ls<35;++ls){A t=q;for(unsigned k=0;k<NF;++k)t[m.free[k]]+=alpha*d[k];A rt;++st.evals;bool ok=m.evaluate(t,x,v,rt,nullptr);double actual=dot(gmerit,m.project(sub(t,q)));if(ok&&actual<0.){A pr=m.project(rt);if(.5*dot(pr,pr)<=merit+1e-4*actual){q=std::move(t);st.backs+=ls;accept=true;break;}}alpha*=.5;}need(accept,"midpoint merit line search refused");
 }
 throw std::runtime_error("Newton cap");
}
int main(int argc,char**argv){try{
 need(argc==4,"seed bounds output only (comparison external)");A input=readbin(argv[1],3*DOF),bb=readbin(argv[2],652);
 A rest(input.begin(),input.begin()+DOF),x(input.begin()+DOF,input.begin()+2*DOF),v(input.begin()+2*DOF,input.end());Mid m(rest,bb);FrozenPattern p(m);std::ofstream out(argv[3],std::ios::binary|std::ios::trunc);need(bool(out),"new output");
 std::cout<<std::setprecision(17);
 for(unsigned k=1;k<=120;++k){Stat st;A q,vv;auto t=std::chrono::steady_clock::now();sparse_step(m,p,x,v,q,vv,st);auto t1=std::chrono::steady_clock::now();
  // Existing reference one accepted Newton/no backtracking gate, no retune.
  need(st.its==1&&st.backs==0,"different Newton/Armijo path, stop and retain actual prefix");
  A qm=midpoint(x,q);for(const A *s:{&q,&vv,&qm})out.write(reinterpret_cast<const char*>(s->data()),DOF*sizeof(double));out.flush();need(bool(out),"raw prefix");
  x.swap(q);v.swap(vv);std::cout<<"ACCEPT step="<<k<<" nonlinear="<<st.its<<" backtracks="<<st.backs<<" evals="<<st.evals<<" inner="<<st.linear<<" cycles="<<st.cycles<<" res="<<st.res<<" linrel="<<st.linear_rel<<" ms="<<std::chrono::duration<double,std::milli>(t1-t).count()<<"\n";
 }
 std::cout<<"EVOLVED_GMRES120_PASS actual standalone (external geometry and reference audit pending)\n";return 0;
 }catch(const std::exception&e){std::cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
