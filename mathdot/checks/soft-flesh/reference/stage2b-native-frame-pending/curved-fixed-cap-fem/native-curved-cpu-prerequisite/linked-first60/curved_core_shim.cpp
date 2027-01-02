// Standalone smoke of test-only opaque boundary. Compile this driver with -fno-exceptions.
#include "mathdot_curved_cpu_test_core.h"
#include <array>
#include <vector>
#include <iostream>
#include <iomanip>
#include <cstring>
#include <cmath>
#include <cstdint>
constexpr unsigned DOF=1215,T=1536,NC=81,STEPS=60;
template<class U> bool read(U* p,unsigned n){return bool(std::cin.read(reinterpret_cast<char*>(p),n*sizeof(U)));}
using A=std::array<double,DOF>;
bool same(const A&a,const A&b){return std::memcmp(a.data(),b.data(),sizeof(A))==0;}
double diff(const A&a,const A&b){double w=0.;for(unsigned i=0;i<DOF;++i)w=std::max(w,std::abs(a[i]-b[i]));return w;}
int main(){
    A X{},z{},q{},v{},oldq{},oldv{},rq{},rv{},retryq{},retryv{};
    std::vector<uint32_t> t(4*T),cap(NC);
    std::array<double,STEPS> planes{};
    std::array<A,STEPS> reference{};
    if(!read(X.data(),DOF)||!read(t.data(),4*T)||!read(cap.data(),NC)||!read(planes.data(),STEPS))return 1;
    for(auto &a:reference)if(!read(a.data(),DOF))return 2;
    if(std::cin.peek()!=std::char_traits<char>::eof())return 3;
    char reason[256]={};MathdotCurvedCPUStats s{},r{};
    if(mathdot_curved_cpu_create(nullptr,t.data(),cap.data(),reason,sizeof(reason))!=nullptr||reason[0]==0)return 4;
    void *primary=mathdot_curved_cpu_create(X.data(),t.data(),cap.data(),reason,sizeof(reason));
    void *sibling=mathdot_curved_cpu_create(X.data(),t.data(),cap.data(),reason,sizeof(reason));
    if(!primary||!sibling)return 5;
    if(mathdot_curved_cpu_commit(primary)||!mathdot_curved_cpu_read(primary,oldq.data(),oldv.data())||!same(oldq,X)||!same(oldv,z))return 6;
    if(mathdot_curved_cpu_prepare(primary,-1.,q.data(),v.data(),&s,reason,sizeof(reason))||reason[0]==0||
       !mathdot_curved_cpu_read(primary,q.data(),v.data())||!same(q,X)||!same(v,z))return 7;
    double maxerr=0.,maxres=0.,lateq=0.,latev=0.;unsigned maxloaded=0,negative=3;
    for(unsigned i=0;i<STEPS;++i){
        if(!mathdot_curved_cpu_read(primary,oldq.data(),oldv.data())||
           !mathdot_curved_cpu_prepare(primary,planes[i],q.data(),v.data(),&s,reason,sizeof(reason))){std::cerr<<"primary "<<i+1<<" "<<reason<<"\n";return 8;}
        if(i==STEPS-1){
            lateq=diff(q,oldq);latev=diff(v,oldv);
            if(!(lateq>1e-5&&latev>1e-5))return 9;
            // Duplicate prepare while a candidate exists must be refused and old state remain exact.
            if(mathdot_curved_cpu_prepare(primary,planes[i],rq.data(),rv.data(),&r,reason,sizeof(reason))||reason[0]==0)return 10;
            ++negative;
            mathdot_curved_cpu_discard(primary);
            if(mathdot_curved_cpu_commit(primary)||!mathdot_curved_cpu_read(primary,rq.data(),rv.data())||!same(rq,oldq)||!same(rv,oldv))return 11;
            ++negative;
            if(!mathdot_curved_cpu_prepare(primary,planes[i],retryq.data(),retryv.data(),&r,reason,sizeof(reason))||!same(q,retryq)||!same(v,retryv))return 12;
        }
        if(!mathdot_curved_cpu_prepare(sibling,planes[i],rq.data(),rv.data(),&r,reason,sizeof(reason))||!same(q,rq)||!same(v,rv))return 13;
        if(!mathdot_curved_cpu_commit(primary)||!mathdot_curved_cpu_commit(sibling)||
           !mathdot_curved_cpu_read(primary,rq.data(),rv.data())||!same(q,rq)||!same(v,rv))return 14;
        maxerr=std::max(maxerr,diff(q,reference[i]));maxres=std::max(maxres,s.residual_N);maxloaded=std::max(maxloaded,s.loaded);
        if(maxerr>=2e-6||s.residual_N>=2.9575e-6||s.min_J<=.05||std::abs(s.volume_ratio-1.)>.03||s.complementarity_J>=1e-8*700*.065*.065*.065)return 15;
    }
    mathdot_curved_cpu_destroy(primary);mathdot_curved_cpu_destroy(sibling);
    std::cout<<std::setprecision(17)<<"{\"mode\":\"standalone_opaque_core_shim_not_engine\",\"accepted\":true,\"steps\":60,\"negative_controls\":"<<negative<<",\"retry_sibling_bitwise\":true,\"max_coordinate_error_m\":"<<maxerr<<",\"max_residual_N\":"<<maxres<<",\"max_loaded\":"<<maxloaded<<",\"late_coordinate_delta_m\":"<<lateq<<",\"late_velocity_delta_m_s\":"<<latev<<"}\n";
    return 0;
}
