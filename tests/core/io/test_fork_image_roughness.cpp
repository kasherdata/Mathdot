/**************************************************************************/
/*  test_fork_image_roughness.cpp                                       */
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

#include "tests/test_macros.h"

TEST_FORCE_LINK(test_fork_image_roughness)

#include "core/io/image.h"
#include "core/io/image_roughness_integral.h"
#include "core/math/random_pcg.h"

namespace TestForkImageRoughness {

struct SizePair {
	int nw;
	int nh;
	int rw;
	int rh;
};

static constexpr SizePair SIZES[] = {
	{ 1, 1, 4, 4 },
	{ 2, 2, 8, 8 },
	{ 4, 4, 8, 8 },
	{ 1, 5, 8, 8 },
	{ 5, 7, 8, 8 },
	{ 8, 8, 8, 8 },
	{ 2, 3, 6, 12 },
	{ 3, 3, 4, 4 },
	{ 12, 1, 7, 9 },
	{ 3, 3, 1, 7 },
	{ 7, 1, 3, 11 },
	{ 2, 2, 2, 2 },
};

static float reference_roughness(const Ref<Image> &p_normal, int p_width, int p_height, int p_x, int p_y, float p_base) {
	// Independent oracle: walk every intersected source texel and add its
	// exact overlap area. Use integer coordinates in rational UV units,
	// not the candidate's table or span decomposition.
	const int nw = p_normal->get_width();
	const int nh = p_normal->get_height();
	const int64_t left = int64_t(p_x) * nw;
	const int64_t right = int64_t(p_x + 1) * nw;
	const int64_t top = int64_t(p_y) * nh;
	const int64_t bottom = int64_t(p_y + 1) * nh;
	double mean[3] = {};
	for (int j = 0; j < nh; j++) {
		const int64_t wy = MAX(int64_t(0), MIN(bottom, int64_t(j + 1) * p_height) - MAX(top, int64_t(j) * p_height));
		for (int i = 0; i < nw; i++) {
			const int64_t wx = MAX(int64_t(0), MIN(right, int64_t(i + 1) * p_width) - MAX(left, int64_t(i) * p_width));
			if (wx == 0 || wy == 0) {
				continue;
			}
			const Color c = p_normal->get_pixel(i, j);
			const double nx = c.r * 2.0 - 1.0;
			const double ny = c.g * 2.0 - 1.0;
			const double nz = Math::sqrt(MAX(0.0, 1.0 - nx * nx - ny * ny));
			const double weight = double(wx) * wy;
			mean[0] += weight * nx;
			mean[1] += weight * ny;
			mean[2] += weight * nz;
		}
	}
	const double div = double(nw) * nh;
	const float r = Vector3(mean[0] / div, mean[1] / div, mean[2] / div).length();
	float variance = 0.0f;
	if (r < 1.0f) {
		const float r2 = r * r;
		const float kappa = (3.0f * r - r * r2) / (1.0f - r2);
		variance = 0.25f / kappa;
	}
	return Math::sqrt(p_base * p_base + MIN(3.0f * variance, 0.4f * 0.4f));
}

TEST_CASE("[Fork][Image] Flat normal maps preserve roughness at all mip sizes") {
	for (const SizePair size : SIZES) {
		Ref<Image> normal = Image::create_empty(size.nw, size.nh, false, Image::FORMAT_RGBAF);
		normal->fill(Color(0.5f, 0.5f, 1.0f, 1.0f));
		Ref<Image> roughness = Image::create_empty(size.rw, size.rh, false, Image::FORMAT_RGBAF);
		const Color base(0.2f, 0.4f, 0.7f, 0.9f);
		roughness->fill(base);
		REQUIRE(roughness->generate_mipmaps() == OK);
		Ref<Image> before = roughness->duplicate();
		REQUIRE(roughness->generate_mipmap_roughness(Image::ROUGHNESS_CHANNEL_R, normal) == OK);
		for (int l = 0; l <= roughness->get_mipmap_count(); l++) {
			const Ref<Image> mip = l == 0 ? roughness : roughness->get_image_from_mipmap(l);
			const Ref<Image> expected = l == 0 ? before : before->get_image_from_mipmap(l);
			for (int y = 0; y < mip->get_height(); y++) {
				for (int x = 0; x < mip->get_width(); x++) {
					const Color a = mip->get_pixel(x, y);
					const Color b = expected->get_pixel(x, y);
					CHECK_MESSAGE(Math::abs(a.r - b.r) < 0.000001f,
							vformat("Normal %dx%d, roughness %dx%d, mip %d, texel (%d,%d).", size.nw, size.nh, size.rw, size.rh, l, x, y));
					CHECK(a.g == b.g);
					CHECK(a.b == b.b);
					CHECK(a.a == b.a);
				}
			}
		}
	}
}

TEST_CASE("[Fork][Image] Normal mip footprints match direct fractional overlap") {
	RandomPCG rng(72819);
	for (int i = 0; i < 72; i++) {
		SizePair size = i < int(sizeof(SIZES) / sizeof(SIZES[0])) ? SIZES[i] :
				SizePair{ 1 + int(rng.rand() % 21), 1 + int(rng.rand() % 21), 1 + int(rng.rand() % 23), 1 + int(rng.rand() % 23) };
		Ref<Image> normal = Image::create_empty(size.nw, size.nh, false, Image::FORMAT_RGBAF);
		for (int y = 0; y < size.nh; y++) {
			for (int x = 0; x < size.nw; x++) {
				const float nx = 0.65f * (2.0f * rng.randf() - 1.0f);
				const float ny = 0.65f * (2.0f * rng.randf() - 1.0f);
				normal->set_pixel(x, y, Color(nx * 0.5f + 0.5f, ny * 0.5f + 0.5f, 1.0f, 1.0f));
			}
		}
		Ref<Image> roughness = Image::create_empty(size.rw, size.rh, false, Image::FORMAT_RGBAF);
		roughness->fill(Color(0.25f, 0.32f, 0.51f, 0.62f));
		REQUIRE(roughness->generate_mipmaps() == OK);
		Ref<Image> before = roughness->duplicate();
		const Image::RoughnessChannel channel = i % 2 == 0 ? Image::ROUGHNESS_CHANNEL_R : Image::ROUGHNESS_CHANNEL_A;
		REQUIRE(roughness->generate_mipmap_roughness(channel, normal) == OK);
		for (int l = 1; l <= roughness->get_mipmap_count(); l++) {
			const Ref<Image> mip = roughness->get_image_from_mipmap(l);
			const Ref<Image> prev = before->get_image_from_mipmap(l);
			for (int y = 0; y < mip->get_height(); y++) {
				for (int x = 0; x < mip->get_width(); x++) {
					const Color a = mip->get_pixel(x, y);
					const Color b = prev->get_pixel(x, y);
					const float got = channel == Image::ROUGHNESS_CHANNEL_R ? a.r : a.a;
					const float base = channel == Image::ROUGHNESS_CHANNEL_R ? b.r : b.a;
					const float expected = reference_roughness(normal, mip->get_width(), mip->get_height(), x, y, base);
					CHECK_MESSAGE(Math::abs(got - expected) < 0.000003f,
							vformat("Normal %dx%d, roughness %dx%d, mip %d, texel (%d,%d): %f != %f.", size.nw, size.nh, size.rw, size.rh, l, x, y, got, expected));
					CHECK(a.g == b.g);
					CHECK(a.b == b.b);
					if (channel == Image::ROUGHNESS_CHANNEL_R) {
						CHECK(a.a == b.a);
					} else {
						CHECK(a.r == b.r);
					}
				}
			}
		}
	}
}

TEST_CASE("[Fork][Image] Footprint endpoints use 64-bit overlap units") {
	// No allocation: exercise dimensions up to Image's documented per-axis
	// maximum, including products beyond 2^32. Integer overlaps partition
	// the complete source span exactly and never refer outside it.
	const int max_axis = Image::MAX_WIDTH;
	for (const int source : { 1, 7, 65537, max_axis - 1, max_axis }) {
		for (const int target : { 1, 17, 32767, max_axis - 1, max_axis }) {
			for (const int index : { 0, target / 2, target - 1 }) {
				const ImageRoughnessIntegral::Footprint fp = ImageRoughnessIntegral::split_footprint(index, source, target);
				REQUIRE(fp.count > 0);
				REQUIRE(fp.count <= 3);
				uint64_t sum = 0;
				const uint64_t l = uint64_t(index) * source;
				const uint64_t r = (uint64_t(index) + 1) * source;
				for (int n = 0; n < fp.count; n++) {
					const ImageRoughnessIntegral::Span &span = fp.spans[n];
					CHECK(span.begin >= 0);
					CHECK(span.end > span.begin);
					CHECK(span.end <= source);
					CHECK(span.weight > 0);
					CHECK(span.weight <= uint64_t(target));
					if (n > 0) {
						CHECK(span.begin == fp.spans[n - 1].end);
					}
					sum += uint64_t(span.end - span.begin) * span.weight;
				}
				CHECK(fp.spans[0].begin == int(l / target));
				CHECK(fp.spans[fp.count - 1].end == int((r - 1) / target) + 1);
				CHECK(sum == uint64_t(source));
			}
		}
	}
}

} // namespace TestForkImageRoughness
