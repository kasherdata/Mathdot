#pragma once

// Isolated double-precision authoring kernel. No Godot state, I/O, or output mutation
// before validation. Units are metres; indexed triangle winding is Godot clockwise.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <map>
#include <tuple>
#include <vector>

namespace mathdot_outfit {

struct V3 {
	double x = 0, y = 0, z = 0;
	V3 operator+(V3 b) const { return {x + b.x, y + b.y, z + b.z}; }
	V3 operator-(V3 b) const { return {x - b.x, y - b.y, z - b.z}; }
	V3 operator*(double s) const { return {x * s, y * s, z * s}; }
	double dot(V3 b) const { return x * b.x + y * b.y + z * b.z; }
	V3 cross(V3 b) const { return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x}; }
	double norm() const { return std::sqrt(dot(*this)); }
	bool finite() const { return std::isfinite(x) && std::isfinite(y) && std::isfinite(z); }
};
struct V2 { double x = 0, y = 0; bool finite() const { return std::isfinite(x) && std::isfinite(y); } };
inline bool bounded(V3 v) { return v.finite() && std::max({ std::abs(v.x), std::abs(v.y), std::abs(v.z) }) <= 1000.0; }
inline V3 unit(V3 v) { return v * (1.0 / v.norm()); }
struct Frame {
	V3 x, y, z;
	V3 local(V3 p) const { return { x.dot(p), y.dot(p), z.dot(p) }; }
	V3 world(V3 p) const { return x * p.x + y * p.y + z * p.z; }
};
using Tri = std::array<int, 3>;
using Weights = std::vector<std::pair<int, double>>;
struct Anchor { int face = -1; V3 bary; double offset = 0; int region = -1; };
struct Correspondence { Anchor anchor; int rigid_group = -1; };
struct RigidGroup { Anchor anchor; int body_bind = -1; };
struct Body {
	std::vector<V3> positions;
	std::vector<Tri> faces;
	std::vector<int> regions;
	std::vector<Weights> weights; // Target only. Indices belong to target body's input bind namespace.
};
struct Surface {
	std::vector<V3> positions;
	std::vector<V3> source_normals; // Optional; equality across duplicate positions indicates soft seam.
	std::vector<V2> uv;
	std::vector<Tri> faces;
	std::vector<Correspondence> correspondence;
};
struct Options {
	int max_influences = 4;
	int destination_bind_count = 0;
	std::vector<int> target_bind_map;
	double max_dropped_mass = .02;
	double source_match_tolerance = .0001;
	double max_rigid_radius = .5;
	// Private Stage2B target-only proposal. Source anchor remains unchanged.
	double target_offset_addition = 0;
};
struct FittedSurface {
	std::vector<V3> positions, normals;
	std::vector<std::array<double, 4>> tangents;
	std::vector<Weights> weights;
};
struct Result {
	bool ok = false;
	const char *reason = "not run";
	std::vector<FittedSurface> surfaces;
	double max_dropped_mass = 0;
	int rigid_vertices = 0;
};
constexpr size_t MAX_VERTICES = 250000;
constexpr size_t MAX_FACES = 500000;
constexpr size_t MAX_SURFACES = 128;
constexpr double SEAM_TOLERANCE = 1e-5;

inline Result failure(const char *reason) { Result r; r.reason = reason; return r; }
inline bool valid_face(Tri f, size_t n) {
	return f[0] >= 0 && f[1] >= 0 && f[2] >= 0 && size_t(f[0]) < n && size_t(f[1]) < n && size_t(f[2]) < n && f[0] != f[1] && f[1] != f[2] && f[0] != f[2];
}
inline bool make_frame(const std::vector<V3> &v, Tri t, Frame &f) {
	if (!valid_face(t, v.size())) { return false; }
	V3 u = v[t[1]] - v[t[0]], w = v[t[2]] - v[t[0]];
	V3 n = w.cross(u); // Godot's front faces use clockwise winding.
	double length = u.norm(), area2 = n.norm();
	if (!std::isfinite(area2) || area2 < 1e-12 || length < 1e-6 || area2 < std::max(u.dot(u), w.dot(w)) * 1e-6) { return false; }
	f.x = u * (1.0 / length); f.z = n * (1.0 / area2); f.y = f.z.cross(f.x);
	return f.x.finite() && f.y.finite() && f.z.finite();
}
inline bool valid_options(const Options &o) {
	if ((o.max_influences != 4 && o.max_influences != 8) || o.destination_bind_count < 1 || o.destination_bind_count > 65536 || o.target_bind_map.empty() || o.target_bind_map.size() > 65536 || !std::isfinite(o.max_dropped_mass) || o.max_dropped_mass < 0 || o.max_dropped_mass > .1 || !std::isfinite(o.source_match_tolerance) || o.source_match_tolerance < 1e-7 || o.source_match_tolerance > .001 || !std::isfinite(o.max_rigid_radius) || o.max_rigid_radius <= 0 || o.max_rigid_radius > 2 || !std::isfinite(o.target_offset_addition) || o.target_offset_addition < 0 || o.target_offset_addition > .1) { return false; }
	std::vector<bool> seen(o.destination_bind_count, false);
	for (int i : o.target_bind_map) {
		if (i < 0 || i >= o.destination_bind_count || seen[i]) { return false; }
		seen[i] = true;
	}
	return true;
}
inline bool valid_anchor(const Anchor &a, const Body &s, const Body &t, Frame &fs, Frame &ft, V3 &b) {
	if (a.face < 0 || size_t(a.face) >= s.faces.size() || a.region < 0 || a.region != s.regions[a.face] || a.region != t.regions[a.face] || !a.bary.finite() || std::min({ a.bary.x, a.bary.y, a.bary.z }) < 0 || std::max({ a.bary.x, a.bary.y, a.bary.z }) > 1.0 || !std::isfinite(a.offset) || a.offset < 0 || a.offset > .75) { return false; }
	double sum = a.bary.x + a.bary.y + a.bary.z;
	if (std::abs(sum - 1) > 1e-6 || !make_frame(s.positions, s.faces[a.face], fs) || !make_frame(t.positions, t.faces[a.face], ft) || fs.z.dot(ft.z) <= 0) { return false; }
	b = a.bary * (1.0 / sum);
	return true;
}
inline V3 anchor_position(const Body &s, const Anchor &a, Frame f, V3 b) {
	Tri t = s.faces[a.face];
	return s.positions[t[0]] * b.x + s.positions[t[1]] * b.y + s.positions[t[2]] * b.z + f.z * a.offset;
}
inline bool same_anchor(const Anchor &a, const Anchor &b) {
	return a.face == b.face && a.region == b.region && a.offset == b.offset && a.bary.x == b.bary.x && a.bary.y == b.bary.y && a.bary.z == b.bary.z;
}
inline bool same_weights(const Weights &a, const Weights &b) {
	if (a.size() != b.size()) { return false; }
	for (size_t i = 0; i < a.size(); ++i) {
		if (a[i].first != b[i].first || std::abs(a[i].second - b[i].second) > 1e-6) { return false; }
	}
	return true;
}
inline bool normalized_target_weights(const Body &t, const Options &o, std::vector<Weights> &out) {
	if (t.weights.size() != t.positions.size()) { return false; }
	out.resize(t.weights.size());
	for (size_t i = 0; i < t.weights.size(); i++) {
		const Weights &row = t.weights[i];
		if (row.size() != 4 && row.size() != 8) { return false; }
		double sum = 0;
		std::map<int, double> aggregate;
		for (auto p : row) {
			if (p.first < 0 || size_t(p.first) >= o.target_bind_map.size() || !std::isfinite(p.second) || p.second < 0 || p.second > 1) { return false; }
			if (p.second > 0) { aggregate[o.target_bind_map[p.first]] += p.second; sum += p.second; }
		}
		// Skin weights in native ArrayMesh may be UNORM16 decoded; tolerate quantization only.
		if (!std::isfinite(sum) || std::abs(sum - 1) > .0005) { return false; }
		for (auto p : aggregate) { out[i].emplace_back(p.first, p.second / sum); }
	}
	return true;
}
inline bool interpolate_weights(Tri face, V3 b, const std::vector<Weights> &tw, const Options &o, Weights &out, double &dropped) {
	std::map<int,double> aggregate;
	const std::array<double, 3> bs = {b.x, b.y, b.z};
	for (int k = 0; k < 3; k++) {
		if (bs[k] == 0) { continue; }
		for (auto p : tw[face[k]]) { aggregate[p.first] += bs[k] * p.second; }
	}
	out.clear();
	for (auto p : aggregate) { if (p.second > 0) { out.push_back(p); } }
	std::sort(out.begin(), out.end(), [](auto a, auto c) { return a.second == c.second ? a.first < c.first : a.second > c.second; });
	dropped = 0;
	for (size_t i = o.max_influences; i < out.size(); i++) { dropped += out[i].second; }
	if (dropped > o.max_dropped_mass + 1e-12 || out.empty()) { return false; }
	if (out.size() > size_t(o.max_influences)) { out.resize(o.max_influences); }
	double kept = 0;
	for (const auto &p : out) { kept += p.second; }
	if (!(kept > 0)) { return false; }
	for (auto &p : out) { p.second /= kept; }
	// Store by deterministic descending weight and then bind index. Padding happens in the adapter.
	return true;
}
inline auto position_key(V3 p) { return std::make_tuple(p.x, p.y, p.z); }
inline auto smooth_key(V3 p, V3 n) { return std::make_tuple(p.x, p.y, p.z, n.x, n.y, n.z); }

inline Result fit(const Body &s, const Body &t, const std::vector<Surface> &garment, const std::vector<RigidGroup> &groups, const Options &o) {
	if (!valid_options(o) || s.positions.empty() || s.positions.size() > MAX_VERTICES || s.positions.size() != t.positions.size() || s.faces.empty() || s.faces.size() > MAX_FACES || s.faces != t.faces || s.regions.size() != s.faces.size() || s.regions != t.regions || garment.empty() || garment.size() > MAX_SURFACES || groups.size() > MAX_VERTICES) { return failure("unsupported topology, metadata, or bounds"); }
	for (size_t i = 0; i < s.positions.size(); i++) { if (!bounded(s.positions[i]) || !bounded(t.positions[i])) { return failure("nonfinite/bounded body position"); } }
	for (size_t i = 0; i < s.faces.size(); i++) { if (!valid_face(s.faces[i], s.positions.size()) || s.regions[i] < 0) { return failure("invalid body index or region"); } }
	std::vector<Weights> target_weights;
	if (!normalized_target_weights(t, o, target_weights)) { return failure("invalid target weights or bind namespace"); }
	struct GroupFrame { Frame source, target; V3 source_anchor, target_anchor; int bone; };
	std::vector<GroupFrame> gf;
	gf.reserve(groups.size());
	for (const auto &g : groups) {
		GroupFrame f; V3 b;
		if (g.body_bind < 0 || size_t(g.body_bind) >= o.target_bind_map.size() || !valid_anchor(g.anchor, s, t, f.source, f.target, b)) { return failure("invalid rigid anchor or bind"); }
		f.source_anchor = anchor_position(s, g.anchor, f.source, b);
		f.target_anchor = anchor_position(t, g.anchor, f.target, b);
		if (o.target_offset_addition > 0) {
			if (g.anchor.offset + o.target_offset_addition > .75) { return failure("rigid target offset exceeds bound"); }
			f.target_anchor = f.target_anchor + f.target.z * o.target_offset_addition;
		}
		f.bone = o.target_bind_map[g.body_bind];
		gf.push_back(f);
	}
	Result out;
	out.surfaces.resize(garment.size());
	std::vector<bool> used_groups(groups.size(), false);
	using VertexRef = std::pair<size_t, size_t>;
	std::map<std::tuple<double,double,double>, VertexRef> seam;
	std::map<std::tuple<double,double,double,double,double,double>, V3> smooth;
	size_t total_v = 0, total_f = 0;
	for (size_t si = 0; si < garment.size(); ++si) {
		const Surface &g = garment[si]; FittedSurface &d = out.surfaces[si];
		if (g.positions.empty() || g.positions.size() > MAX_VERTICES - total_v || g.faces.empty() || g.faces.size() > MAX_FACES - total_f || g.correspondence.size() != g.positions.size() || (!g.uv.empty() && g.uv.size() != g.positions.size()) || (!g.source_normals.empty() && g.source_normals.size() != g.positions.size())) { return failure("invalid garment arrays or bounds"); }
		total_v += g.positions.size(); total_f += g.faces.size();
		d.positions.resize(g.positions.size()); d.weights.resize(g.positions.size()); d.normals.resize(g.positions.size());
		for (size_t vi = 0; vi < g.positions.size(); ++vi) {
			if (!bounded(g.positions[vi]) || (!g.uv.empty() && !g.uv[vi].finite()) || (!g.source_normals.empty() && (!g.source_normals[vi].finite() || std::abs(g.source_normals[vi].norm()-1.0)>.005))) { return failure("invalid garment vertex attributes"); }
			const Correspondence &c = g.correspondence[vi];
			if (c.rigid_group < -1 || (c.rigid_group >= 0 && size_t(c.rigid_group) >= gf.size())) { return failure("invalid rigid group index"); }
			if (c.rigid_group >= 0) {
				const auto &f = gf[c.rigid_group];
				V3 delta = g.positions[vi] - f.source_anchor;
				if (!same_anchor(c.anchor, groups[c.rigid_group].anchor) || delta.norm() > o.max_rigid_radius) { return failure("rigid member does not match explicit group anchor/radius"); }
				d.positions[vi] = f.target_anchor + f.target.world(f.source.local(delta));
				d.weights[vi] = {{f.bone, 1.0}};
				used_groups[c.rigid_group] = true; ++out.rigid_vertices;
			} else {
				Frame fs, ft; V3 b;
				if (!valid_anchor(c.anchor, s, t, fs, ft, b)) { return failure("invalid/inverted/collapsed flexible anchor or region"); }
				if ((g.positions[vi] - anchor_position(s,c.anchor,fs,b)).norm() > o.source_match_tolerance) { return failure("source garment lies outside authored anchor tolerance"); }
				d.positions[vi] = anchor_position(t,c.anchor,ft,b);
				if (o.target_offset_addition > 0) {
					if (c.anchor.offset + o.target_offset_addition > .75) { return failure("flexible target offset exceeds bound"); }
					d.positions[vi] = d.positions[vi] + ft.z * o.target_offset_addition;
				}
				double lost = 0;
				if (!interpolate_weights(t.faces[c.anchor.face], b, target_weights, o, d.weights[vi], lost)) { return failure("target skin influence truncation exceeds budget"); }
				out.max_dropped_mass = std::max(out.max_dropped_mass,lost);
			}
			if (!bounded(d.positions[vi])) { return failure("fitted position outside finite bounds"); }
			auto key = position_key(g.positions[vi]);
			auto ins = seam.emplace(key, VertexRef(si,vi));
			if (!ins.second) {
				const VertexRef &first = ins.first->second;
				const FittedSurface &p = out.surfaces[first.first];
				if ((p.positions[first.second] - d.positions[vi]).norm() > SEAM_TOLERANCE || !same_weights(p.weights[first.second],d.weights[vi])) { return failure("coincident authored seam would split or animate differently"); }
				// Snap duplicate output positions and weights exactly. Hard normal/UV splits are untouched.
				d.positions[vi] = p.positions[first.second]; d.weights[vi] = p.weights[first.second];
			}
		}
		for (Tri f : g.faces) {
			Frame fs, ft;
			if (!make_frame(g.positions, f, fs) || !make_frame(d.positions, f, ft)) { return failure("collapsed source/fitted garment triangle"); }
			// A rigid face can rotate freely under its proper frame, but all other rest-fit faces
			// must stay in the source normal's open hemisphere for this conservative first stage.
			int group = g.correspondence[f[0]].rigid_group;
			bool all_rigid = group >= 0 && g.correspondence[f[1]].rigid_group == group && g.correspondence[f[2]].rigid_group == group;
			if (!all_rigid && (g.correspondence[f[0]].rigid_group >= 0 || g.correspondence[f[1]].rigid_group >= 0 || g.correspondence[f[2]].rigid_group >= 0)) { return failure("mixed rigid or rigid/flexible triangle requires explicit authored separation"); }
			if (!all_rigid && fs.z.dot(ft.z) <= 0) { return failure("inverted fitted garment face"); }
			V3 area = (d.positions[f[2]]-d.positions[f[0]]).cross(d.positions[f[1]]-d.positions[f[0]]);
			for (int k : f) { d.normals[k] = d.normals[k] + area; }
		}
		// Keep authored smooth duplicated UV seams continuous, without welding vertices/UVs.
		if (!g.source_normals.empty()) {
			for (size_t vi=0; vi<g.positions.size(); vi++) {
				auto key = smooth_key(g.positions[vi],g.source_normals[vi]);
				smooth[key] = smooth[key] + d.normals[vi];
			}
		}
	}
	for (bool used : used_groups) { if (!used) { return failure("unused rigid group"); } }
	for (size_t si=0; si<garment.size(); si++) {
		const Surface &g=garment[si]; FittedSurface &d=out.surfaces[si];
		for (size_t vi=0; vi<g.positions.size(); vi++) {
			if (!g.source_normals.empty()) { d.normals[vi]=smooth[smooth_key(g.positions[vi],g.source_normals[vi])]; }
			if (!(d.normals[vi].norm()>1e-12)) { return failure("unreferenced/cancelling garment normal"); }
			d.normals[vi]=unit(d.normals[vi]);
		}
		if (g.uv.empty()) { continue; }
		std::vector<V3> tan(g.positions.size()), bitan(g.positions.size());
		std::vector<int> signs(g.positions.size(),0);
		for (Tri f:g.faces) {
			V3 e1=d.positions[f[1]]-d.positions[f[0]], e2=d.positions[f[2]]-d.positions[f[0]];
			V2 a=g.uv[f[0]], b=g.uv[f[1]], c=g.uv[f[2]];
			double du1=b.x-a.x,dv1=b.y-a.y,du2=c.x-a.x,dv2=c.y-a.y,det=du1*dv2-du2*dv1;
			if (!std::isfinite(det) || std::abs(det)<1e-12) { return failure("degenerate garment UV tangent chart"); }
			V3 tu=(e1*dv2-e2*dv1)*(1.0/det), tv=(e2*du1-e1*du2)*(1.0/det);
			double area=e2.cross(e1).norm();
			for (int k:f) {
				int sign=d.normals[k].cross(tu).dot(tv)<0 ? -1 : 1;
				if (signs[k]!=0 && signs[k]!=sign) { return failure("mirrored tangent chart must have authored split vertices"); }
				signs[k]=sign; tan[k]=tan[k]+tu*area; bitan[k]=bitan[k]+tv*area;
			}
		}
		d.tangents.resize(g.positions.size());
		for (size_t vi=0;vi<g.positions.size();vi++) {
			V3 n=d.normals[vi], v=tan[vi]-n*n.dot(tan[vi]);
			if (!v.finite() || v.norm()<1e-12 || !bitan[vi].finite() || std::abs(n.cross(v).dot(bitan[vi]))<1e-18) { return failure("degenerate fitted tangents"); }
			v=unit(v); double sign=n.cross(v).dot(bitan[vi])>=0 ? 1.0 : -1.0;
			d.tangents[vi]={v.x,v.y,v.z,sign};
		}
	}
	out.ok=true; out.reason=""; return out;
}
} // namespace mathdot_outfit
