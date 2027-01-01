/**************************************************************************/
/*  test_mathdot_fractional_coverage_mask.h                                               */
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


#pragma once

#include "../mathdot_coverage_mask.h"
#include "../mathdot_coverage_mask_math.h"
#include "tests/test_macros.h"

#include <cstring>

namespace TestMathdotFractionalCoverageMask {

// Independent exact integer oracle. Search legal half codes by their value
// in units of 2^-24; all cross-products fit uint64_t (< 2^57).
static uint32_t half_units(uint16_t p_bits) {
	const uint32_t exponent = p_bits >> 10;
	const uint32_t mantissa = p_bits & 1023U;
	return exponent == 0 ? mantissa : ((1024U + mantissa) << (exponent - 1));
}

static uint16_t reference_fractional_half(uint32_t p_sum, uint32_t p_shift) {
	const uint64_t denominator = uint64_t(255) << p_shift;
	const uint64_t target = uint64_t(p_sum) << 24;
	uint16_t low = 0;
	uint16_t high = 0x3c00;
	if (target == uint64_t(half_units(high)) * denominator) {
		return high;
	}
	while (high - low > 1) {
		const uint16_t mid = (low + high) / 2;
		if (uint64_t(half_units(mid)) * denominator <= target) {
			low = mid;
		} else {
			high = mid;
		}
	}
	const uint64_t left = target - uint64_t(half_units(low)) * denominator;
	const uint64_t right = uint64_t(half_units(high)) * denominator - target;
	return (left < right || (left == right && !(low & 1))) ? low : high;
}

TEST_CASE("[Mathdot][FractionalCoverageMask] Exact integer RNE at all half transitions") {
	using MathdotCoverageMaskMath::fractional_coverage_half_rne;
	uint32_t bad = 0;
	uint32_t queries = 0;
	for (uint32_t shift = 0; shift <= 7; ++shift) {
		const uint32_t denominator = 255U << shift;
		for (uint32_t sum = 0; sum <= denominator; ++sum) {
			bad += fractional_coverage_half_rne(sum, shift) != reference_fractional_half(sum, shift);
			++queries;
		}
	}
	uint32_t seed = 0x6bff099dU;
	for (uint32_t shift = 0; shift <= 24; ++shift) {
		const uint64_t denominator = uint64_t(255) << shift;
		for (uint16_t bits = 0; bits < 0x3c00; ++bits) {
			const uint64_t midpoint = (uint64_t(half_units(bits)) + half_units(bits + 1)) * denominator / (uint64_t(1) << 25);
			for (int delta = -1; delta <= 2; ++delta) {
				const int64_t n = int64_t(midpoint) + delta;
				if (n >= 0 && uint64_t(n) <= denominator) {
					bad += fractional_coverage_half_rne(uint32_t(n), shift) != reference_fractional_half(uint32_t(n), shift);
					++queries;
				}
			}
		}
		for (int i = 0; i < 2000; ++i) {
			seed = seed * 1664525U + 1013904223U;
			const uint32_t n = uint32_t(uint64_t(seed) % (denominator + 1));
			bad += fractional_coverage_half_rne(n, shift) != reference_fractional_half(n, shift);
			++queries;
		}
	}
	CHECK(queries > 1000000U);
	CHECK(bad == 0);
	CHECK(fractional_coverage_half_rne(1, 24) == 0);
	CHECK(fractional_coverage_half_rne(255, 24) == 1);
	CHECK(fractional_coverage_half_rne(0xff000000U, 24) == 0x3c00);
}

static uint16_t read_half(const PackedByteArray &p_bytes, int64_t p_offset) {
	uint16_t bits = 0;
	std::memcpy(&bits, p_bytes.ptr() + p_offset, sizeof(bits));
	return bits;
}

static void verify_image(const PackedByteArray &p_scalar, int p_width, int p_height) {
	Ref<Image> image = MathdotCoverageMask::prepare_linear(p_scalar, p_width, p_height);
	REQUIRE(image.is_valid());
	CHECK(image->get_format() == Image::FORMAT_RH);
	CHECK(image->get_width() == p_width);
	CHECK(image->get_height() == p_height);
	CHECK(image->has_mipmaps() == (p_width > 1 || p_height > 1));
	const PackedByteArray bytes = image->get_data();
	int64_t offset = 0;
	int w = p_width, h = p_height, bx = 1, by = 1;
	uint32_t shift = 0;
	for (;;) {
		for (int y = 0; y < h; ++y) {
			for (int x = 0; x < w; ++x) {
				uint32_t sum = 0;
				for (int dy = 0; dy < by; ++dy) {
					for (int dx = 0; dx < bx; ++dx) {
						sum += p_scalar[(y * by + dy) * p_width + x * bx + dx];
					}
				}
				REQUIRE(offset + 2 <= bytes.size());
				CHECK(read_half(bytes, offset) == reference_fractional_half(sum, shift));
				offset += 2;
			}
		}
		if (w == 1 && h == 1) {
			break;
		}
		if (w > 1) {
			w >>= 1;
			bx <<= 1;
			++shift;
		}
		if (h > 1) {
			h >>= 1;
			by <<= 1;
			++shift;
		}
	}
	CHECK(offset == bytes.size());
}

TEST_CASE("[Mathdot][FractionalCoverageMask] All byte codes and rectangular exact source sums") {
	PackedByteArray all;
	REQUIRE(all.resize(256) == OK);
	for (int i = 0; i < 256; ++i) {
		all.set(i, uint8_t(i));
	}
	verify_image(all, 256, 1);
	verify_image(all, 1, 256);
	Ref<Image> image = MathdotCoverageMask::prepare_linear(all, 256, 1);
	REQUIRE(image.is_valid());
	CHECK(image->get_data().size() == 2 * 511);
	const PackedByteArray base_bytes = image->get_data();
	int base_changed = 0;
	for (int i = 0; i < 256; ++i) {
		base_changed += (uint64_t(half_units(read_half(base_bytes, i * 2))) * 255 != (uint64_t(i) << 24));
	}
	CHECK(base_changed == 254);

	const Vector2i sizes[] = { Vector2i(1, 1), Vector2i(1, 4096), Vector2i(4096, 1), Vector2i(8, 32), Vector2i(32, 8), Vector2i(64, 64), Vector2i(256, 64), Vector2i(64, 256) };
	uint32_t seed = 0xa53a74e1U;
	for (const Vector2i &size : sizes) {
		PackedByteArray mask;
		REQUIRE(mask.resize(size.x * size.y) == OK);
		for (int pattern = 0; pattern < 4; ++pattern) {
			for (int64_t i = 0; i < mask.size(); ++i) {
				seed = seed * 1664525U + 1013904223U;
				const uint8_t value = pattern == 0 ? 128 : pattern == 1 ? uint8_t(i & 255) : pattern == 2 ? (i % 257 == 0 ? 1 : 0) : uint8_t(seed >> 24);
				mask.set(i, value);
			}
			verify_image(mask, size.x, size.y);
		}
	}
	// For true binary inputs the new path is byte-identical to strict prepare.
	PackedByteArray binary;
	REQUIRE(binary.resize(512) == OK);
	for (int i = 0; i < 512; ++i) {
		binary.set(i, i % 7 == 0 ? 255 : 0);
	}
	Ref<Image> strict = MathdotCoverageMask::prepare(binary, 32, 16);
	Ref<Image> linear = MathdotCoverageMask::prepare_linear(binary, 32, 16);
	REQUIRE(strict.is_valid());
	REQUIRE(linear.is_valid());
	CHECK(strict->get_data() == linear->get_data());
}

TEST_CASE("[Mathdot][FractionalCoverageMask] Maximum square total and tiny impulses") {
	constexpr int axis = 4096;
	constexpr int64_t base_count = int64_t(axis) * axis;
	constexpr int64_t full_texels = 22369621;
	PackedByteArray mask;
	REQUIRE(mask.resize(base_count) == OK);
	for (int pattern = 0; pattern < 3; ++pattern) {
		const uint8_t impulse = pattern == 1 ? 1 : 255;
		std::memset(mask.ptrw(), pattern == 0 ? 255 : 0, base_count);
		if (pattern != 0) {
			mask.set(0, impulse);
		}
		Ref<Image> image = MathdotCoverageMask::prepare_linear(mask, axis, axis);
		REQUIRE(image.is_valid());
		CHECK(image->get_format() == Image::FORMAT_RH);
		CHECK(image->has_mipmaps());
		const PackedByteArray data = image->get_data();
		REQUIRE(data.size() == full_texels * 2);
		int64_t offset = 0;
		uint64_t mismatches = 0;
		for (int w = axis, shift = 0;; w >>= 1, shift += 2) {
			const int64_t count = int64_t(w) * w;
			const uint16_t first = pattern == 0 ? 0x3c00 : reference_fractional_half(impulse, shift);
			const uint16_t rest = pattern == 0 ? 0x3c00 : 0;
			for (int64_t i = 0; i < count; ++i) {
				mismatches += read_half(data, offset + i * 2) != (i == 0 ? first : rest);
			}
			offset += count * 2;
			if (w == 1) {
				break;
			}
		}
		CHECK(mismatches == 0);
		CHECK(offset == full_texels * 2);
		CHECK(read_half(data, offset - 2) == (pattern == 0 ? 0x3c00 : (pattern == 1 ? 0 : 1)));
	}
}

TEST_CASE("[Mathdot][FractionalCoverageMask] Invalid shapes fail closed and binary API remains strict") {
	ERR_PRINT_OFF;
	CHECK(MathdotCoverageMask::prepare_linear(PackedByteArray(), 0, 1).is_null());
	CHECK(MathdotCoverageMask::prepare_linear(PackedByteArray(), -1, 4).is_null());
	CHECK(MathdotCoverageMask::prepare_linear(PackedByteArray(), INT64_MAX, INT64_MAX).is_null());
	CHECK(MathdotCoverageMask::prepare_linear(PackedByteArray(), 8192, 1).is_null());
	CHECK(MathdotCoverageMask::prepare_linear(PackedByteArray{ 0, 0, 0 }, 3, 1).is_null());
	CHECK(MathdotCoverageMask::prepare_linear(PackedByteArray{ 0 }, 2, 1).is_null());
	CHECK(MathdotCoverageMask::prepare(PackedByteArray{ 0, 128 }, 2, 1).is_null());
	ERR_PRINT_ON;
	CHECK(MathdotCoverageMask::prepare_linear(PackedByteArray{ 0, 128 }, 2, 1).is_valid());
	CHECK(MathdotCoverageMask::get_shader_code().contains("prepare_linear"));
}

} // namespace TestMathdotFractionalCoverageMask
