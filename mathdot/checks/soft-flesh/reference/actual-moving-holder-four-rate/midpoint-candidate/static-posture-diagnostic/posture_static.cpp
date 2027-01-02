// Fixed posture gravity-only equilibrium diagnostic, neutral N4 fixture.
// Not time-stepping, not a curved holder, no contact projection or parameter tuning.
#define main midpoint_oracle_entry_unused
#include "midpoint_firststep.cpp"
#undef main
using namespace midpoint_preflight;
struct StaticPosture{
 Mid m;double anchor_scale;V gravity_delta;
 StaticPosture(A X,const A&bb,double anchor,V g):m(std::move(X),bb),anchor_scale(anchor/.2),gravity_delta(g){}
 bool eval(const A&q,double f,A&r,Dense*H)const{
  if(!m.feasible(q,true))return false;
  // Rest pad centered at local x=0; translating to left pair center -1.08R places the medial plane at local +1.08R.
  for(unsigned i=0;i<N;++i)if(q[3*i]>=1.08*R)return false;
  r=m.capmul(sub(q,m.p.X));for(unsigned k=0;k<DOF;++k)r[k]=anchor_scale*r[k]-f*m.p.md[k]*gravity_delta[k%3];
  if(H)for(unsigned a=0;a<NC;++a)for(unsigned b=0;b<NC;++b)for(unsigned k=0;k<2;++k)H->at(m.ix[3*m.cap[a]+k],m.ix[3*m.cap[b]+k])+=anchor_scale*m.Kcap.at(a,b);
  for(const auto&t:m.p.t){
   M F=m.p.deformation(t,q);double J=det(F);if(!midpoint_preflight::finite(J)||J<=.05)return false;
   M invT=transpose(inverse(F,J));double b=lam*std::log(J)-mu;
   M P=add(scale(F,mu),invT,b);m.p.scatter(r,t,P);
   if(H){for(unsigned k=0;k<4;++k)for(unsigned j=0;j<3;++j){
    int col=m.ix[3*t.id[k]+j];if(col<0)continue;M D{};for(unsigned v=0;v<3;++v)D[3*j+v]=t.G[k][v];
    M dP=add(scale(D,mu),invT,lam*mdot(invT,D));dP=add(dP,mm(mm(invT,transpose(D)),invT),-b);
    for(unsigned a=0;a<4;++a)for(unsigned i=0;i<3;++i){int row=m.ix[3*t.id[a]+i];if(row<0)continue;double v=0.;for(unsigned z=0;z<3;++z)v+=dP[3*i+z]*t.G[a][z];H->at(row,col)+=t.vol*v;}
   }}
  }
  maxabs(r);if(H)maxabs(H->a);return true;
 }
 double settle(A&q,double f,unsigned&nit,unsigned&backs)const{
  for(nit=0;nit<40;++nit){
   Dense H(NF);A r;need(eval(q,f,r,&H),"initial static contact-free feasibility");A rf=m.project(r);double norm=maxabs(rf);
   if(norm<tolerance){m.geom(q);return norm;}
   A b=rf;for(double&x:b)x=-x;unsigned swaps=0;A d=solve(H,b,swaps);
   A lin=H.mul(d);accum(lin,rf);need(maxabs(lin)<=1e-8*std::max(norm,1e-12),"strict static linear residual");
   A grad=H.mul(rf,true);need(dot(grad,d)<0.,"static merit descent");double merit=.5*dot(rf,rf),alpha=1.;bool ok=false;
   for(unsigned ls=0;ls<35;++ls){A trial=q;for(unsigned k=0;k<NF;++k)trial[m.free[k]]+=alpha*d[k];A rt;if(eval(trial,f,rt,nullptr)){A p=m.project(rt);double a=dot(grad,m.project(sub(trial,q)));if(a<0.&&.5*dot(p,p)<=merit+1e-4*a){q.swap(trial);backs+=ls;ok=true;break;}}alpha*=.5;}
   need(ok,"static residual merit line search or strict feasibility refused");
  }
  throw std::runtime_error("static Newton cap");
 }
};
int main(int argc,char**argv){try{
 need(argc==4,"seed bounds output prefix");A input=readbin(argv[1],3*DOF),bb=readbin(argv[2],652),X(input.begin(),input.begin()+DOF);
 std::cout<<std::setprecision(17);unsigned accepted=0,refused=0;
 for(double anchor:{.2,8.})for(int theta:{0,75,90,180,-45}){
  const double rad=theta*std::acos(-1.)/180.;V dg={0.,9.81*(1.-std::cos(rad)),9.81*std::sin(rad)};
  if(theta==180)dg[2]=0.;
  if(theta==90)dg[1]=9.81; // exact specified right-angle trig only
  StaticPosture s(X,bb,anchor,dg);A q=X;unsigned n=0;
  try{
   for(n=1;n<=20;++n){unsigned it=0,back=0;double res=s.settle(q,double(n)/20.,it,back);std::cout<<"LOAD anchor="<<anchor<<" theta="<<theta<<" stage="<<n<<" residual="<<res<<" it="<<it<<" back="<<back<<"\n";}
   auto geom=s.m.geom(q);V com{},com0{};double top=0.,top0=0.,total=0.;
   for(unsigned i=0;i<N;++i){double w=s.m.p.mass[i];total+=w;for(unsigned k=0;k<3;++k){com[k]+=q[3*i+k]*w;com0[k]+=X[3*i+k]*w;}top=std::max(top,q[3*i+2]);top0=std::max(top0,X[3*i+2]);}
   std::ofstream out(std::string(argv[3])+"-"+std::to_string(int(anchor*10))+"-"+std::to_string(theta)+".bin",std::ios::binary);out.write(reinterpret_cast<const char*>(q.data()),DOF*sizeof(double));need(bool(out),"write");
   std::cout<<"EQUILIBRIUM_ACCEPT anchor="<<anchor<<" theta="<<theta<<" com_dx="<<(com[0]-com0[0])/total<<" com_dy="<<(com[1]-com0[1])/total<<" com_dz="<<(com[2]-com0[2])/total<<" thickness_ratio="<<top/top0<<" volume="<<geom.ratio<<" minJ="<<geom.minJ<<" maxSkin="<<geom.maxSkin<<" maxDome="<<geom.maxDome<<" maxSlide="<<geom.maxSlide<<"\n";++accepted;
  }catch(const std::exception&e){std::cout<<"EQUILIBRIUM_REFUSED anchor="<<anchor<<" theta="<<theta<<" stage="<<n<<" reason="<<e.what()<<"\n";++refused;}
 }
 std::cout<<"POSTURE_DIAGNOSTIC cases=10 accepted="<<accepted<<" refused="<<refused<<" (not physical acceptance)\n";
 return 0;
 }catch(const std::exception&e){std::cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
