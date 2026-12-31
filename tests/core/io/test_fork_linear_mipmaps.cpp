/**************************************************************************/
/*  test_fork_linear_mipmaps.cpp                                          */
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

TEST_FORCE_LINK(test_fork_linear_mipmaps)

#include "core/io/image.h"
#include "core/math/random_pcg.h"

namespace TestForkLinearMipmaps {

// Called by name so that this file also compiles, and fails, on an engine without the option.
static void generate(const Ref<Image> &p_image, bool p_linear_light, bool p_renormalize = false) {
	p_image->call("generate_mipmaps", p_renormalize, false, 0.5f, p_linear_light);
}

static Color average_light(const Ref<Image> &p_image, int p_level) {
	const Ref<Image> level = p_level ? p_image->get_image_from_mipmap(p_level) : p_image;
	double r = 0, g = 0, b = 0;
	for (int y = 0; y < level->get_height(); y++) {
		for (int x = 0; x < level->get_width(); x++) {
			const Color c = level->get_pixel(x, y).srgb_to_linear();
			r += c.r;
			g += c.g;
			b += c.b;
		}
	}
	const double count = level->get_width() * level->get_height();
	return Color(r / count, g / count, b / count);
}

TEST_CASE("[Fork][Image] Linear light mipmaps keep the average brightness") {
	RandomPCG rng(6);
	for (const Image::Format format : { Image::FORMAT_L8, Image::FORMAT_RGB8, Image::FORMAT_RGBA8 }) {
		Ref<Image> image = Image::create_empty(64, 64, false, format);
		for (int y = 0; y < 64; y++) {
			for (int x = 0; x < 64; x++) {
				const float v = (x + y) % 2;
				image->set_pixel(x, y, format == Image::FORMAT_L8 ? Color(v, v, v) : Color(v, rng.randf(), x / 63.0f));
			}
		}
		const Color expected = average_light(image, 0).linear_to_srgb();
		generate(image, true);
		REQUIRE(image->get_mipmap_count() == 6);
		for (int i = 1; i <= 6; i++) {
			const Color got = average_light(image, i).linear_to_srgb();
			CHECK(Math::abs(got.r - expected.r) <= 1.0f / 255.0f);
			CHECK(Math::abs(got.g - expected.g) <= 1.0f / 255.0f);
			CHECK(Math::abs(got.b - expected.b) <= 1.0f / 255.0f);
		}
		CHECK(image->get_image_from_mipmap(1)->get_pixel(0, 0).get_r8() == 188);
	}
}

TEST_CASE("[Fork][Image] Linear light mipmaps ignore the colour of transparent pixels") {
	Ref<Image> image = Image::create_empty(4, 4, false, Image::FORMAT_RGBA8);
	for (int y = 0; y < 4; y++) {
		for (int x = 0; x < 4; x++) {
			image->set_pixel(x, y, (x + y) % 2 ? Color(1, 0, 0, 1) : Color(0, 1, 0, 0));
		}
	}
	generate(image, true);
	for (int i = 1; i <= 2; i++) {
		const Color c = image->get_image_from_mipmap(i)->get_pixel(0, 0);
		CHECK(c.get_r8() == 255);
		CHECK(c.get_g8() == 0);
		CHECK(c.get_a8() == 128);
	}
}

TEST_CASE("[Fork][Image] Linear light mipmaps are opt-in") {
	Ref<Image> image = Image::create_empty(16, 8, false, Image::FORMAT_RGB8);
	RandomPCG rng(8);
	for (int y = 0; y < 8; y++) {
		for (int x = 0; x < 16; x++) {
			image->set_pixel(x, y, Color(rng.randf(), rng.randf(), rng.randf()));
		}
	}
	Ref<Image> plain = image->duplicate();
	Ref<Image> off = image->duplicate();
	plain->generate_mipmaps();
	generate(off, false);
	CHECK(plain->get_data() == off->get_data());
	// Normal maps are not light, so renormalizing wins.
	Ref<Image> normal_plain = image->duplicate();
	Ref<Image> normal_linear = image->duplicate();
	normal_plain->generate_mipmaps(true);
	generate(normal_linear, true, true);
	CHECK(normal_plain->get_data() == normal_linear->get_data());
}

} // namespace TestForkLinearMipmaps
