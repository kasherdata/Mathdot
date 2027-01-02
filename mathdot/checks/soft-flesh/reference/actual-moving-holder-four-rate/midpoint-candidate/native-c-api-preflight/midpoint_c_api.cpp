// Test-only exception-enabled implementation TU; no engine headers.
#include "midpoint_c_api.h"
#include <memory>
#include <type_traits>
#define main mdmp_v1_pinned_midpoint_standalone_entry_unused
#include "midpoint_firststep.cpp"
#undef main
namespace mp=midpoint_preflight;
using mp::A;
struct mdmp_handle {
    mp::Mid solver;
    A q,v,pending_q,pending_v,pending_mid;
    mdmp_stats pending_stats{};
    uint32_t revision=0;
    bool pending=false;
    explicit mdmp_handle(A rest,A initial,A velocity,A bounds):
        solver(std::move(rest),bounds),q(std::move(initial)),v(std::move(velocity)) {}
};
static_assert(MDMP_DOF==mp::DOF && MDMP_INPUT_COUNT==3*mp::DOF,"ABI dimensions");
static_assert(std::is_nothrow_destructible<mdmp_handle>::value &&
              noexcept(std::declval<A&>().swap(std::declval<A&>())),
              "commit/destruction must not throw");
namespace {
void error_text(char *dst,size_t cap,const char *s) noexcept {
    if(!dst || !cap)return;
    const size_t n=std::min(cap,size_t(MDMP_ERROR_MAX));
    size_t i=0;
    if(s)for(;i+1<n && s[i];++i)dst[i]=s[i];
    dst[i]='\0';
}
mdmp_status fail(mdmp_status status,char *dst,size_t cap,const char *s) noexcept {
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
    constexpr size_t bytes=MDMP_DOF*sizeof(double);
    return nq==MDMP_DOF && nv==MDMP_DOF && range_ok(q,bytes) && range_ok(v,bytes) &&
           !overlap(q,bytes,v,bytes);
}
mdmp_geometry convert(const mp::Geometry&g) noexcept {
    return {g.ratio,g.minJ,g.maxSkin,g.maxDome,g.maxPrincipal,g.maxAll,g.minZ,g.maxSlide};
}
} // namespace
extern "C" uint32_t mdmp_abi_version(void) noexcept {return MDMP_ABI_VERSION;}
extern "C" mdmp_status mdmp_create(const double *input,size_t input_count,
    const double *bounds,size_t bounds_count,mdmp_handle **out,char *error,size_t cap) noexcept {
    // Do not overwrite an existing handle; caller must initialize *out to null.
    if(!out || *out)return fail(MDMP_INVALID,error,cap,"output handle must be initialized to null");
    if(!input || input_count!=MDMP_INPUT_COUNT || !bounds || bounds_count!=MDMP_BOUNDS_COUNT)
        return fail(MDMP_INVALID,error,cap,"exact input and bounds lengths required");
    try {
        A rest(input,input+MDMP_DOF),q(input+MDMP_DOF,input+2*MDMP_DOF),
            v(input+2*MDMP_DOF,input+MDMP_INPUT_COUNT),bb(bounds,bounds+MDMP_BOUNDS_COUNT);
        mp::maxabs(rest);mp::maxabs(q);mp::maxabs(v);mp::maxabs(bb);
        mp::need(bb[0]<bb[1]&&bb[2]<bb[3],"finite holder bounds ordering");
        for(unsigned i=0;i<2*mp::NC;++i)
            mp::need(bb[4+i]<=bb[4+4*mp::NC+i]&&bb[4+4*mp::NC+i]<=bb[4+6*mp::NC+i]&&bb[4+6*mp::NC+i]<=bb[4+2*mp::NC+i],"strict and supplementary bounds order");
        auto h=std::make_unique<mdmp_handle>(std::move(rest),std::move(q),std::move(v),std::move(bb));
        for(auto i:h->solver.cap)mp::need(h->v[3*i+2]==0.,"fixed cap normal initial velocity");
        h->solver.geom(h->q);
        *out=h.release();error_text(error,cap,"");return MDMP_OK;
    }catch(const std::exception&e){return fail(MDMP_REFUSED,error,cap,e.what());}
    catch(...){return fail(MDMP_REFUSED,error,cap,"unknown create exception");}
}
extern "C" mdmp_status mdmp_prepare(mdmp_handle *h,double step_seconds,char *error,size_t cap) noexcept {
    if(!h || step_seconds!=mp::dt)return fail(MDMP_INVALID,error,cap,"exact 60 Hz step required");
    if(h->pending || h->revision!=0)return fail(MDMP_STATE,error,cap,"pending or already committed diagnostic step");
    try {
        // All work local. No side effect on committed q/v/revision, including on refusal.
        auto step=h->solver.step(h->q,h->v);
        A mid=mp::midpoint(h->q,step.q);
        const auto endpoint=h->solver.geom(step.q),middle=h->solver.geom(mid);
        const mdmp_stats stats={MDMP_ABI_VERSION,step.iterations,step.evaluations,
            step.backtracks,step.swaps,step.residual,step.linear,convert(endpoint),convert(middle)};
        h->pending_q.swap(step.q);h->pending_v.swap(step.v);h->pending_mid.swap(mid);
        h->pending_stats=stats;h->pending=true;
        error_text(error,cap,"");return MDMP_OK;
    }catch(const std::exception&e){return fail(MDMP_REFUSED,error,cap,e.what());}
    catch(...){return fail(MDMP_REFUSED,error,cap,"unknown prepare exception");}
}
extern "C" mdmp_status mdmp_read_committed(const mdmp_handle *h,double *q,size_t nq,
    double *v,size_t nv,uint32_t *revision) noexcept {
    constexpr size_t bytes=MDMP_DOF*sizeof(double);
    if(!h||!output_buffers(q,nq,v,nv)||!range_ok(revision,sizeof(*revision))||
       overlap(q,bytes,revision,sizeof(*revision))||overlap(v,bytes,revision,sizeof(*revision)))return MDMP_INVALID;
    std::memcpy(q,h->q.data(),bytes);std::memcpy(v,h->v.data(),bytes);*revision=h->revision;return MDMP_OK;
}
extern "C" mdmp_status mdmp_read_prepared(const mdmp_handle *h,double *q,size_t nq,double *v,size_t nv,
    double *mid,size_t nm,mdmp_stats *stats) noexcept {
    constexpr size_t bytes=MDMP_DOF*sizeof(double);
    if(!h || !output_buffers(q,nq,v,nv)||nm!=MDMP_DOF||!range_ok(mid,bytes)||
       !range_ok(stats,sizeof(*stats))||overlap(q,bytes,mid,bytes)||overlap(v,bytes,mid,bytes)||
       overlap(q,bytes,stats,sizeof(*stats))||overlap(v,bytes,stats,sizeof(*stats))||
       overlap(mid,bytes,stats,sizeof(*stats)))return MDMP_INVALID;
    if(!h->pending)return MDMP_STATE;
    std::memcpy(q,h->pending_q.data(),bytes);std::memcpy(v,h->pending_v.data(),bytes);
    std::memcpy(mid,h->pending_mid.data(),bytes);*stats=h->pending_stats;return MDMP_OK;
}
extern "C" mdmp_status mdmp_commit(mdmp_handle*h) noexcept {
    if(!h)return MDMP_INVALID;
    if(!h->pending || h->revision!=0)return MDMP_STATE;
    h->q.swap(h->pending_q);h->v.swap(h->pending_v);h->pending=false;h->revision=1;return MDMP_OK;
}
extern "C" mdmp_status mdmp_discard(mdmp_handle*h) noexcept {
    if(!h)return MDMP_INVALID;
    h->pending=false;h->pending_q.clear();h->pending_v.clear();h->pending_mid.clear();return MDMP_OK;
}
extern "C" void mdmp_destroy(mdmp_handle*h) noexcept {delete h;}
