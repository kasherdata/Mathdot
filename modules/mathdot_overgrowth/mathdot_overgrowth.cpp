// SPDX-License-Identifier: MIT
#include "mathdot_overgrowth.h"

#include "overgrowth_core.h"

#include "core/object/class_db.h"
#include "core/variant/dictionary.h"
#include "scene/resources/mesh.h"

#include <array>
#include <map>

using namespace mathdot_overgrowth;

static Vec to_v(const Vector3 &p_v) {
	return { p_v.x, p_v.y, p_v.z };
}

static Vector3 from_v(const Vec &p_v) {
	return Vector3(p_v.x, p_v.y, p_v.z);
}

void MathdotOvergrowth::_bind_methods() {
	ClassDB::bind_method(D_METHOD("generate", "triangles", "start", "normal", "settings"), &MathdotOvergrowth::generate);
}

static void add_stem(const Stem &p_stem, PackedVector3Array &r_points, PackedVector3Array &r_normals, PackedVector2Array &r_uvs, PackedColorArray &r_colors, PackedInt32Array &r_indices) {
	const int base = r_points.size();
	const int sides = p_stem.sides;
	const int rings = p_stem.p.size();
	Vector3 side;
	double along = 0;
	for (int i = 0; i < rings; i++) {
		const Vector3 at = from_v(p_stem.p[i]);
		const Vector3 tangent = from_v((p_stem.p[MIN(i + 1, rings - 1)] - p_stem.p[MAX(0, i - 1)]).unit());
		side -= tangent * side.dot(tangent);
		if (side.length_squared() < 1e-6) {
			side = tangent.cross(Math::abs(tangent.y) < 0.8 ? Vector3(0, 1, 0) : Vector3(1, 0, 0));
		}
		side.normalize();
		const Vector3 other = tangent.cross(side);
		if (i > 0) {
			along += (p_stem.p[i] - p_stem.p[i - 1]).len();
		}
		const double youth = CLAMP(1.0 - p_stem.r[i] / 0.004, 0.0, 1.0);
		// One more point than sides, so that the texture closes.
		for (int k = 0; k <= sides; k++) {
			const double a = Math::TAU * k / sides;
			const Vector3 out = side * real_t(std::cos(a)) + other * real_t(std::sin(a));
			r_points.push_back(at + out * real_t(p_stem.r[i]));
			r_normals.push_back(out);
			r_uvs.push_back(Vector2(real_t(k) / sides, along));
			r_colors.push_back(Color(youth, 0, 0));
		}
		if (i > 0) {
			const int a = base + (i - 1) * (sides + 1);
			const int b = base + i * (sides + 1);
			for (int k = 0; k < sides; k++) {
				for (const int index : { a + k, b + k, a + k + 1, a + k + 1, b + k, b + k + 1 }) {
					r_indices.push_back(index);
				}
			}
		}
	}
	const int last = base + (rings - 1) * (sides + 1);
	for (int k = 1; k < sides - 1; k++) {
		for (const int index : { base, base + k, base + k + 1, last, last + k + 1, last + k }) {
			r_indices.push_back(index);
		}
	}
}

Dictionary MathdotOvergrowth::generate(const PackedVector3Array &p_triangles, const Vector3 &p_start, const Vector3 &p_normal, const Dictionary &p_settings) const {
	Dictionary ret;
	ret["ok"] = false;
	if (p_triangles.size() < 3 || p_triangles.size() % 3 || !p_start.is_finite()) {
		ret["error"] = "There are no triangles here.";
		return ret;
	}
	Settings s;
	s.length = p_settings.get("length", s.length);
	s.step = p_settings.get("step", s.step);
	s.radius = p_settings.get("radius", s.radius);
	s.upward = p_settings.get("upward", s.upward);
	s.branching = p_settings.get("branching", s.branching);
	s.density = p_settings.get("density", s.density);
	s.age = p_settings.get("age", s.age);
	s.leaf_size = p_settings.get("leaf_size", s.leaf_size);
	s.hanging = p_settings.get("hanging", s.hanging);
	s.light = to_v(p_settings.get("light", from_v(s.light)));
	s.seed = uint32_t(int64_t(p_settings.get("seed", int64_t(s.seed))));
	s.budget = p_settings.get("budget", s.budget);
	s.roots = p_settings.get("roots", s.roots);

	// Only what the plant can reach, and around the start, so that the
	// numbers stay small far away from the middle of the world.
	std::vector<Tri> input;
	const double within = s.length + 1;
	const Vector3 *points = p_triangles.ptr();
	for (int i = 0; i < p_triangles.size(); i += 3) {
		const Tri t = tri(to_v(points[i] - p_start), to_v(points[i + 1] - p_start), to_v(points[i + 2] - p_start));
		if (!t.a.finite() || !t.b.finite() || !t.c.finite()) {
			continue;
		}
		if (closest({}, t).len() < within) {
			input.push_back(t);
		}
	}
	const Result result = grow(BVH(std::move(input)), {}, to_v(p_normal), s);
	ret["error"] = String(result.error);
	if (result.error[0]) {
		return ret;
	}

	PackedVector3Array vertices, normals;
	PackedVector2Array uvs;
	PackedColorArray colors;
	PackedInt32Array indices;
	Array paths;
	for (const Stem &stem : result.stems) {
		add_stem(stem, vertices, normals, uvs, colors, indices);
		PackedVector3Array path;
		PackedFloat32Array thickness;
		for (size_t i = 0; i < stem.p.size(); i++) {
			path.push_back(from_v(stem.p[i]));
			thickness.push_back(stem.r[i]);
		}
		Dictionary d;
		d["points"] = path;
		d["radii"] = thickness;
		paths.push_back(d);
	}
	Array arrays;
	arrays.resize(Mesh::ARRAY_MAX);
	arrays[Mesh::ARRAY_VERTEX] = vertices;
	arrays[Mesh::ARRAY_NORMAL] = normals;
	arrays[Mesh::ARRAY_TEX_UV] = uvs;
	arrays[Mesh::ARRAY_COLOR] = colors;
	arrays[Mesh::ARRAY_INDEX] = indices;

	// Leaves in groups of about two metres, so that each group can be left
	// out of the picture or drawn simpler by itself.
	std::map<std::array<int, 3>, PackedFloat32Array> groups;
	for (const Leaf &leaf : result.leaves) {
		PackedFloat32Array &buffer = groups[{ int(std::floor(leaf.place.x / 2)), int(std::floor(leaf.place.y / 2)), int(std::floor(leaf.place.z / 2)) }];
		for (const double v : { leaf.x.x, leaf.y.x, leaf.z.x, leaf.place.x, leaf.x.y, leaf.y.y, leaf.z.y, leaf.place.y, leaf.x.z, leaf.y.z, leaf.z.z, leaf.place.z, leaf.shade, leaf.youth, leaf.chance, std::fmod(leaf.chance * 977, 1.0) }) {
			buffer.push_back(v);
		}
	}
	Array leaves;
	for (const auto &group : groups) {
		leaves.push_back(group.second);
	}

	ret["ok"] = true;
	ret["stem_arrays"] = arrays;
	ret["leaf_groups"] = leaves;
	ret["leaf_count"] = int(result.leaves.size());
	ret["paths"] = paths;
	ret["triangles"] = result.triangles;
	ret["reach"] = result.reach;
	ret["total_length"] = result.total_length;
	ret["thinned"] = result.thinned;
	return ret;
}
