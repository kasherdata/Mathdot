#ifdef __HIPCC__
#include <hip/hip_runtime.h>
#endif
#include "ggx_lut.hpp"
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <thread>
#include <vector>
constexpr double PI=3.1415926535897932384626433832795;
constexpr int N=8192,W=64,H=64;
double radical(uint32_t i) {
    uint32_t b=0;
    for(int k=0;k<32;++k){b=(b<<1)|(i&1);i>>=1;}
    return double(b)/4294967296.0;
}
template<class T> std::vector<Sample<T>> samples(int n) {
    std::vector<Sample<T>> v;
    for(int i=0;i<n;++i){double p=2*PI*radical(i);v.push_back({T((i+.5)/n),T(cos(p)),T(sin(p))});}
    return v;
}
// Independent direct light-direction midpoint hemisphere integral (not half-vector importance sampling).
Pair<double> direct(double nv,double rough,int rows,int cols){
    const double a2=std::pow(rough,4),vx=std::sqrt(1-nv*nv),gv=std::sqrt(a2+(1-a2)*nv*nv);
    Pair<double> p{0,0};
    for(int y=0;y<rows;++y){
        const double nl=(y+.5)/rows,lxy=std::sqrt(1-nl*nl),gl=std::sqrt(a2+(1-a2)*nl*nl);
        const double G=2*nv*nl/(nl*gv+nv*gl);
        for(int x=0;x<cols;++x){
            const double lx=lxy*std::cos(2*PI*(x+.5)/cols);
            const double lh=std::sqrt(std::max(0.0,(1+vx*lx+nv*nl)/2));
            const double nh=(nv+nl)/(2*lh);
            const double D=a2/(PI*std::pow(1+nh*nh*(a2-1),2)),F=std::pow(1-lh,5);
            const double value=D*G/(4*nv);
            p.a+=(1-F)*value; p.b+=F*value;
        }
    }
    p.a*=2*PI/(rows*cols);p.b*=2*PI/(rows*cols);return p;
}
template<class T> std::vector<Pair<T>> cpu(const std::vector<Sample<T>>& s,unsigned jobs) {
    std::vector<Pair<T>> out(W*H); std::vector<std::thread> pool;
    for(unsigned j=0;j<jobs;++j) pool.emplace_back([&,j]{
        for(size_t i=j;i<out.size();i+=jobs)out[i]=ggx_lut<T>((T(i%W)+T(.5))/W,(T(i/W)+T(.5))/H,s.data(),int(s.size()));
    });
    for(auto &t:pool)t.join();
    return out;
}
#ifdef __HIPCC__
#define HIP(x) do {hipError_t e=(x);if(e!=hipSuccess){std::cerr<<#x<<": "<<hipGetErrorString(e)<<"\n";return 2;}}while(0)
__global__ void kernel(const Sample<float>* s,Pair<float>* out,int start,int count){
    int j=blockIdx.x*blockDim.x+threadIdx.x;
    if(j>=count)return;int i=start+j;
    out[i]=ggx_lut<float>((float(i%W)+.5f)/W,(float(i/W)+.5f)/H,s,N);
}
int gpu(const std::vector<Sample<float>>& s,std::vector<Pair<float>>& o,double &kernel_ms,double &total_ms) {
    auto t=std::chrono::steady_clock::now(); hipDeviceProp_t prop{};
    HIP(hipGetDeviceProperties(&prop,0));HIP(hipSetDevice(0));std::cout<<"adapter "<<prop.name<<"\n";
    Sample<float>* ds=nullptr;Pair<float>* dout=nullptr;
    hipEvent_t a{},b{};
    HIP(hipMalloc(reinterpret_cast<void**>(&ds),s.size()*sizeof(*ds)));HIP(hipMalloc(reinterpret_cast<void**>(&dout),o.size()*sizeof(*dout)));
    HIP(hipMemcpy(ds,s.data(),s.size()*sizeof(*ds),hipMemcpyHostToDevice));HIP(hipEventCreate(&a));HIP(hipEventCreate(&b));
    // Bounded launches: one group of 8 rows each, not a single huge display-GPU kernel.
    HIP(hipEventRecord(a,0));
    for(int y=0;y<H;y+=8){int cnt=W*std::min(8,H-y);
        hipLaunchKernelGGL(kernel,dim3((cnt+127)/128),dim3(128),0,0,ds,dout,y*W,cnt);HIP(hipGetLastError());}
    HIP(hipEventRecord(b,0));HIP(hipEventSynchronize(b));float elapsed=0;HIP(hipEventElapsedTime(&elapsed,a,b));kernel_ms=elapsed;
    HIP(hipMemcpy(o.data(),dout,o.size()*sizeof(*dout),hipMemcpyDeviceToHost));
    HIP(hipEventDestroy(a));HIP(hipEventDestroy(b));HIP(hipFree(ds));HIP(hipFree(dout));
    total_ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();return 0;
}
#endif
int main(){
    auto s=samples<double>(N);
    auto sf=samples<float>(N);
    unsigned jobs=std::max(1u,std::min(4u,std::thread::hardware_concurrency()));
    auto t=std::chrono::steady_clock::now();auto r=cpu(s,jobs);
    double t64=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();
    t=std::chrono::steady_clock::now();auto f=cpu(sf,jobs);
    double t32=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();
    double mex=0,rms=0,energy=0; int bad=0;
    for(size_t i=0;i<r.size();++i){
        if(!(std::isfinite(r[i].a)&&std::isfinite(r[i].b)&&std::isfinite(f[i].a)&&std::isfinite(f[i].b)&&r[i].a>=0&&r[i].b>=0&&f[i].a>=0&&f[i].b>=0)) ++bad;
        energy=std::max(energy,r[i].a+r[i].b);
        double x=std::abs(r[i].a-f[i].a),y=std::abs(r[i].b-f[i].b);
        mex=std::max({mex,x,y});rms+=x*x+y*y;
    }
    auto hi=samples<double>(65536);
    double independent_error=0,quadrature_convergence=0,table_error=0,table_rms=0;
    int checks=0;
    for(int y:{0,1,7,15,31,47,62,63})for(int x:{0,1,7,15,31,47,62,63}){
        const auto a=ggx_lut((x+.5)/W,(y+.5)/H,hi.data(),int(hi.size())),b=r[y*W+x];
        double dx=std::abs(a.a-b.a),dy=std::abs(a.b-b.b);
        table_error=std::max({table_error,dx,dy});table_rms+=dx*dx+dy*dy;checks+=2;
    }
    for(double nv:{.25,.5,.9,1.0})for(double rough:{.4,.7,1.0}){
        const auto a=ggx_lut(nv,rough,hi.data(),int(hi.size())),b=direct(nv,rough,256,512),c=direct(nv,rough,512,1024);
        independent_error=std::max({independent_error,std::abs(a.a-c.a),std::abs(a.b-c.b)});
        quadrature_convergence=std::max({quadrature_convergence,std::abs(b.a-c.a),std::abs(b.b-c.b)});
    }
    const auto q=ggx_lut(1.0,1.0,hi.data(),int(hi.size()));
    const double analytic_error=std::abs(q.a+q.b-(1-std::log(2.0)));
    std::cout<<std::setprecision(12)<<"texels "<<r.size()<<" samples_per_texel "<<N<<" jobs "<<jobs<<"\n"
       <<"cpu_fp64_ms "<<t64<<" cpu_fp32_ms "<<t32<<" fp32_max "<<mex<<" fp32_rms "<<std::sqrt(rms/(2*r.size()))<<"\n"
       <<"table_high_sample_max "<<table_error<<" rms "<<std::sqrt(table_rms/checks)<<" checks "<<checks<<"\n"<<"independent_high_sample_max "<<independent_error<<" direct_quadrature_convergence "<<quadrature_convergence<<" analytic_normal_rough1_error "<<analytic_error<<" max_energy "<<energy<<" invalid "<<bad<<"\n";
    if(bad||energy>1.01||mex>.001||table_error>.02||independent_error>.002||quadrature_convergence>.002||analytic_error>.0001)return 1;
#ifdef __HIPCC__
    std::vector<Pair<float>> dev(W*H);
    double mx=0,sum=0,k=0,e=0;int status=gpu(sf,dev,k,e);if(status)return status;
    for(size_t i=0;i<r.size();++i){if(!std::isfinite(dev[i].a)||!std::isfinite(dev[i].b))return 3;double x=std::abs(r[i].a-dev[i].a),y=std::abs(r[i].b-dev[i].b);mx=std::max({mx,x,y});sum+=x*x+y*y;}
    std::cout<<"hip_kernel_ms "<<k<<" hip_total_ms "<<e<<" hip_fp64_max "<<mx<<" hip_fp64_rms "<<std::sqrt(sum/(2*r.size()))<<"\n";
    if(mx>.001)return 4;
    for(size_t i=0;i<r.size();++i)r[i]={double(dev[i].a),double(dev[i].b)}; // only validated GPU samples become asset data.
#endif
    std::ofstream csv("ggx-lut.csv");csv<<"x,y,A,B\n"<<std::setprecision(12);
    for(size_t i=0;i<r.size();++i)csv<<i%W<<","<<i/W<<","<<r[i].a<<","<<r[i].b<<"\n";
    return csv?0:5;
}
