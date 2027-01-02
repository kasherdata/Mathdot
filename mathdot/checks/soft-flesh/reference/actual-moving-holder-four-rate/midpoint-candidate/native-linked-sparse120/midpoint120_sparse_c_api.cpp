// Test-only exception-enabled implementation TU; no engine headers.
#include "midpoint120_c_api.h"
#include <memory>
#include <type_traits>
#define midpoint_preflight midpoint_trace120_preflight
#define main mdmp120_v1_pinned_midpoint_standalone_entry_unused
#include "midpoint_firststep.cpp"
#undef main
#undef midpoint_preflight
namespace mp=midpoint_trace120_preflight;
using mp::A;
#include "gmres64_ilu0.h"
namespace {
using namespace mp;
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
struct Stat {unsigned its=0,backs=0,evals=0,linear=0,cycles=0;double res=0,linear_rel=0,linear_abs=0;};
void sparse_step(const Mid&m,FrozenPattern&p,const A&x,const A&v,A&q,A&vv,Stat&st){
 q=x;
 for(unsigned it=0;it<40;++it){
  A r;Dense H(NF);need(m.evaluate(q,x,v,r,&H),"initial midpoint feasibility");++st.evals;A rf=m.project(r);st.res=maxabs(rf);
  if(st.res<tolerance){st.its=it;vv=sub(q,x);for(unsigned k=0;k<DOF;++k)vv[k]=2.*vv[k]/dt-v[k];m.geom(q);m.geom(midpoint(x,q));m.work(x,v,q,vv,st.res);return;}
  A minus=rf;for(double&z:minus)z=-z;p.fill(H);A d;mdmp_sparse64::Stats gs;
  need(mdmp_sparse64::solve(p.a,minus,d,gs),"fixed GMRES/ILU0 refused");st.linear+=gs.iterations;st.cycles+=gs.cycles;
  A lin=H.mul(d);accum(lin,rf);double err=maxabs(lin);st.linear_rel=std::max(st.linear_rel,err/std::max(st.res,1e-12));st.linear_abs=std::max(st.linear_abs,err);
  need(err<=1e-8*std::max(st.res,1e-12),"independent exact dense strict linear residual");
  A gmerit=H.mul(rf,true);need(dot(gmerit,d)<0.,"true merit descent");double merit=.5*dot(rf,rf),alpha=1.;bool accept=false;
  for(unsigned ls=0;ls<35;++ls){A t=q;for(unsigned k=0;k<NF;++k)t[m.free[k]]+=alpha*d[k];A rt;++st.evals;bool ok=m.evaluate(t,x,v,rt,nullptr);double actual=dot(gmerit,m.project(sub(t,q)));if(ok&&actual<0.){A pr=m.project(rt);if(.5*dot(pr,pr)<=merit+1e-4*actual){q=std::move(t);st.backs+=ls;accept=true;break;}}alpha*=.5;}need(accept,"midpoint merit line search refused");
 }
 throw std::runtime_error("Newton cap");
}
}

struct mdmp120_handle {
    mp::Mid solver;
    FrozenPattern pattern;
    A q,v,pending_q,pending_v,pending_mid;
    mdmp120_stats pending_stats{};
    uint32_t revision=0, pending_revision=0;
    bool pending=false;
    explicit mdmp120_handle(A rest,A initial,A velocity,A bounds):
        solver(std::move(rest),bounds),pattern(solver),q(std::move(initial)),v(std::move(velocity)) {}
};
static_assert(MDMP120_DOF==mp::DOF && MDMP120_INPUT_COUNT==3*mp::DOF,"ABI dimensions");
static_assert(std::is_nothrow_destructible<mdmp120_handle>::value &&
              noexcept(std::declval<A&>().swap(std::declval<A&>())),
              "commit/destruction must not throw");
namespace {
void error_text(char *dst,size_t cap,const char *s) noexcept {
    if(!dst || !cap)return;
    const size_t n=std::min(cap,size_t(MDMP120_ERROR_MAX));
    size_t i=0;
    if(s)for(;i+1<n && s[i];++i)dst[i]=s[i];
    dst[i]='\0';
}
mdmp120_status fail(mdmp120_status status,char *dst,size_t cap,const char *s) noexcept {
    error_text(dst,cap,s);return status;
}
bool range_ok(const void *p,size_t n) noexcept {
    return p && n>0 && reinterpret_cast<uintptr_t>(p)<=std::numeric_limits<uintptr_t>::max()-n;
}
bool overlap(const void *a,size_t na,const void *b,size_t nb) noexcept {
    return reinterpret_cast<uintptr_t>(a)<reinterpret_cast<uintptr_t>(b)+nb &&
           reinterpret_cast<uintptr_t>(b)<reinterpret_cast<uintptr_t>(a)+na;
}
bool output_buffers(double *q,size_t nq,double *v,size_t nv) noexcept {
    constexpr size_t bytes=MDMP120_DOF*sizeof(double);
    return nq==MDMP120_DOF && nv==MDMP120_DOF && range_ok(q,bytes) && range_ok(v,bytes) &&
           !overlap(q,bytes,v,bytes);
}
mdmp120_geometry convert(const mp::Geometry&g) noexcept {
    return {g.ratio,g.minJ,g.maxSkin,g.maxDome,g.maxPrincipal,g.maxAll,g.minZ,g.maxSlide};
}
} // namespace
extern "C" uint32_t mdmp120_abi_version(void) noexcept {return MDMP120_ABI_VERSION;}
extern "C" mdmp120_status mdmp120_create(const double *input,size_t input_count,
    const double *bounds,size_t bounds_count,mdmp120_handle **out,char *error,size_t cap) noexcept {
    // Do not overwrite an existing handle; caller must initialize *out to null.
    if(!out || *out)return fail(MDMP120_INVALID,error,cap,"output handle must be initialized to null");
    if(!input || input_count!=MDMP120_INPUT_COUNT || !bounds || bounds_count!=MDMP120_BOUNDS_COUNT)
        return fail(MDMP120_INVALID,error,cap,"exact input and bounds lengths required");
    try {
        A rest(input,input+MDMP120_DOF),q(input+MDMP120_DOF,input+2*MDMP120_DOF),
            v(input+2*MDMP120_DOF,input+MDMP120_INPUT_COUNT),bb(bounds,bounds+MDMP120_BOUNDS_COUNT);
        mp::maxabs(rest);mp::maxabs(q);mp::maxabs(v);mp::maxabs(bb);
        mp::need(bb[0]<bb[1]&&bb[2]<bb[3],"finite holder bounds ordering");
        for(unsigned i=0;i<2*mp::NC;++i)
            mp::need(bb[4+i]<=bb[4+4*mp::NC+i]&&bb[4+4*mp::NC+i]<=bb[4+6*mp::NC+i]&&bb[4+6*mp::NC+i]<=bb[4+2*mp::NC+i],"strict and supplementary bounds order");
        auto h=std::make_unique<mdmp120_handle>(std::move(rest),std::move(q),std::move(v),std::move(bb));
        for(auto i:h->solver.cap)mp::need(h->v[3*i+2]==0.,"fixed cap normal initial velocity");
        h->solver.geom(h->q);
        *out=h.release();error_text(error,cap,"");return MDMP120_OK;
    }catch(const std::exception&e){return fail(MDMP120_REFUSED,error,cap,e.what());}
    catch(...){return fail(MDMP120_REFUSED,error,cap,"unknown create exception");}
}
extern "C" mdmp120_status mdmp120_prepare(mdmp120_handle *h,uint32_t expected_step,double step_seconds,char *error,size_t cap) noexcept {
    if(!h || step_seconds!=mp::dt)return fail(MDMP120_INVALID,error,cap,"exact 60 Hz step required");
    if(h->pending || h->revision>=MDMP120_MAX_STEPS || expected_step!=h->revision+1)return fail(MDMP120_STATE,error,cap,"pending or invalid sequential diagnostic step");
    try {
        // All work local. No side effect on committed q/v/revision, including on refusal.
        A candidate_q,candidate_v;Stat step;
        sparse_step(h->solver,h->pattern,h->q,h->v,candidate_q,candidate_v,step);
        mp::need(step.its==1&&step.backs==0,"distinct Newton/Armijo path: short diagnostic refuses");
        A mid=mp::midpoint(h->q,candidate_q);
        const auto endpoint=h->solver.geom(candidate_q),middle=h->solver.geom(mid);
        const mdmp120_stats stats={MDMP120_ABI_VERSION,step.its,step.evals,
            step.backs,0,step.res,step.linear_abs,convert(endpoint),convert(middle)};
        h->pending_q.swap(candidate_q);h->pending_v.swap(candidate_v);h->pending_mid.swap(mid);
        h->pending_stats=stats;h->pending_revision=expected_step;h->pending=true;
        error_text(error,cap,"");return MDMP120_OK;
    }catch(const std::exception&e){return fail(MDMP120_REFUSED,error,cap,e.what());}
    catch(...){return fail(MDMP120_REFUSED,error,cap,"unknown prepare exception");}
}
extern "C" mdmp120_status mdmp120_read_committed(const mdmp120_handle *h,double *q,size_t nq,
    double *v,size_t nv,uint32_t *revision) noexcept {
    constexpr size_t bytes=MDMP120_DOF*sizeof(double);
    if(!h||!output_buffers(q,nq,v,nv)||!range_ok(revision,sizeof(*revision))||
       overlap(q,bytes,revision,sizeof(*revision))||overlap(v,bytes,revision,sizeof(*revision)))return MDMP120_INVALID;
    std::memcpy(q,h->q.data(),bytes);std::memcpy(v,h->v.data(),bytes);*revision=h->revision;return MDMP120_OK;
}
extern "C" mdmp120_status mdmp120_read_prepared(const mdmp120_handle *h,double *q,size_t nq,double *v,size_t nv,
    double *mid,size_t nm,mdmp120_stats *stats) noexcept {
    constexpr size_t bytes=MDMP120_DOF*sizeof(double);
    if(!h || !output_buffers(q,nq,v,nv)||nm!=MDMP120_DOF||!range_ok(mid,bytes)||
       !range_ok(stats,sizeof(*stats))||overlap(q,bytes,mid,bytes)||overlap(v,bytes,mid,bytes)||
       overlap(q,bytes,stats,sizeof(*stats))||overlap(v,bytes,stats,sizeof(*stats))||
       overlap(mid,bytes,stats,sizeof(*stats)))return MDMP120_INVALID;
    if(!h->pending)return MDMP120_STATE;
    std::memcpy(q,h->pending_q.data(),bytes);std::memcpy(v,h->pending_v.data(),bytes);
    std::memcpy(mid,h->pending_mid.data(),bytes);*stats=h->pending_stats;return MDMP120_OK;
}
extern "C" mdmp120_status mdmp120_commit(mdmp120_handle*h,uint32_t expected_step) noexcept {
    if(!h)return MDMP120_INVALID;
    if(!h->pending || h->revision>=MDMP120_MAX_STEPS || expected_step!=h->revision+1 || h->pending_revision!=expected_step)return MDMP120_STATE;
    h->q.swap(h->pending_q);h->v.swap(h->pending_v);h->revision=h->pending_revision;h->pending_revision=0;h->pending=false;return MDMP120_OK;
}
extern "C" mdmp120_status mdmp120_discard(mdmp120_handle*h) noexcept {
    if(!h)return MDMP120_INVALID;
    h->pending=false;h->pending_revision=0;h->pending_q.clear();h->pending_v.clear();h->pending_mid.clear();return MDMP120_OK;
}
extern "C" void mdmp120_destroy(mdmp120_handle*h) noexcept {delete h;}
