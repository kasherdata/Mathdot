// SPDX-License-Identifier: MIT
#include "mathdot_bc4_quality.h"

#ifdef TOOLS_ENABLED
#include "mathdot_bc4_quality_kernel.h"
#include "core/object/class_db.h"

namespace {
namespace K = MathdotBC4QualityKernel;

Dictionary refused(const char *p_reason) {
	Dictionary out;
	out["ok"] = false;
	out["reason"] = String(p_reason);
	out["image"] = Variant();
	return out;
}

void accumulate(K::Metrics &r_total, const K::Metrics &p_block) {
	r_total.ideal.sse += p_block.ideal.sse;
	r_total.ideal.maximum = std::max(r_total.ideal.maximum, p_block.ideal.maximum);
	r_total.floor.sse += p_block.floor.sse;
	r_total.floor.maximum = std::max(r_total.floor.maximum, p_block.floor.maximum);
}
Dictionary metric_dict(const K::Metrics &p_value) {
	Dictionary d;
	d["ideal_sse_scaled_35_squared"] = p_value.ideal.sse;
	d["ideal_max_scaled_35"] = p_value.ideal.maximum;
	d["cpu_floor_sse"] = p_value.floor.sse;
	d["cpu_floor_max"] = p_value.floor.maximum;
	return d;
}
} // namespace

Dictionary MathdotBC4Quality::compress_r8(const Ref<Image> &p_source, int p_quality_mode, int p_exact_node_budget) {
	if (p_quality_mode != QUALITY_LOCAL && p_quality_mode != QUALITY_EXACT) {
		return refused("invalid_quality_mode");
	}
	if (p_exact_node_budget < 0 || p_exact_node_budget > MAX_TOTAL_NODES) {
		return refused("invalid_exact_node_budget");
	}
	if (p_source.is_null() || p_source->is_empty() || p_source->get_format() != Image::FORMAT_R8 || p_source->has_mipmaps()) {
		return refused("requires_nonempty_r8_without_mipmaps");
	}
	const int width = p_source->get_width();
	const int height = p_source->get_height();
	if (width < 4 || height < 4 || width > MAX_AXIS || height > MAX_AXIS ||
			(width & 3) != 0 || (height & 3) != 0 || int64_t(width) * height > MAX_PIXELS) {
		return refused("requires_aligned_bounded_dimensions");
	}
	const int64_t pixels = int64_t(width) * height;
	const int64_t block_count = pixels / 16;
	const Vector<uint8_t> source = p_source->get_data();
	if (source.size() != pixels) {
		return refused("unexpected_source_size");
	}
	// Native compressor is applied to an independent image created from a
	// copy-on-write byte vector, never the caller's Image.
	Ref<Image> baseline = Image::create_from_data(width, height, false, Image::FORMAT_R8, source);
	if (baseline.is_null() || baseline->is_empty() ||
			baseline->compress(Image::COMPRESS_S3TC, Image::COMPRESS_SOURCE_GENERIC, Image::COMPRESS_PROFILE_AUTOMATIC) != OK ||
			baseline->get_format() != Image::FORMAT_RGTC_R || baseline->has_mipmaps() ||
			baseline->get_width() != width || baseline->get_height() != height) {
		return refused("native_bc4_unavailable");
	}
	const Vector<uint8_t> native_bytes = baseline->get_data();
	if (native_bytes.size() != block_count * 8) {
		return refused("unexpected_native_size");
	}
	Vector<uint8_t> output = native_bytes;
	const uint8_t *src = source.ptr();
	const uint8_t *original = native_bytes.ptr();
	uint8_t *dst = output.ptrw();
	// Copy-on-write detaches output. No engine callback or importer changed.
	K::Metrics native_metrics;
	K::Metrics output_metrics;
	int64_t changed = 0, local_selected = 0, exact_selected = 0, capped = 0;
	int64_t exact_nodes = 0;
	const K::Mode mode = p_quality_mode == QUALITY_EXACT ? K::Mode::EXACT : K::Mode::LOCAL;
	for (int by = 0; by < height; by += 4) {
		for (int bx = 0; bx < width; bx += 4) {
			const int64_t offset = (int64_t(by / 4) * (width / 4) + bx / 4) * 8;
			K::Block block{};
			K::Bytes ordinary{};
			for (int row = 0; row < 4; ++row) {
				for (int col = 0; col < 4; ++col) {
					block[row * 4 + col] = src[int64_t(by + row) * width + bx + col];
				}
			}
			for (int k = 0; k < 8; ++k) {
				ordinary[k] = original[offset + k];
			}
			const uint32_t remaining = uint32_t(std::min<int64_t>(K::MAX_NODES, int64_t(p_exact_node_budget) - exact_nodes));
			const K::Choice choice = K::choose(block, ordinary, mode, remaining);
			exact_nodes += choice.nodes;
			if (choice.cap_reached) {
				++capped;
			}
			const K::Metrics nm = K::metrics(block, ordinary);
			accumulate(native_metrics, nm);
			// Defensive no-regression gate is repeated at the engine boundary.
			if (choice.bytes != ordinary && K::improves(choice.metrics, nm)) {
				for (int k = 0; k < 8; ++k) {
					dst[offset + k] = choice.bytes[k];
				}
				++changed;
				if (choice.status == K::Status::EXACT) {
					++exact_selected;
				} else {
					++local_selected;
				}
				accumulate(output_metrics, choice.metrics);
			} else {
				accumulate(output_metrics, nm);
			}
		}
	}
	Ref<Image> result = baseline;
	String reason = "ok";
	if (changed != 0) {
		result = Image::create_from_data(width, height, false, Image::FORMAT_RGTC_R, output);
		if (result.is_null() || result->is_empty() || result->get_format() != Image::FORMAT_RGTC_R ||
				result->get_width() != width || result->get_height() != height || result->has_mipmaps() ||
				result->get_data().size() != native_bytes.size()) {
			result = baseline;
			reason = "native_fallback_output_unavailable";
			changed = local_selected = exact_selected = 0;
			output_metrics = native_metrics;
		}
	}
	Dictionary out;
	out["ok"] = true;
	out["reason"] = reason;
	out["image"] = result;
	out["block_count"] = block_count;
	out["changed_blocks"] = changed;
	out["native_blocks"] = block_count - changed;
	out["local_blocks"] = local_selected;
	out["exact_blocks"] = exact_selected;
	out["capped_blocks"] = capped;
	out["exact_nodes"] = exact_nodes;
	out["native_metrics"] = metric_dict(native_metrics);
	out["output_metrics"] = metric_dict(output_metrics);
	return out;
}

void MathdotBC4Quality::_bind_methods() {
	ClassDB::bind_static_method("MathdotBC4Quality", D_METHOD("compress_r8", "source", "quality_mode", "exact_node_budget"), &MathdotBC4Quality::compress_r8, DEFVAL(MAX_TOTAL_NODES));
	BIND_CONSTANT(QUALITY_LOCAL);
	BIND_CONSTANT(QUALITY_EXACT);
	BIND_CONSTANT(MAX_AXIS);
	BIND_CONSTANT(MAX_PIXELS);
	BIND_CONSTANT(MAX_TOTAL_NODES);
}
#endif // TOOLS_ENABLED
