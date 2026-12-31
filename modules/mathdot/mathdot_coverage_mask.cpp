/**************************************************************************/
/*  mathdot_coverage_mask.cpp                                               */
/**************************************************************************/
/*                         This file is part of:                          */
/*                             GODOT ENGINE                               */
/*                        https://godotengine.org                         */
/**************************************************************************/
/* Copyright (c) 2014-present Godot Engine contributors (see AUTHORS.md). */
/* Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.                  */
/*                                                                        */
/* Permission is hereby granted, free of charge, to any person obtaining  */
/* a copy of this software and associated documentation files (the        */
/* "Software"), to deal in the Software without restriction, including    */
/* without limitation the rights to use, copy, modify, merge, publish,    */
/* distribute, sublicense, and/or sell copies of the Software, and to     */
/* permit persons to whom the Software is furnished to do so, subject to  */
/* the following conditions:                                              */
/*                                                                        */
/* The above copyright notice and this permission notice shall be         */
/* included in all copies or substantial portions of the Software.        */
/*                                                                        */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,        */
/* EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF     */
/* MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. */
/* IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY   */
/* CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,   */
/* TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE      */
/* SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                 */
/**************************************************************************/


#include "mathdot_coverage_mask.h"

#include "mathdot_coverage_mask_math.h"

#include "core/object/class_db.h"
#include <cstring>

namespace {
constexpr int64_t MAX_AXIS = 4096;
constexpr int64_t MAX_PIXELS = 16777216;

bool is_power_of_two(int64_t p_value) {
	return p_value > 0 && (p_value & (p_value - 1)) == 0;
}

void write_half(uint8_t *p_destination, uint16_t p_bits) {
	// Image::FORMAT_RH uses native uint16_t storage. memcpy avoids unaligned writes.
	std::memcpy(p_destination, &p_bits, sizeof(p_bits));
}
} // namespace

Ref<Image> MathdotCoverageMask::prepare(const PackedByteArray &p_binary_mask, int64_t p_width, int64_t p_height) {
	ERR_FAIL_COND_V_MSG(p_width <= 0 || p_height <= 0 || p_width > MAX_AXIS || p_height > MAX_AXIS, Ref<Image>(), "Coverage mask axes must be in [1, 4096].");
	ERR_FAIL_COND_V_MSG(!is_power_of_two(p_width) || !is_power_of_two(p_height), Ref<Image>(), "Coverage mask axes must be powers of two.");
	const int64_t base_pixels = p_width * p_height;
	ERR_FAIL_COND_V_MSG(base_pixels > MAX_PIXELS || p_binary_mask.size() != base_pixels, Ref<Image>(), "Coverage mask byte count must equal width * height, with at most 16777216 pixels.");
	const uint8_t *src = p_binary_mask.ptr();
	for (int64_t i = 0; i < base_pixels; ++i) {
		ERR_FAIL_COND_V_MSG(src[i] != 0 && src[i] != 255, Ref<Image>(), "Coverage mask must contain only bytes 0 and 255.");
	}

	const int width = int(p_width);
	const int height = int(p_height);
	int64_t total_pixels = base_pixels;
	for (int w = width, h = height; w > 1 || h > 1;) {
		w = MAX(1, w >> 1);
		h = MAX(1, h >> 1);
		total_pixels += int64_t(w) * h;
	}
	PackedByteArray data;
	ERR_FAIL_COND_V_MSG(data.resize(total_pixels * 2) != OK, Ref<Image>(), "Unable to allocate coverage mask image.");
	uint8_t *dst = data.ptrw();
	for (int64_t i = 0; i < base_pixels; ++i) {
		write_half(dst + i * 2, src[i] ? 0x3c00 : 0);
	}

	if (width == 1 && height == 1) {
		return Image::create_from_data(width, height, false, Image::FORMAT_RH, data);
	}

	// Allocate counts only for the first reduced mip, avoiding a full-size
	// uint32 buffer for the original image. Counts always represent base pixels.
	int w = MAX(1, width >> 1);
	int h = MAX(1, height >> 1);
	Vector<uint32_t> counts;
	ERR_FAIL_COND_V_MSG(counts.resize(int64_t(w) * h) != OK, Ref<Image>(), "Unable to allocate coverage counts.");
	uint32_t *count = counts.ptrw();
	const int first_x = width > 1 ? 2 : 1;
	const int first_y = height > 1 ? 2 : 1;
	uint32_t shift = uint32_t(width > 1) + uint32_t(height > 1);
	for (int y = 0; y < h; ++y) {
		for (int x = 0; x < w; ++x) {
			uint32_t sum = 0;
			for (int dy = 0; dy < first_y; ++dy) {
				for (int dx = 0; dx < first_x; ++dx) {
					sum += src[(y * first_y + dy) * width + x * first_x + dx] == 255;
				}
			}
			count[y * w + x] = sum;
		}
	}

	int64_t offset = base_pixels;
	for (;;) {
		const int pixels = w * h;
		for (int i = 0; i < pixels; ++i) {
			write_half(dst + (offset + i) * 2, MathdotCoverageMaskMath::coverage_half_rne(count[i], shift));
		}
		offset += pixels;
		if (w == 1 && h == 1) {
			break;
		}
		const int sx = w > 1 ? 2 : 1;
		const int sy = h > 1 ? 2 : 1;
		const int nw = MAX(1, w >> 1);
		const int nh = MAX(1, h >> 1);
		// Row-major in-place reduction: the earliest source child of each
		// output has index >= that output index, and future children are later.
		for (int y = 0; y < nh; ++y) {
			for (int x = 0; x < nw; ++x) {
				uint32_t sum = 0;
				for (int dy = 0; dy < sy; ++dy) {
					for (int dx = 0; dx < sx; ++dx) {
						sum += count[(y * sy + dy) * w + x * sx + dx];
					}
				}
				count[y * nw + x] = sum;
			}
		}
		shift += uint32_t(w > 1) + uint32_t(h > 1);
		w = nw;
		h = nh;
	}
	DEV_ASSERT(offset == total_pixels);
	return Image::create_from_data(width, height, true, Image::FORMAT_RH, data);
}

Ref<Image> MathdotCoverageMask::prepare_linear(const PackedByteArray &p_scalar_mask, int64_t p_width, int64_t p_height) {
	ERR_FAIL_COND_V_MSG(p_width <= 0 || p_height <= 0 || p_width > MAX_AXIS || p_height > MAX_AXIS, Ref<Image>(), "Coverage mask axes must be in [1, 4096].");
	ERR_FAIL_COND_V_MSG(!is_power_of_two(p_width) || !is_power_of_two(p_height), Ref<Image>(), "Coverage mask axes must be powers of two.");
	const int64_t base_pixels = p_width * p_height;
	ERR_FAIL_COND_V_MSG(base_pixels > MAX_PIXELS || p_scalar_mask.size() != base_pixels, Ref<Image>(), "Coverage mask byte count must equal width * height, with at most 16777216 pixels.");
	const uint8_t *src = p_scalar_mask.ptr();

	const int width = int(p_width);
	const int height = int(p_height);
	int64_t total_pixels = base_pixels;
	for (int w = width, h = height; w > 1 || h > 1;) {
		w = MAX(1, w >> 1);
		h = MAX(1, h >> 1);
		total_pixels += int64_t(w) * h;
	}
	PackedByteArray data;
	ERR_FAIL_COND_V_MSG(data.resize(total_pixels * 2) != OK, Ref<Image>(), "Unable to allocate coverage mask image.");
	uint8_t *dst = data.ptrw();
	// All 256 possible base values are encoded once; the original bytes
	// remain the source for every reduced mip, never the rounded RH values.
	uint16_t base_lut[256];
	for (uint32_t i = 0; i < 256; ++i) {
		base_lut[i] = MathdotCoverageMaskMath::fractional_coverage_half_rne(i, 0);
	}
	for (int64_t i = 0; i < base_pixels; ++i) {
		write_half(dst + i * 2, base_lut[src[i]]);
	}

	if (width == 1 && height == 1) {
		return Image::create_from_data(width, height, false, Image::FORMAT_RH, data);
	}

	// Allocate sums only for the first reduced mip, avoiding a full-size
	// uint32 buffer for the original image. Sums represent original byte totals.
	// At most 255 * 4096^2, including each in-place parent sum, fits uint32_t.
	int w = MAX(1, width >> 1);
	int h = MAX(1, height >> 1);
	Vector<uint32_t> sums;
	ERR_FAIL_COND_V_MSG(sums.resize(int64_t(w) * h) != OK, Ref<Image>(), "Unable to allocate coverage sums.");
	uint32_t *sum_data = sums.ptrw();
	const int first_x = width > 1 ? 2 : 1;
	const int first_y = height > 1 ? 2 : 1;
	uint32_t shift = uint32_t(width > 1) + uint32_t(height > 1);
	for (int y = 0; y < h; ++y) {
		for (int x = 0; x < w; ++x) {
			uint32_t sum = 0;
			for (int dy = 0; dy < first_y; ++dy) {
				for (int dx = 0; dx < first_x; ++dx) {
					sum += src[(y * first_y + dy) * width + x * first_x + dx];
				}
			}
			sum_data[y * w + x] = sum;
		}
	}

	int64_t offset = base_pixels;
	for (;;) {
		const int pixels = w * h;
		for (int i = 0; i < pixels; ++i) {
			write_half(dst + (offset + i) * 2, MathdotCoverageMaskMath::fractional_coverage_half_rne(sum_data[i], shift));
		}
		offset += pixels;
		if (w == 1 && h == 1) {
			break;
		}
		const int sx = w > 1 ? 2 : 1;
		const int sy = h > 1 ? 2 : 1;
		const int nw = MAX(1, w >> 1);
		const int nh = MAX(1, h >> 1);
		// Row-major in-place reduction: the earliest source child of each
		// output has index >= that output index, and future children are later.
		for (int y = 0; y < nh; ++y) {
			for (int x = 0; x < nw; ++x) {
				uint32_t sum = 0;
				for (int dy = 0; dy < sy; ++dy) {
					for (int dx = 0; dx < sx; ++dx) {
						sum += sum_data[(y * sy + dy) * w + x * sx + dx];
					}
				}
				sum_data[y * nw + x] = sum;
			}
		}
		shift += uint32_t(w > 1) + uint32_t(h > 1);
		w = nw;
		h = nh;
	}
	DEV_ASSERT(offset == total_pixels);
	return Image::create_from_data(width, height, true, Image::FORMAT_RH, data);
}

String MathdotCoverageMask::get_shader_code() {
	return R"(// Optional precise repeat-mask filtering. Only use a complete PO2 linear RH
// mip chain prepared by MathdotCoverageMask.prepare() or prepare_linear().
// No source_color hint.
// uniform sampler2D coverage_mask : repeat_enable, filter_nearest_mipmap;
// float coverage = mathdot_coverage_mask_sample(coverage_mask, UV, explicit_lod);
// Caller supplies finite UV and the desired explicit LOD; not anisotropic filtering.
// This helper samples coverage, not a complete material or opacity decision.

float mathdot_coverage_mask_bilinear(sampler2D mask_tex, vec2 uv, int level) {
	ivec2 size = textureSize(mask_tex, level);
	ivec2 wrap = size - ivec2(1);
	highp vec2 z = fract(uv) * vec2(size) - vec2(0.5);
	ivec2 i = ivec2(floor(z));
	highp vec2 f = fract(z);
	highp float a = texelFetch(mask_tex, i & wrap, level).r;
	highp float b = texelFetch(mask_tex, (i + ivec2(1, 0)) & wrap, level).r;
	highp float c = texelFetch(mask_tex, (i + ivec2(0, 1)) & wrap, level).r;
	highp float d = texelFetch(mask_tex, (i + ivec2(1, 1)) & wrap, level).r;
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float mathdot_coverage_mask_sample(sampler2D mask_tex, vec2 uv, float lod) {
	ivec2 base_size = textureSize(mask_tex, 0);
	int last = int(round(log2(float(max(base_size.x, base_size.y)))));
	highp float l = clamp(lod, 0.0, float(last));
	int level = int(floor(l));
	highp float t = fract(l);
	highp float a = mathdot_coverage_mask_bilinear(mask_tex, uv, level);
	if (t == 0.0 || level == last) {
		return a;
	}
	return mix(a, mathdot_coverage_mask_bilinear(mask_tex, uv, level + 1), t);
}
)";
}

void MathdotCoverageMask::_bind_methods() {
	ClassDB::bind_static_method("MathdotCoverageMask", D_METHOD("prepare", "binary_mask", "width", "height"), &MathdotCoverageMask::prepare);
	ClassDB::bind_static_method("MathdotCoverageMask", D_METHOD("prepare_linear", "scalar_mask", "width", "height"), &MathdotCoverageMask::prepare_linear);
	ClassDB::bind_static_method("MathdotCoverageMask", D_METHOD("get_shader_code"), &MathdotCoverageMask::get_shader_code);
}
