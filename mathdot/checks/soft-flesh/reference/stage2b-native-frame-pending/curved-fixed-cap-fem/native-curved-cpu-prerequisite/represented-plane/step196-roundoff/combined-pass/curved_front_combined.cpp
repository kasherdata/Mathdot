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
template<class U> void read(U& x){std::cin.read(reinterpret_cast<char*>(&x),sizeof(x));need(bool(std::cin),"truncated binary input");}
template<class U,size_t K> void read(std::array<U,K>& a){for(auto& x:a)read(x);}
A readA(unsigned n){A a(n);for(auto &x:a)read(x);maxabs(a);return a;}
double diff(const A&a,const A&b){need(a.size()==b.size(),"difference shape");A c(a.size());for(unsigned i=0;i<a.size();++i)c[i]=a[i]-b[i];return maxabs(c);}
double max_node_difference(const A&a,const A&b){double w=0.;for(unsigned k=0;k<a.size();k+=3){double d=0.;for(unsigned i=0;i<3;++i){double z=a[k+i]-b[k+i];d+=z*z;}w=std::max(w,std::sqrt(d));}return w;}
}
int main(){
    using namespace curved_n4;
    try{
        need(sizeof(double)==8&&std::numeric_limits<double>::is_iec559,"binary64 required");uint32_t endian=1;need(*reinterpret_cast<unsigned char*>(&endian)==1,"little endian input");
        uint32_t magic=0,n=0,nt=0,nc=0,controls=0,steps=0;read(magic);read(n);read(nt);read(nc);read(controls);read(steps);
        need(magic==0x4e344650u&&n==N&&nt==T&&nc==NC&&controls==8&&steps==252,"pinned front fixture header");
        A X=readA(DOF);std::vector<std::array<uint32_t,4>> cells(T);for(auto &t:cells)read(t);
        std::vector<uint32_t> cap(NC);for(auto &i:cap)read(i);
        std::array<uint32_t,512*3> boundary{};read(boundary);std::vector<bool> boundary_ids(N,false);
        for(auto id:boundary){need(id<N,"boundary index");boundary_ids[id]=true;}
        Model model(X,cells,cap);double maxg=0.,maxh=0.,maxj=0.,maxvolume=0.,maxres=0.,maxreaction=0.;
        for(unsigned c=0;c<controls;++c){
            uint32_t tag=0,touch=0,loaded=0;double plane=0.,jref=0.,vrref=0.,uref=0.,lref=0.;read(tag);read(plane);
            const A q=readA(DOF),x=readA(DOF),v=readA(DOF),gref=readA(DOF),d=readA(DOF),href=readA(DOF);
            read(jref);read(vrref);read(uref);read(lref);read(touch);read(loaded);
            const auto cp=model.history(x);const auto pred=model.predicted(x,v);Eval e;need(model.front_eval(q,pred,cp,plane,e),"raw front frame infeasible");
            auto r=model.reactions(q,e,plane);
            for(unsigned i=0;i<N;++i)if(!model.fixed[3*i]&&(q[3*i+2]==plane||q[3*i+2]==0.))need(boundary_ids[i],"raw contact must be boundary");
            maxg=std::max(maxg,diff(gref,e.g));maxh=std::max(maxh,diff(model.hvp(e,d),href)/std::max(1.,maxabs(href)));
            maxj=std::max(maxj,std::abs(e.minJ-jref));maxvolume=std::max(maxvolume,std::abs(e.volume/model.restvol-vrref));
            maxres=std::max(maxres,r.residual);maxreaction=std::max({maxreaction,std::abs(r.upper-uref),std::abs(r.lower-lref)});
            need(tag>=1&&tag<=252&&r.residual<tolerance&&r.comp<1e-8*mu*R*R*R&&r.touch==touch&&r.loaded==loaded&&std::abs(e.volume/model.restvol-1.)<=.03,"raw front strict KKT");
        }
        need(maxg<1e-9&&maxh<1e-9&&maxj<1e-12&&maxvolume<1e-12&&maxreaction<1e-9,"raw front independent differential");
        std::vector<A> refs;std::vector<double> planes,forces;
        std::vector<uint32_t> touches,loads;
        for(unsigned s=0;s<steps;++s){double plane=0.,force=0.;uint32_t touch=0,loaded=0;read(plane);read(force);read(touch);read(loaded);planes.push_back(plane);forces.push_back(force);touches.push_back(touch);loads.push_back(loaded);refs.push_back(readA(DOF));}
        need(std::cin.peek()==std::char_traits<char>::eof(),"no extra frame bytes");
        std::cout<<std::setprecision(17)<<"{\"kind\":\"front_controls\",\"passed\":true,\"frames\":"<<controls<<",\"max_gradient_N\":"<<maxg<<",\"max_HVP_relative\":"<<maxh<<",\"max_J_error\":"<<maxj<<",\"max_volume_error\":"<<maxvolume<<",\"max_residual_N\":"<<maxres<<",\"max_reaction_error_N\":"<<maxreaction<<"}\n";
        A q=X,v(DOF,0.);unsigned completed=0;std::vector<bool> previous_loaded;double previous_plane=0.,previous_upper_force=0.;unsigned previous_loaded_count=0;
        for(unsigned s=0;s<steps;++s){
            try{
                double plane=planes[s];Model::FrontStep trial;bool release_retry=false,stable_retry=false,stable_cap_then_warm=false;
                const auto prior_release_verified=[&](){
                    if(s==0||plane<=previous_plane||plane-previous_plane>.1*model.min_rest_edge||previous_loaded.size()!=DOF||previous_loaded_count==0||!(previous_upper_force>0.))return false;
                    unsigned count=0;for(unsigned k=0;k<DOF;++k)if(previous_loaded[k]){if(model.fixed[k]||k%3!=2||q[k]!=previous_plane||!boundary_ids[k/3])return false;++count;}
                    return count==previous_loaded_count;
                };
                try{trial=model.front_step(q,v,plane);}
                catch(const std::runtime_error& err){
                    const std::string why=err.what();
                    if(why=="front bounded line search refused"){
                        try{trial=model.front_step(q,v,plane,nullptr,0.,true);stable_retry=true;}
                        catch(const std::runtime_error& second){
                            // Only the measured failure sequence: original Armijo
                            // refusal, then stable arithmetic exhausting the same
                            // 40 Newton iterations, on a small outward release.
                            // Every new solve starts from the original committed state.
                            if(std::string(second.what())!="front Newton iteration cap"||!prior_release_verified())throw;
                            stable_cap_then_warm=true;
                            try{trial=model.front_step(q,v,plane,&previous_loaded,previous_plane);}
                            catch(const std::runtime_error& third){
                                if(std::string(third.what())!="front bounded line search refused")throw;
                                trial=model.front_step(q,v,plane,&previous_loaded,previous_plane,true);stable_retry=true;
                            }
                            release_retry=true;
                        }
                    }else{
                        if(why!="front Newton iteration cap"||s==0||plane<=previous_plane||
                           plane-previous_plane>.1*model.min_rest_edge||previous_loaded.size()!=DOF||std::none_of(previous_loaded.begin(),previous_loaded.end(),[](bool b){return b;}))throw;
                        // Same previously verified release continuation; only a
                        // separate bounded line-search refusal invokes stable arithmetic.
                        try{trial=model.front_step(q,v,plane,&previous_loaded,previous_plane);}
                        catch(const std::runtime_error& second){
                            if(std::string(second.what())!="front bounded line search refused")throw;
                            trial=model.front_step(q,v,plane,&previous_loaded,previous_plane,true);stable_retry=true;
                        }
                        release_retry=true;
                    }
                }
                need(!stable_retry||!trial.stable_events.empty(),"stable retry must contain a strict incremental event");
                A rv(DOF);const A& previous=s?refs[s-1]:X;for(unsigned i=0;i<DOF;++i)rv[i]=(refs[s][i]-previous[i])/dt;
                const double eq=max_node_difference(trial.q,refs[s]),ev=max_node_difference(trial.v,rv);
                need(eq<2e-6&&ev<2e-4&&std::abs(trial.reaction.upper-forces[s])<1e-4&&trial.reaction.touch==touches[s]&&trial.reaction.loaded==loads[s],"front reference comparison");
                for(unsigned i=0;i<N;++i)if(!model.fixed[3*i]&&(trial.q[3*i+2]==plane||trial.q[3*i+2]==0.))need(boundary_ids[i],"actual front contact must be boundary");
                q=trial.q;v=trial.v;++completed;const auto& r=trial.reaction;previous_loaded=r.upper_loaded;previous_plane=plane;previous_loaded_count=r.loaded;previous_upper_force=r.upper;
                std::cout<<"{\"kind\":\"front_frame\",\"frame\":"<<completed<<",\"plane\":"<<plane<<",\"residual_N\":"<<r.residual<<",\"upper_force_N\":"<<r.upper<<",\"lower_force_N\":"<<r.lower<<",\"comp_J\":"<<r.comp<<",\"touch\":"<<r.touch<<",\"loaded\":"<<r.loaded<<",\"min_J\":"<<trial.minJ<<",\"volume_ratio\":"<<trial.volume_ratio<<",\"position_error_m\":"<<eq<<",\"velocity_error_m_s\":"<<ev<<",\"release_warm_start_retry\":"<<(release_retry?"true":"false")<<",\"stable_line_search_retry\":"<<(stable_retry?"true":"false")<<",\"stable_cap_then_warm_retry\":"<<(stable_cap_then_warm?"true":"false")<<",\"retry_reason\":\""<<(stable_cap_then_warm?"original_line_search_refusal_then_stable_Newton_cap_then_prior_active_warm":"ordinary_existing_route")<<"\",\"newton\":"<<trial.newton<<",\"pcg\":"<<trial.pcg<<",\"blocked\":"<<trial.blocked<<",\"backtracks\":"<<trial.backtracks<<",\"stable_events\":[";
                for(unsigned i=0;i<trial.stable_events.size();++i){const auto &a=trial.stable_events[i];if(i)std::cout<<',';std::cout<<"{\"iteration\":"<<a.iteration<<",\"ties\":"<<a.ties<<",\"alpha\":"<<a.alpha<<",\"delta_m\":"<<a.delta<<",\"direct_difference_J\":"<<a.direct<<",\"stable_difference_J\":"<<a.change<<",\"reserve_J\":"<<a.reserve<<",\"directional_J\":"<<a.direction<<",\"strict_rhs_J\":"<<a.strict_rhs<<",\"condition_inf\":"<<a.condition<<",\"inverse_residual_inf\":"<<a.inverse_residual<<",\"energy_ulp_J\":"<<a.energy_ulp<<",\"coordinate_limit_m\":"<<a.coordinate_limit<<"}";}
                std::cout<<"],\"q\":[";
                for(unsigned k=0;k<DOF;++k){if(k)std::cout<<',';std::cout<<q[k];}
                std::cout<<"],\"v\":[";for(unsigned k=0;k<DOF;++k){if(k)std::cout<<',';std::cout<<v[k];}
                std::cout<<"]}\n";
            }catch(const std::exception& err){std::cerr<<"front frame "<<s+1<<" REFUSED: "<<err.what()<<"\n";break;}
        }
        std::cout<<"{\"kind\":\"front_end\",\"completed\":"<<completed<<",\"accepted\":"<<(completed==steps?"true":"false")<<"}\n";
        return completed==steps?0:2;
    }catch(const std::exception& e){std::cerr<<"front REFUSED: "<<e.what()<<"\n";return 1;}
}
