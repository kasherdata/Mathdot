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
using A=std::array<float,9>;
struct B { float a[3][3]; };
struct Colors { float a[9][4]; };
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
inline Colors baseline_rgb(B const&b,Colors a){for(int c=0;c<3;c++){float sh[9];for(int j=0;j<9;j++)sh[j]=a.a[j][c];baseline(b.a,sh);for(int j=0;j<9;j++)a.a[j][c]=sh[j];}return a;}
struct Factors {float v[5][3],d2[5];B b;};
inline Factors factors(B const&b){
 Factors p{};p.b=b;
 const float c3=0.94617469575,c4=-0.31539156525,c4c3=c4/c3,c4x2=(c4/c3)*2.0;
 for(int k=0;k<3;k++){p.v[0][k]=b.a[k][0];p.v[1][k]=b.a[k][2];p.v[2][k]=b.a[k][0]+b.a[k][1];p.v[3][k]=b.a[k][0]+b.a[k][2];p.v[4][k]=b.a[k][1]+b.a[k][2];}
 for(int j=0;j<5;j++){float z=p.v[j][2];p.d2[j]=z*z+(j<2?c4c3:c4x2);}return p;
}
inline Colors exact_rgb(Factors const&p,Colors a){
 const float c3=0.94617469575,c5=0.54627421529,sci=0.91529123286551084,sc=1.0/0.91529123286551084,rc2=1.5853309190550713*sc,s2=c3*sci,s4=c5*sci;
 auto const&m=p.b.a;Colors src=a;
 for(int c=0;c<3;c++){a.a[1][c]=m[1][1]*src.a[1][c]-m[1][2]*src.a[2][c]+m[1][0]*src.a[3][c];a.a[2][c]=-m[2][1]*src.a[1][c]+m[2][2]*src.a[2][c]-m[2][0]*src.a[3][c];a.a[3][c]=m[0][1]*src.a[1][c]-m[0][2]*src.a[2][c]+m[0][0]*src.a[3][c];}
 float sh[5][3],d[5][3];
 for(int c=0;c<3;c++){sh[0][c]=src.a[7][c]+src.a[8][c]+src.a[8][c]-src.a[5][c];sh[1][c]=src.a[4][c]+rc2*src.a[6][c]+src.a[7][c]+src.a[8][c];sh[2][c]=src.a[4][c];sh[3][c]=-src.a[7][c];sh[4][c]=-src.a[5][c];}
 for(int j=0;j<5;j++){float x=p.v[j][0],y=p.v[j][1],z=p.v[j][2];for(int c=0;c<3;c++){float s=sh[j][c],sx=s*x,sy=s*y;float e0=sx*y,e1=sy*z,e2=s*p.d2[j],e3=sx*z,e4=sx*x-sy*y;if(j==0){d[0][c]=e0;d[1][c]=e1;d[2][c]=e2;d[3][c]=e3;d[4][c]=e4;}else {d[0][c]+=e0;d[1][c]+=e1;d[2][c]+=e2;d[3][c]+=e3;d[4][c]+=e4;}}}
 for(int c=0;c<3;c++){a.a[4][c]=d[0][c];a.a[5][c]=-d[1][c];a.a[6][c]=d[2][c]*s2;a.a[7][c]=-d[3][c];a.a[8][c]=d[4][c]*s4;}return a;
}
inline Colors checked(Factors const&p,B const&b,Colors a){if(std::memcmp(&p.b,&b,sizeof(B)))return baseline_rgb(b,a);return exact_rgb(p,a);}
static B rot(double x,double y,double z,double w){double n=sqrt(x*x+y*y+z*z+w*w);x/=n;y/=n;z/=n;w/=n;return B{{{float(1-2*(y*y+z*z)),float(2*(x*y-z*w)),float(2*(x*z+y*w))},{float(2*(x*y+z*w)),float(1-2*(x*x+z*z)),float(2*(y*z-x*w))},{float(2*(x*z-y*w)),float(2*(y*z+x*w)),float(1-2*(x*x+y*y))}}};}
std::mt19937_64 rng(88123);double u(){return double(rng()>>11)*0x1.0p-53*2-1;}
B choose(int f){B b;if(f==0)b=rot(0,0,0,1);else if(f==1){double a=u()*3.14159265;b=rot(0,sin(a*.5),0,cos(a*.5));}else if(f==2)b=rot(u()*1e-7,u()*1e-7,u()*1e-7,1);else b=rot(u(),u(),u(),u());if(f==4)for(int i=0;i<3;i++)b.a[i][0]=-b.a[i][0];if(f==5)b.a[0][0]=2;return b;}
Colors val(){Colors r{};double sc=pow(10,u()*4);for(auto&a:r.a)for(float&v:a)v=float(sc*u());return r;}
volatile double sink=0;
int main(){int bad=0,checks=0,nonfinite=0;double maxerr=0;
 for(int k=0;k<12000;k++){B b=choose(k%6);Colors x=val();if(k%13==0)x.a[k%9][k%3]=0.f;if(k%17==0)x.a[k%9][k%3]=-0.f;if(k%19==0)x.a[k%9][k%3]=std::numeric_limits<float>::infinity();if(k%23==0)x.a[k%9][k%3]=std::numeric_limits<float>::quiet_NaN();
 auto a=baseline_rgb(b,x),f=exact_rgb(factors(b),x);for(int i=0;i<9;i++)for(int j=0;j<4;j++){checks++;if(std::isnan(a.a[i][j])&&std::isnan(f.a[i][j])){nonfinite++;continue;}if(std::memcmp(&a.a[i][j],&f.a[i][j],sizeof(float))){bad++;maxerr=std::max(maxerr,double(std::abs(a.a[i][j]-f.a[i][j])));}}
 }printf("RGB AoS checks=%d mismatch=%d matching_nan=%d maxerr=%g prepared_bytes=%zu\n",checks,bad,nonfinite,maxerr,sizeof(Factors));
 B b=choose(3),changed=choose(3);auto x=val(),p=baseline_rgb(changed,x),q=checked(factors(b),changed,x);if(std::memcmp(&p,&q,sizeof(p)))return 2;
 const int N=65536;std::vector<Colors> inputs(N),out(N);for(auto&r:inputs)r=val();using Clock=std::chrono::steady_clock;
 for(int K:{1,2,4,16,64,256,1024}){std::vector<B> bs(N/K);for(auto&b:bs)b=choose(3);std::vector<Factors> cache;for(auto&b:bs)cache.push_back(factors(b));
 auto trial=[&](int mode){auto start=Clock::now();for(int i=0;i<N;i+=K){auto&b=bs[i/K];if(mode==0){for(int j=0;j<K;j++)out[i+j]=baseline_rgb(b,inputs[i+j]);}else if(mode==1){auto p=factors(b);for(int j=0;j<K;j++)out[i+j]=exact_rgb(p,inputs[i+j]);}else if(mode==2){auto&p=cache[i/K];for(int j=0;j<K;j++)out[i+j]=checked(p,b,inputs[i+j]);}else{for(int j=0;j<K;j++)out[i+j]=exact_rgb(factors(b),inputs[i+j]);}}auto end=Clock::now();double sum=0;for(auto&r:out)sum+=r.a[7][1];sink=sum;return std::chrono::duration<double,std::milli>(end-start).count();};
 std::vector<double> times[4];for(int m=0;m<4;m++)trial(m);for(int i=0;i<17;i++)for(int j=0;j<4;j++){int mode=(i+j)%4;times[mode].push_back(trial(mode));}double med[4];for(int m=0;m<4;m++){std::sort(times[m].begin(),times[m].end());med[m]=times[m][8];}printf("K=%d baselineRGB=%.4f factorRGBprepped=%.4f checkedCache=%.4f factorRGBnocache=%.4f\n",K,med[0],med[1],med[2],med[3]);}
}
