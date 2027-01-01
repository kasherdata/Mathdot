#include "mathdot_flesh_stage2b_slab_core.h"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <limits>
#include <random>

using namespace mathdot_stage2b;
using Mat = std::array<std::array<double,4>,4>;
using Vec = std::array<double,4>;
static unsigned checks=0;
static double maxq=0,maxv=0,maxr=0;
static void check(bool b){++checks;if(!b){std::fprintf(stderr,"failed check %u\n",checks);std::abort();}}
static Vec solve(Mat a, Vec b) {
	for(unsigned c=0;c<4;++c){
		unsigned p=c;
		for(unsigned i=c+1;i<4;++i) if(std::abs(a[i][c])>std::abs(a[p][c]))p=i;
		std::swap(a[c],a[p]);std::swap(b[c],b[p]);
		check(std::isfinite(a[c][c])&&a[c][c]!=0);
		for(unsigned i=c+1;i<4;++i){
			double m=a[i][c]/a[c][c];
			for(unsigned j=c;j<4;++j)a[i][j]-=m*a[c][j];
			b[i]-=m*b[c];
		}
	}
	Vec x{};
	for(int i=3;i>=0;--i){double y=b[i];for(unsigned j=i+1;j<4;++j)y-=a[i][j]*x[j];x[i]=y/a[i][i];}
	return x;
}
static Mat inverse(const Mat &a) {
	Mat b{};
	for(unsigned j=0;j<4;++j){Vec e{};e[j]=1;Vec c=solve(a,e);for(unsigned i=0;i<4;++i)b[i][j]=c[i];}
	return b;
}
static Recipe recipe(double h=0.03125) {
	Recipe r{};
	r.h=h;r.soft_owner=1;r.holder_owner=2;r.holder_min={-.2,-.2,-.1};r.holder_max={.2,.2,0};
	r.density=1000;r.old_k=700;r.surface_k=35000;r.alpha=.5;r.bulk_drag=.8;r.surface_drag=120;r.travel=.1;
	for(unsigned i=0;i<8;++i)r.nodes[i]={{double(i&1)*h,double((i>>1)&1)*h,double((i>>2)&1)*h},1,1};
	return r;
}
// Independent dense ordinary direct implicit-Euler reference. Product basis
// Gram integral from 1D linear basis, no modal transforms and no core certificate.
static State baseline(const Recipe &r,const Step &t,const State &s) {
	const double m=r.density*r.h*r.h*r.h/8;
	Mat gram{}, K{}, C{};
	for(unsigned i=0;i<4;++i)for(unsigned j=0;j<4;++j){
		unsigned p=i^j;
		gram[i][j]=r.h*r.h*(p&1?1.:2.)*(p&2?1.:2.)/36.;
		K[i][j]=r.surface_k*gram[i][j];
		C[i][j]=r.surface_drag*gram[i][j]+(i==j?m*r.bulk_drag:0);
	}
	Mat compliance=inverse(K);
	for(unsigned i=0;i<4;++i)for(unsigned j=0;j<4;++j)compliance[i][j]=r.alpha*compliance[i][j]+(i==j?1/r.old_k:0);
	K=inverse(compliance);
	Mat A{};
	for(unsigned i=0;i<4;++i)for(unsigned j=0;j<4;++j)A[i][j]=(i==j?m:0)+t.dt*C[i][j]+t.dt*t.dt*K[i][j];
	State n{};
	for(unsigned axis=0;axis<2;++axis){
		Vec b{};
		for(unsigned i=0;i<4;++i){
			b[i]=m*s.v[i][axis]+t.dt*t.force[i][axis];
			for(unsigned j=0;j<4;++j)b[i]-=t.dt*K[i][j]*s.q[j][axis];
		}
		Vec v=solve(A,b);
		for(unsigned i=0;i<4;++i){n.v[i][axis]=v[i];n.q[i][axis]=s.q[i][axis]+t.dt*v[i];}
		for(unsigned i=0;i<4;++i){
			double residual=-m*s.v[i][axis]-t.dt*t.force[i][axis];
			for(unsigned j=0;j<4;++j)residual+=(i==j?m*n.v[j][axis]:0)+t.dt*(C[i][j]*n.v[j][axis]+K[i][j]*n.q[j][axis]);
			maxr=std::max(maxr,std::abs(residual));
		}
	}
	return n;
}
static bool identical(const State &a,const State &b){return a.q==b.q&&a.v==b.v;}
int main(){
	std::mt19937_64 rng(19);
	std::uniform_real_distribution<double> U(-1,1);
	for(double h:{.015625,.03125,.0625})for(double alpha:{.1,.5,1.})for(unsigned hz:{20,30,60,120}){
		Recipe r=recipe(h);r.alpha=alpha;Certificate c;
		check(certify(r,c)==Status::ok);
		check(std::abs(8*c.mass-r.density*h*h*h)<1e-13);
		check(c.area==h*h);
		State a{},b{};
		for(unsigned i=0;i<4;++i)for(unsigned k=0;k<2;++k){a.q[i][k]=.0001*U(rng);a.v[i][k]=.001*U(rng);}
		b=a;
		for(unsigned n=0;n<hz*2;++n){
			Step t{};t.dt=1./hz;
			for(unsigned i=0;i<4;++i)t.force[i]={.005*U(rng),.005*U(rng),100*U(rng)};
			State next;
			check(advance(r,t,a,next)==Status::ok);
			b=baseline(r,t,b);
			for(unsigned i=0;i<4;++i){
				check(next.q[i][2]==0 && next.v[i][2]==0);
				for(unsigned k=0;k<2;++k){
					maxq=std::max(maxq,std::abs(next.q[i][k]-b.q[i][k]));
					maxv=std::max(maxv,std::abs(next.v[i][k]-b.v[i][k]));
					check(std::abs(next.q[i][k]-b.q[i][k])<1e-12);
					check(std::abs(next.v[i][k]-b.v[i][k])<1e-11);
				}
			}
			a=next;
		}
	}
	Recipe r=recipe();State s{},marker{};marker.q[0][0]=43;State out=marker;Step t{};t.dt=.01;
	auto refuse=[&](Recipe bad,Step st,State in,Status expected){out=marker;check(advance(bad,st,in,out)==expected);check(identical(out,marker));};
	Recipe bad=r;bad.alpha=0;refuse(bad,t,s,Status::legacy);
	bad=r;bad.nodes[2].soft_owner=2;refuse(bad,t,s,Status::ownership);
	bad=r;bad.nodes[2].adjacent_cells=2;refuse(bad,t,s,Status::ownership);
	bad=r;bad.holder_owner=1;refuse(bad,t,s,Status::ownership);
	bad=r;bad.nodes[3].rest[0]=0;refuse(bad,t,s,Status::geometry); // rank-degenerate face
	bad=r;bad.nodes[1].rest[2]=.001;refuse(bad,t,s,Status::geometry); // not a coplanar full face
	bad=r;bad.holder_max[2]=.001;refuse(bad,t,s,Status::geometry); // not actual claimed plane
	bad=r;bad.holder_max[0]=r.h/2;refuse(bad,t,s,Status::geometry); // footprint outside
	bad=recipe(std::ldexp(1.0,-20));refuse(bad,t,s,Status::mass); // no floor
	bad=r;bad.surface_k=0;refuse(bad,t,s,Status::material);
	bad=r;bad.alpha=std::numeric_limits<double>::quiet_NaN();refuse(bad,t,s,Status::material);
	State initial=s;initial.q[0][2]=.001;refuse(r,t,initial,Status::state);
	Step wall=t;wall.wall_count=1;wall.walls[0]={{0,0,1},.0001};refuse(r,wall,s,Status::constraint);
	Step enormous=t;for(auto &f:enormous.force)f={10000,0,0};refuse(r,enormous,s,Status::constraint);
	bad=r;bad.travel=.000001;
	Step mild=t;for(auto &f:mild.force)f={.001,0,0};check(advance(r,mild,s,out)==Status::ok);refuse(bad,mild,s,Status::constraint);
	wall=t;wall.wall_count=1;wall.walls[0]={{-1,0,0},-.035};for(auto &f:wall.force)f={.25,0,0};
	Step no_wall=wall;no_wall.wall_count=0;check(advance(r,no_wall,s,out)==Status::ok);refuse(r,wall,s,Status::constraint);
	wall=t;wall.wall_count=2;wall.walls[0]={{0,0,1},0};wall.walls[1]={{1,0,0},-.1};check(advance(r,wall,s,out)==Status::ok);
	// Independent physical static uniform-load limit and exact empty normal update.
	Certificate c;check(certify(r,c)==Status::ok);
	check(c.stiffness[0]>c.stiffness[1] && c.stiffness[1]==c.stiffness[2] && c.stiffness[2]>c.stiffness[3]);
	// Uniform equilibrium force uses the uniform-mode series stiffness.
	State equilibrated{};
	for(auto &q:equilibrated.q) q[0]=.001;
	Step equilibrium=t;
	for(auto &f:equilibrium.force) f={c.stiffness[0]*.001,0,1e5};
	check(advance(r,equilibrium,equilibrated,out)==Status::ok);
	for(unsigned i=0;i<4;++i){check(std::abs(out.q[i][0]-.001)<1e-15);check(std::abs(out.v[i][0])<1e-15);}
	State pull_out=out;
	for(auto &f:equilibrium.force) f[2]=-1e5;
	check(advance(r,equilibrium,equilibrated,out)==Status::ok);check(identical(pull_out,out));
	std::printf("PASS %u checks; max displacement delta %.17g m, velocity delta %.17g m/s, reference force-step residual %.17g Ns\n",checks,maxq,maxv,maxr);
	return 0;
}
