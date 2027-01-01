#ifndef MATHDOT_FLESH_STAGE2B_SLAB_CORE_H
#define MATHDOT_FLESH_STAGE2B_SLAB_CORE_H

// Isolated mechanical witness, not wired to MathdotFlesh3D or its shaders.
// Single full Q1 cube, separately owned actual rectangular holder in its local frame.
#include <array>
#include <cmath>
#include <cstdint>

namespace mathdot_stage2b {
using V3 = std::array<double, 3>;
using Face = std::array<V3, 4>;
enum class Status { ok, legacy, geometry, ownership, mass, material, state, constraint };
struct Node {
	V3 rest{};
	uint32_t soft_owner = 0;
	uint32_t adjacent_cells = 0; // exactly one in this single-cell witness
};
struct Recipe {
	std::array<Node, 8> nodes{}; // x bit0, y bit1, z bit2; z=0 is support
	uint32_t soft_owner = 0, holder_owner = 0;
	V3 holder_min{}, holder_max{}; // actual rigid rectangular box, top z=0
	double h = 0, density = 0, old_k = 0, surface_k = 0, alpha = 0;
	double bulk_drag = 0, surface_drag = 0, travel = 0;
};
struct State {
	Face q{}, v{}; // local displacement and relative velocity; normal components exactly zero
};
struct Halfspace {
	V3 n{};
	double offset = 0; // n dot absolute position >= offset
};
struct Step {
	double dt = 0;
	Face force{}; // external force per face node in holder frame, N
	std::array<Halfspace, 3> walls{};
	unsigned wall_count = 0;
};
struct Certificate {
	double area = 0, mass = 0; // physical face area and nodal physical mass
	std::array<double, 4> stiffness{}, damping{}; // orthonormal Q1 face modes
};

inline bool finite(double x) { return std::isfinite(x); }
inline bool finite(const V3 &v) { return finite(v[0]) && finite(v[1]) && finite(v[2]); }
inline bool pos(double x) { return finite(x) && x > 0; }
inline bool nonneg(double x) { return finite(x) && x >= 0; }
inline double dot(const V3 &a, const V3 &b) { return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]; }
inline double sign(unsigned mode, unsigned node) {
	const unsigned bits = mode & node;
	return ((bits ^ (bits >> 1)) & 1) ? -0.5 : 0.5;
}

inline Status certify(const Recipe &r, Certificate &out) {
	if (r.alpha == 0) return Status::legacy; // caller must dispatch untouched legacy path
	if (!pos(r.alpha) || r.alpha > 1 || !pos(r.old_k) || !pos(r.surface_k) ||
			!nonneg(r.bulk_drag) || !nonneg(r.surface_drag) || !pos(r.travel)) return Status::material;
	if (!r.soft_owner || !r.holder_owner || r.soft_owner == r.holder_owner) return Status::ownership;
	if (!pos(r.h) || !finite(r.holder_min) || !finite(r.holder_max) ||
			!(r.holder_min[0] < r.holder_max[0] && r.holder_min[1] < r.holder_max[1] &&
			  r.holder_min[2] < 0 && r.holder_max[2] == 0)) return Status::geometry;
	const V3 origin = r.nodes[0].rest;
	if (!finite(origin) || origin[2] != 0) return Status::geometry;
	for (unsigned i = 0; i < 8; ++i) {
		const Node &n = r.nodes[i];
		if (n.soft_owner != r.soft_owner || n.adjacent_cells != 1) return Status::ownership;
		for (unsigned axis = 0; axis < 3; ++axis) {
			const double expect = origin[axis] + ((i & (1u << axis)) ? r.h : 0.0);
			if (!finite(n.rest[axis]) || !finite(expect) || n.rest[axis] != expect) return Status::geometry;
		}
		// Reject collapsed grid coordinates (e.g. huge origin with tiny h).
		for (unsigned axis = 0; axis < 3; ++axis)
			if ((i & (1u << axis)) && n.rest[axis] - origin[axis] != r.h) return Status::geometry;
		if (i < 4 && (n.rest[0] < r.holder_min[0] || n.rest[0] > r.holder_max[0] ||
				n.rest[1] < r.holder_min[1] || n.rest[1] > r.holder_max[1])) return Status::geometry;
	}
	if (!pos(r.density)) return Status::mass;
	Certificate c{};
	c.area = r.h*r.h;
	c.mass = r.density*c.area*r.h/8.0;
	if (!pos(c.area) || !finite(c.mass) || c.mass < 1e-9) return Status::mass;
	// Full positive-area bilinear face has four independent normal modes;
	// for a square the Gram eigenvalues are A/4, A/12, A/12, A/36.
	// Compliance is series, preserving finite physical interface stiffness
	// for alpha>0. Uniform old_k is a deliberately restricted witness assumption.
	const double divisors[4] = {4,12,12,36};
	for (unsigned j=0;j<4;++j) {
		const double a = c.area/divisors[j];
		const double k = r.surface_k*a;
		if (!pos(k)) return Status::material;
		const double compliance = 1.0/r.old_k+r.alpha/k;
		if (!pos(compliance)) return Status::material;
		c.stiffness[j] = 1.0/compliance;
		c.damping[j] = c.mass*r.bulk_drag+r.surface_drag*a;
		if (!pos(c.stiffness[j]) || !nonneg(c.damping[j])) return Status::material;
	}
	out = c;
	return Status::ok;
}

inline Status feasible(const Recipe &r, const Step &step, const State &s) {
	if (step.wall_count > step.walls.size()) return Status::constraint;
	for (unsigned k=0;k<step.wall_count;++k) {
		const Halfspace &w=step.walls[k];
		if (!finite(w.n) || !finite(w.offset) || !pos(dot(w.n,w.n))) return Status::constraint;
	}
	for (unsigned i=0;i<4;++i) {
		if (!finite(s.q[i]) || !finite(s.v[i]) || s.q[i][2]!=0 || s.v[i][2]!=0) return Status::state;
		const V3 absolute{r.nodes[i].rest[0]+s.q[i][0], r.nodes[i].rest[1]+s.q[i][1],0};
		if (!finite(absolute) || std::hypot(s.q[i][0],s.q[i][1])>r.travel ||
			absolute[0]<r.holder_min[0] || absolute[0]>r.holder_max[0] ||
			absolute[1]<r.holder_min[1] || absolute[1]>r.holder_max[1]) return Status::constraint;
		for (unsigned k=0;k<step.wall_count;++k) {
			const double d=dot(step.walls[k].n,absolute);
			if (!finite(d) || d<step.walls[k].offset) return Status::constraint;
		}
	}
	return Status::ok;
}

// Direct implicit Euler for one Q1 face: the tangent mass, damping and
// stiffness share four orthonormal modes. Every node's normal displacement
// and velocity are constrained exactly, including tensile normal reaction.
// Failure leaves output untouched; no hidden clamp, no switching dispatch
// on an already modified topology. This endpoint proof does not solve an
// active boundary or continuous collision; it refuses outside joint constraints.
inline Status advance(const Recipe &r, const Step &step, const State &s, State &out) {
	Certificate c;
	Status status=certify(r,c);
	if (status!=Status::ok) return status;
	if (!pos(step.dt)) return Status::state;
	for (const V3 &f:step.force) if (!finite(f)) return Status::state;
	status=feasible(r,step,s);
	if (status!=Status::ok) return status;
	State next{};
	for (unsigned axis=0;axis<2;++axis) {
		for (unsigned j=0;j<4;++j) {
			double x=0,v=0,f=0;
			for (unsigned i=0;i<4;++i) {
				const double t=sign(j,i);
				x+=t*s.q[i][axis];v+=t*s.v[i][axis];f+=t*step.force[i][axis];
			}
			const double dt=step.dt,k=c.stiffness[j],d=c.damping[j];
			const double denom=c.mass+dt*d+dt*dt*k;
			if (!pos(denom)) return Status::state;
			// v_new=(M v_old + dt(f-K x_old))/(M+dt C+dt² K).
			const double vn=(c.mass*v+dt*(f-k*x))/denom;
			const double xn=x+dt*vn;
			if (!finite(vn)||!finite(xn)) return Status::state;
			for (unsigned i=0;i<4;++i) {
				next.q[i][axis]+=sign(j,i)*xn;
				next.v[i][axis]+=sign(j,i)*vn;
			}
		}
	}
	status=feasible(r,step,next);
	if (status!=Status::ok) return status;
	out=next;
	return Status::ok;
}
} // namespace mathdot_stage2b
#endif // MATHDOT_FLESH_STAGE2B_SLAB_CORE_H
