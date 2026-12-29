// SPDX-License-Identifier: MIT
#include "mathdot_skin_weight_balance.h"
#ifdef TOOLS_ENABLED
#include "mathdot_skin_weight_balance_kernel.h"
#include "core/object/class_db.h"

namespace {
namespace K = MathdotSkinWeightBalanceKernel;
Dictionary refused(const char *p_reason, int64_t p_row = -1) {
	Dictionary d;
	d["ok"] = false;
	d["reason"] = String(p_reason);
	d["invalid_row"] = p_row;
	d["weights"] = Vector<float>();
	d["codes"] = Vector<int32_t>();
	return d;
}
} // namespace

Dictionary MathdotSkinWeightBalance::prepare(const Vector<float> &p_weights, int p_influence_count) {
	if (p_influence_count != 4 && p_influence_count != 8) {
		return refused("invalid_influence_count");
	}
	const int64_t size = p_weights.size();
	if (size <= 0 || size > MAX_WEIGHTS || size % p_influence_count != 0) {
		return refused("invalid_weight_count");
	}
	Vector<float> weights;
	Vector<int32_t> codes;
	if (weights.resize(size) != OK || codes.resize(size) != OK) {
		return refused("allocation_failed");
	}
	const float *src = p_weights.ptr();
	float *dst = weights.ptrw();
	int32_t *encoded = codes.ptrw();
	const int64_t rows = size / p_influence_count;
	for (int64_t row = 0; row < rows; ++row) {
		const int64_t offset = row * p_influence_count;
		K::Weights w{};
		K::Codes q{};
		for (int i = 0; i < p_influence_count; ++i) {
			w[i] = src[offset + i];
		}
		if (!K::balance(w, p_influence_count, q)) {
			return refused("invalid_or_unnormalized_row", row);
		}
		for (int i = 0; i < p_influence_count; ++i) {
			const float value = K::reencode(q[i]);
			// Fail closed if the native packing arithmetic on this target
			// cannot reproduce the exact integer code.
			if (int32_t(value * float(K::SCALE)) != q[i]) {
				return refused("native_quantization_roundtrip_failed", row);
			}
			dst[offset + i] = value;
			encoded[offset + i] = q[i];
		}
	}
	Dictionary result;
	result["ok"] = true;
	result["reason"] = "ok";
	result["invalid_row"] = -1;
	result["weights"] = weights;
	result["codes"] = codes;
	result["rows"] = rows;
	result["influence_count"] = p_influence_count;
	return result;
}

void MathdotSkinWeightBalance::_bind_methods() {
	ClassDB::bind_static_method("MathdotSkinWeightBalance", D_METHOD("prepare", "weights", "influence_count"), &MathdotSkinWeightBalance::prepare);
	BIND_CONSTANT(MAX_WEIGHTS);
}
#endif // TOOLS_ENABLED

