#include <fstream>
#include <set>
#include <utility>
#include <type_traits>
#include "fixture_topology.h"
// Test-only curved N4 CPU FEM prerequisite. Standalone C++17, no engine hooks.
// Input: authenticated fixture and raw controls serialized by companion auditor.
// Independent fixed-holder midpoint first-step test only.
#include <array>
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <iomanip>
#include <stdexcept>
#include <limits>
#include <string>

namespace midpoint_preflight {
using V=std::array<double,3>;
using M=std::array<double,9>;
using A=std::vector<double>;
constexpr double mu=700., bulk=35000., lam=bulk-2.*mu/3., rho=1000., lag=.012, R=.065, dt=1./60.;
constexpr double tolerance=1e-6*mu*R*R;
constexpr unsigned N=405,T=1536,NC=81,DOF=3*N;
void need(bool ok,const char *why) {if(!ok)throw std::runtime_error(why);}
bool finite(double x){return std::isfinite(x);}
double maxabs(const A& a){double r=0.;for(double x:a){need(finite(x),"nonfinite vector");r=std::max(r,std::abs(x));}return r;}
double dot(const A& a,const A& b){need(a.size()==b.size(),"dot shape");double s=0.;for(unsigned i=0;i<a.size();++i)s+=a[i]*b[i];return s;}
double mdot(const M&a,const M&b){double s=0.;for(unsigned i=0;i<9;++i)s+=a[i]*b[i];return s;}
M eye(){return {1,0,0,0,1,0,0,0,1};}
M transpose(const M&a){M b{};for(unsigned i=0;i<3;++i)for(unsigned j=0;j<3;++j)b[3*i+j]=a[3*j+i];return b;}
M mm(const M&a,const M&b){M c{};for(unsigned i=0;i<3;++i)for(unsigned j=0;j<3;++j)for(unsigned k=0;k<3;++k)c[3*i+j]+=a[3*i+k]*b[3*k+j];return c;}
M add(const M&a,const M&b,double s=1.){M c{};for(unsigned i=0;i<9;++i)c[i]=a[i]+s*b[i];return c;}
M scale(const M&a,double s){M c{};for(unsigned i=0;i<9;++i)c[i]=s*a[i];return c;}
M dev(M a){const double t=(a[0]+a[4]+a[8])/3.;a[0]-=t;a[4]-=t;a[8]-=t;return a;}
double det(const M&a){return a[0]*(a[4]*a[8]-a[5]*a[7])-a[1]*(a[3]*a[8]-a[5]*a[6])+a[2]*(a[3]*a[7]-a[4]*a[6]);}
M inverse(const M&a,double j){
    need(finite(j)&&j>0.,"inverse positive determinant");
    return scale(M{a[4]*a[8]-a[5]*a[7],a[2]*a[7]-a[1]*a[8],a[1]*a[5]-a[2]*a[4],
                   a[5]*a[6]-a[3]*a[8],a[0]*a[8]-a[2]*a[6],a[2]*a[3]-a[0]*a[5],
                   a[3]*a[7]-a[4]*a[6],a[1]*a[6]-a[0]*a[7],a[0]*a[4]-a[1]*a[3]},1./j);
}
struct Tet{std::array<uint32_t,4> id;std::array<V,4> G;double vol;};

struct Model{
    A X,mass,md;std::vector<Tet> t;std::vector<bool> fixed;double restvol=0.,min_rest_edge=std::numeric_limits<double>::infinity();
    Model(A q,const std::vector<std::array<uint32_t,4>>& cells,const std::vector<uint32_t>& cap):X(std::move(q)),mass(N,0.),md(DOF,0.),fixed(DOF,false){
        need(X.size()==DOF&&cells.size()==T&&cap.size()==NC,"pinned N4 dimensions");
        maxabs(X);
        for(auto k:cap){need(k<N&&!fixed[3*k+2]&&X[3*k+2]==0.,"unique planar cap");fixed[3*k+2]=true;}
        for(unsigned i=0;i<N;++i)need((X[3*i+2]==0.)==fixed[3*i+2]&&X[3*i+2]>=0.,"complete cap/halfspace");
        for(auto ids:cells){
            Tet c{};c.id=ids;auto s=ids;std::sort(s.begin(),s.end());
            need(s.back()<N&&std::adjacent_find(s.begin(),s.end())==s.end(),"tet indices");
            for(unsigned a=0;a<4;++a)for(unsigned b=a+1;b<4;++b){double d2=0.;for(unsigned k=0;k<3;++k){const double d=X[3*ids[a]+k]-X[3*ids[b]+k];d2+=d*d;}min_rest_edge=std::min(min_rest_edge,std::sqrt(d2));}
            M D{};for(unsigned i=0;i<3;++i)for(unsigned j=0;j<3;++j)D[3*i+j]=X[3*ids[j+1]+i]-X[3*ids[0]+i];
            const double j=det(D);need(finite(j)&&j>0.,"positive rest tetra");
            c.vol=j/6.;restvol+=c.vol;const M inv=inverse(D,j);
            for(unsigned a=1;a<4;++a)for(unsigned k=0;k<3;++k){c.G[a][k]=inv[3*(a-1)+k];c.G[0][k]-=c.G[a][k];}
            for(auto id:ids)mass[id]+=rho*c.vol/4.;
            t.push_back(c);
        }
        double sum=0.;for(unsigned i=0;i<N;++i){need(mass[i]>0.&&finite(mass[i]),"positive nodal mass");sum+=mass[i];for(unsigned a=0;a<3;++a)md[3*i+a]=mass[i];}
        need(std::abs(sum-rho*restvol)<1e-12&&std::abs(restvol-.000564953982993307)<1e-15,"pinned rest mass/volume");
    }
    M deformation(const Tet& c,const A& q)const {
        M F{};for(unsigned a=0;a<4;++a)for(unsigned i=0;i<3;++i)for(unsigned k=0;k<3;++k)F[3*i+k]+=q[3*c.id[a]+i]*c.G[a][k];
        return F;
    }

    void scatter(A& g,const Tet& c,const M& P)const {
        for(unsigned a=0;a<4;++a)for(unsigned i=0;i<3;++i){double f=0.;for(unsigned k=0;k<3;++k)f+=P[3*i+k]*c.G[a][k];g[3*c.id[a]+i]+=c.vol*f;}
    }

};
constexpr unsigned NF=DOF-NC;
constexpr double tau=.012, eta=mu*lag, abswork=1e-10, absforce=1e-8, rel=1e-8, affine=1e-10;
double close(double a,double b,double t,const char*label){need(finite(a)&&finite(b)&&std::abs(a-b)<=t+rel*std::abs(b),label);return std::abs(a-b);}
double maxm(const M&a){double z=0.;for(auto v:a){need(finite(v),"nonfinite matrix");z=std::max(z,std::abs(v));}return z;}
A readbin(const std::string&path,unsigned n){static_assert(sizeof(double)==8&&std::numeric_limits<double>::is_iec559,"IEEE double");uint16_t e=1;need(*reinterpret_cast<unsigned char*>(&e)==1,"LE machine");std::ifstream f(path,std::ios::binary);need(bool(f),"input file");A x(n);f.read(reinterpret_cast<char*>(x.data()),std::streamsize(n*sizeof(double)));need(f.gcount()==std::streamsize(n*sizeof(double)),"exact data length");char c;need(!f.get(c),"trailing data");maxabs(x);return x;}
A sub(const A&a,const A&b){A r(a.size());need(a.size()==b.size(),"sub shape");for(unsigned i=0;i<a.size();++i)r[i]=a[i]-b[i];return r;}
A midpoint(const A&x,const A&q){A m(x.size());for(unsigned i=0;i<x.size();++i)m[i]=x[i]+.5*(q[i]-x[i]);return m;}
void accum(A&a,const A&b,double s=1.){need(a.size()==b.size(),"add shape");for(unsigned i=0;i<a.size();++i)a[i]+=s*b[i];}
using Face=std::array<uint32_t,3>;
using Edge=std::array<uint32_t,2>;
double len3(V a){return std::sqrt(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]);}
V diff(const A&q,unsigned a,unsigned b){return {q[3*a]-q[3*b],q[3*a+1]-q[3*b+1],q[3*a+2]-q[3*b+2]};}
double vdot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
V cross(V a,V b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
struct Dense{unsigned n;A a;explicit Dense(unsigned k):n(k),a(size_t(k)*k,0.){}double& at(unsigned i,unsigned j){return a[size_t(i)*n+j];}double at(unsigned i,unsigned j)const{return a[size_t(i)*n+j];}A mul(const A&x,bool tr=false)const{A y(n);for(unsigned i=0;i<n;++i)for(unsigned j=0;j<n;++j)y[i]+=(tr?at(j,i):at(i,j))*x[j];return y;}};
A solve(Dense a,A b,unsigned&swaps){const unsigned n=a.n;need(n==b.size(),"dense shape");for(unsigned k=0;k<n;++k){unsigned p=k;for(unsigned i=k+1;i<n;++i)if(std::abs(a.at(i,k))>std::abs(a.at(p,k)))p=i;need(finite(a.at(p,k))&&a.at(p,k)!=0.,"zero/nonfinite dense pivot");if(p!=k){for(unsigned j=0;j<n;++j)std::swap(a.at(k,j),a.at(p,j));std::swap(b[k],b[p]);++swaps;}const double pivot=a.at(k,k);for(unsigned i=k+1;i<n;++i){double f=a.at(i,k)/pivot;a.at(i,k)=0.;for(unsigned j=k+1;j<n;++j)a.at(i,j)-=f*a.at(k,j);b[i]-=f*b[k];}}A x(n);for(unsigned k=n;k-->0;){double s=b[k];for(unsigned j=k+1;j<n;++j)s-=a.at(k,j)*x[j];x[k]=s/a.at(k,k);}maxabs(x);return x;}
struct MatState{M F0,F1,Fm,invT,dB;double b;};
struct Geometry{double ratio=0.,minJ=1e100,maxSkin=0.,maxDome=0.,maxPrincipal=0.,maxAll=0.,minZ=1e100,maxSlide=0.;};
struct Mid{
 Model p;std::vector<uint32_t> cap;std::vector<Face> faces;std::vector<int> ix;std::vector<unsigned> free;Dense Kcap;A bb;std::set<Edge> all,skin,dome;
 Mid(A rest,const A&bounds):p(std::move(rest),std::vector<std::array<uint32_t,4>>(fixture_tets.begin(),fixture_tets.end()),std::vector<uint32_t>(fixture_cap.begin(),fixture_cap.end())),cap(fixture_cap.begin(),fixture_cap.end()),faces(fixture_boundary.begin(),fixture_boundary.end()),ix(DOF,-1),Kcap(NC),bb(bounds){
 need(bb.size()==4+8*NC,"exact bounds layout");for(unsigned k=0;k<DOF;++k)if(!p.fixed[k]){ix[k]=int(free.size());free.push_back(k);}need(free.size()==NF&&NF==1134,"1134 tangential-free dofs");
 auto iscap=[&](uint32_t i){return p.fixed[3*i+2];};A lump(NC);std::vector<int> ci(N,-1);for(unsigned i=0;i<NC;++i)ci[cap[i]]=int(i);
 unsigned capfaces=0;double area=0.;
 for(Face f:faces){for(unsigned a=0;a<3;++a){Edge e{f[a],f[(a+1)%3]};std::sort(e.begin(),e.end());skin.insert(e);if(!(iscap(f[0])&&iscap(f[1])&&iscap(f[2])))dome.insert(e);}
 if(iscap(f[0])&&iscap(f[1])&&iscap(f[2])){++capfaces;double s=.5*len3(cross(diff(p.X,f[1],f[0]),diff(p.X,f[2],f[0])));need(s>0.,"cap triangle area");area+=s;for(unsigned i=0;i<3;++i){lump[ci[f[i]]]+=s/3.;for(unsigned j=0;j<3;++j)Kcap.at(ci[f[i]],ci[f[j]])+=mu*.2/R*s/12.*(i==j?2.:1.);}}}
 for(auto c:p.t)for(unsigned i=0;i<4;++i)for(unsigned j=i+1;j<4;++j){Edge e{c.id[i],c.id[j]};std::sort(e.begin(),e.end());all.insert(e);}
 need(capfaces==128&&faces.size()==512,"boundary cap topology");double total=0.;for(unsigned i=0;i<NC;++i){double row=0.;for(unsigned j=0;j<NC;++j){need(Kcap.at(i,j)==Kcap.at(j,i),"exact symmetric P1");row+=Kcap.at(i,j);}close(row,lump[i]*mu*.2/R,1e-12,"cap row sums");total+=row;}close(total,28.383732859031234,absforce,"cap uniform stiffness");close(total,area*mu*.2/R,absforce,"P1 physical area stiffness");
 }
 A project(const A&a)const{A r(NF);for(unsigned i=0;i<NF;++i)r[i]=a[free[i]];return r;}
 A capmul(const A&a)const{A r(DOF);for(unsigned i=0;i<NC;++i)for(unsigned j=0;j<NC;++j)for(unsigned k=0;k<2;++k)r[3*cap[i]+k]+=Kcap.at(i,j)*a[3*cap[j]+k];return r;}
 bool feasible(const A&q,bool supplementary=false)const{for(unsigned i=0;i<N;++i){double x=q[3*i],y=q[3*i+1],z=q[3*i+2];if(!finite(x)||!finite(y)||!finite(z)||x<bb[0]||x>bb[1]||y<bb[2]||y>bb[3])return false;if(p.fixed[3*i+2]){if(std::memcmp(&z,&p.X[3*i+2],sizeof(double))!=0)return false;}else if(z<=0.)return false;}for(unsigned i=0;i<NC;++i)for(unsigned k=0;k<2;++k){unsigned j=2*i+k;double c=q[3*cap[i]+k];if(c<bb[4+j]||c>bb[4+2*NC+j])return false;if(supplementary&&(c<bb[4+4*NC+j]||c>bb[4+6*NC+j]))return false;}return true;}
 Geometry geom(const A&q)const{need(feasible(q,true),"endpoint geometry bounds");Geometry g;double vol=0.;for(const auto&t:p.t){double j=det(p.deformation(t,q));need(finite(j)&&j>.05,"positive J");g.minJ=std::min(g.minJ,j);vol+=j*t.vol;}g.ratio=vol/p.restvol;need(std::abs(g.ratio-1.)<=.03,"volume<=3%");auto edges=[&](const std::set<Edge>&e){std::vector<double> v;for(auto i:e){double r=len3(diff(q,i[0],i[1]))/len3(diff(p.X,i[0],i[1]));need(finite(r)&&r>0.,"edge ratio");v.push_back(r);}return *std::max_element(v.begin(),v.end());};g.maxAll=edges(all);g.maxSkin=edges(skin);g.maxDome=edges(dome);need(g.maxSkin<1.4&&g.maxDome<1.4,"skin and dome edge maximum<1.4 (implies p95/tail mean)");for(auto f:faces){V u=diff(p.X,f[1],f[0]),v=diff(p.X,f[2],f[0]),a=diff(q,f[1],f[0]),b=diff(q,f[2],f[0]);double A=vdot(u,u),B=vdot(u,v),C=vdot(v,v),aa=vdot(a,a),bb_=vdot(a,b),cc=vdot(b,b),den=A*C-B*B,d=aa*cc-bb_*bb_,tr=(C*aa+A*cc-2.*B*bb_)/den,detg=d/den;need(den>0.&&detg>0.&&tr>0.,"positive boundary Gram");double l=.5*(tr+std::sqrt(std::max(0.,tr*tr-4.*detg)));g.maxPrincipal=std::max(g.maxPrincipal,std::sqrt(l));}for(unsigned i=0;i<N;++i)if(!p.fixed[3*i+2])g.minZ=std::min(g.minZ,q[3*i+2]);for(auto i:cap)for(unsigned k=0;k<2;++k)g.maxSlide=std::max(g.maxSlide,std::abs(q[3*i+k]-p.X[3*i+k]));return g;}
 bool evaluate(const A&q,const A&x,const A&v,A&r,Dense*H)const{
 A qm=midpoint(x,q),dx=sub(q,x);if(!feasible(q)||!feasible(qm))return false;
 r=capmul(sub(qm,p.X));accum(r,capmul(dx),tau/dt);
 for(unsigned i=0;i<DOF;++i)r[i]+=2.*p.md[i]/(dt*dt)*(dx[i]-dt*v[i]);
 if(H){for(unsigned i=0;i<NF;++i)H->at(i,i)=2.*p.md[free[i]]/(dt*dt);for(unsigned a=0;a<NC;++a)for(unsigned b=0;b<NC;++b)for(unsigned k=0;k<2;++k)H->at(ix[3*cap[a]+k],ix[3*cap[b]+k])+=(.5+tau/dt)*Kcap.at(a,b);}
 for(const auto&t:p.t){MatState s{};s.F0=p.deformation(t,x);s.F1=p.deformation(t,q);s.Fm=p.deformation(t,qm);double j=det(s.Fm),j1=det(s.F1);if(!finite(j)||!finite(j1)||j<=.05||j1<=.05)return false;s.invT=transpose(inverse(s.Fm,j));s.b=lam*std::log(j)-mu;s.dB=add(dev(mm(transpose(s.F1),s.F1)),dev(mm(transpose(s.F0),s.F0)),-1.);
 M P=add(scale(s.Fm,mu),s.invT,s.b);P=add(P,mm(s.Fm,s.dB),eta/dt);p.scatter(r,t,P);
 if(H){for(unsigned b=0;b<4;++b)for(unsigned k=0;k<3;++k){int col=ix[3*t.id[b]+k];if(col<0)continue;M D{};for(unsigned z=0;z<3;++z)D[3*k+z]=t.G[b][z];
 M NHD=add(scale(D,mu),s.invT,lam*mdot(s.invT,D));NHD=add(NHD,mm(mm(s.invT,transpose(D)),s.invT),-s.b);
 M dB=dev(add(mm(transpose(s.F1),D),mm(transpose(D),s.F1)));
 M dP=add(scale(NHD,.5),add(scale(mm(D,s.dB),.5),mm(s.Fm,dB)),eta/dt);
 for(unsigned a=0;a<4;++a)for(unsigned i=0;i<3;++i){int row=ix[3*t.id[a]+i];if(row<0)continue;double f=0.;for(unsigned z=0;z<3;++z)f+=dP[3*i+z]*t.G[a][z];H->at(row,col)+=t.vol*f;}
 }}}
 maxabs(r);if(H)maxabs(H->a);return true;}
 void work(const A&x,const A&v,const A&q,const A&vv,double residual)const{
 A dx=sub(q,x),qm=midpoint(x,q),gI(DOF),gNH(DOF),gMat(DOF);A gCap=capmul(sub(qm,p.X)),gIf=capmul(dx);for(unsigned i=0;i<DOF;++i){gIf[i]*=tau/dt;gI[i]=p.md[i]/dt*(vv[i]-v[i]);}
 double dK=0.,dNH=0.,DMat=0.,nodal_mat=0.,secant=0.,grad=0.,mid=0.;for(unsigned k=0;k<DOF;++k){dK+=.5*p.md[k]*(vv[k]*vv[k]-v[k]*v[k]);if(p.fixed[k])need(dx[k]==0.&&vv[k]==0.,"fixed normal work");}
 for(const auto&t:p.t){M F0=p.deformation(t,x),F1=p.deformation(t,q),Fm=p.deformation(t,qm),dF=p.deformation(t,dx),dB=add(dev(mm(transpose(F1),F1)),dev(mm(transpose(F0),F0)),-1.);grad=std::max(grad,maxm(add(add(F1,F0,-1.),dF,-1.)));mid=std::max(mid,maxm(add(Fm,scale(add(F0,F1),.5),-1.)));secant=std::max(secant,maxm(add(dB,dev(add(mm(transpose(Fm),dF),mm(transpose(dF),Fm))),-1.)));
 auto energy=[](const M& F){double l=std::log(det(F));return .5*mu*(mdot(F,F)-3.)-mu*l+.5*lam*l*l;};
 dNH+=t.vol*(energy(F1)-energy(F0));double j=det(Fm);M Pnh=add(scale(Fm,mu),transpose(inverse(Fm,j)),lam*std::log(j)-mu),Pm=scale(mm(Fm,dB),eta/dt);p.scatter(gNH,t,Pnh);p.scatter(gMat,t,Pm);DMat+=eta/(2.*dt)*t.vol*mdot(dB,dB);nodal_mat+=t.vol*mdot(Pm,dF);}
 need(grad<=affine&&mid<=affine&&secant<=affine,"affine work identities");
 A d0=sub(x,p.X),d1=sub(q,p.X);double dCap=.5*(dot(d1,capmul(d1))-dot(d0,capmul(d0))),DIf=tau/dt*dot(dx,capmul(dx)),RNH=dot(gNH,dx)-dNH;A r=gI;accum(r,gNH);accum(r,gCap);accum(r,gIf);accum(r,gMat);double rr=maxabs(project(r));need(rr<tolerance,"independent stationarity");close(residual,rr,absforce,"independent residual equality");
 double Wres=dot(r,dx),sum=0.;for(auto i:free)sum+=std::abs(dx[i]);double bound=rr*sum;need(DIf>=0.&&DMat>=0.&&std::abs(Wres)<=bound+abswork+rel*bound,"residual work bound and dissipation");double werr=0.;werr=std::max(werr,close(dot(gI,dx),dK,abswork,"inertia secant"));werr=std::max(werr,close(dot(gCap,dx),dCap,abswork,"cap secant"));werr=std::max(werr,close(dot(gIf,dx),DIf,abswork,"interface work"));werr=std::max(werr,close(dot(gMat,dx),nodal_mat,abswork,"material nodal"));werr=std::max(werr,close(nodal_mat,DMat,abswork,"material physical"));double closure=dK+dCap+dNH+DIf+DMat+RNH-Wres;werr=std::max(werr,close(closure,0.,abswork,"energy closure"));std::cout<<"WORK residual="<<rr<<" closure="<<closure<<" max_identity_error="<<werr<<" DIf="<<DIf<<" DMat="<<DMat<<" NH_remainder="<<RNH<<" affine="<<std::max({grad,mid,secant})<<"\n";}
 struct Step{A q,v;unsigned iterations=0,backtracks=0,evaluations=0,swaps=0;double residual=0.,linear=0.;};
 Step step(const A&x,const A&v)const{Step s;s.q=x;for(unsigned it=0;it<40;++it){A r;Dense H(NF);need(evaluate(s.q,x,v,r,&H),"initial midpoint feasibility");++s.evaluations;A rf=project(r);s.residual=maxabs(rf);
 if(s.residual<tolerance){s.iterations=it;s.v=sub(s.q,x);for(unsigned k=0;k<DOF;++k)s.v[k]=2.*s.v[k]/dt-v[k];geom(s.q);geom(midpoint(x,s.q));work(x,v,s.q,s.v,s.residual);return s;}
 A minus=rf;for(double&a:minus)a=-a;A d=solve(H,minus,s.swaps);A lin=H.mul(d);accum(lin,rf);double err=maxabs(lin);s.linear=std::max(s.linear,err);need(err<=1e-8*std::max(s.residual,1e-12),"strict linear residual");A gmerit=H.mul(rf,true);need(dot(gmerit,d)<0.,"true merit descent");double merit=.5*dot(rf,rf),alpha=1.;bool accept=false;
 for(unsigned ls=0;ls<35;++ls){A t=s.q;for(unsigned k=0;k<NF;++k)t[free[k]]+=alpha*d[k];A rt;++s.evaluations;bool ok=evaluate(t,x,v,rt,nullptr);double actual=dot(gmerit,project(sub(t,s.q)));if(ok&&actual<0.){A pr=project(rt);if(.5*dot(pr,pr)<=merit+1e-4*actual){s.q=std::move(t);s.backtracks+=ls;accept=true;break;}}alpha*=.5;}need(accept,"midpoint merit line search refused");}throw std::runtime_error("Newton cap");}
 void fd(const A&q,const A&x,const A&v)const{A r;Dense H(NF);need(evaluate(q,x,v,r,&H),"FD base");double maxerr=0.,maxrel=0.,asym=0.;unsigned checks=0;for(unsigned j=0;j<NF;++j){A a=q,b=q;double h=1e-7;a[free[j]]+=h;b[free[j]]-=h;A ra,rb;need(evaluate(a,x,v,ra,nullptr)&&evaluate(b,x,v,rb,nullptr),"FD feasible");double den=a[free[j]]-b[free[j]];for(unsigned k=0;k<NF;++k){double z=(ra[free[k]]-rb[free[k]])/den,e=std::abs(z-H.at(k,j));maxerr=std::max(maxerr,e);maxrel=std::max(maxrel,e/std::max(1.,std::abs(H.at(k,j))));asym=std::max(asym,std::abs(H.at(k,j)-H.at(j,k)));need(e<=1e-6*std::max(1.,std::abs(H.at(k,j))),"full residual finite difference");++checks;}}need(asym>1e-7,"genuinely nonsymmetric tangent witness");std::cout<<"FD full entries="<<checks<<" max_abs="<<maxerr<<" max_scaled="<<maxrel<<" max_asym="<<asym<<"\n";}
};
int main(int argc,char**argv){try{need(argc==5,"input reference bounds output paths");std::cout<<std::setprecision(17);A input=readbin(argv[1],3*DOF),ref=readbin(argv[2],3*DOF),bounds=readbin(argv[3],652);A X(input.begin(),input.begin()+DOF),q0(input.begin()+DOF,input.begin()+2*DOF),v0(input.begin()+2*DOF,input.end());Mid m(X,bounds);
 Dense pivot(2);pivot.at(0,0)=0.;pivot.at(0,1)=2.;pivot.at(1,0)=1.;pivot.at(1,1)=3.;unsigned swaps=0;auto solution=solve(pivot,{4.,7.},swaps);need(swaps==1&&solution[0]==1.&&solution[1]==2.,"row swap control");
 auto static_step=m.step(X,A(DOF));need(static_step.iterations==0&&std::memcmp(static_step.q.data(),X.data(),DOF*sizeof(double))==0&&maxabs(static_step.v)==0.,"exact static control");
 // Derivative preflight on the supplied, independently audited first endpoint;
 // neither reference endpoint nor its tangent is used to initialize Newton.
 A qref(ref.begin(),ref.begin()+DOF);m.fd(qref,q0,v0);
 auto s=m.step(q0,v0);A vref(ref.begin()+DOF,ref.begin()+2*DOF),mref(ref.begin()+2*DOF,ref.end());A qm=midpoint(q0,s.q);
 double dq=maxabs(sub(s.q,qref)),dv=maxabs(sub(s.v,vref)),dm=maxabs(sub(qm,mref));need(dq<=1e-6&&dv<=.00012&&dm<=.5e-6,"predeclared first-step comparison");
 auto g=m.geom(s.q),gm=m.geom(qm);
 std::ofstream out(argv[4],std::ios::binary|std::ios::trunc);need(bool(out),"output actual step");for(const A* a:{&s.q,&s.v,&qm})out.write(reinterpret_cast<const char*>(a->data()),DOF*sizeof(double));need(bool(out),"write actual step");out.close();
 std::cout<<"FIRST_STEP q_error_m="<<dq<<" v_error_m_s="<<dv<<" midpoint_error_m="<<dm<<" iterations="<<s.iterations<<" evaluations="<<s.evaluations<<" backtracks="<<s.backtracks<<" swaps="<<s.swaps<<" residual_N="<<s.residual<<" maxlinear_N="<<s.linear<<" endpoint_vol="<<g.ratio<<" endpoint_minJ="<<g.minJ<<" endpoint_skin="<<g.maxSkin<<" endpoint_dome="<<g.maxDome<<" endpoint_principal="<<g.maxPrincipal<<" endpoint_minZ="<<g.minZ<<" endpoint_slide="<<g.maxSlide<<" midpoint_vol="<<gm.ratio<<" midpoint_minJ="<<gm.minJ<<" midpoint_skin="<<gm.maxSkin<<" midpoint_dome="<<gm.maxDome<<" midpoint_principal="<<gm.maxPrincipal<<" midpoint_minZ="<<gm.minZ<<" midpoint_slide="<<gm.maxSlide<<"\nPASS local gates; independent exact global boundary audit and host integration not performed\n";return 0;
 }catch(const std::exception&e){std::cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
} // namespace midpoint_preflight
int main(int argc,char**argv){return midpoint_preflight::main(argc,argv);}
