#include "mathdot_outfit_fitting.h"
#include "mathdot_outfit_rest_qa.h"
#include "core/math/transform_3d.h"
#include <algorithm>
#include <cmath>
#include <vector>

namespace mathdot_outfit_layer_detail {

constexpr size_t MAX_VERTICES = 250000;
constexpr size_t MAX_FACES = 200000;
constexpr int MAX_LAYERS = 8;
constexpr int MAX_POSES = 10;

bool int32_value(const Variant &v, int &out) {
	if (v.get_type() != Variant::INT) { return false; }
	const int64_t n = v;
	if (n < INT32_MIN || n > INT32_MAX) { return false; }
	out = int(n);
	return true;
}
bool real_value(const Variant &v, double &out) {
	if (v.get_type() != Variant::FLOAT && v.get_type() != Variant::INT) { return false; }
	out = double(v);
	return std::isfinite(out);
}
bool bounded_vec(const Vector3 &v) {
	return std::isfinite(double(v.x)) && std::isfinite(double(v.y)) && std::isfinite(double(v.z)) &&
			std::max({std::abs(double(v.x)), std::abs(double(v.y)), std::abs(double(v.z))}) <= 1000.0;
}
bool arrays_equal(const PackedInt32Array &a, const PackedInt32Array &b) {
	if (a.size() != b.size()) { return false; }
	for (int i = 0; i < a.size(); ++i) { if (a[i] != b[i]) { return false; } }
	return true;
}
bool mesh_counts(const Ref<ArrayMesh> &m, size_t &nv, size_t &nf, int max_surfaces = 128) {
	if (m.is_null() || m->get_surface_count() < 1 || m->get_surface_count() > max_surfaces || m->get_blend_shape_count() != 0) { return false; }
	for (int s = 0; s < m->get_surface_count(); ++s) {
		const int v = m->surface_get_array_len(s), i = m->surface_get_array_index_len(s);
		if (v < 3 || i < 3 || i % 3 || size_t(v) > MAX_VERTICES - nv || size_t(i / 3) > MAX_FACES - nf ||
				m->surface_get_primitive_type(s) != Mesh::PRIMITIVE_TRIANGLES ||
				(m->surface_get_format(s) & Mesh::ARRAY_FLAG_USE_2D_VERTICES) || !m->surface_get_lods(s).is_empty()) { return false; }
		nv += size_t(v); nf += size_t(i / 3);
	}
	return true;
}

struct LayerRecipe {
	Ref<ArrayMesh> garment;
	Dictionary fit;
	Variant canonical_ids;
	Array charts;
};

// A Stage1 per-vertex anchor becomes a face chart only when ALL three corners
// are flexible and share the same explicitly authored body face and region.
bool make_charts(const LayerRecipe &g, Array &charts) {
	if (g.fit.get("surface_maps", Variant()).get_type() != Variant::ARRAY ||
			g.fit.get("rigid_groups", Variant()).get_type() != Variant::ARRAY) { return false; }
	const Array maps = g.fit["surface_maps"];
	const Array rigid = g.fit["rigid_groups"];
	if (maps.size() != g.garment->get_surface_count() || !rigid.is_empty()) { return false; }
	for (int s = 0; s < maps.size(); ++s) {
		if (maps[s].get_type() != Variant::DICTIONARY) { return false; }
		const Dictionary m = maps[s];
		if (m.get("face", Variant()).get_type() != Variant::PACKED_INT32_ARRAY ||
				m.get("region", Variant()).get_type() != Variant::PACKED_INT32_ARRAY ||
				m.get("rigid_group", Variant()).get_type() != Variant::PACKED_INT32_ARRAY ||
				m.get("bary", Variant()).get_type() != Variant::PACKED_VECTOR3_ARRAY ||
				m.get("offset", Variant()).get_type() != Variant::PACKED_FLOAT32_ARRAY) { return false; }
		const PackedInt32Array faces = m["face"], regions = m["region"], groups = m["rigid_group"];
		const PackedVector3Array bary = m["bary"];
		const PackedFloat32Array offset = m["offset"];
		const int n = g.garment->surface_get_array_len(s);
		if (faces.size() != n || regions.size() != n || groups.size() != n || bary.size() != n || offset.size() != n) { return false; }
		const Array a = g.garment->surface_get_arrays(s);
		if (a.size() != Mesh::ARRAY_MAX || a[Mesh::ARRAY_INDEX].get_type() != Variant::PACKED_INT32_ARRAY) { return false; }
		const PackedInt32Array indices = a[Mesh::ARRAY_INDEX];
		if (indices.size() != g.garment->surface_get_array_index_len(s) || indices.size() % 3) { return false; }
		for (int i = 0; i < indices.size(); i += 3) {
			const int x = indices[i], y = indices[i + 1], z = indices[i + 2];
			if (x < 0 || x >= n || y < 0 || y >= n || z < 0 || z >= n ||
					groups[x] != -1 || groups[y] != -1 || groups[z] != -1 ||
					faces[x] != faces[y] || faces[x] != faces[z] ||
					regions[x] != regions[y] || regions[x] != regions[z]) { return false; }
			Dictionary chart;
			chart["body_face"] = faces[x]; chart["region"] = regions[x];
			PackedVector3Array b; b.resize(3); b.set(0, bary[x]); b.set(1, bary[y]); b.set(2, bary[z]);
			PackedFloat32Array h; h.resize(3); h.set(0, offset[x]); h.set(1, offset[y]); h.set(2, offset[z]);
			chart["bary"] = b; chart["offset"] = h;
			charts.push_back(chart);
		}
	}
	return !charts.is_empty();
}
bool same_charts(const Array &a, const Array &b) {
	if (a.size() != b.size()) { return false; }
	for (int i = 0; i < a.size(); ++i) {
		const Dictionary x = a[i], y = b[i];
		if (x["body_face"] != y["body_face"] || x["region"] != y["region"]) { return false; }
		const PackedVector3Array bx = x["bary"], by = y["bary"];
		for (int k = 0; k < 3; ++k) { if (bx[k] != by[k]) { return false; } }
	}
	return true;
}
Array shifted_charts(const Array &a, double offset) {
	Array out;
	for (int i = 0; i < a.size(); ++i) {
		Dictionary d = Dictionary(a[i]).duplicate();
		PackedFloat32Array h = d["offset"];
		for (int k = 0; k < 3; ++k) { h.set(k, float(double(h[k]) + offset)); }
		d["offset"] = h;
		out.push_back(d);
	}
	return out;
}
Dictionary layer_record(const Ref<ArrayMesh> &mesh, const Variant &ids, const Array &charts = Array()) {
	Dictionary d; d["mesh"] = mesh;
	if (ids.get_type() != Variant::NIL) { d["canonical_ids"] = ids; }
	if (!charts.is_empty()) { d["charts"] = charts; }
	return d;
}

bool rigid_transform(const Transform3D &t) {
	const Vector3 a = t.basis.get_column(0), b = t.basis.get_column(1), c = t.basis.get_column(2);
	const double eps = 1e-5;
	return bounded_vec(a) && bounded_vec(b) && bounded_vec(c) && bounded_vec(t.origin) &&
			std::abs(double(a.dot(a)) - 1) <= eps && std::abs(double(b.dot(b)) - 1) <= eps &&
			std::abs(double(c.dot(c)) - 1) <= eps && std::abs(double(a.dot(b))) <= eps &&
			std::abs(double(a.dot(c))) <= eps && std::abs(double(b.dot(c))) <= eps &&
			std::abs(double(t.basis.determinant()) - 1) <= eps;
}
using Pose = std::vector<Transform3D>;
bool read_poses(const Variant &v, int binds, std::vector<Pose> &out) {
	if (v.get_type() != Variant::ARRAY) { return false; }
	const Array poses = v;
	if (poses.size() > MAX_POSES) { return false; }
	for (int p = 0; p < poses.size(); ++p) {
		if (poses[p].get_type() != Variant::ARRAY) { return false; }
		const Array matrices = poses[p];
		if (matrices.size() != binds) { return false; }
		Pose pose;
		pose.reserve(binds);
		for (int i = 0; i < matrices.size(); ++i) {
			if (matrices[i].get_type() != Variant::TRANSFORM3D) { return false; }
			const Transform3D t = matrices[i];
			if (!rigid_transform(t)) { return false; }
			pose.push_back(t);
		}
		out.push_back(std::move(pose));
	}
	return true;
}

// Construct a new position/index-only ArrayMesh; decoded native weights are
// used as stored (including UNORM16 quantization). No rescaling or normalizing
// the represented data. A sampled CPU LBS diagnostic, not GPU readback.
Ref<ArrayMesh> bake_pose(const Ref<ArrayMesh> &mesh, const Pose &pose, const PackedInt32Array *body_bind_map) {
	Ref<ArrayMesh> out;
	out.instantiate();
	for (int s = 0; s < mesh->get_surface_count(); ++s) {
		const Array a = mesh->surface_get_arrays(s);
		if (a.size() != Mesh::ARRAY_MAX || a[Mesh::ARRAY_VERTEX].get_type() != Variant::PACKED_VECTOR3_ARRAY ||
				a[Mesh::ARRAY_BONES].get_type() != Variant::PACKED_INT32_ARRAY ||
				a[Mesh::ARRAY_WEIGHTS].get_type() != Variant::PACKED_FLOAT32_ARRAY ||
				a[Mesh::ARRAY_INDEX].get_type() != Variant::PACKED_INT32_ARRAY) { return Ref<ArrayMesh>(); }
		const PackedVector3Array pos = a[Mesh::ARRAY_VERTEX];
		const PackedInt32Array bones = a[Mesh::ARRAY_BONES];
		const PackedFloat32Array weight = a[Mesh::ARRAY_WEIGHTS];
		const int width = (mesh->surface_get_format(s) & Mesh::ARRAY_FLAG_USE_8_BONE_WEIGHTS) ? 8 : 4;
		if (pos.size() != mesh->surface_get_array_len(s) || bones.size() != pos.size() * width || weight.size() != bones.size()) { return Ref<ArrayMesh>(); }
		PackedVector3Array dst; dst.resize(pos.size());
		for (int i = 0; i < pos.size(); ++i) {
			Vector3 q;
			double sum = 0;
			for (int k = 0; k < width; ++k) {
				const int j = i * width + k, raw_bone = bones[j];
				const double w = weight[j];
				if (!std::isfinite(w) || w < 0 || w > 1 || raw_bone < 0) { return Ref<ArrayMesh>(); }
				int bone = raw_bone;
				if (body_bind_map) {
					if (raw_bone >= body_bind_map->size()) { return Ref<ArrayMesh>(); }
					bone = (*body_bind_map)[raw_bone];
				}
				if (bone < 0 || size_t(bone) >= pose.size()) { return Ref<ArrayMesh>(); }
				if (w != 0) { q += pose[bone].xform(pos[i]) * real_t(w); }
				sum += w;
			}
			if (std::abs(sum - 1) > .0005 || !bounded_vec(q)) { return Ref<ArrayMesh>(); }
			dst.set(i, q);
		}
		Array b; b.resize(Mesh::ARRAY_MAX);
		b[Mesh::ARRAY_VERTEX] = dst; b[Mesh::ARRAY_INDEX] = a[Mesh::ARRAY_INDEX];
		out->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, b);
		if (out->get_surface_count() != s + 1) { return Ref<ArrayMesh>(); }
	}
	return out;
}

struct Work {
	int candidates = 0, audits = 0;
	int64_t leaf = 0, nodes = 0, rays = 0, pairs = 0;
	void add_audit(const Dictionary &d) {
		++audits;
		leaf += int64_t(d.get("leaf_pair_visits", 0));
		nodes += int64_t(d.get("node_visits", 0));
		rays += int64_t(d.get("ray_tests", 0));
		pairs += int64_t(d.get("pair_tests", 0));
	}
	void write(Dictionary &d) const {
		d["candidates"] = candidates; d["audits"] = audits;
		d["leaf_pair_visits_total"] = leaf; d["node_visits_total"] = nodes;
		d["ray_tests_total"] = rays; d["pair_tests_total"] = pairs;
	}
};
Dictionary refuse(const String &reason, const Work &w, int layer = -1, int pose = -1, const Dictionary &audit = Dictionary()) {
	Dictionary d; d["ok"] = false; d["reason"] = reason;
	d["layer_index"] = layer; d["pose_index"] = pose;
	if (!audit.is_empty()) { d["last_audit"] = audit; }
	w.write(d);
	// A refusal deliberately returns no candidate mesh, even earlier successful layers.
	return d;
}
bool retryable(const Dictionary &a) {
	if (!bool(a.get("body_closed", false)) || bool(a.get("budget_exhausted", false))) { return false; }
	const String r = a.get("reason", "");
	return r == "contact, too-close, or uncertain pair prevents rest QA" ||
			r == "garment component embedded in body or exterior unresolved" ||
			r == "same-chart paired vertex-normal gap not certified";
}
double canonical_offset(double x) {
	// Never exceed the caller's double bound when packing a candidate to binary32.
	float y = float(x);
	if (double(y) > x) { y = std::nextafter(y, 0.0f); }
	return double(y);
}

} // namespace mathdot_outfit_layer_detail

Dictionary MathdotOutfitFitting::fit_layered(const Ref<ArrayMesh> &p_source_body,
		const Ref<ArrayMesh> &p_target_body, const Array &p_layers,
		const Dictionary &p_qa_recipe, const Dictionary &p_proposal) const {
	using namespace mathdot_outfit_layer_detail;
	Work work;
	if (p_layers.is_empty() || p_layers.size() > MAX_LAYERS) {
		return refuse("expected one to eight ordered garments", work);
	}
	size_t sv = 0, sf = 0, tv = 0, tf = 0;
	if (!mesh_counts(p_source_body, sv, sf, 1) || !mesh_counts(p_target_body, tv, tf, 1) ||
			sv != tv || sf != tf || p_qa_recipe.get("body_face_regions", Variant()).get_type() != Variant::PACKED_INT32_ARRAY) {
		return refuse("unsupported source/target body or QA regions", work);
	}
	const PackedInt32Array qa_regions = p_qa_recipe["body_face_regions"];
	if (size_t(qa_regions.size()) != tf) { return refuse("QA region count mismatch", work); }
	double step = 0, max_add = 0;
	int max_candidates = 0, max_audits = 0;
	if (!real_value(p_proposal.get("step_m", .002), step) || step < .0001 || step > .02 ||
			!real_value(p_proposal.get("max_addition_m", .024), max_add) || max_add < 0 || max_add > .1 ||
			!int32_value(p_proposal.get("max_candidates", 16), max_candidates) || max_candidates < 1 || max_candidates > 32 ||
			!int32_value(p_proposal.get("max_audits", 64), max_audits) || max_audits < 1 || max_audits > 64) {
		return refuse("invalid bounded proposal options", work);
	}
	std::vector<LayerRecipe> layers;
	int binds = 0;
	PackedInt32Array bind_map;
	size_t nv = 0, nf = 0;
	// Preflight combined data size and charts before attempting any fitting.
	for (int i = 0; i < p_layers.size(); ++i) {
		if (p_layers[i].get_type() != Variant::DICTIONARY) { return refuse("invalid layer dictionary", work, i); }
		const Dictionary d = p_layers[i];
		const Variant mv = d.get("garment", Variant()), fr = d.get("fit_recipe", Variant());
		LayerRecipe l;
		if (mv.get_type() != Variant::OBJECT || fr.get_type() != Variant::DICTIONARY) { return refuse("garment or Stage1 recipe missing", work, i); }
		l.garment = mv; l.fit = fr; l.canonical_ids = d.get("canonical_ids", Variant());
		const size_t before = nv;
		int layer_binds = 0;
		if (!mesh_counts(l.garment, nv, nf) ||
				(l.canonical_ids.get_type() != Variant::NIL &&
				(l.canonical_ids.get_type() != Variant::PACKED_INT32_ARRAY ||
				(!PackedInt32Array(l.canonical_ids).is_empty() && size_t(PackedInt32Array(l.canonical_ids).size()) != nv - before))) ||
				l.fit.get("target_face_regions", Variant()).get_type() != Variant::PACKED_INT32_ARRAY ||
				!arrays_equal(qa_regions, PackedInt32Array(l.fit["target_face_regions"])) ||
				l.fit.get("target_bind_map", Variant()).get_type() != Variant::PACKED_INT32_ARRAY ||
				!int32_value(l.fit.get("destination_bind_count", Variant()), layer_binds) || layer_binds < 1 || layer_binds > 65536) {
			return refuse("unsupported layer geometry, canonical IDs, regions or bind namespace", work, i);
		}
		const PackedInt32Array bm = l.fit["target_bind_map"];
		if (bm.is_empty() || bm.size() > 65536) { return refuse("invalid target bind map size", work, i); }
		std::vector<bool> seen(size_t(layer_binds), false);
		for (int k = 0; k < bm.size(); ++k) {
			if (bm[k] < 0 || bm[k] >= layer_binds || seen[bm[k]]) { return refuse("invalid or noninjective bind map", work, i); }
			seen[bm[k]] = true;
		}
		if (i == 0) { binds = layer_binds; bind_map = bm; }
		else if (layer_binds != binds || !arrays_equal(bind_map, bm)) { return refuse("all layers require one destination Skin namespace", work, i); }
		if (p_layers.size() > 1 && (!make_charts(l, l.charts) ||
				(i > 0 && !same_charts(layers[0].charts, l.charts)))) {
			return refuse("multilayer fitting requires matched flexible per-face charts; rigid or unmatched panels unsupported", work, i);
		}
		layers.push_back(std::move(l));
	}

	std::vector<Pose> poses;
	if (!read_poses(p_proposal.get("pose_transforms", Array()), binds, poses)) {
		return refuse("pose transforms must be at most ten arrays of pure rigid destination-bind transforms", work);
	}
	std::vector<Ref<ArrayMesh>> posed_bodies;
	std::vector<Array> posed_accepted(poses.size());
	for (size_t p = 0; p < poses.size(); ++p) {
		Ref<ArrayMesh> m = bake_pose(p_target_body, poses[p], &bind_map);
		if (m.is_null()) { return refuse("target body pose skin decode failed", work, -1, int(p)); }
		posed_bodies.push_back(m);
	}
	Ref<MathdotOutfitRestQA> qa; qa.instantiate();
	Array meshes, accepted, final_pose_audits;
	PackedFloat32Array additions;
	Dictionary final_rest;
	for (size_t layer = 0; layer < layers.size(); ++layer) {
		const LayerRecipe &l = layers[layer];
		bool success = false;
		Dictionary last_audit;
		String last_reason = "no candidate";
		int last_pose = -1;
		for (int i = 0; i <= max_candidates; ++i) {
			if (work.candidates >= max_candidates) { return refuse("global fitting candidate budget exhausted", work, int(layer), last_pose, last_audit); }
			const double proposed = std::min(max_add, double(i) * step);
			const double extra = canonical_offset(proposed);
			const bool final_candidate = proposed >= max_add;
			++work.candidates;
			const Dictionary fit_result = fit_with_offset(p_source_body, p_target_body, l.garment, l.fit, extra);
			if (!bool(fit_result.get("ok", false))) {
				last_reason = fit_result.get("reason", "Stage1 transfer failed");
				last_audit = Dictionary(); last_pose = -1;
				// Zero-offset failure is not a clearance problem; never conceal it with inflation.
				if (i == 0) { return refuse(last_reason, work, int(layer)); }
				if (final_candidate) { break; }
				continue;
			}
			const Ref<ArrayMesh> m = fit_result["mesh"];
			Dictionary candidate = layer_record(m, l.canonical_ids, shifted_charts(l.charts, extra));
			Array stack = accepted.duplicate(); stack.push_back(candidate);
			if (work.audits >= max_audits) { return refuse("global fitting audit budget exhausted", work, int(layer), -1, last_audit); }
			Dictionary rest = qa->audit(p_target_body, stack, p_qa_recipe);
			work.add_audit(rest);
			last_audit = rest; last_pose = -1;
			if (!bool(rest.get("ok", false))) {
				last_reason = rest.get("reason", "rest clearance audit failed");
				if (!retryable(rest)) { return refuse(last_reason, work, int(layer), -1, rest); }
				if (final_candidate) { break; }
				continue;
			}

			Array proposed_pose_layers, pose_reports;
			bool poses_clear = true;
			for (size_t p = 0; p < poses.size(); ++p) {
				const Ref<ArrayMesh> posed = bake_pose(m, poses[p], nullptr);
				if (posed.is_null()) { return refuse("garment pose skin decode failed", work, int(layer), int(p)); }
				Dictionary posed_record = layer_record(posed, l.canonical_ids);
				Array posed_stack = posed_accepted[p].duplicate(); posed_stack.push_back(posed_record);
				if (work.audits >= max_audits) { return refuse("global fitting audit budget exhausted", work, int(layer), int(p), last_audit); }
				Dictionary report = qa->audit_pose_geometry(posed_bodies[p], posed_stack, p_qa_recipe);
				work.add_audit(report);
				if (!bool(report.get("ok", false))) {
					last_audit = report; last_pose = int(p);
					last_reason = report.get("reason", "sampled pose clearance audit failed");
					if (!retryable(report)) { return refuse(last_reason, work, int(layer), int(p), report); }
					poses_clear = false;
					break;
				}
				proposed_pose_layers.push_back(posed_record);
				pose_reports.push_back(report);
			}
			if (!poses_clear) {
				if (final_candidate) { break; }
				continue;
			}
			// Transactional commit to local candidate state only. No input edits.
			meshes.push_back(m); additions.push_back(float(extra)); accepted.push_back(candidate);
			for (size_t p = 0; p < poses.size(); ++p) { posed_accepted[p].push_back(proposed_pose_layers[int(p)]); }
			final_rest = rest; final_pose_audits = pose_reports;
			success = true; break;
		}
		if (!success) { return refuse(String("no certified bounded layer proposal: ") + last_reason, work, int(layer), last_pose, last_audit); }
	}

	Dictionary out;
	out["ok"] = true; out["meshes"] = meshes; out["offset_additions"] = additions;
	out["rest_audit"] = final_rest; out["pose_audits"] = final_pose_audits;
	out["pose_count"] = int(poses.size());
	out["pose_layer_order_certified"] = false;
	out["pose_cpu_lbs_only"] = true;
	work.write(out);
	return out;
}
