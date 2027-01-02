// Isolated test-only deterministic nonsymmetric linear solve candidate.
// Fixed GMRES(64), maximum 512 inner iterations, no fallback or pivot repair.
#ifndef MDMP_GMRES64_ILU0_H
#define MDMP_GMRES64_ILU0_H
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <limits>
#include <vector>

namespace mdmp_sparse64 {
constexpr int restart=64, max_inner=512;
enum class Status { accepted, malformed, nonfinite, ilu_zero_pivot, ilu_nonfinite,
                    arnoldi_breakdown, cap_reached, arithmetic_failure };
struct Stats {
    int iterations=0, cycles=0, matvecs=0, prec_solves=0;
    std::size_t symbolic_entries=0;
    double rhs_inf=0.0, residual_inf=std::numeric_limits<double>::infinity();
    double limit=0.0;
    Status status=Status::malformed;
};
inline const char *status_name(Status s) {
    switch(s) {
        case Status::accepted:return "accepted";
        case Status::malformed:return "malformed";
        case Status::nonfinite:return "nonfinite";
        case Status::ilu_zero_pivot:return "ilu_zero_pivot";
        case Status::ilu_nonfinite:return "ilu_nonfinite";
        case Status::arnoldi_breakdown:return "arnoldi_breakdown";
        case Status::cap_reached:return "cap_reached";
        case Status::arithmetic_failure:return "arithmetic_failure";
    }
    return "unknown";
}
// All arrays owned by caller and immutable during solve. Sorted structural
// zeros are kept; no compression, reordering, insertion or dropping.
struct CSR {
    int n=0;
    std::vector<int> row,col;
    std::vector<double> value;
};
inline bool finite(double x) { return std::isfinite(x); }
inline bool all_finite(const std::vector<double>& x) {
    return std::all_of(x.begin(),x.end(),[](double u){return finite(u);});
}
inline double infnorm(const std::vector<double>& x) {
    double z=0; for(double u:x) { if(!finite(u))return std::numeric_limits<double>::infinity();z=std::max(z,std::abs(u)); } return z;
}
inline double dot(const double* x,const double* y,int n) {
    double z=0;for(int i=0;i<n;++i)z+=x[i]*y[i];return z;
}
// Scaled norm, fixed deterministic order, guards overflow.
inline double norm2(const double* x,int n) {
    double scale=0,ssq=1;
    for(int i=0;i<n;++i) {
        const double a=std::abs(x[i]);if(!finite(a))return std::numeric_limits<double>::infinity();
        if(a==0)continue;
        if(scale<a){const double t=scale/a;ssq=1+ssq*t*t;scale=a;}
        else{const double t=a/scale;ssq+=t*t;}
    }
    return scale==0?0:scale*std::sqrt(ssq);
}
inline Status validate(const CSR& a,const std::vector<double>& b,std::vector<int>& diag) {
    if(a.n<=0||a.row.size()!=static_cast<std::size_t>(a.n)+1||
       a.col.size()!=a.value.size()||b.size()!=static_cast<std::size_t>(a.n)||
       a.col.size()>static_cast<std::size_t>(std::numeric_limits<int>::max())||
       a.row.front()!=0||a.row.back()!=static_cast<int>(a.col.size()))
        return Status::malformed;
    if(!all_finite(a.value)||!all_finite(b))return Status::nonfinite;
    diag.assign(static_cast<std::size_t>(a.n),-1);
    for(int i=0;i<a.n;++i){
        if(a.row[i]<0||a.row[i]>=a.row[i+1]||a.row[i+1]>a.row.back())return Status::malformed;
        int last=-1;
        for(int k=a.row[i];k<a.row[i+1];++k){
            int j=a.col[k];if(j<0||j>=a.n||j<=last)return Status::malformed;
            if(j==i)diag[i]=k;
            last=j;
        }
        if(diag[i]<0)return Status::malformed;
    }
    return Status::accepted;
}
inline Status factor_ilu0(const CSR& a,const std::vector<int>& diag,std::vector<double>& lu) {
    lu=a.value;
    for(int i=0;i<a.n;++i) {
        for(int jpos=a.row[i];jpos<diag[i];++jpos) {
            const int j=a.col[jpos];
            const double piv=lu[diag[j]];
            if(!finite(piv))return Status::ilu_nonfinite;
            if(piv==0)return Status::ilu_zero_pivot;
            const double lij=lu[jpos]/piv;
            if(!finite(lij))return Status::ilu_nonfinite;
            lu[jpos]=lij;
            // Intersect remaining row i with upper row j, discard all
            // potential off-pattern fill by never materializing it.
            int k=jpos+1,l=diag[j]+1;
            while(k<a.row[i+1]&&l<a.row[j+1]) {
                if(a.col[k]<a.col[l])++k;
                else if(a.col[k]>a.col[l])++l;
                else {
                    lu[k]-=lij*lu[l];
                    if(!finite(lu[k]))return Status::ilu_nonfinite;
                    ++k;++l;
                }
            }
        }
        if(!finite(lu[diag[i]]))return Status::ilu_nonfinite;
        if(lu[diag[i]]==0)return Status::ilu_zero_pivot;
    }
    return Status::accepted;
}
inline bool apply_ilu(const CSR& a,const std::vector<int>& diag,const std::vector<double>& lu,
                      const std::vector<double>& rhs,std::vector<double>& x,Stats& s) {
    ++s.prec_solves;
    x=rhs;
    for(int i=0;i<a.n;++i) {
        double z=x[i];
        for(int k=a.row[i];k<diag[i];++k)z-=lu[k]*x[a.col[k]];
        if(!finite(z))return false;
        x[i]=z;
    }
    for(int i=a.n-1;i>=0;--i) {
        double z=x[i];
        for(int k=diag[i]+1;k<a.row[i+1];++k)z-=lu[k]*x[a.col[k]];
        z/=lu[diag[i]];
        if(!finite(z))return false;
        x[i]=z;
    }
    return true;
}
inline bool multiply(const CSR& a,const double* x,std::vector<double>& y,Stats& s) {
    ++s.matvecs;
    for(int i=0;i<a.n;++i) {
        double z=0;
        for(int k=a.row[i];k<a.row[i+1];++k)z+=a.value[k]*x[a.col[k]];
        if(!finite(z))return false;
        y[i]=z;
    }
    return true;
}
inline bool residual(const CSR& a,const std::vector<double>& b,const std::vector<double>& x,
                     std::vector<double>& r,Stats& s) {
    if(!multiply(a,x.data(),r,s))return false;
    for(int i=0;i<a.n;++i)r[i]=b[i]-r[i];
    s.residual_inf=infnorm(r);
    return finite(s.residual_inf);
}
// On every inner iteration, independently recompute original unpreconditioned
// residual b-A*x (not the Hessenberg residual estimate). x_out unchanged unless
// accepted. No implicit fallback, no warm start, no regularization.
inline bool solve(const CSR& a,const std::vector<double>& b,std::vector<double>& x_out,Stats& s) {
    s=Stats{};
    auto fail=[&](Status status){s.status=status;return false;};
    std::vector<int> diag;
    const Status valid=validate(a,b,diag);
    if(valid!=Status::accepted)return fail(valid);
    s.symbolic_entries=a.value.size();s.rhs_inf=infnorm(b);
    s.limit=1e-8*std::max(s.rhs_inf,1e-12);
    const std::size_t n=static_cast<std::size_t>(a.n);
    if(n>std::vector<double>().max_size()/static_cast<std::size_t>(restart+1))return fail(Status::malformed);
    std::vector<double> x(n,0),r(n),lu;
    if(!residual(a,b,x,r,s))return fail(Status::arithmetic_failure);
    // Even a trivially accepted RHS requires a finite valid preconditioner;
    // malformed/singular input cannot masquerade as a successful solve.
    const Status f=factor_ilu0(a,diag,lu);
    if(f!=Status::accepted)return fail(f);
    if(s.residual_inf<=s.limit){x_out.swap(x);s.status=Status::accepted;return true;}
    std::vector<double> basis(n*static_cast<std::size_t>(restart+1),0),w(n),ax(n),trial(n);
    std::vector<double> h(static_cast<std::size_t>(restart+1)*restart,0),g(restart+1),c(restart),sn(restart),y(restart);
    auto V=[&](int j){return basis.data()+static_cast<std::size_t>(j)*n;};
    auto H=[&](int i,int j)->double&{return h[static_cast<std::size_t>(j)*(restart+1)+i];};
    while(s.iterations<max_inner) {
        ++s.cycles;
        if(!apply_ilu(a,diag,lu,r,w,s))return fail(Status::arithmetic_failure);
        double beta=norm2(w.data(),a.n);
        if(!finite(beta)||beta==0)return fail(Status::arnoldi_breakdown);
        for(int k=0;k<a.n;++k)V(0)[k]=w[k]/beta;
        std::fill(h.begin(),h.end(),0);std::fill(g.begin(),g.end(),0);g[0]=beta;
        const int cycle_max=std::min(restart,max_inner-s.iterations);
        for(int j=0;j<cycle_max;++j) {
            ++s.iterations;
            if(!multiply(a,V(j),ax,s)||!apply_ilu(a,diag,lu,ax,w,s))
                return fail(Status::arithmetic_failure);
            // Deterministic twice-modified Gram-Schmidt.
            for(int pass=0;pass<2;++pass)
                for(int i=0;i<=j;++i) {
                    const double z=dot(V(i),w.data(),a.n);
                    H(i,j)+=z;
                    if(!finite(z)||!finite(H(i,j)))return fail(Status::arithmetic_failure);
                    for(int k=0;k<a.n;++k)w[k]-=z*V(i)[k];
                }
            const double tail=norm2(w.data(),a.n);
            if(!finite(tail))return fail(Status::arithmetic_failure);
            H(j+1,j)=tail;
            if(tail!=0)
                for(int k=0;k<a.n;++k)V(j+1)[k]=w[k]/tail;
            for(int i=0;i<j;++i) {
                const double u=H(i,j),v=H(i+1,j);
                H(i,j)=c[i]*u+sn[i]*v;
                H(i+1,j)=-sn[i]*u+c[i]*v;
            }
            const double d=std::hypot(H(j,j),H(j+1,j));
            if(!finite(d)||d==0)return fail(Status::arnoldi_breakdown);
            c[j]=H(j,j)/d;sn[j]=H(j+1,j)/d;
            H(j,j)=d;H(j+1,j)=0;
            const double u=g[j],v=g[j+1];
            g[j]=c[j]*u+sn[j]*v;g[j+1]=-sn[j]*u+c[j]*v;
            for(int i=j;i>=0;--i) {
                double z=g[i];
                for(int k=i+1;k<=j;++k)z-=H(i,k)*y[k];
                if(H(i,i)==0)return fail(Status::arnoldi_breakdown);
                y[i]=z/H(i,i);
                if(!finite(y[i]))return fail(Status::arithmetic_failure);
            }
            trial=x;
            for(int i=0;i<=j;++i)
                for(int k=0;k<a.n;++k)trial[k]+=V(i)[k]*y[i];
            if(!all_finite(trial)||!residual(a,b,trial,r,s))return fail(Status::arithmetic_failure);
            if(s.residual_inf<=s.limit){x_out.swap(trial);s.status=Status::accepted;return true;}
            // A happy breakdown is accepted only by the true residual gate.
            if(tail==0)return fail(Status::arnoldi_breakdown);
            if(j+1==cycle_max)x.swap(trial);
        }
    }
    return fail(Status::cap_reached);
}
}
#endif
