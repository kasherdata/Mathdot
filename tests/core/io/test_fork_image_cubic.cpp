/**************************************************************************/
/*  test_fork_image_cubic.cpp                                             */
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

TEST_FORCE_LINK(test_fork_image_cubic)

#include "core/io/image.h"
#include "core/math/random_pcg.h"

namespace TestForkImageCubic {

TEST_CASE("[Fork][Image] Cubic resize interpolates half-float images") {
	RandomPCG rng(4);
	Ref<Image> full = Image::create_empty(16, 16, false, Image::FORMAT_RGBAF);
	for (int y = 0; y < 16; y++) {
		for (int x = 0; x < 16; x++) {
			full->set_pixel(x, y, Color(rng.randf(), rng.randf() * 4.0f, x / 16.0f, 1.0f));
		}
	}
	Ref<Image> half = full->duplicate();
	half->convert(Image::FORMAT_RGBAH);
	for (const int size : { 5, 11, 32, 40 }) {
		Ref<Image> a = full->duplicate();
		Ref<Image> b = half->duplicate();
		a->resize(size, size, Image::INTERPOLATE_CUBIC);
		b->resize(size, size, Image::INTERPOLATE_CUBIC);
		float worst = 0.0f;
		for (int y = 0; y < size; y++) {
			for (int x = 0; x < size; x++) {
				const Color d = a->get_pixel(x, y) - b->get_pixel(x, y);
				worst = MAX(worst, MAX(Math::abs(d.r), MAX(Math::abs(d.g), MAX(Math::abs(d.b), Math::abs(d.a)))));
			}
		}
		CHECK_MESSAGE(worst < 0.005f, vformat("Size %d, worst difference %f.", size, worst));
	}
}

TEST_CASE("[Fork][Image] Cubic resize filters out detail it can't keep") {
	Ref<Image> stripes = Image::create_empty(256, 256, false, Image::FORMAT_L8);
	for (int y = 0; y < 256; y++) {
		for (int x = 0; x < 256; x++) {
			const float v = 0.5f + 0.5f * Math::sin(x * 2.3f + y * 0.9f);
			stripes->set_pixel(x, y, Color(v, v, v));
		}
	}
	stripes->resize(32, 32, Image::INTERPOLATE_CUBIC);
	float low = 1.0f, high = 0.0f;
	for (int y = 2; y < 30; y++) {
		for (int x = 2; x < 30; x++) {
			const float v = stripes->get_pixel(x, y).r;
			low = MIN(low, v);
			high = MAX(high, v);
		}
	}
	CHECK_MESSAGE(high - low < 0.02f, vformat("Left-over contrast %f.", high - low));
	CHECK(low == doctest::Approx(0.5).epsilon(0.02));
}

TEST_CASE("[Fork][Image] Cubic resize keeps flat images flat") {
	for (const int size : { 3, 17, 64, 100 }) {
		Ref<Image> flat = Image::create_empty(64, 64, false, Image::FORMAT_RGBA8);
		flat->fill(Color::from_rgba8(200, 100, 50, 255));
		flat->resize(size, size * 2, Image::INTERPOLATE_CUBIC);
		int wrong = 0;
		for (int y = 0; y < size * 2; y++) {
			for (int x = 0; x < size; x++) {
				wrong += flat->get_pixel(x, y) != Color::from_rgba8(200, 100, 50, 255);
			}
		}
		CHECK(wrong == 0);
	}
}

} // namespace TestForkImageCubic
