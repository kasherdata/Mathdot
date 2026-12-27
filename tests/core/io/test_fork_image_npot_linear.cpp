/**************************************************************************/
/*  test_fork_image_npot_linear.cpp                                     */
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

TEST_FORCE_LINK(test_fork_image_npot_linear)

#include "core/io/image.h"
#include "core/math/random_pcg.h"

namespace TestForkImageNPOTLinear {

static Color mean_premult_linear(const Ref<Image> &p_image) {
	double sum[4] = {};
	for (int y = 0; y < p_image->get_height(); y++) {
		for (int x = 0; x < p_image->get_width(); x++) {
			const Color px = p_image->get_pixel(x, y);
			const Color light = px.srgb_to_linear();
			sum[0] += light.r * px.a;
			sum[1] += light.g * px.a;
			sum[2] += light.b * px.a;
			sum[3] += px.a;
		}
	}
	const double n = double(p_image->get_width()) * p_image->get_height();
	return Color(sum[0] / n, sum[1] / n, sum[2] / n, sum[3] / n);
}

TEST_CASE("[Fork][Image] Exact NPOT linear-light mips conserve outer texel light") {
	for (const Vector2i size : { Vector2i(3, 1), Vector2i(1, 3), Vector2i(5, 3), Vector2i(7, 7), Vector2i(8, 8) }) {
		Ref<Image> image = Image::create_empty(size.x, size.y, false, Image::FORMAT_RGBA8);
		image->fill(Color(0, 0, 0, 1));
		for (int y = 0; y < size.y; y++) {
			image->set_pixel(size.x - 1, y, Color(1, 0, 0, 1));
		}
		const float expected = 1.0f / size.x;
		Ref<Image> legacy = image->duplicate();
		REQUIRE(legacy->generate_mipmaps(false, false, 0.5f, true) == OK);
		REQUIRE(image->generate_mipmaps(false, false, 0.5f, true, true) == OK);
		for (int l = 1; l <= image->get_mipmap_count(); l++) {
			CHECK(Math::abs(mean_premult_linear(image->get_image_from_mipmap(l)).r - expected) < 0.005f);
		}
		if (size == Vector2i(8, 8)) {
			CHECK(image->get_data() == legacy->get_data());
		}
		if (size.x == 3 || size.x == 5 || size.x == 7) {
			CHECK(mean_premult_linear(legacy->get_image_from_mipmap(1)).r == 0.0f);
		}
	}
}

TEST_CASE("[Fork][Image] Exact NPOT linear-light mips conserve premultiplied color and alpha") {
	RandomPCG rng(57319);
	for (int n = 0; n < 40; n++) {
		const int w = 1 + rng.rand() % 31;
		const int h = 1 + rng.rand() % 31;
		Ref<Image> img = Image::create_empty(w, h, false, Image::FORMAT_RGBA8);
		for (int y = 0; y < h; y++) {
			for (int x = 0; x < w; x++) {
				img->set_pixel(x, y, Color(rng.randf(), rng.randf(), rng.randf(), n % 7 == 0 ? 0.0f : (n % 11 == 0 ? 1.0f : rng.randf())));
			}
		}
		const Color ref = mean_premult_linear(img);
		Ref<Image> legacy = img->duplicate();
		Ref<Image> exact_off = img->duplicate();
		REQUIRE(legacy->generate_mipmaps(false, false, 0.5f, false) == OK);
		REQUIRE(exact_off->generate_mipmaps(false, false, 0.5f, false, true) == OK);
		CHECK(exact_off->get_data() == legacy->get_data());
		REQUIRE(img->generate_mipmaps(false, false, 0.5f, true, true) == OK);
		for (int l = 1; l <= img->get_mipmap_count(); l++) {
			const Color proxy = mean_premult_linear(img->get_image_from_mipmap(l));
			CHECK(Math::abs(proxy.r - ref.r) < 0.005f);
			CHECK(Math::abs(proxy.g - ref.g) < 0.005f);
			CHECK(Math::abs(proxy.b - ref.b) < 0.005f);
			CHECK(Math::abs(proxy.a - ref.a) < 0.0021f);
		}
	}
}

TEST_CASE("[Fork][Image] Exact NPOT color option leaves incompatible mip paths unchanged") {
	Ref<Image> source = Image::create_empty(5, 3, false, Image::FORMAT_RGBA8);
	source->fill(Color(0.5f, 0.5f, 1.0f, 0.25f));
	source->set_pixel(4, 2, Color(1.0f, 0.5f, 0.5f, 0.8f));
	for (const bool alpha_coverage : { false, true }) {
		Ref<Image> a = source->duplicate();
		Ref<Image> b = source->duplicate();
		const bool renormalize = !alpha_coverage;
		REQUIRE(a->generate_mipmaps(renormalize, alpha_coverage, 0.5f, true, false) == OK);
		REQUIRE(b->generate_mipmaps(renormalize, alpha_coverage, 0.5f, true, true) == OK);
		CHECK(a->get_data() == b->get_data());
	}
	Ref<Image> transparent = Image::create_empty(3, 1, false, Image::FORMAT_RGBA8);
	transparent->fill(Color(0, 0, 0, 0));
	transparent->set_pixel(2, 0, Color(1, 0, 0, 0));
	REQUIRE(transparent->generate_mipmaps(false, false, 0.5f, true, true) == OK);
	const Color c = transparent->get_image_from_mipmap(1)->get_pixel(0, 0);
	CHECK(c.a == 0.0f);
	CHECK(Math::abs(c.srgb_to_linear().r - 1.0f / 3.0f) < 0.005f);
}

} // namespace TestForkImageNPOTLinear
