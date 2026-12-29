// SPDX-License-Identifier: MIT
#include "mathdot_periodic_uv.h"
#ifdef TOOLS_ENABLED
#include "mathdot_periodic_uv_kernel.h"
#include "core/object/class_db.h"
#include "servers/rendering/rendering_server.h"

namespace {
namespace K = MathdotPeriodicUVKernel;
struct Metrics {
	double sse = 0.0;
	double max_squared = 0.0;
	double edge_sse = 0.0;
	double edge_max_squared = 0.0;
};
struct Evaluation {
	Metrics uv;
	Metrics uv2;
};
Dictionary refused(const char *reason) {
	Dictionary d;
	d["ok"] = false;
	d["reason"] = String(reason);
	d["uv"] = Vector<Vector2>();
	d["uv2"] = Vector<Vector2>();
	d["offsets"] = Vector<Vector2>();
	return d;
}
Dictionary metric_dict(const Metrics &p) {
	Dictionary d;
	d["sse"] = p.sse;
	d["max_squared"] = p.max_squared;
	d["edge_sse"] = p.edge_sse;
	d["edge_max_squared"] = p.edge_max_squared;
	return d;
}
bool no_worse(const Metrics &a, const Metrics &b) {
	return a.sse <= b.sse && a.max_squared <= b.max_squared &&
			a.edge_sse <= b.edge_sse && a.edge_max_squared <= b.edge_max_squared;
}
bool improves(const Evaluation &a, const Evaluation &b) {
	return a.uv.sse < b.uv.sse && no_worse(a.uv, b.uv) && no_worse(a.uv2, b.uv2);
}
bool measure(const Vector<Vector2> &source, const Vector<Vector2> &decoded,
		const std::vector<int32_t> &chart, const std::vector<int32_t> &indices,
		const std::vector<K::UV> &offsets, Metrics &r) {
	r = {};
	if (source.size() != decoded.size()) {
		return false;
	}
	if (source.is_empty()) {
		return true;
	}
	std::vector<K::UV> error(static_cast<size_t>(source.size()));
	for (int64_t i = 0; i < source.size(); ++i) {
		const K::UV shift = offsets.empty() ? K::UV{} : offsets[chart[i]];
		const double x = double(decoded[i].x) + shift.x - double(source[i].x);
		const double y = double(decoded[i].y) + shift.y - double(source[i].y);
		const double sq = x * x + y * y;
		if (!std::isfinite(sq)) {
			return false;
		}
		error[i] = { x, y };
		r.sse += sq;
		r.max_squared = std::max(r.max_squared, sq);
	}
	for (size_t i = 0; i < indices.size(); i += 3) {
		for (int k = 0; k < 3; ++k) {
			const K::UV a = error[indices[i + k]];
			const K::UV b = error[indices[i + (k + 1) % 3]];
			const double x = a.x - b.x, y = a.y - b.y;
			const double sq = x * x + y * y;
			r.edge_sse += sq;
			r.edge_max_squared = std::max(r.edge_max_squared, sq);
		}
	}
	return std::isfinite(r.sse) && std::isfinite(r.edge_sse);
}
bool native_decode(const Vector<Vector3> &points, const Vector<Vector2> &uv,
		const Vector<Vector2> &uv2, Vector<Vector2> &r_uv, Vector<Vector2> &r_uv2) {
	RenderingServer *rs = RenderingServer::get_singleton();
	if (!rs) {
		return false;
	}
	Array arrays;
	arrays.resize(RSE::ARRAY_MAX);
	arrays[RSE::ARRAY_VERTEX] = points;
	arrays[RSE::ARRAY_TEX_UV] = uv;
	if (!uv2.is_empty()) {
		arrays[RSE::ARRAY_TEX_UV2] = uv2;
	}
	RenderingServerTypes::SurfaceData data;
	// CPU-only pack/decode; no RID, render or persistent mesh.
	if (rs->mesh_create_surface_data_from_arrays(&data, RSE::PRIMITIVE_POINTS, arrays,
				Array(), Dictionary(), RSE::ARRAY_FLAG_COMPRESS_ATTRIBUTES) != OK ||
			(data.format & RSE::ARRAY_FLAG_COMPRESS_ATTRIBUTES) == 0 ||
			data.vertex_count != uint32_t(uv.size())) {
		return false;
	}
	const Array decoded = rs->mesh_create_arrays_from_surface_data(data);
	if (decoded.size() != RSE::ARRAY_MAX || decoded[RSE::ARRAY_TEX_UV].get_type() != Variant::PACKED_VECTOR2_ARRAY ||
			(!uv2.is_empty() && decoded[RSE::ARRAY_TEX_UV2].get_type() != Variant::PACKED_VECTOR2_ARRAY)) {
		return false;
	}
	r_uv = decoded[RSE::ARRAY_TEX_UV];
	r_uv2.clear();
	if (!uv2.is_empty()) {
		r_uv2 = decoded[RSE::ARRAY_TEX_UV2];
	}
	return r_uv.size() == uv.size() && r_uv2.size() == uv2.size();
}
bool candidate(const Vector<Vector3> &points, const Vector<Vector2> &source,
		const Vector<Vector2> &uv2, const std::vector<K::UV> &source2,
		const std::vector<int32_t> &chart, const std::vector<int32_t> &indices,
		const std::vector<K::UV> &offsets, Vector<Vector2> &r_shifted, Evaluation &r_eval) {
	if (r_shifted.resize(source.size()) != OK) {
		return false;
	}
	std::vector<K::UV> native_values(static_cast<size_t>(source.size()));
	bool changed = false;
	for (int64_t i = 0; i < source.size(); ++i) {
		const K::UV k = offsets[chart[i]];
		const Vector2 old = source[i];
		const Vector2 moved(real_t(double(old.x) - k.x), real_t(double(old.y) - k.y));
		// Exact reconstruction of represented input, no recovery or loss of source bits.
		if (double(moved.x) + k.x != double(old.x) || double(moved.y) + k.y != double(old.y)) {
			return false;
		}
		changed |= moved != old;
		r_shifted.write[i] = moved;
		native_values[i] = { double(moved.x), double(moved.y) };
	}
	if (!changed || !K::safe_native_pack(native_values, source2)) {
		return false;
	}
	Vector<Vector2> decoded, decoded2;
	if (!native_decode(points, r_shifted, uv2, decoded, decoded2)) {
		return false;
	}
	const std::vector<K::UV> none;
	return measure(source, decoded, chart, indices, offsets, r_eval.uv) &&
			measure(uv2, decoded2, chart, indices, none, r_eval.uv2);
}
} // namespace

Dictionary MathdotPeriodicUV::prepare(const Vector<Vector2> &p_uv, const Vector<Vector2> &p_uv2,
		const Vector<int32_t> &p_chart_ids, const Vector<int32_t> &p_indices, bool p_repeat_only) {
	if (!p_repeat_only) {
		return refused("requires_explicit_repeat_only_contract");
	}
	const int64_t n = p_uv.size();
	if (n <= 0 || n > K::MAX_VERTICES || p_chart_ids.size() != n ||
			(!p_uv2.is_empty() && p_uv2.size() != n) || p_indices.size() <= 0 ||
			p_indices.size() > K::MAX_INDICES || p_indices.size() % 3 != 0) {
		return refused("invalid_bounded_array_sizes");
	}
	std::vector<K::UV> uv(static_cast<size_t>(n)), uv2(static_cast<size_t>(p_uv2.size()));
	std::vector<int32_t> chart(static_cast<size_t>(n)), indices(static_cast<size_t>(p_indices.size()));
	for (int64_t i = 0; i < n; ++i) {
		uv[i] = { double(p_uv[i].x), double(p_uv[i].y) };
		chart[i] = p_chart_ids[i];
	}
	for (int64_t i = 0; i < p_uv2.size(); ++i) {
		uv2[i] = { double(p_uv2[i].x), double(p_uv2[i].y) };
	}
	for (int64_t i = 0; i < p_indices.size(); ++i) {
		indices[i] = p_indices[i];
	}
	const K::Plan plan = K::make_plan(uv, uv2, chart, indices, p_repeat_only);
	if (!plan.ok) {
		return refused("invalid_chart_or_uv");
	}
	if (!K::safe_native_pack(uv, uv2)) {
		return refused("unsafe_native_scaled_axis");
	}
	Vector<Vector3> points;
	if (points.resize(n) != OK) {
		return refused("allocation_failed");
	}
	for (int64_t i = 0; i < n; ++i) {
		points.write[i] = Vector3(real_t(i % 3), real_t((i / 3) % 1024), 0);
	}
	Vector<Vector2> raw_decoded, raw_decoded2;
	if (!native_decode(points, p_uv, p_uv2, raw_decoded, raw_decoded2)) {
		return refused("native_pack_unavailable");
	}
	const std::vector<K::UV> none;
	Evaluation raw;
	if (!measure(p_uv, raw_decoded, chart, indices, none, raw.uv) ||
			!measure(p_uv2, raw_decoded2, chart, indices, none, raw.uv2)) {
		return refused("nonfinite_native_metric");
	}
	Vector<Vector2> selected = p_uv;
	std::vector<K::UV> offsets(plan.floor.size());
	Evaluation best = raw;
	String mode = "raw";
	Vector<Vector2> shifted;
	Evaluation trial;
	if (candidate(points, p_uv, p_uv2, uv2, chart, indices, plan.floor, shifted, trial) &&
			improves(trial, best)) {
		selected = shifted;
		offsets = plan.floor;
		best = trial;
		mode = "floor";
	}
	if (candidate(points, p_uv, p_uv2, uv2, chart, indices, plan.centered, shifted, trial) &&
			improves(trial, best)) {
		selected = shifted;
		offsets = plan.centered;
		best = trial;
		mode = "center";
	}
	Vector<Vector2> result_offsets;
	if (result_offsets.resize(offsets.size()) != OK) {
		return refused("allocation_failed");
	}
	for (size_t i = 0; i < offsets.size(); ++i) {
		result_offsets.write[i] = Vector2(real_t(offsets[i].x), real_t(offsets[i].y));
	}
	Dictionary out;
	out["ok"] = true;
	out["reason"] = "ok";
	out["mode"] = mode;
	out["uv"] = selected;
	out["uv2"] = p_uv2;
	out["offsets"] = result_offsets;
	out["raw_uv_metrics"] = metric_dict(raw.uv);
	out["raw_uv2_metrics"] = metric_dict(raw.uv2);
	out["output_uv_metrics"] = metric_dict(best.uv);
	out["output_uv2_metrics"] = metric_dict(best.uv2);
	return out;
}

void MathdotPeriodicUV::_bind_methods() {
	ClassDB::bind_static_method("MathdotPeriodicUV", D_METHOD("prepare", "uv", "uv2", "chart_ids", "indices", "repeat_only"), &MathdotPeriodicUV::prepare);
}
#endif // TOOLS_ENABLED

