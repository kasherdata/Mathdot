#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>
#ifdef REAL_DOUBLE
using real_t=double;
#else
using real_t=float;
#endif
#define MAX std::max
namespace Math { using std::abs; using std::sqrt; using std::isfinite; using std::atan2; using std::cos; using std::sin; bool is_finite(double x) {return isfinite(x);} }
struct Quaternion {
 real_t x,y,z,w;
 Quaternion(real_t a=0,real_t b=0,real_t c=0,real_t d=1):x(a),y(b),z(c),w(d){}
 Quaternion operator-() const {return {-x,-y,-z,-w};}
 bool operator==(const Quaternion &b) const {return x==b.x&&y==b.y&&z==b.z&&w==b.w;}
 Quaternion normalized() const {double n=std::sqrt(double(x)*x+double(y)*y+double(z)*z+double(w)*w);return {real_t(x/n),real_t(y/n),real_t(z/n),real_t(w/n)};}
};
// Stable near-collinear path for normalized quaternions, preserving the chosen sign.
// Error-free product residuals and compensated sums avoid losing the small
// relative axis when the inputs are nearly opposite. Use double even for float builds.
static double _slerpni_component(double a, double b, double c, double d, double e, double f, double g, double h) {
	const double lhs[4] = { a, c, e, g };
	const double rhs[4] = { b, d, f, h };
	double expansion[8] = {};
	int size = 0;
	for (int i = 0; i < 4; i++) {
		const double product = lhs[i] * rhs[i];
		const double parts[2] = { std::fma(lhs[i], rhs[i], -product), product };
		for (double part : parts) {
			// Grow a nonoverlapping expansion with TwoSum (at most eight terms).
			int count = 0;
			for (int j = 0; j < size; j++) {
				const double term = expansion[j];
				const double next = part + term;
				const double recovered = next - part;
				const double error = (part - (next - recovered)) + (term - recovered);
				if (error != 0.0) {
					expansion[count++] = error;
				}
				part = next;
			}
			if (part != 0.0 || count == 0) {
				expansion[count++] = part;
			}
			size = count;
		}
	}
	double sum = 0.0;
	for (int i = 0; i < size; i++) {
		sum += expansion[i];
	}
	return sum;
}

static Quaternion _slerpni_near(const Quaternion &a, const Quaternion &b, real_t weight) {
	if (a == b || a == -b) {
		// There is no unique great circle for exactly opposite inputs.
		return a;
	}
	const double vx = _slerpni_component(a.w, b.x, -a.x, b.w, -a.y, b.z, a.z, b.y);
	const double vy = _slerpni_component(a.w, b.y, -a.y, b.w, -a.z, b.x, a.x, b.z);
	const double vz = _slerpni_component(a.w, b.z, -a.z, b.w, -a.x, b.y, a.y, b.x);
	const double rw = _slerpni_component(a.w, b.w, a.x, b.x, a.y, b.y, a.z, b.z);
	const double scale = MAX(Math::abs(vx), MAX(Math::abs(vy), Math::abs(vz)));
	if (!(scale > 0.0) || !Math::is_finite(scale) || !Math::is_finite(rw)) {
		return a;
	}
	const double ux = vx / scale;
	const double uy = vy / scale;
	const double uz = vz / scale;
	const double length = Math::sqrt(ux * ux + uy * uy + uz * uz);
	const double phase = (double)weight * Math::atan2(scale * length, rw);
	if (!Math::is_finite(phase)) {
		return a;
	}
	const double s = Math::sin(phase) / length;
	const double x = ux * s;
	const double y = uy * s;
	const double z = uz * s;
	const double w = Math::cos(phase);
	// Compose in double precision before rounding to the engine's real_t.
	return Quaternion(
			a.w * x + a.x * w + a.y * z - a.z * y,
			a.w * y - a.x * z + a.y * w + a.z * x,
			a.w * z + a.x * y - a.y * x + a.z * w,
			a.w * w - a.x * x - a.y * y - a.z * z).normalized();
}


static double error(Quaternion a,Quaternion b) {
 return std::hypot(std::hypot(double(a.x)-b.x,double(a.y)-b.y),std::hypot(double(a.z)-b.z,double(a.w)-b.w));
}
int main() {
 const Quaternion identity;
 double max_error=0;
 int n=0;
 for(int j=0;j<100;j++){
 const double angle=std::pow(10.,-15.+(13.*j/99.));
 for(double sign: {-1.,1.}){
 Quaternion b(0,0,sign*std::sin(angle),sign*std::cos(angle));
 const double theta=std::atan2(std::abs(double(b.z)),double(b.w));
 for(real_t t:{real_t(-.5),real_t(.25),real_t(.5),real_t(.75),real_t(1.5)}){
 auto q=_slerpni_near(identity,b,t);
 Quaternion expected(0,0,sign*std::sin(double(t)*theta),std::cos(double(t)*theta));
 max_error=std::max(max_error,error(q,expected));n++;
 }}
 }
 const real_t d=std::numeric_limits<real_t>::epsilon();
 Quaternion a(.5,.5,.5,.5), b(-.5+d,-.5,-.5,-.5);
 auto q=_slerpni_near(a,b,.5);
 // Independent exact dyadic relative vector (d/2,-d/2,d/2), scalar -1+d/2.
 double theta=std::atan2(std::sqrt(3.)*d/2.,-1.+d/2.);
 double r=std::sin(theta*.5)/std::sqrt(3.),w=std::cos(theta*.5);
 Quaternion expected((w+3*r)/2,(w-r)/2,(w-r)/2,(w-r)/2); // direct multiply a * (r,-r,r,w)
 // x=a.w*r+a.x*w+a.y*r-a.z*(-r); y=-r/2-r/2+w/2+r/2; z=r/2-r/2-r/2+w/2.
 max_error=std::max(max_error,error(q,expected));++n;
 assert(_slerpni_near(a,-a,.5)==a);
 assert(_slerpni_near(a,a,.5)==a);
 assert(max_error< (sizeof(real_t)==4?2e-7:5e-15));
 std::printf("%s: %d analytic checks, max signed component-distance %.17g\n",sizeof(real_t)==4?"float32":"float64",n,max_error);
}
