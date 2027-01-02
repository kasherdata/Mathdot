#define main midpoint_firststep_unused_main
#include "midpoint_firststep.cpp"
#undef main
using namespace midpoint_preflight;

// Independent element application using explicit four-index constitutive
// formula; not the column assembly or the algebraic directional derivative.
static A action(const Mid&m,const A&q,const A&x,const A&d){
 A qm=midpoint(x,q),g=m.capmul(d);for(unsigned j=0;j<DOF;++j)g[j]=(.5+tau/dt)*g[j]+2*m.p.md[j]/(dt*dt)*d[j];
 for(const auto&t:m.p.t){M F0=m.p.deformation(t,x),F1=m.p.deformation(t,q),Fm=m.p.deformation(t,qm),D=m.p.deformation(t,d),I=transpose(inverse(Fm,det(Fm))),B=add(dev(mm(transpose(F1),F1)),dev(mm(transpose(F0),F0)),-1.),K=mm(Fm,transpose(F1));double b=lam*std::log(det(Fm))-mu;M P{};
  for(unsigned i=0;i<3;++i)for(unsigned a=0;a<3;++a)for(unsigned j=0;j<3;++j)for(unsigned c=0;c<3;++c){double Cnh=mu*double(i==j&&a==c)+lam*I[3*i+a]*I[3*j+c]-b*I[3*i+c]*I[3*j+a];double Cmat=eta/dt*(.5*double(i==j)*B[3*c+a]+Fm[3*i+c]*F1[3*j+a]+double(a==c)*K[3*i+j]-(2./3.)*Fm[3*i+a]*F1[3*j+c]);P[3*i+a]+=(.5*Cnh+Cmat)*D[3*j+c];}
  m.p.scatter(g,t,P);
 }
 return m.project(g);
}
int main(int argc,char**argv){try{need(argc==4,"input bounds actual");auto inp=readbin(argv[1],3*DOF),bb=readbin(argv[2],652),out=readbin(argv[3],3*DOF);A X(inp.begin(),inp.begin()+DOF),x(inp.begin()+DOF,inp.begin()+2*DOF),v(inp.begin()+2*DOF,inp.end()),q(out.begin(),out.begin()+DOF);Mid m(X,bb);std::cout<<std::setprecision(17);
 for(unsigned mode=0;mode<2;++mode){const A& state=mode?q:x;Dense H(NF);A r;need(m.evaluate(state,x,v,r,&H),"actual state tangent");A d(DOF);if(mode==0)d=sub(q,x);else{for(unsigned k:m.free)d[k]=1e-3*std::sin(double(k+1)*.173);};A a=action(m,state,x,d),h=H.mul(m.project(d));double e=maxabs(sub(a,h));need(e<=1e-10*std::max(maxabs(h),1e-12),"independent exact element action");
 double lin=0.;if(mode==0){A rf=m.project(r);lin=maxabs(sub(a,[&]{for(double&z:rf)z=-z;return rf;}()));need(lin<=1e-8*std::max(maxabs(m.project(r)),1e-12),"independent represented Newton direction residual");}
 std::cout<<"ELEMENT_ACTION mode="<<mode<<" max_difference="<<e<<" action_scale="<<maxabs(h)<<" represented_direction_residual="<<lin<<"\n";}
 return 0;}catch(const std::exception&e){std::cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
