#ifdef MATHDOT_CURVED_CPU_CAPTURE_TEST
#include "mathdot_curved_cpu_test_core.h"
#include <memory>
#include <cstdio>
// Test-only curved N4 CPU FEM prerequisite. Standalone C++17, no engine hooks.
// Input: authenticated fixture and raw controls serialized by companion auditor.
// Ordinary matrix-free Newton/PCG, no regularization and no production claim.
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

namespace curved_n4 {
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
struct Local{M F,invT,dc;double b,J;};
struct Eval{double energy=0.,minJ=std::numeric_limits<double>::infinity(),volume=0.;A g;std::vector<Local> state;};
struct Model{
    A X,mass,md;std::vector<Tet> t;std::vector<bool> fixed;double restvol=0.,min_rest_edge=std::numeric_limits<double>::infinity();
    Model(A q,const std::vector<std::array<uint32_t,4>>& cells,const std::vector<uint32_t>& cap):X(std::move(q)),mass(N,0.),md(DOF,0.),fixed(DOF,false){
        need(X.size()==DOF&&cells.size()==T&&cap.size()==NC,"pinned N4 dimensions");
        maxabs(X);
        for(auto k:cap){need(k<N&&!fixed[3*k]&&X[3*k+2]==0.,"unique planar cap");for(unsigned a=0;a<3;++a)fixed[3*k+a]=true;}
        for(unsigned i=0;i<N;++i)need((X[3*i+2]==0.)==fixed[3*i]&&X[3*i+2]>=0.,"complete cap/halfspace");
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
    std::vector<M> history(const A& x)const{
        std::vector<M> out;for(const Tet& c:t){const M F=deformation(c,x);need(det(F)>.05,"history positive determinant");out.push_back(dev(mm(transpose(F),F)));}
        return out;
    }
    void scatter(A& g,const Tet& c,const M& P)const {
        for(unsigned a=0;a<4;++a)for(unsigned i=0;i<3;++i){double f=0.;for(unsigned k=0;k<3;++k)f+=P[3*i+k]*c.G[a][k];g[3*c.id[a]+i]+=c.vol*f;}
    }
    bool eval(const A& q,const A& pred,const V& gravity,const std::vector<M>& cp,Eval& e)const{
        need(q.size()==DOF&&pred.size()==DOF&&cp.size()==T,"eval shape");
        e=Eval{};e.g.assign(DOF,0.);e.state.reserve(T);
        for(unsigned k=0;k<DOF;++k){if(!finite(q[k])||(fixed[k]&&q[k]!=X[k])||(k%3==2&&q[k]<0.))return false;}
        const double visc=mu*lag/dt;
        for(unsigned i=0;i<T;++i){
            const Tet& c=t[i];Local s{};s.F=deformation(c,q);s.J=det(s.F);
            if(!finite(s.J)||s.J<=.05)return false;
            const double l=std::log(s.J);s.invT=transpose(inverse(s.F,s.J));s.b=lam*l-mu;
            s.dc=add(dev(mm(transpose(s.F),s.F)),cp[i],-1.);
            double W=.5*mu*(mdot(s.F,s.F)-3.)-mu*l+.5*lam*l*l+.25*visc*mdot(s.dc,s.dc);
            M P=add(scale(s.F,mu),s.invT,s.b);P=add(P,mm(s.F,s.dc),visc);
            scatter(e.g,c,P);e.energy+=c.vol*W;e.volume+=c.vol*s.J;e.minJ=std::min(e.minJ,s.J);e.state.push_back(s);
        }
        for(unsigned k=0;k<DOF;++k){const double d=q[k]-pred[k];const double ff=md[k]*gravity[k%3];e.energy+=.5*md[k]/(dt*dt)*d*d-ff*(q[k]-X[k]);e.g[k]+=md[k]/(dt*dt)*d-ff;}
        need(finite(e.energy)&&finite(e.volume),"nonfinite energy/volume");maxabs(e.g);return true;
    }
    M dP(const Local&s,const M&D)const{
        const double vis=mu*lag/dt;
        // dJ/J=F^-T:D. d(F^-T)=-F^-T D^T F^-T.
        M out=add(scale(D,mu),s.invT,lam*mdot(s.invT,D));
        out=add(out,mm(mm(s.invT,transpose(D)),s.invT),-s.b);
        const M dC=dev(add(mm(transpose(s.F),D),mm(transpose(D),s.F)));
        return add(out,add(mm(D,s.dc),mm(s.F,dC)),vis);
    }
    A hvp(const Eval&e,const A& d)const{
        need(e.state.size()==T&&d.size()==DOF,"HVP inputs");A out(DOF,0.);
        for(unsigned i=0;i<T;++i)scatter(out,t[i],dP(e.state[i],deformation(t[i],d)));
        for(unsigned k=0;k<DOF;++k)out[k]+=md[k]/(dt*dt)*d[k];
        maxabs(out);return out;
    }
    A diag(const Eval&e)const{
        A out(DOF);for(unsigned k=0;k<DOF;++k)out[k]=md[k]/(dt*dt);
        for(unsigned i=0;i<T;++i){
            const Tet&c=t[i];
            for(unsigned a=0;a<4;++a)for(unsigned k=0;k<3;++k){
                M D{};for(unsigned j=0;j<3;++j)D[3*k+j]=c.G[a][j];const M P=dP(e.state[i],D);
                double z=0.;for(unsigned j=0;j<3;++j)z+=P[3*k+j]*c.G[a][j];out[3*c.id[a]+k]+=c.vol*z;
            }
        }
        for(unsigned k=0;k<DOF;++k)if(!fixed[k])need(finite(out[k])&&out[k]>0.,"nonpositive Jacobi diagonal");
        return out;
    }
    void project(A& x)const{for(unsigned k=0;k<DOF;++k)if(fixed[k])x[k]=0.;}
    A cg(const Eval&e,unsigned &count,double &residual,const std::vector<bool>* working=nullptr)const{
        const auto& locked=working?*working:fixed;
        auto mask=[&](A& a){for(unsigned k=0;k<DOF;++k)if(locked[k])a[k]=0.;};
        A b=e.g;for(double &x:b)x=-x;mask(b);A x(DOF,0.),r=b,z(DOF),p(DOF);const A dc=diag(e);
        for(unsigned i=0;i<DOF;++i){if(!locked[i])z[i]=r[i]/dc[i];}
        p=z;
        const double threshold=1e-8*std::max(maxabs(b),1e-12);
        double rz=dot(r,z);need(rz>0.&&finite(rz),"PCG start");
        for(unsigned it=0;it<4*DOF;++it){
            A Hp=hvp(e,p);mask(Hp);const double curv=dot(p,Hp);
            need(curv>0.&&finite(curv),"PCG indefinite curvature");
            const double step=rz/curv;need(finite(step),"PCG nonfinite step");
            for(unsigned i=0;i<DOF;++i){x[i]+=step*p[i];r[i]-=step*Hp[i];}
            if(maxabs(r)<=.5*threshold){
                A rr=hvp(e,x);mask(rr);for(unsigned i=0;i<DOF;++i)rr[i]-=b[i];residual=maxabs(rr);
                if(residual<=threshold){count=it+1;need(dot(e.g,x)<0.,"PCG not descent");return x;}
                // Residual replacement avoids false convergence on a recursive residual.
                for(unsigned i=0;i<DOF;++i)r[i]=-rr[i];
                for(unsigned i=0;i<DOF;++i)z[i]=locked[i]?0.:r[i]/dc[i];
                p=z;rz=dot(r,z);need(rz>0.&&finite(rz),"PCG residual replacement");continue;
            }
            for(unsigned i=0;i<DOF;++i)z[i]=locked[i]?0.:r[i]/dc[i];
            const double rz2=dot(r,z);need(rz2>0.&&finite(rz2),"PCG preconditioned residual");
            for(unsigned i=0;i<DOF;++i)p[i]=z[i]+rz2/rz*p[i];
            rz=rz2;
        }
        throw std::runtime_error("PCG iteration cap");
    }
    bool front_eval(const A& q,const A& y,const std::vector<M>& cp,double plane,Eval& e)const{
        need(finite(plane)&&plane>=.04&&plane<=.067,"finite scheduled plate");
        for(unsigned i=0;i<N;++i)if(!(std::abs(q[3*i])<.125&&std::abs(q[3*i+1])<.125&&q[3*i+2]>=0.&&q[3*i+2]<=plane))return false;
        return eval(q,y,V{},cp,e);
    }
    struct Reactions{double residual=0.,upper=0.,lower=0.,comp=0.;unsigned touch=0,loaded=0;std::vector<bool> active,upper_loaded;};
    Reactions reactions(const A&q,const Eval&e,double plane)const{
        Reactions r;r.active=fixed;r.upper_loaded.assign(DOF,false);
        for(unsigned k=0;k<DOF;++k){
            if(fixed[k])continue;
            const bool low=k%3==2&&q[k]==0.,high=k%3==2&&q[k]==plane;
            if(high)++r.touch;
            if(low&&e.g[k]>=0.){r.lower+=e.g[k];r.comp=std::max(r.comp,std::abs(e.g[k]*q[k]));r.active[k]=true;}
            if(high&&e.g[k]<=0.){r.upper-=e.g[k];r.comp=std::max(r.comp,std::abs(e.g[k]*(plane-q[k])));r.active[k]=true;if(e.g[k]<0.){++r.loaded;r.upper_loaded[k]=true;}}
            if(!r.active[k])r.residual=std::max(r.residual,std::abs(e.g[k]));
        }
        return r;
    }
    struct StableDelta{long double change=0.,scale=0.;double condition=0.,inverse_residual=0.;};
    StableDelta stable_delta(const A&u,const A&z,const A&pred,const std::vector<M>&cp)const{
        need(std::numeric_limits<long double>::digits>53,"stable energy needs extended precision");
        using L=long double;using LM=std::array<L,9>;
        auto tr=[](const LM&a){LM b{};for(unsigned i=0;i<3;++i)for(unsigned j=0;j<3;++j)b[3*i+j]=a[3*j+i];return b;};
        auto mul=[](const LM&a,const LM&b){LM c{};for(unsigned i=0;i<3;++i)for(unsigned j=0;j<3;++j)for(unsigned k=0;k<3;++k)c[3*i+j]+=a[3*i+k]*b[3*k+j];return c;};
        auto dm=[](LM a){const L c=(a[0]+a[4]+a[8])/3.;a[0]-=c;a[4]-=c;a[8]-=c;return a;};
        auto addl=[](const LM&a,const LM&b){LM c{};for(unsigned i=0;i<9;++i)c[i]=a[i]+b[i];return c;};
        auto detl=[](const LM&a){return a[0]*(a[4]*a[8]-a[5]*a[7])-a[1]*(a[3]*a[8]-a[5]*a[6])+a[2]*(a[3]*a[7]-a[4]*a[6]);};
        auto norminf=[](const LM&a){L m=0.;for(unsigned i=0;i<3;++i){L v=0.;for(unsigned k=0;k<3;++k)v+=std::abs(a[3*i+k]);m=std::max(m,v);}return m;};
        auto sumprod=[](const LM&a,const LM&b,bool absolute){L r=0.;for(unsigned k=0;k<9;++k){const L p=a[k]*b[k];r+=absolute?std::abs(p):p;}return r;};
        StableDelta out;
        const L visc=L(mu*lag/dt);
        for(unsigned ti=0;ti<T;++ti){
            const Tet&c=t[ti];LM F{},D{};
            for(unsigned a=0;a<4;++a)for(unsigned i=0;i<3;++i)for(unsigned k=0;k<3;++k){
                const unsigned id=3*c.id[a]+i;const L g=L(c.G[a][k]);
                F[3*i+k]+=L(u[id])*g;D[3*i+k]+=(L(z[id])-L(u[id]))*g;
            }
            const L j=detl(F);need(std::isfinite(j)&&j>L(.05),"stable determinant");
            LM inv={F[4]*F[8]-F[5]*F[7],F[2]*F[7]-F[1]*F[8],F[1]*F[5]-F[2]*F[4],
                    F[5]*F[6]-F[3]*F[8],F[0]*F[8]-F[2]*F[6],F[2]*F[3]-F[0]*F[5],
                    F[3]*F[7]-F[4]*F[6],F[1]*F[6]-F[0]*F[7],F[0]*F[4]-F[1]*F[3]};
            for(L &a:inv)a/=j;
            const L cond=norminf(F)*norminf(inv);LM err=mul(F,inv);err[0]-=1.;err[4]-=1.;err[8]-=1.;const L res=norminf(err);
            const L guard=L(64)*L(std::numeric_limits<double>::epsilon())*std::max(L(1),cond);
            need(std::isfinite(cond)&&std::isfinite(res)&&guard<L(1e-6)&&res<=guard,"stable inverse conditioning");
            out.condition=std::max(out.condition,double(cond));out.inverse_residual=std::max(out.inverse_residual,double(res));
            const LM E=mul(inv,D);
            const L trace=E[0]+E[4]+E[8];
            const L minors=(E[0]*E[4]-E[1]*E[3])+(E[0]*E[8]-E[2]*E[6])+(E[4]*E[8]-E[5]*E[7]);
            const L delta_j=trace+minors+detl(E);need(delta_j>-1.&&std::isfinite(delta_j),"stable determinant change");
            const L dl=std::log1p(delta_j),b=L(lam)*std::log(j)-L(mu);
            LM C=dm(mul(tr(F),F));for(unsigned k=0;k<9;++k)C[k]-=L(cp[ti][k]);
            const LM dC=dm(addl(addl(mul(tr(F),D),mul(tr(D),F)),mul(tr(D),D)));
            const L shear=L(mu)*(sumprod(F,D,false)+.5L*sumprod(D,D,false));
            const L volume=b*dl+.5L*L(lam)*dl*dl;
            const L viscosity=visc*(.5L*sumprod(C,dC,false)+.25L*sumprod(dC,dC,false));
            L eabs=0.;for(L x:E)eabs+=std::abs(x);
            const L shear_abs=L(mu)*(sumprod(F,D,true)+.5L*sumprod(D,D,false));
            const L volume_abs=(std::abs(b)+L(lam)*std::abs(dl))*(eabs+eabs*eabs+eabs*eabs*eabs)+.5L*L(lam)*dl*dl;
            const L visc_abs=visc*(.5L*sumprod(C,dC,true)+.25L*sumprod(dC,dC,false));
            out.change+=L(c.vol)*(shear+volume+viscosity);out.scale+=L(c.vol)*(shear_abs+volume_abs+visc_abs);
        }
        for(unsigned k=0;k<DOF;++k){
            const L d=L(z[k])-L(u[k]),m=L(md[k]/(dt*dt)),a=m*(L(u[k])-L(pred[k]))*d,b=.5L*m*d*d;
            out.change+=a+b;out.scale+=std::abs(a)+b;
        }
        need(std::isfinite(out.change)&&std::isfinite(out.scale),"stable incremental energy finite");
        return out;
    }
    struct StableEvent{unsigned iteration=0,ties=0;double alpha=0.,delta=0.,direct=0.,change=0.,reserve=0.,direction=0.,strict_rhs=0.,condition=0.,inverse_residual=0.,energy_ulp=0.,coordinate_limit=0.;};
    struct FrontStep{A q,v;unsigned newton=0,pcg=0,blocked=0,backtracks=0;double maxlinear=0.,minJ=0.,volume_ratio=0.;Reactions reaction;std::vector<StableEvent> stable_events;};
    FrontStep front_step(const A& x,const A& v,double plane,const std::vector<bool>* previous_active=nullptr,double previous_plane=0.,bool stable_retry=false)const{
        FrontStep out;out.q=x;
        // Conventional feasible warm start, matching the independent reference.
        // It is NOT committed, and all actual acceptance follows constrained equilibrium.
        for(unsigned k=2;k<DOF;k+=3)if(!fixed[k])out.q[k]=std::clamp(out.q[k],0.,plane);
        if(previous_active){
            need(previous_active->size()==DOF&&plane>previous_plane&&previous_plane>0.&&plane-previous_plane<=.1*min_rest_edge,"release warm-start provenance");
            unsigned seeded=0;
            for(unsigned k=0;k<DOF;++k)if((*previous_active)[k]){
                need(!fixed[k]&&k%3==2&&x[k]==previous_plane,"previous positive upper contact");
                out.q[k]=plane;++seeded;
            }
            need(seeded>0,"release warm-start must seed physical prior contacts");
        }
        const A y=predicted(x,v);const auto cp=history(x);
        for(unsigned it=0;it<40;++it){
            Eval e;need(front_eval(out.q,y,cp,plane,e),"front initial infeasible");
            const auto r=reactions(out.q,e,plane);
            if(r.residual<tolerance){
                out.newton=it;out.reaction=r;out.minJ=e.minJ;out.volume_ratio=e.volume/restvol;
                need(std::abs(out.volume_ratio-1.)<=.03&&r.comp<1e-8*mu*R*R*R,"front volume/complementarity");
                out.v.resize(DOF);for(unsigned k=0;k<DOF;++k)out.v[k]=(out.q[k]-x[k])/dt;
                return out;
            }
            auto active=r.active;A d;
            bool tangent=false;
            for(unsigned a=0;a<=N-NC;++a){
                unsigned n=0;double rr=0.;d=cg(e,n,rr,&active);out.pcg+=n;out.maxlinear=std::max(out.maxlinear,rr);
                unsigned blocks=0;
                for(unsigned k=2;k<DOF;k+=3)if(!active[k]&&((out.q[k]==0.&&d[k]<0.)||(out.q[k]==plane&&d[k]>0.))){active[k]=true;++blocks;}
                out.blocked+=blocks;if(!blocks){tangent=true;break;}
            }
            need(tangent&&dot(e.g,d)<0.,"front tangent descent");
            double alpha=1.;A ratios(DOF,std::numeric_limits<double>::infinity());
            for(unsigned k=2;k<DOF;k+=3)if(!fixed[k]&&d[k]!=0.){
                ratios[k]=((d[k]<0.?0.:plane)-out.q[k])/d[k];alpha=std::min(alpha,ratios[k]);
            }
            need(alpha>0.&&finite(alpha),"front feasible event");
            const double event=alpha;bool accepted=false;
            A rejected_first;double rejected_gd=0.,rejected_delta=0.,rejected_direct=0.,rejected_ulp=0.,rejected_limit=0.;unsigned rejected_ties=0;
            for(unsigned j=0;j<35;++j){
                A trial=out.q;
                for(unsigned k=0;k<DOF;++k)trial[k]+=alpha*d[k];
                // Snap exactly the first reached physical event, no projection of
                // other candidate motion (apart from rounding-size violation at that event).
                if(j==0)for(unsigned k=2;k<DOF;k+=3)if(!fixed[k]&&ratios[k]==event)trial[k]=(d[k]<0.?0.:plane);
                A delta(DOF);for(unsigned k=0;k<DOF;++k)delta[k]=trial[k]-out.q[k];
                const double gd=dot(e.g,delta);Eval z;
                const bool feasible=gd<0.&&front_eval(trial,y,cp,plane,z);
                if(feasible&&z.energy<=e.energy+1e-4*gd){
                    out.q=std::move(trial);out.backtracks+=j;accepted=true;break;
                }
                if(stable_retry&&j==0&&feasible&&event<1.){
                    unsigned ties=0;
                    for(unsigned k=2;k<DOF;k+=3)if(!fixed[k]&&ratios[k]==event){
                        const double bound=(d[k]<0.?0.:plane);
                        if(out.q[k]!=bound&&trial[k]==bound)++ties;
                    }
                    const double delta_m=maxabs(delta);
                    const double ulp=std::nextafter(std::abs(e.energy),std::numeric_limits<double>::infinity())-std::abs(e.energy);
                    const double limit=32.*std::numeric_limits<double>::epsilon()*std::max(maxabs(out.q),maxabs(trial));
                    if(ties&&delta_m<=limit&&std::abs(z.energy-e.energy)<=8.*ulp){
                        rejected_first=trial;rejected_gd=gd;rejected_delta=delta_m;rejected_direct=z.energy-e.energy;rejected_ties=ties;rejected_ulp=ulp;rejected_limit=limit;
                    }
                }
                alpha*=.5;
            }
            // Only after all 35 unchanged ordinary candidates refused, and only
            // during an explicit same-frame retry following the original refusal.
            if(!accepted&&stable_retry&&!rejected_first.empty()){
                const auto de=stable_delta(out.q,rejected_first,y,cp);
                using L=long double;
                const L cond=L(de.condition);const L eps=L(std::numeric_limits<double>::epsilon());
                const L reserve=128.*eps*de.scale*(1.+cond)*(1.+cond);
                L direction_scale=0.;
                for(unsigned k=0;k<DOF;++k)direction_scale+=std::abs(L(e.g[k])*(L(rejected_first[k])-L(out.q[k])));
                const L direction_reserve=128.*eps*direction_scale;
                const L rhs=L(1e-4)*(L(rejected_gd)-reserve-direction_reserve);
                if(std::isfinite(reserve)&&std::isfinite(rhs)&&de.change+reserve<=rhs){
                    out.stable_events.push_back({it,rejected_ties,event,rejected_delta,rejected_direct,double(de.change),double(reserve),rejected_gd,double(rhs),de.condition,de.inverse_residual,rejected_ulp,rejected_limit});
                    out.q=std::move(rejected_first);accepted=true;
                }
            }
            need(accepted,"front bounded line search refused");
        }
        throw std::runtime_error("front Newton iteration cap");
    }
    A predicted(const A&x,const A&v)const{A y(DOF);for(unsigned i=0;i<DOF;++i)y[i]=x[i]+dt*v[i];return y;}
    struct Step{A q,v;unsigned newton=0,pcg=0,backtracks=0;double maxlinear=0.,residual=0.,minJ=0.,volume_ratio=0.;};
    Step one_step(const A&x,const A&v,const V& gravity)const{
        Step out;out.q=x;const A y=predicted(x,v);const auto cp=history(x);
        for(unsigned i=0;i<30;++i){
            Eval e;need(eval(out.q,y,gravity,cp,e),"Newton initial infeasible");
            A r=e.g;project(r);out.residual=maxabs(r);
            if(out.residual<tolerance){
                out.newton=i;out.minJ=e.minJ;out.volume_ratio=e.volume/restvol;need(std::abs(out.volume_ratio-1.)<=.03,"volume gate");
                out.v.resize(DOF);for(unsigned k=0;k<DOF;++k)out.v[k]=(out.q[k]-x[k])/dt;return out;
            }
            unsigned n=0;double rr=0.;A d=cg(e,n,rr);out.pcg+=n;out.maxlinear=std::max(out.maxlinear,rr);
            const double gd=dot(e.g,d);need(gd<0.,"Newton not descent");
            bool accept=false;double alpha=1.;
            for(unsigned j=0;j<35;++j){
                A trial=out.q;for(unsigned k=0;k<DOF;++k)trial[k]+=alpha*d[k];
                Eval z;if(eval(trial,y,gravity,cp,z)&&z.energy<=e.energy+1e-4*alpha*gd){out.q=std::move(trial);out.backtracks+=j;accept=true;break;}
                alpha*=.5;
            }
            need(accept,"ordinary line search refused");
        }
        throw std::runtime_error("Newton iteration cap");
    }
};
}

namespace {
struct State {
    curved_n4::Model model;
    curved_n4::A q,v;
    curved_n4::Model::FrontStep scratch;
    std::array<bool,curved_n4::N> boundary{};
    std::vector<bool> previous_loaded;
    double previous_plane=0.,previous_upper_force=0.,scratch_plane=0.;
    unsigned previous_loaded_count=0;
    bool previous_valid=false,prepared=false;
    State(curved_n4::A x,const std::vector<std::array<uint32_t,4>>& cells,const std::vector<uint32_t>& cap,const uint32_t *skin):
        model(x,cells,cap),q(std::move(x)),v(curved_n4::DOF,0.),previous_loaded(curved_n4::DOF,false){
        for(unsigned i=0;i<258;++i){const unsigned id=skin[i];curved_n4::need(id<curved_n4::N&&!boundary[id],"unique actual boundary identity");boundary[id]=true;}
        for(const auto id:cap)curved_n4::need(boundary[id],"cap must be actual boundary");
    }
    bool prior_release_verified(double plane)const{
        if(!previous_valid||plane<=previous_plane||plane-previous_plane>.1*model.min_rest_edge||
                previous_loaded.size()!=curved_n4::DOF||previous_loaded_count==0||!(previous_upper_force>0.))return false;
        unsigned count=0;
        for(unsigned k=0;k<curved_n4::DOF;++k)if(previous_loaded[k]){
            if(model.fixed[k]||k%3!=2||q[k]!=previous_plane||!boundary[k/3])return false;
            ++count;
        }
        return count==previous_loaded_count;
    }
};
void set_reason(char *dst,std::size_t size,const char *value) noexcept{
    if(dst&&size)std::snprintf(dst,size,"%s",value);
}
}
extern "C" void *mathdot_curved_cpu_create(const double *rest,const uint32_t *cells,const uint32_t *cap,const uint32_t *skin,char *reason,std::size_t reason_size) noexcept{
    try{
        curved_n4::need(rest&&cells&&cap&&skin,"null fixture");
        curved_n4::A x(rest,rest+curved_n4::DOF);
        std::vector<std::array<uint32_t,4>> t(curved_n4::T);
        for(unsigned i=0;i<curved_n4::T;++i)for(unsigned k=0;k<4;++k)t[i][k]=cells[4*i+k];
        std::vector<uint32_t> c(cap,cap+curved_n4::NC);
        auto p=std::make_unique<State>(std::move(x),t,c,skin);set_reason(reason,reason_size,"");return p.release();
    }catch(const std::exception& e){set_reason(reason,reason_size,e.what());return nullptr;}
    catch(...){set_reason(reason,reason_size,"unknown test core exception");return nullptr;}
}
extern "C" bool mathdot_curved_cpu_prepare(void *opaque,double plane,double *q,double *v,MathdotCurvedCPUStats *stats,char *reason,std::size_t reason_size) noexcept{
    auto *p=static_cast<State*>(opaque);
    try{
        curved_n4::need(p&&q&&v&&stats&&!p->prepared,"invalid prepare state");
        curved_n4::Model::FrontStep scratch;
        bool release_retry=false,stable_retry=false,stable_cap_then_warm=false;
        // Same standalone combined retry tree; all attempts see the original
        // committed q/v/contact state. No attempted state is published here.
        try{scratch=p->model.front_step(p->q,p->v,plane);}
        catch(const std::runtime_error& first){
            const std::string why=first.what();
            if(why=="front bounded line search refused"){
                try{scratch=p->model.front_step(p->q,p->v,plane,nullptr,0.,true);stable_retry=true;}
                catch(const std::runtime_error& second){
                    if(std::string(second.what())!="front Newton iteration cap"||!p->prior_release_verified(plane))throw;
                    stable_cap_then_warm=true;
                    try{scratch=p->model.front_step(p->q,p->v,plane,&p->previous_loaded,p->previous_plane);}
                    catch(const std::runtime_error& third){
                        if(std::string(third.what())!="front bounded line search refused")throw;
                        scratch=p->model.front_step(p->q,p->v,plane,&p->previous_loaded,p->previous_plane,true);stable_retry=true;
                    }
                    release_retry=true;
                }
            }else{
                if(why!="front Newton iteration cap"||!p->prior_release_verified(plane))throw;
                try{scratch=p->model.front_step(p->q,p->v,plane,&p->previous_loaded,p->previous_plane);}
                catch(const std::runtime_error& second){
                    if(std::string(second.what())!="front bounded line search refused")throw;
                    scratch=p->model.front_step(p->q,p->v,plane,&p->previous_loaded,p->previous_plane,true);stable_retry=true;
                }
                release_retry=true;
            }
        }
        curved_n4::need(!stable_retry||!scratch.stable_events.empty(),"stable retry must contain strict incremental event");
        curved_n4::need(scratch.stable_events.size()<=40,"stable evidence capacity");
        for(unsigned k=0;k<curved_n4::N;++k)if(!p->model.fixed[3*k]&&(scratch.q[3*k+2]==plane||scratch.q[3*k+2]==0.))
            curved_n4::need(p->boundary[k],"actual contact must be boundary");
        const auto &r=scratch.reaction;
        *stats=MathdotCurvedCPUStats{};
        stats->residual_N=r.residual;stats->upper_force_N=r.upper;stats->lower_force_N=r.lower;stats->complementarity_J=r.comp;
        stats->min_J=scratch.minJ;stats->volume_ratio=scratch.volume_ratio;stats->linear_residual_N=scratch.maxlinear;
        stats->touch=r.touch;stats->loaded=r.loaded;stats->newton=scratch.newton;stats->pcg=scratch.pcg;stats->blocked=scratch.blocked;stats->backtracks=scratch.backtracks;
        stats->release_warm_start_retry=release_retry;stats->stable_line_search_retry=stable_retry;stats->stable_cap_then_warm_retry=stable_cap_then_warm;
        stats->stable_event_count=uint32_t(scratch.stable_events.size());
        for(unsigned i=0;i<stats->stable_event_count;++i){
            const auto&a=scratch.stable_events[i];stats->stable_events[i]={a.iteration,a.ties,a.alpha,a.delta,a.direct,a.change,a.reserve,a.direction,a.strict_rhs,a.condition,a.inverse_residual,a.energy_ulp,a.coordinate_limit};
        }
        std::copy(scratch.q.begin(),scratch.q.end(),q);std::copy(scratch.v.begin(),scratch.v.end(),v);
        p->scratch=std::move(scratch);p->scratch_plane=plane;p->prepared=true;set_reason(reason,reason_size,"");return true;
    }catch(const std::exception& e){set_reason(reason,reason_size,e.what());return false;}
    catch(...){set_reason(reason,reason_size,"unknown test core exception");return false;}
}
extern "C" bool mathdot_curved_cpu_read(void *opaque,double *q,double *v) noexcept{
    auto *p=static_cast<State*>(opaque);if(!p||!q||!v)return false;
    std::copy(p->q.begin(),p->q.end(),q);std::copy(p->v.begin(),p->v.end(),v);return true;
}
extern "C" bool mathdot_curved_cpu_read_contact(void *opaque,MathdotCurvedCPUContactState *out) noexcept{
    auto *p=static_cast<State*>(opaque);if(!p||!out||p->previous_loaded.size()!=curved_n4::DOF)return false;
    *out=MathdotCurvedCPUContactState{};out->valid=p->previous_valid;out->loaded=p->previous_loaded_count;out->plane_m=p->previous_plane;out->upper_force_N=p->previous_upper_force;
    for(unsigned k=0;k<curved_n4::DOF;++k)out->positive_upper_mask[k]=p->previous_loaded[k]?1:0;
    return true;
}
extern "C" uint32_t mathdot_curved_cpu_extended_digits() noexcept{return uint32_t(std::numeric_limits<long double>::digits);}
extern "C" bool mathdot_curved_cpu_commit(void *opaque) noexcept{
    auto *p=static_cast<State*>(opaque);if(!p||!p->prepared)return false;
    // All potentially allocating operations happened during prepare. Commit is
    // noexcept swaps and scalar writes only, including the physical prior mask.
    p->q.swap(p->scratch.q);p->v.swap(p->scratch.v);p->previous_loaded.swap(p->scratch.reaction.upper_loaded);
    p->previous_plane=p->scratch_plane;p->previous_upper_force=p->scratch.reaction.upper;p->previous_loaded_count=p->scratch.reaction.loaded;p->previous_valid=true;
    p->prepared=false;return true;
}
extern "C" void mathdot_curved_cpu_discard(void *opaque) noexcept{auto *p=static_cast<State*>(opaque);if(p)p->prepared=false;}
extern "C" void mathdot_curved_cpu_destroy(void *opaque) noexcept{delete static_cast<State*>(opaque);}
#endif
