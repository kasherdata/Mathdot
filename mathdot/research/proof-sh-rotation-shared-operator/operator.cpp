#include <array>
#include <vector>
#include <random>
#include <chrono>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <limits>
#include <cassert>
using A=std::array<float,9>;
struct B { float a[3][3]; };
struct RGB { A c[3]; };
template<class real_t> inline void baseline(const real_t rows[3][3], real_t *p_values) {
	// code by John Hable
	// http://filmicworlds.com/blog/simple-and-fast-spherical-harmonic-rotation/
	// this code is Public Domain

	const static real_t s_c3 = 0.94617469575; // (3*sqrt(5))/(4*sqrt(pi))
	const static real_t s_c4 = -0.31539156525; // (-sqrt(5))/(4*sqrt(pi))
	const static real_t s_c5 = 0.54627421529; // (sqrt(15))/(4*sqrt(pi))

	const static real_t s_c_scale = 1.0 / 0.91529123286551084;
	const static real_t s_c_scale_inv = 0.91529123286551084;

	const static real_t s_rc2 = 1.5853309190550713 * s_c_scale;
	const static real_t s_c4_div_c3 = s_c4 / s_c3;
	const static real_t s_c4_div_c3_x2 = (s_c4 / s_c3) * 2.0;

	const static real_t s_scale_dst2 = s_c3 * s_c_scale_inv;
	const static real_t s_scale_dst4 = s_c5 * s_c_scale_inv;

	const real_t src[9] = { p_values[0], p_values[1], p_values[2], p_values[3], p_values[4], p_values[5], p_values[6], p_values[7], p_values[8] };

	real_t m00 = rows[0][0];
	real_t m01 = rows[0][1];
	real_t m02 = rows[0][2];
	real_t m10 = rows[1][0];
	real_t m11 = rows[1][1];
	real_t m12 = rows[1][2];
	real_t m20 = rows[2][0];
	real_t m21 = rows[2][1];
	real_t m22 = rows[2][2];

	p_values[0] = src[0];
	p_values[1] = m11 * src[1] - m12 * src[2] + m10 * src[3];
	p_values[2] = -m21 * src[1] + m22 * src[2] - m20 * src[3];
	p_values[3] = m01 * src[1] - m02 * src[2] + m00 * src[3];

	real_t sh0 = src[7] + src[8] + src[8] - src[5];
	real_t sh1 = src[4] + s_rc2 * src[6] + src[7] + src[8];
	real_t sh2 = src[4];
	real_t sh3 = -src[7];
	real_t sh4 = -src[5];

	// Rotations.  R0 and R1 just use the raw matrix columns
	real_t r2x = m00 + m01;
	real_t r2y = m10 + m11;
	real_t r2z = m20 + m21;

	real_t r3x = m00 + m02;
	real_t r3y = m10 + m12;
	real_t r3z = m20 + m22;

	real_t r4x = m01 + m02;
	real_t r4y = m11 + m12;
	real_t r4z = m21 + m22;

	// dense matrix multiplication one column at a time

	// column 0
	real_t sh0_x = sh0 * m00;
	real_t sh0_y = sh0 * m10;
	real_t d0 = sh0_x * m10;
	real_t d1 = sh0_y * m20;
	real_t d2 = sh0 * (m20 * m20 + s_c4_div_c3);
	real_t d3 = sh0_x * m20;
	real_t d4 = sh0_x * m00 - sh0_y * m10;

	// column 1
	real_t sh1_x = sh1 * m02;
	real_t sh1_y = sh1 * m12;
	d0 += sh1_x * m12;
	d1 += sh1_y * m22;
	d2 += sh1 * (m22 * m22 + s_c4_div_c3);
	d3 += sh1_x * m22;
	d4 += sh1_x * m02 - sh1_y * m12;

	// column 2
	real_t sh2_x = sh2 * r2x;
	real_t sh2_y = sh2 * r2y;
	d0 += sh2_x * r2y;
	d1 += sh2_y * r2z;
	d2 += sh2 * (r2z * r2z + s_c4_div_c3_x2);
	d3 += sh2_x * r2z;
	d4 += sh2_x * r2x - sh2_y * r2y;

	// column 3
	real_t sh3_x = sh3 * r3x;
	real_t sh3_y = sh3 * r3y;
	d0 += sh3_x * r3y;
	d1 += sh3_y * r3z;
	d2 += sh3 * (r3z * r3z + s_c4_div_c3_x2);
	d3 += sh3_x * r3z;
	d4 += sh3_x * r3x - sh3_y * r3y;

	// column 4
	real_t sh4_x = sh4 * r4x;
	real_t sh4_y = sh4 * r4y;
	d0 += sh4_x * r4y;
	d1 += sh4_y * r4z;
	d2 += sh4 * (r4z * r4z + s_c4_div_c3_x2);
	d3 += sh4_x * r4z;
	d4 += sh4_x * r4x - sh4_y * r4y;

	// extra multipliers
	p_values[4] = d0;
	p_values[5] = -d1;
	p_values[6] = d2 * s_scale_dst2;
	p_values[7] = -d3;
	p_values[8] = d4 * s_scale_dst4;
}
struct Prepared { float d[5][5]; B source; bool valid; };
static Prepared prepare(B const &b){
 Prepared p{};p.source=b;p.valid=true;
 for(auto &row:b.a)for(float f:row)if(!std::isfinite(f)||std::abs(f)>1.001f)p.valid=false;
 if(!p.valid)return p;
 constexpr float s_c3=0.94617469575f,s_c4=-0.31539156525f,s_c5=0.54627421529f,sci=0.91529123286551084f,sc=1.0f/sci,rc2=1.5853309190550713f*sc,c4c3=s_c4/s_c3,s2=s_c3*sci,s4=s_c5*sci;
 // Source initializes s_c_scale using double division then rounds real_t.
 const float rc2src=float(1.5853309190550713*float(1.0/0.91529123286551084));
 float v[5][3]{};
 for(int k=0;k<3;k++){v[0][k]=b.a[k][0];v[1][k]=b.a[k][2];v[2][k]=b.a[k][0]+b.a[k][1];v[3][k]=b.a[k][0]+b.a[k][2];v[4][k]=b.a[k][1]+b.a[k][2];}
 float Q[5][5]{};for(int j=0;j<5;j++){float x=v[j][0],y=v[j][1],z=v[j][2];Q[0][j]=x*y;Q[1][j]=y*z;Q[2][j]=z*z+c4c3*(j<2?1.f:2.f);Q[3][j]=x*z;Q[4][j]=x*x-y*y;}
 const float scale[5]={1,-1,s2,-1,s4};
 for(int i=0;i<5;i++){
   // Compute shared operator columns via linearity of source sh0..sh4 transform.
   const float* q=Q[i]; float tmp[5]={q[1]+q[2],-q[0]-q[4],q[1]*rc2src,q[0]+q[1]-q[3],2*q[0]+q[1]};
   for(int j=0;j<5;j++)p.d[i][j]=tmp[j]*scale[i];
 }
 return p;
}
static inline void apply(Prepared const&p,A &a){
 if(!p.valid){baseline(p.source.a,a.data());return;}
 const auto &m=p.source.a;A src=a;
 a[1]=m[1][1]*src[1]-m[1][2]*src[2]+m[1][0]*src[3];a[2]=-m[2][1]*src[1]+m[2][2]*src[2]-m[2][0]*src[3];a[3]=m[0][1]*src[1]-m[0][2]*src[2]+m[0][0]*src[3];
 for(int i=0;i<5;i++){const auto &d=p.d[i];a[4+i]=d[0]*src[4]+d[1]*src[5]+d[2]*src[6]+d[3]*src[7]+d[4]*src[8];}
}
static inline RGB scalar(B const&b, RGB r){for(auto &a:r.c)baseline(b.a,a.data());return r;}
static inline RGB batch(Prepared const&p,RGB r){for(auto&a:r.c)apply(p,a);return r;}
static inline RGB checkedBatch(Prepared const&p,B const&current,RGB r){
 if(std::memcmp(&p.source,&current,sizeof(B))!=0)return scalar(current,r);
 for(auto&a:r.c)for(float x:a)if(!std::isfinite(x)||std::abs(x)>1e30f)return scalar(current,r);
 return batch(p,r);
}
static inline RGB unitMatrixApply(float const (&M)[5][5],B const&b,RGB r){for(auto&a:r.c){A src=a;auto&m=b.a;a[1]=m[1][1]*src[1]-m[1][2]*src[2]+m[1][0]*src[3];a[2]=-m[2][1]*src[1]+m[2][2]*src[2]-m[2][0]*src[3];a[3]=m[0][1]*src[1]-m[0][2]*src[2]+m[0][0]*src[3];for(int i=0;i<5;i++){a[i+4]=0;for(int j=0;j<5;j++)a[i+4]+=M[i][j]*src[j+4];}}return r;}
static inline void unitMatrix(B const&b,float (&M)[5][5]){for(int j=0;j<5;j++){A x{};x[j+4]=1;baseline(b.a,x.data());for(int i=0;i<5;i++)M[i][j]=x[i+4];}}
static B rot(double x,double y,double z,double w){double n=sqrt(x*x+y*y+z*z+w*w);x/=n;y/=n;z/=n;w/=n;return B{{{float(1-2*(y*y+z*z)),float(2*(x*y-z*w)),float(2*(x*z+y*w))},{float(2*(x*y+z*w)),float(1-2*(x*x+z*z)),float(2*(y*z-x*w))},{float(2*(x*z-y*w)),float(2*(y*z+x*w)),float(1-2*(x*x+y*y))}}};}
std::mt19937_64 rng(88123);
double u(){return double(rng()>>11)*0x1.0p-53*2-1;}
B choose(int f){B b;if(f==0)b=rot(0,0,0,1);else if(f==1){double a=u()*3.14159265;b=rot(0,sin(a*.5),0,cos(a*.5));}else if(f==2)b=rot(u()*1e-7,u()*1e-7,u()*1e-7,1);else b=rot(u(),u(),u(),u());if(f==4)for(int i=0;i<3;i++)b.a[i][0]=-b.a[i][0];if(f==5)b.a[0][0]=2;return b;}
RGB values(){RGB r{};double sc=pow(10,u()*4);for(auto&a:r.c)for(float&v:a)v=float(sc*u());return r;}
volatile double sink=0;
int main(){
 double maxRel=0,maxLongBase=0,maxLongFast=0,maxUnitRel=0;int cases=0,fallback=0,failing=0,better=0,worse=0;
 for(int k=0;k<7000;k++){B b=choose(k%6);RGB x=values();auto p=prepare(b);auto a=scalar(b,x),f=batch(p,x);float M[5][5];unitMatrix(b,M);auto um=unitMatrixApply(M,b,x);if(!p.valid){fallback++;if(std::memcmp(&a,&f,sizeof(RGB)))return 2;continue;}
 double norm=0,erB=0,erF=0;for(auto &c:x.c)for(float v:c)norm=std::max(norm,double(std::abs(v)));for(int c=0;c<3;c++){long double m[3][3],l[9];for(int i=0;i<3;i++)for(int j=0;j<3;j++)m[i][j]=b.a[i][j];for(int j=0;j<9;j++)l[j]=x.c[c][j];baseline(m,l);for(int j=0;j<9;j++){double e=std::abs(double(a.c[c][j])-f.c[c][j])/norm;maxRel=std::max(maxRel,e);maxUnitRel=std::max(maxUnitRel,std::abs(double(a.c[c][j])-um.c[c][j])/norm);erB=std::max(erB,std::abs(double(a.c[c][j]-l[j]))/norm);erF=std::max(erF,std::abs(double(f.c[c][j]-l[j]))/norm);if(e>5e-6)failing++;}}maxLongBase=std::max(maxLongBase,erB);maxLongFast=std::max(maxLongFast,erF);better+=erF<erB;worse+=erF>erB;cases++;
 }
 printf("valid=%d fallback=%d max_scaled_source_error=%.9g max_unit_probe_source_error=%.9g fail=%d long_baseline=%.9g long_prepared=%.9g better_cases=%d worse_cases=%d prepared_bytes=%zu\n",cases,fallback,maxRel,maxUnitRel,failing,maxLongBase,maxLongFast,better,worse,sizeof(Prepared));
 // 65536 captures per trial, alternating measured order, batches of K captures share one B.
 // Negative controls: stale rotation and nonfinite/huge channel values must use scalar source.
 { B b=choose(3),changed=choose(3);RGB x=values();auto p=prepare(b);auto a=scalar(changed,x),checked=checkedBatch(p,changed,x),unchecked=batch(p,x);
 if(std::memcmp(&a,&checked,sizeof(RGB))||!std::memcmp(&a,&unchecked,sizeof(RGB)))return 3;
 for(float invalid:{std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN(),1e35f}){
   x.c[0][5]=invalid;a=scalar(b,x);checked=checkedBatch(p,b,x);
   for(int c=0;c<3;c++)for(int j=0;j<9;j++)if(!(a.c[c][j]==checked.c[c][j]||(std::isnan(a.c[c][j])&&std::isnan(checked.c[c][j]))))return 4;
 }printf("stale_and_value_fallback_controls=4\n");}
 const int N=65536;std::vector<RGB> input(N),out(N);for(auto&r:input)r=values();
 using clock=std::chrono::steady_clock;
 for(int K:{1,2,4,16,64,256,1024}){std::vector<B> bs(N/K);for(auto&b:bs)b=choose(3);std::vector<Prepared> cache;struct UMat{float m[5][5];};std::vector<UMat> uc(bs.size());for(size_t i=0;i<bs.size();i++){cache.push_back(prepare(bs[i]));unitMatrix(bs[i],uc[i].m);}
  auto trial=[&](int mode){auto start=clock::now();for(int i=0;i<N;i+=K){auto const&b=bs[i/K];if(mode==0){for(int j=0;j<K;j++)out[i+j]=scalar(b,input[i+j]);}else if(mode==1){auto p=prepare(b);for(int j=0;j<K;j++)out[i+j]=batch(p,input[i+j]);}else if(mode==2){auto const&p=cache[i/K];for(int j=0;j<K;j++)out[i+j]=batch(p,input[i+j]);}else if(mode==4){auto const&p=cache[i/K];for(int j=0;j<K;j++)out[i+j]=checkedBatch(p,b,input[i+j]);}else if(mode==5){auto &M=uc[i/K].m;for(int j=0;j<K;j++)out[i+j]=unitMatrixApply(M,b,input[i+j]);}else{float M[5][5];unitMatrix(b,M);for(int j=0;j<K;j++)out[i+j]=unitMatrixApply(M,b,input[i+j]);}}auto end=clock::now();double sum=0;for(auto&r:out)sum+=r.c[1][7];sink=sum;return std::chrono::duration<double,std::milli>(end-start).count();};
  double meds[6];for(int m=0;m<6;m++)trial(m);
  std::vector<double> times[6];for(int rep=0;rep<17;rep++)for(int j=0;j<6;j++){int m=(rep+j)%6;times[m].push_back(trial(m));}
  for(int m=0;m<6;m++){std::sort(times[m].begin(),times[m].end());meds[m]=times[m][8];}printf("K=%d baseline=%.4f prep=%.4f cache=%.4f unit=%.4f checkedcache=%.4f unitcache=%.4f\n",K,meds[0],meds[1],meds[2],meds[3],meds[4],meds[5]);
 }
}
