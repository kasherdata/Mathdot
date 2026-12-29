#define main fixture_main
#include "symmetric_top_guarded.cpp"
#undef main
template<class T> void fallback_bench(const char*tag){
std::mt19937 gen(0x7b83);std::uniform_real_distribution<double>u(0,1);auto r=[&](){return u(gen);};std::vector<Input<T>> cases;
for(int i=0;i<720;i++){int k=gen()%3;T a=.1+3*r(),b=.1+4*r();V<T>D={a,a,a};D[k]=b;M<T>R=spin(V<T>{T(r()),T(r()),T(r())},T(6*r()));V<T>w={T(r()),T(r()),T(r())};Input<T>x{R,D,w,{},T(1.0/60)};
switch(i%4){case 0:x.D[(k+1)%3]*=T(1.001);break;case 1:x.D[k]=a*T(1.0001);break;case 2:x.bias[0]=T(.01);break;case 3:x.omega=mv(R,axis<T>(k));break;}
auto base=run(x,false),hy=run(x,true);check<T>(!hy.fast&&base.applied==hy.applied&&(!base.applied||(base.turned==hy.turned&&base.omega==hy.omega&&base.rotation==hy.rotation)),"fallback-only parity");cases.push_back(x);}
auto bench=[&](bool hy){volatile double sum=0;auto s=std::chrono::steady_clock::now();for(int j=0;j<50;j++)for(auto&x:cases){auto o=run(x,hy);if(o.applied)sum+=o.omega[0]+o.rotation[0][0];}auto e=std::chrono::steady_clock::now();return std::chrono::duration<double,std::micro>(e-s).count();};bench(false);bench(true);for(int trial=0;trial<9;trial++){double a,b;if(trial%2){b=bench(true);a=bench(false);}else{a=bench(false);b=bench(true);}std::cout<<tag<<","<<trial<<","<<cases.size()<<","<<a<<","<<b<<"\n";}}
int main(){std::cout<<std::setprecision(12)<<"type,trial,cases,baseline_us,hybrid_us\n";fallback_bench<double>("f64");fallback_bench<float>("f32");}
