/**************************************************************************/
/*  test_fork_image_alpha_edges.cpp                                    */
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

TEST_FORCE_LINK(test_fork_image_alpha_edges)

#include "core/io/image.h"
#include "core/math/random_pcg.h"

namespace TestForkImageAlphaEdges {

// Independent exact legacy implementation, reading from an immutable source
// snapshot. Strict comparison retains the legacy row-major donor tie rule.
static Vector<uint8_t> legacy(const Vector<uint8_t> &p_source, int p_width, int p_height) {
	Vector<uint8_t> out = p_source;
	const uint8_t *src = p_source.ptr();
	uint8_t *dst = out.ptrw();
	for (int y = 0; y < p_height; y++) {
		for (int x = 0; x < p_width; x++) {
			const size_t p = (size_t(y) * p_width + x) * 4;
			if (src[p + 3] >= 20) {
				continue;
			}
			int best = 0x7fffffff;
			size_t donor = 0;
			for (int sy = MAX(0, y - 4); sy <= MIN(p_height - 1, y + 4); sy++) {
				for (int sx = MAX(0, x - 4); sx <= MIN(p_width - 1, x + 4); sx++) {
					const int dx = sx - x;
					const int dy = sy - y;
					const int d = dx * dx + dy * dy;
					const size_t q = (size_t(sy) * p_width + sx) * 4;
					if (d < best && src[q + 3] >= 20) {
						best = d;
						donor = q;
					}
				}
			}
			if (best != 0x7fffffff) {
				dst[p] = src[donor];
				dst[p + 1] = src[donor + 1];
				dst[p + 2] = src[donor + 2];
			}
		}
	}
	return out;
}

static void check_image(int p_w, int p_h, int p_pattern, RandomPCG &p_rng, bool p_mips) {
	Vector<uint8_t> data;
	REQUIRE(data.resize(p_w * p_h * 4) == OK);
	uint8_t *pixels = data.ptrw();
	for (int y = 0; y < p_h; y++) {
		for (int x = 0; x < p_w; x++) {
			const size_t p = (size_t(y) * p_w + x) * 4;
			pixels[p] = p_rng.rand() % 256;
			pixels[p + 1] = p_rng.rand() % 256;
			pixels[p + 2] = p_rng.rand() % 256;
			const bool center = x == p_w / 2 && y == p_h / 2;
			if (p_pattern == 0) {
				pixels[p + 3] = 20;
			} else if (p_pattern == 1) {
				pixels[p + 3] = 19;
			} else if (p_pattern == 2) {
				pixels[p + 3] = center ? 19 : 20;
			} else if (p_pattern == 3) {
				pixels[p + 3] = center ? 20 : 19;
			} else if (p_pattern == 4) {
				pixels[p + 3] = ((x + y) % 2) ? 19 : 20;
			} else {
				pixels[p + 3] = p_rng.rand() % 256;
			}
		}
	}
	Ref<Image> img = Image::create_from_data(p_w, p_h, false, Image::FORMAT_RGBA8, data);
	if (p_mips) {
		REQUIRE(img->generate_mipmaps() == OK);
	}
	const Vector<uint8_t> source = img->get_data();
	const Vector<uint8_t> expected = legacy(source, p_w, p_h);
	img->fix_alpha_edges();
	CHECK(img->get_data() == expected);
	CHECK(img->has_mipmaps() == p_mips);
}

TEST_CASE("[Fork][Image] Alpha edge acceleration preserves exact base and mip bytes") {
	RandomPCG rng(513004);
	for (const Vector2i size : { Vector2i(1, 1), Vector2i(3, 4), Vector2i(17, 9), Vector2i(97, 83), Vector2i(256, 128), Vector2i(4096, 3), Vector2i(3, 4096) }) {
		for (int pattern = 0; pattern < 6; pattern++) {
			check_image(size.x, size.y, pattern, rng, false);
			if (size.x > 1 || size.y > 1) {
				check_image(size.x, size.y, pattern, rng, true);
			}
		}
	}
	for (int i = 0; i < 50; i++) {
		check_image(1 + rng.rand() % 53, 1 + rng.rand() % 47, 5, rng, false);
	}
}

TEST_CASE("[Fork][Image] Alpha edge square radius and threshold preserve row-major donor ties") {
	for (int dx = -5; dx <= 5; dx++) {
		for (int dy = -5; dy <= 5; dy++) {
			for (int alpha : { 19, 20, 21, 255 }) {
				Ref<Image> img = Image::create_empty(11, 11, false, Image::FORMAT_RGBA8);
				img->fill(Color(17.0f / 255, 0, 0, 0));
				img->set_pixel(5 + dx, 5 + dy, Color(201.0f / 255, 31.0f / 255, 77.0f / 255, alpha / 255.0f));
				const Vector<uint8_t> expected = legacy(img->get_data(), 11, 11);
				img->fix_alpha_edges();
				CHECK(img->get_data() == expected);
			}
		}
	}
	Ref<Image> rgb = Image::create_empty(5, 3, false, Image::FORMAT_RGB8);
	rgb->fill(Color(0.1f, 0.2f, 0.3f));
	const Vector<uint8_t> old = rgb->get_data();
	rgb->fix_alpha_edges();
	CHECK(rgb->get_data() == old);
	Ref<Image> empty;
	empty.instantiate();
	empty->fix_alpha_edges();
	CHECK(empty->is_empty());
}

} // namespace TestForkImageAlphaEdges
