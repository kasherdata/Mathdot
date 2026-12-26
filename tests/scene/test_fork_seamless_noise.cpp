/**************************************************************************/
/*  test_fork_seamless_noise.cpp                                          */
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

TEST_FORCE_LINK(test_fork_seamless_noise)

#include "modules/modules_enabled.gen.h"

#ifdef MODULE_NOISE_ENABLED

#include "modules/noise/fastnoise_lite.h"

namespace TestForkSeamlessNoise {

struct Spread {
	double sum = 0.0;
	double squares = 0.0;
	double count = 0.0;
	void add(double p_v) {
		sum += p_v;
		squares += p_v * p_v;
		count += 1.0;
	}
	double deviation() const { return std::sqrt(squares / count - (sum / count) * (sum / count)); }
};

TEST_CASE("[Fork][Noise] Seamless images keep their contrast") {
	for (const FastNoiseLite::NoiseType type : { FastNoiseLite::TYPE_SIMPLEX_SMOOTH, FastNoiseLite::TYPE_VALUE, FastNoiseLite::TYPE_PERLIN }) {
		Ref<FastNoiseLite> noise;
		noise.instantiate();
		noise->set_noise_type(type);
		noise->set_frequency(0.06);
		noise->set_fractal_type(FastNoiseLite::FRACTAL_NONE);
		Spread band, corner, rest;
		for (int seed = 0; seed < 50; seed++) {
			noise->set_seed(seed);
			const Ref<Image> image = noise->get_seamless_image(256, 256, false, false, 0.25, false);
			const Vector<uint8_t> data = image->get_data();
			for (int y = 0; y < 120; y++) {
				for (int x = 157; x < 164; x++) {
					band.add(data[y * 256 + x]);
				}
				for (int x = 20; x < 100; x += 4) {
					rest.add(data[y * 256 + x]);
				}
			}
			for (int y = 152; y < 168; y++) {
				for (int x = 152; x < 168; x++) {
					corner.add(data[y * 256 + x]);
				}
			}
		}
		CHECK(band.deviation() / rest.deviation() == doctest::Approx(1.0).epsilon(0.05));
		CHECK(corner.deviation() / rest.deviation() == doctest::Approx(1.0).epsilon(0.1));
	}
}

TEST_CASE("[Fork][Noise] Seamless 3D images keep their contrast across depth") {
	Ref<FastNoiseLite> noise;
	noise.instantiate();
	noise->set_noise_type(FastNoiseLite::TYPE_SIMPLEX_SMOOTH);
	noise->set_frequency(0.12);
	noise->set_fractal_type(FastNoiseLite::FRACTAL_NONE);
	Spread band, rest;
	for (int seed = 0; seed < 12; seed++) {
		noise->set_seed(seed);
		const TypedArray<Image> slices = noise->get_seamless_image_3d(64, 64, 48, false, 0.25, false);
		for (int z = 0; z < 48; z++) {
			const bool in_band = z >= 29 && z <= 31;
			if (!in_band && z >= 22) {
				continue;
			}
			const Vector<uint8_t> data = Ref<Image>(slices[z])->get_data();
			for (int y = 0; y < 30; y++) {
				for (int x = 0; x < 30; x++) {
					(in_band ? band : rest).add(data[y * 64 + x]);
				}
			}
		}
	}
	CHECK(band.deviation() / rest.deviation() == doctest::Approx(1.0).epsilon(0.08));
}

TEST_CASE("[Fork][Noise] Seamless images still wrap") {
	Ref<FastNoiseLite> noise;
	noise.instantiate();
	noise->set_noise_type(FastNoiseLite::TYPE_SIMPLEX_SMOOTH);
	noise->set_frequency(0.02);
	noise->set_fractal_type(FastNoiseLite::FRACTAL_NONE);
	for (const double skirt : { 0.05, 0.1, 0.5, 1.0 }) {
		const Ref<Image> image = noise->get_seamless_image(128, 128, false, false, skirt, false);
		const Vector<uint8_t> data = image->get_data();
		int inside = 0, across = 0;
		for (int i = 0; i < 128; i++) {
			for (int j = 0; j < 127; j++) {
				inside = MAX(inside, Math::abs(data[i * 128 + j] - data[i * 128 + j + 1]));
				inside = MAX(inside, Math::abs(data[j * 128 + i] - data[(j + 1) * 128 + i]));
			}
			across = MAX(across, Math::abs(data[i * 128] - data[i * 128 + 127]));
			across = MAX(across, Math::abs(data[i] - data[127 * 128 + i]));
		}
		CHECK_MESSAGE(across <= inside, vformat("Skirt %f: step over the edge %d, inside %d.", skirt, across, inside));
		CHECK(inside < 60);
	}
}

} // namespace TestForkSeamlessNoise

#endif // MODULE_NOISE_ENABLED
