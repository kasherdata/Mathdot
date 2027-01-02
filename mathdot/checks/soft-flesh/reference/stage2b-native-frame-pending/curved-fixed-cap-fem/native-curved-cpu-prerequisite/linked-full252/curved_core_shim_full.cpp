// Full252 standalone opaque-ABI transaction smoke; not linked engine.
#include "mathdot_curved_cpu_test_core.h"
#include <array>
#include <vector>
#include <iostream>
#include <iomanip>
#include <cstring>
#include <cmath>
#include <cstdint>
#include <algorithm>
constexpr unsigned DOF=1215,T=1536,NC=81,NS=258,STEPS=252;
template<class U> bool read(U* p,unsigned n){return bool(std::cin.read(reinterpret_cast<char*>(p),n*sizeof(U)));}
using A=std::array<double,DOF>;
bool same(const A&a,const A&b){return std::memcmp(a.data(),b.data(),sizeof(A))==0;}
double diff(const A&a,const A&b){double w=0.;for(unsigned i=0;i<DOF;++i)w=std::max(w,std::abs(a[i]-b[i]));return w;}
bool same_contact(const MathdotCurvedCPUContactState&a,const MathdotCurvedCPUContactState&b){
    return a.valid==b.valid&&a.loaded==b.loaded&&a.plane_m==b.plane_m&&a.upper_force_N==b.upper_force_N&&
            std::memcmp(a.positive_upper_mask,b.positive_upper_mask,DOF)==0;
}
bool contact_valid(const MathdotCurvedCPUContactState&s,const A&q,double plane,const MathdotCurvedCPUStats&r){
    if(!s.valid||s.plane_m!=plane||s.loaded!=r.loaded||s.upper_force_N!=r.upper_force_N)return false;
    unsigned count=0;for(unsigned k=0;k<DOF;++k){uint8_t a=s.positive_upper_mask[k];if(a>1)return false;if(a){if(k%3!=2||q[k]!=plane)return false;++count;}}
    return count==s.loaded;
}
int main(){
    A X{},zero{},q{},v{},oldq{},oldv{},otherq{},otherv{},retryq{},retryv{};
    std::vector<uint32_t> t(4*T),cap(NC),skin(NS);
    std::array<double,STEPS> planes{};
    std::vector<A> reference_q(STEPS),reference_v(STEPS);
    if(!read(X.data(),DOF)||!read(t.data(),4*T)||!read(cap.data(),NC)||!read(skin.data(),NS)||!read(planes.data(),STEPS))return 1;
    for(auto &a:reference_q)if(!read(a.data(),DOF))return 2;
    for(auto &a:reference_v)if(!read(a.data(),DOF))return 3;
    if(std::cin.peek()!=std::char_traits<char>::eof())return 4;
    char reason[256]={};MathdotCurvedCPUStats s{},r{};
    if(mathdot_curved_cpu_create(nullptr,t.data(),cap.data(),skin.data(),reason,sizeof(reason))!=nullptr||reason[0]==0)return 5;
    void *primary=mathdot_curved_cpu_create(X.data(),t.data(),cap.data(),skin.data(),reason,sizeof(reason));
    void *sibling=mathdot_curved_cpu_create(X.data(),t.data(),cap.data(),skin.data(),reason,sizeof(reason));
    if(!primary||!sibling)return 6;
    MathdotCurvedCPUContactState initial{},before{},after{},sibling_contact{};
    if(!mathdot_curved_cpu_read_contact(primary,&initial)||initial.valid||initial.loaded||initial.upper_force_N!=0.||initial.plane_m!=0.)return 7;
    for(auto a:initial.positive_upper_mask)if(a)return 8;
    if(mathdot_curved_cpu_commit(primary)||!mathdot_curved_cpu_read(primary,oldq.data(),oldv.data())||!same(oldq,X)||!same(oldv,zero))return 9;
    if(mathdot_curved_cpu_prepare(primary,-1.,q.data(),v.data(),&s,reason,sizeof(reason))||reason[0]==0||
            !mathdot_curved_cpu_read(primary,q.data(),v.data())||!same(q,X)||!same(v,zero))return 10;
    unsigned combined=0,release=0,stable=0,negative=3;double maxres=0.,maxvol=0.,minj=1.,maxqdelta=0.,maxvdelta=0.;
    for(unsigned i=0;i<STEPS;++i){
        if(!mathdot_curved_cpu_read(primary,oldq.data(),oldv.data())||!mathdot_curved_cpu_read_contact(primary,&before)||
           !mathdot_curved_cpu_prepare(primary,planes[i],q.data(),v.data(),&s,reason,sizeof(reason))){std::cerr<<"primary "<<i+1<<" "<<reason<<"\n";return 11;}
        if(!mathdot_curved_cpu_read_contact(primary,&after)||!same_contact(before,after))return 12;
        if(i==59||i==195){
            maxqdelta=std::max(maxqdelta,diff(q,oldq));maxvdelta=std::max(maxvdelta,diff(v,oldv));
            if(!(diff(q,oldq)>1e-5&&diff(v,oldv)>1e-6)){std::cerr<<"scratch not meaningful "<<i+1<<" "<<diff(q,oldq)<<" "<<diff(v,oldv)<<"\n";return 13;}
            if(mathdot_curved_cpu_prepare(primary,planes[i],otherq.data(),otherv.data(),&r,reason,sizeof(reason))||reason[0]==0)return 14;
            ++negative;
            mathdot_curved_cpu_discard(primary);
            if(mathdot_curved_cpu_commit(primary)||!mathdot_curved_cpu_read(primary,otherq.data(),otherv.data())||!same(otherq,oldq)||!same(otherv,oldv)||
               !mathdot_curved_cpu_read_contact(primary,&after)||!same_contact(before,after))return 15;
            ++negative;
            if(!mathdot_curved_cpu_prepare(primary,planes[i],retryq.data(),retryv.data(),&r,reason,sizeof(reason))||!same(q,retryq)||!same(v,retryv)||
               r.release_warm_start_retry!=s.release_warm_start_retry||r.stable_line_search_retry!=s.stable_line_search_retry||r.stable_cap_then_warm_retry!=s.stable_cap_then_warm_retry)return 16;
        }
        if(!mathdot_curved_cpu_prepare(sibling,planes[i],otherq.data(),otherv.data(),&r,reason,sizeof(reason))||!same(q,otherq)||!same(v,otherv))return 17;
        if(!mathdot_curved_cpu_commit(primary)||!mathdot_curved_cpu_commit(sibling)||
           !mathdot_curved_cpu_read(primary,otherq.data(),otherv.data())||!same(q,otherq)||!same(v,otherv)||
           !mathdot_curved_cpu_read_contact(primary,&after)||!mathdot_curved_cpu_read_contact(sibling,&sibling_contact)||!same_contact(after,sibling_contact)||
           !contact_valid(after,q,planes[i],s))return 18;
        if(!same(q,reference_q[i])||!same(v,reference_v[i])){std::cerr<<"standalone combined bytes differ at "<<i+1<<" q "<<diff(q,reference_q[i])<<" v "<<diff(v,reference_v[i])<<"\n";return 19;}
        if(s.residual_N>=2.9575e-6||s.min_J<=.05||std::abs(s.volume_ratio-1.)>.03||s.complementarity_J>=1e-8*700*.065*.065*.065)return 20;
        maxres=std::max(maxres,s.residual_N);maxvol=std::max(maxvol,std::abs(s.volume_ratio-1.));minj=std::min(minj,s.min_J);
        combined+=s.stable_cap_then_warm_retry;release+=s.release_warm_start_retry;stable+=s.stable_line_search_retry;
        if(i==195&&(!s.stable_cap_then_warm_retry||!s.release_warm_start_retry||s.stable_line_search_retry||s.stable_event_count))return 21;
    }
    if(combined!=1||release!=11||stable!=0)return 22;
    mathdot_curved_cpu_destroy(primary);mathdot_curved_cpu_destroy(sibling);
    std::cout<<std::setprecision(17)<<"{\"mode\":\"standalone_full252_opaque_core_shim_not_engine\",\"accepted\":true,\"steps\":252,\"negative_controls\":"<<negative<<",\"all_standalone_combined_bytes_exact\":true,\"retry_sibling_bitwise\":true,\"contact_state_rollback_exact\":true,\"combined_retries\":"<<combined<<",\"release_retries\":"<<release<<",\"accepted_stable_retries\":"<<stable<<",\"long_double_digits\":"<<mathdot_curved_cpu_extended_digits()<<",\"max_residual_N\":"<<maxres<<",\"min_J\":"<<minj<<",\"max_volume_error\":"<<maxvol<<",\"max_injected_coordinate_delta_m\":"<<maxqdelta<<",\"max_injected_velocity_delta_m_s\":"<<maxvdelta<<"}\n";
    return 0;
}
