#include <array>
#include <vector>
#include <cmath>
#include <algorithm>
#include <iostream>
#include <limits>
#include <chrono>
#include <cstdint>
struct V{double x,y,z;V operator+(const V&a)const{return{x+a.x,y+a.y,z+a.z};}V operator*(double a)const{return{x*a,y*a,z*a};}};
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}double norm(V a){return std::sqrt(dot(a,a));}V unit(V a){double n=norm(a);return n? a*(1/n):V{0,0,0};}
double err(V a,V b){return std::atan2(norm(cross(a,b)),dot(a,b))*180/std::acos(-1.);}
V normal(double gx,double gy){return unit({-gx,-gy,1});}
// Actual SurfaceTool corner normal weighting, oriented here consistently toward +Z.
V max_normal(const std::vector<V>& p){float sx=0,sy=0,sz=0;for(size_t i=0;i<p.size();i++){V a=p[i],b=p[(i+1)%p.size()];float ax=a.x,ay=a.y,az=a.z,bx=b.x,by=b.y,bz=b.z;float cx=ay*bz-az*by,cy=az*bx-ax*bz,cz=ax*by-ay*bx;float l=std::sqrt(cx*cx+cy*cy+cz*cz),la=ax*ax+ay*ay+az*az,lb=bx*bx+by*by+bz*bz;double den=double(la)*lb;if(den>0&&l>0){float w=float(l/den);sx+=(cx/l)*w;sy+=(cy/l)*w;sz+=(cz/l)*w;}}float l=std::sqrt(sx*sx+sy*sy+sz*sz);return l?V{sx/l,sy/l,sz/l}:V{0,0,0};}
struct Fit{bool ok=false;double gx=0,gy=0,resid=0,bound=0,ratio=0;};
Fit fit(const std::vector<V>& p,int m,double H,double M,double noise){
	double scale=0;for(auto v:p)scale=std::max(scale,std::hypot(v.x,v.y));if(!(scale>0&&std::isfinite(scale))||p.size()<size_t(m))return {};
	const int n=int(p.size());double Q[5][32]{},R[5][5]{},A[5][32]{};if(n>32)return {};
	for(int i=0;i<n;i++){auto v=p[i];double x=v.x/scale,y=v.y/scale;A[0][i]=x;A[1][i]=y;A[2][i]=x*x;A[3][i]=x*y;A[4][i]=y*y;}
	double mn=1e100,mx=0;for(int j=0;j<m;j++){for(int i=0;i<n;i++)Q[j][i]=A[j][i];for(int pass=0;pass<2;pass++)for(int k=0;k<j;k++){double s=0;for(int i=0;i<n;i++)s+=Q[k][i]*Q[j][i];R[k][j]+=s;for(int i=0;i<n;i++)Q[j][i]-=s*Q[k][i];}double t=0;for(int i=0;i<n;i++)t+=Q[j][i]*Q[j][i];t=std::sqrt(t);if(t<1e-11)return {};R[j][j]=t;mn=std::min(mn,t);mx=std::max(mx,t);for(int i=0;i<n;i++)Q[j][i]/=t;}
	if(mn/mx<.08)return {}; // Conservative heuristic, not a condition-number certificate.
	auto solve=[&](double *rhs,double *c){for(int j=m-1;j>=0;j--){double z=rhs[j];for(int k=j+1;k<m;k++)z-=R[j][k]*c[k];c[j]=z/R[j][j];}};
	double rhs[5]{},c[5]{};for(int j=0;j<m;j++)for(int i=0;i<n;i++)rhs[j]+=Q[j][i]*p[i].z;solve(rhs,c);Fit out{true,c[0]/scale,c[1]/scale,0,0,mn/mx};
	for(int i=0;i<n;i++){double pred=0;for(int j=0;j<m;j++)pred+=c[j]*A[j][i];out.resid=std::max(out.resid,std::abs(p[i].z-pred));double qrhs[5]{},w[5]{};for(int j=0;j<m;j++)qrhs[j]=Q[j][i];solve(qrhs,w);double r=std::hypot(p[i].x,p[i].y);double rem=m==5?M*r*r*r/6:H*r*r/2;out.bound+=std::hypot(w[0],w[1])/scale*(rem+noise);}
	return out;
}
uint32_t state=0x238734ac;double rnd(){state^=state<<13;state^=state>>17;state^=state<<5;return state/4294967296.;}
int main(){std::cout<<"family,count,fit,selected,max_sum,linear_sum,quad_sum,gated_sum,max_peak,quad_peak,gated_peak,bound_miss,selected_worse,rank_refuse,residual_refuse\n";
for(int family=0;family<8;family++){int cnt=0,valid=0,selected=0,miss=0,worse=0,rank=0,resref=0;double se0=0,se1=0,se2=0,seg=0,peak0=0,peak2=0,peakg=0;
for(int k=0;k<600;k++){double gx=(rnd()-.5)*1.4,gy=(rnd()-.5)*1.4,a=(rnd()-.5)*1.2,b=(rnd()-.5)*1.2,c=(rnd()-.5)*1.2,d=(rnd()-.5)*.7;double R=.02+ .5*rnd(),phase=rnd()*6.28;double H=2*std::max(std::abs(a),std::abs(c))+std::abs(b),M=0,noise=0;
if(family==0){a=b=c=d=0;H=0;}if(family==1){d=0;}if(family==2){M=6*std::abs(d);H+=M*R;}if(family==3){gx=gy=0;a=b=c=d=0;H=2;M=4;}if(family==4){a=b=c=d=0;H=1.2;M=2.4;}if(family==5){noise=.004*R;a=b=c=d=0;H=0;}if(family==6){d=0;}if(family==7){d=0;}
std::vector<V> p;int n=7+int(rnd()*14);for(int i=0;i<n;i++){double ang=phase+6.283185307179586*(i+(.5-rnd())*.6)/n;double r=R*(.3+.7*rnd()),x=r*cos(ang),y=r*sin(ang);if(family==6)y*=1e-5;x=float(x);y=float(y);double z=gx*x+gy*y+a*x*x+b*x*y+c*y*y+(family==2?d*x*x*x:0);
if(family==3)z=1-std::sqrt(1-x*x-y*y);if(family==4){z=.25*std::sin(2*x)+.3*std::sin(2*y);gx=.5;gy=.6;}if(family==5)z+=noise*(2*rnd()-1);if(family==7)z+=.3*std::abs(x);p.push_back({x,y,float(z)});}
noise+=2e-7*R;V ref=normal(gx,gy),native=max_normal(p);Fit lin=fit(p,2,H,M,noise),quad=fit(p,5,H,M,noise);double e0=err(native,ref),e1=lin.ok?err(normal(lin.gx,lin.gy),ref):e0,e2=quad.ok?err(normal(quad.gx,quad.gy),ref):e0;
bool eligible=quad.ok&&lin.ok&&family!=7&&family!=6; // explicit smooth chart only, known derivative/noise bounds; hard crease and rank-deficient controls refuse
if(!quad.ok)rank++;if(quad.ok&&quad.resid>std::max(3*noise,.008*R))resref++;
Fit chosen=quad.bound<=lin.bound?quad:lin;V candidate=normal(chosen.gx,chosen.gy);double ec=err(candidate,ref);double separation=err(candidate,native)*std::acos(-1.)/180;bool gate=eligible&&separation>2*chosen.bound+1e-9&&chosen.bound<=.12;
if(eligible){valid++;if(std::hypot(quad.gx-gx,quad.gy-gy)>quad.bound+1e-9||std::hypot(lin.gx-gx,lin.gy-gy)>lin.bound+1e-9)miss++;}
if(gate){selected++;if(ec>e0+1e-8)worse++;}
double eg=gate?ec:e0;cnt++;se0+=e0*e0;se1+=e1*e1;se2+=e2*e2;seg+=eg*eg;peak0=std::max(peak0,e0);peak2=std::max(peak2,e2);peakg=std::max(peakg,eg);}
std::cout<<family<<","<<cnt<<","<<valid<<","<<selected<<","<<se0<<","<<se1<<","<<se2<<","<<seg<<","<<peak0<<","<<peak2<<","<<peakg<<","<<miss<<","<<worse<<","<<rank<<","<<resref<<"\n";
}}

