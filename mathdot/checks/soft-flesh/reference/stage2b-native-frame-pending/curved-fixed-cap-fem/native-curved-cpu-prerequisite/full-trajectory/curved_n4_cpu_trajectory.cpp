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
    A X,mass,md;std::vector<Tet> t;std::vector<bool> fixed;double restvol=0.;
    Model(A q,const std::vector<std::array<uint32_t,4>>& cells,const std::vector<uint32_t>& cap):X(std::move(q)),mass(N,0.),md(DOF,0.),fixed(DOF,false){
        need(X.size()==DOF&&cells.size()==T&&cap.size()==NC,"pinned N4 dimensions");
        maxabs(X);
        for(auto k:cap){need(k<N&&!fixed[3*k]&&X[3*k+2]==0.,"unique planar cap");for(unsigned a=0;a<3;++a)fixed[3*k+a]=true;}
        for(unsigned i=0;i<N;++i)need((X[3*i+2]==0.)==fixed[3*i]&&X[3*i+2]>=0.,"complete cap/halfspace");
        for(auto ids:cells){
            Tet c{};c.id=ids;auto s=ids;std::sort(s.begin(),s.end());
            need(s.back()<N&&std::adjacent_find(s.begin(),s.end())==s.end(),"tet indices");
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
    A cg(const Eval&e,unsigned &count,double &residual)const{
        A b=e.g;for(double &x:b)x=-x;project(b);A x(DOF,0.),r=b,z(DOF),p(DOF);const A dc=diag(e);
        for(unsigned i=0;i<DOF;++i){if(!fixed[i])z[i]=r[i]/dc[i];}
        p=z;
        const double threshold=1e-8*std::max(maxabs(b),1e-12);
        double rz=dot(r,z);need(rz>0.&&finite(rz),"PCG start");
        for(unsigned it=0;it<4*DOF;++it){
            A Hp=hvp(e,p);project(Hp);const double curv=dot(p,Hp);
            need(curv>0.&&finite(curv),"PCG indefinite curvature");
            const double step=rz/curv;need(finite(step),"PCG nonfinite step");
            for(unsigned i=0;i<DOF;++i){x[i]+=step*p[i];r[i]-=step*Hp[i];}
            if(maxabs(r)<=.5*threshold){
                A rr=hvp(e,x);project(rr);for(unsigned i=0;i<DOF;++i)rr[i]-=b[i];residual=maxabs(rr);
                if(residual<=threshold){count=it+1;need(dot(e.g,x)<0.,"PCG not descent");return x;}
                // Residual replacement avoids false convergence on a recursive residual.
                for(unsigned i=0;i<DOF;++i)r[i]=-rr[i];
                for(unsigned i=0;i<DOF;++i)z[i]=fixed[i]?0.:r[i]/dc[i];
                p=z;rz=dot(r,z);need(rz>0.&&finite(rz),"PCG residual replacement");continue;
            }
            for(unsigned i=0;i<DOF;++i)z[i]=fixed[i]?0.:r[i]/dc[i];
            const double rz2=dot(r,z);need(rz2>0.&&finite(rz2),"PCG preconditioned residual");
            for(unsigned i=0;i<DOF;++i)p[i]=z[i]+rz2/rz*p[i];
            rz=rz2;
        }
        throw std::runtime_error("PCG iteration cap");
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
        uint32_t magic=0,n=0,nt=0,nc=0,controls=0;read(magic);read(n);read(nt);read(nc);read(controls);
        need(magic==0x4e344645u&&n==N&&nt==T&&nc==NC&&controls>=2&&controls<=16,"pinned fixture header");
        A X=readA(DOF);std::vector<std::array<uint32_t,4>> cells(T);for(auto &t:cells)read(t);
        std::vector<uint32_t> cap(NC);for(auto &i:cap)read(i);
        Model model(X,cells,cap);double maxg=0.,maxh=0.,maxfdg=0.,maxfdh=0.,maxj=0.,maxvolume=0.,maxres=0.;
        A expected1;V grav1{};
        for(unsigned c=0;c<controls;++c){
            uint32_t tag=0;read(tag);need(tag>0,"control tag");
            const A q=readA(DOF),x=readA(DOF),v=readA(DOF);V gravity{};read(gravity);
            const A gref=readA(DOF),d=readA(DOF),href=readA(DOF);double jref=0.,vrref=0.;read(jref);read(vrref);
            const A pred=model.predicted(x,v);const auto cp=model.history(x);Eval e;need(model.eval(q,pred,gravity,cp,e),"raw frame infeasible");
            const A Hd=model.hvp(e,d);maxg=std::max(maxg,diff(e.g,gref));maxh=std::max(maxh,diff(Hd,href)/std::max(1.,maxabs(href)));
            maxj=std::max(maxj,std::abs(e.minJ-jref));maxvolume=std::max(maxvolume,std::abs(e.volume/model.restvol-vrref));
            A residual=e.g;model.project(residual);maxres=std::max(maxres,maxabs(residual));
            need(maxabs(residual)<tolerance&&std::abs(e.volume/model.restvol-1.)<=.03,"raw strict KKT/volume");
            A plus=q,minus=q;const double h=2e-7;
            for(unsigned k=0;k<DOF;++k){plus[k]+=h*d[k];minus[k]-=h*d[k];}
            Eval ep,em;need(model.eval(plus,pred,gravity,cp,ep)&&model.eval(minus,pred,gravity,cp,em),"raw derivative perturbation infeasible");
            const double fg=(ep.energy-em.energy)/(2*h);
            maxfdg=std::max(maxfdg,std::abs(fg-dot(e.g,d))/std::max(1.,std::abs(dot(e.g,d))));
            A fd(DOF);for(unsigned k=0;k<DOF;++k)fd[k]=(ep.g[k]-em.g[k])/(2*h);
            maxfdh=std::max(maxfdh,diff(fd,Hd)/std::max(1.,maxabs(Hd)));
            if(tag==1){expected1=q;grav1=gravity;}
        }
        uint32_t ncases=0;read(ncases);need(ncases==2,"two trajectory cases");
        std::array<std::vector<A>,2> refs;std::array<V,2> gravs{};
        for(unsigned k=0;k<2;++k){
            uint32_t tag=0,frames=0;read(tag);read(frames);read(gravs[k]);
            need(tag==k+1&&frames==120,"trajectory header");
            need(gravs[k]==(k==0?V{9.81,0.,0.}:V{0.,0.,9.81}),"trajectory gravity");
            for(unsigned i=0;i<120;++i)refs[k].push_back(readA(DOF));
        }
        need(std::cin.peek()==std::char_traits<char>::eof(),"unexpected trailing fixture bytes");
        need(maxg<1e-9&&maxh<1e-9&&maxj<1e-12&&maxvolume<1e-12,"independent force/HVP/J/volume comparison");
        need(maxfdg<1e-6&&maxfdh<1e-6,"finite difference check");
        need(expected1.size()==DOF&&grav1==V{9.81,0.,0.},"missing exact first lean frame");
        const A zero(DOF,0.);auto out=model.one_step(X,zero,grav1);
        A refv(DOF);for(unsigned k=0;k<DOF;++k)refv[k]=(expected1[k]-X[k])/dt;
        const double qe=max_node_difference(out.q,expected1),ve=max_node_difference(out.v,refv);
        need(qe<2e-6&&ve<2e-4&&out.residual<tolerance,"one-step native-reference comparison");
        std::cout<<std::setprecision(17)<<"{\"mode\":\"native_curved_cpu_standalone_not_engine\",\"passed\":true,\"nodes\":"<<N<<",\"tets\":"<<T
            <<",\"replayed_frames\":"<<controls<<",\"rest_volume_m3\":"<<model.restvol<<",\"max_gradient_error_N\":"<<maxg
            <<",\"max_HVP_relative_error\":"<<maxh<<",\"max_fd_gradient_relative_error\":"<<maxfdg<<",\"max_fd_HVP_relative_error\":"<<maxfdh
            <<",\"max_raw_residual_N\":"<<maxres<<",\"max_J_error\":"<<maxj<<",\"max_volume_ratio_error\":"<<maxvolume
            <<",\"one_step_position_error_m\":"<<qe<<",\"one_step_velocity_error_m_s\":"<<ve<<",\"one_step_residual_N\":"<<out.residual
            <<",\"one_step_min_J\":"<<out.minJ<<",\"one_step_volume_ratio\":"<<out.volume_ratio<<",\"newton_iterations\":"<<out.newton
            <<",\"pcg_iterations\":"<<out.pcg<<",\"max_linear_residual_N\":"<<out.maxlinear<<",\"line_search_backtracks\":"<<out.backtracks<<"}\n";
        bool all=true;
        for(unsigned k=0;k<2;++k){
            A q=X,v(DOF,0.);unsigned completed=0;
            for(unsigned s=0;s<120;++s){
                try{
                    const auto trial=model.one_step(q,v,gravs[k]);
                    const A& reference=refs[k][s];const A& previous=s?refs[k][s-1]:X;
                    A rv(DOF);for(unsigned i=0;i<DOF;++i)rv[i]=(reference[i]-previous[i])/dt;
                    const double eq=max_node_difference(trial.q,reference),ev=max_node_difference(trial.v,rv);
                    need(eq<2e-6&&ev<2e-4&&trial.residual<tolerance,"per-frame native-reference comparison");
                    // Commit happens only after all acceptance gates. Raw sampled states are emitted unrounded.
                    q=trial.q;v=trial.v;++completed;
                    std::cout<<"{\"kind\":\"trajectory_frame\",\"case\":"<<k+1<<",\"frame\":"<<completed
                        <<",\"position_error_m\":"<<eq<<",\"velocity_error_m_s\":"<<ev
                        <<",\"residual_N\":"<<trial.residual<<",\"min_J\":"<<trial.minJ
                        <<",\"volume_ratio\":"<<trial.volume_ratio<<",\"newton\":"<<trial.newton
                        <<",\"pcg\":"<<trial.pcg<<",\"linear_residual_N\":"<<trial.maxlinear
                        <<",\"backtracks\":"<<trial.backtracks<<",\"q\":[";
                    for(unsigned i=0;i<DOF;++i){if(i)std::cout<<',';std::cout<<q[i];}
                    std::cout<<"],\"v\":[";
                    for(unsigned i=0;i<DOF;++i){if(i)std::cout<<',';std::cout<<v[i];}
                    std::cout<<"]}\n";
                }catch(const std::exception& error){
                    std::cerr<<"curved CPU trajectory case "<<k+1<<" frame "<<s+1<<" REFUSED: "<<error.what()<<"\n";
                    all=false;break;
                }
            }
            std::cout<<"{\"kind\":\"trajectory_end\",\"case\":"<<k+1<<",\"completed\":"<<completed
                <<",\"accepted\":"<<(completed==120?"true":"false")<<"}\n";
        }
        return all?0:2;
    }catch(const std::exception& e){std::cerr<<"curved CPU REFUSED: "<<e.what()<<"\n";return 1;}
}
