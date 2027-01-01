/**************************************************************************/
/*  test_mathdot_terrain.h                                                */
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

#include "../mathdot_terrain.h"

#include "core/io/compression.h"
#include "core/math/random_pcg.h"
#include "tests/test_macros.h"

namespace TestMathdotTerrain {

static PackedFloat32Array make_noise(const Vector2i &p_size, uint64_t p_seed) {
	RandomPCG random(p_seed);
	PackedFloat32Array heights;
	heights.resize(p_size.x * p_size.y);
	for (int i = 0; i < heights.size(); i++) {
		heights.set(i, random.randf());
	}
	return heights;
}

// How many cells inside the map have no lower neighbor.
static int count_hollows(const Vector2i &p_size, const PackedFloat32Array &p_heights) {
	int hollows = 0;
	for (int y = 1; y < p_size.y - 1; y++) {
		for (int x = 1; x < p_size.x - 1; x++) {
			bool lower = false;
			for (int i = 0; i < 9; i++) {
				lower = lower || p_heights[(y + i / 3 - 1) * p_size.x + x + i % 3 - 1] < p_heights[y * p_size.x + x];
			}
			hollows += !lower;
		}
	}
	return hollows;
}

TEST_CASE("[Mathdot][Terrain] Rivers carry all water to the edge") {
	const Vector2i size(96, 80);
	const PackedFloat32Array noise = make_noise(size, 1);
	CHECK(count_hollows(size, noise) > 500);
	const PackedFloat32Array filled = MathdotTerrain::fill_hollows(size, noise);
	CHECK(count_hollows(size, filled) == 0);
	bool raised = true;
	for (int i = 0; i < noise.size(); i++) {
		raised = raised && filled[i] >= noise[i];
	}
	CHECK(raised);
	const bool unchanged = MathdotTerrain::fill_hollows(size, filled) == filled;
	CHECK(unchanged);

	const PackedFloat32Array soft = MathdotTerrain::carve_rivers(size, noise, 50, 0.1, 0.1, 0.02, 1.0);
	CHECK(count_hollows(size, soft) == 0);

	// Without soil creep, the slope must follow the area that drains through a cell: slope = uplift / (strength * sqrt(area)).
	const PackedFloat32Array land = MathdotTerrain::carve_rivers(size, noise, 3000, 0.1, 0.1, 0.0, 1.0);
	const PackedFloat32Array cells = MathdotTerrain::drained_cells(size, land);
	double edge_sum = 0.0;
	double worst = 0.0;
	for (int y = 0; y < size.y; y++) {
		for (int x = 0; x < size.x; x++) {
			const int i = y * size.x + x;
			if (x == 0 || y == 0 || x == size.x - 1 || y == size.y - 1) {
				edge_sum += cells[i];
				continue;
			}
			double steepest = 0.0;
			for (int j = 0; j < 9; j++) {
				const double distance = j % 2 == 0 ? Math::SQRT2 : 1.0;
				steepest = MAX(steepest, (land[i] - land[(y + j / 3 - 1) * size.x + x + j % 3 - 1]) / distance);
			}
			worst = MAX(worst, Math::abs(steepest * Math::sqrt(cells[i]) - 1.0));
		}
	}
	CHECK(edge_sum == doctest::Approx(size.x * size.y));
	CHECK(worst < 0.02);
}

TEST_CASE("[Mathdot][Terrain] The real hills are found in rough ground") {
	const Vector2i size(96, 96);
	RandomPCG random(3);
	for (int test = 0; test < 20; test++) {
		CAPTURE(test);
		LocalVector<Vector2> hills;
		while (hills.size() < 8) {
			const Vector2 hill(random.random(8.0, 88.0), random.random(8.0, 88.0));
			bool free = true;
			for (const Vector2 &other : hills) {
				free = free && other.distance_to(hill) > 24.0;
			}
			if (free) {
				hills.push_back(hill);
			}
		}
		PackedFloat32Array heights;
		for (int i = 0; i < size.x * size.y; i++) {
			double height = random.random(0.0, 0.15);
			for (uint32_t j = 0; j < hills.size(); j++) {
				height += (1.0 + 0.05 * j) * Math::exp(-hills[j].distance_squared_to(Vector2(i % size.x, i / size.x)) / 50.0);
			}
			heights.push_back(height);
		}
		const TypedArray<Dictionary> peaks = MathdotTerrain::find_peaks(size, heights, 0.35);
		REQUIRE(peaks.size() == 8);
		for (int i = 0; i < 8; i++) {
			const Dictionary peak = peaks[i];
			double nearest = 100.0;
			for (const Vector2 &hill : hills) {
				nearest = MIN(nearest, hill.distance_to((Vector2i)peak["cell"]));
			}
			CHECK(nearest < 5.0);
			const Vector2i pass = peak["pass"];
			if (i == 0) {
				CHECK(pass == Vector2i(-1, -1));
			} else {
				CHECK((double)peak["height"] - heights[pass.y * size.x + pass.x] == doctest::Approx((double)peak["prominence"]));
			}
		}
		CHECK(MathdotTerrain::find_peaks(size, heights, 0.0).size() > 100);
	}
}

TEST_CASE("[Mathdot][Terrain] Compressed heights keep their cliffs, and the promised error") {
	for (const Vector2i &size : { Vector2i(256, 256), Vector2i(77, 200), Vector2i(1, 9), Vector2i(1, 1), Vector2i(300, 2) }) {
		CAPTURE(size.x);
		PackedFloat32Array heights;
		for (int i = 0; i < size.x * size.y; i++) {
			const double x = i % size.x;
			const double y = i / size.x;
			heights.push_back(100.0 * Math::sin(x * 0.03) * Math::cos(y * 0.021) + 3.0 * Math::sin(x * 0.31 + y * 0.17) + (x + 0.4 * y > 150.0 ? 60.0 : 0.0));
		}
		const PackedByteArray data = MathdotTerrain::compress_heights(size, heights, 0.05);
		const Dictionary full = MathdotTerrain::decompress_heights(data, 0);
		REQUIRE((Vector2i)full["size"] == size);
		const PackedFloat32Array loaded = full["heights"];
		double worst = 0.0;
		for (int i = 0; i < heights.size(); i++) {
			worst = MAX(worst, (double)Math::abs(loaded[i] - heights[i]));
		}
		CHECK(worst < 0.0501);
		if (size.x == 256) {
			// Against the same whole numbers, packed the same way without wavelets.
			PackedByteArray plain;
			plain.resize(heights.size() * 2);
			for (int i = 0; i < heights.size(); i++) {
				const int value = (int)Math::round((heights[i] + 200.0) / 0.1);
				plain.set(i, value);
				plain.set(i + heights.size(), value >> 8);
			}
			PackedByteArray packed;
			packed.resize(Compression::get_max_compressed_buffer_size(plain.size(), Compression::MODE_ZSTD));
			const int64_t plain_size = Compression::compress(packed.ptrw(), plain.ptr(), plain.size(), Compression::MODE_ZSTD);
			INFO(vformat("%d bytes with wavelets, %d without.", data.size(), plain_size).utf8().get_data());
			CHECK(data.size() < plain_size * 0.7);

			// A coarse version is close to the average of the cells that it stands for.
			const Dictionary coarse = MathdotTerrain::decompress_heights(data, 2);
			REQUIRE((Vector2i)coarse["size"] == Vector2i(64, 64));
			CHECK((int)coarse["cell_scale"] == 4);
			const PackedFloat32Array small = coarse["heights"];
			double error = 0.0;
			for (int i = 0; i < small.size(); i++) {
				error += Math::abs(small[i] - heights[(i / 64) * 4 * 256 + (i % 64) * 4]) / small.size();
			}
			CHECK(error < 3.0);
		}
	}
	ERR_PRINT_OFF;
	CHECK(MathdotTerrain::decompress_heights(PackedByteArray(), 0).is_empty());
	PackedByteArray damaged = MathdotTerrain::compress_heights(Vector2i(16, 16), make_noise(Vector2i(16, 16), 0), 0.01);
	damaged.resize(damaged.size() - 5);
	CHECK(MathdotTerrain::decompress_heights(damaged, 0).is_empty());
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Terrain] Spots and stripes have the spacing that was asked for") {
	for (const double stripes : { 0.0, 0.25, 0.5, 0.75, 1.0 }) {
		for (const double spacing : { 10.0, 30.0 }) {
			CAPTURE(stripes);
			CAPTURE(spacing);
			const int size = (int)spacing * 16;
			const PackedFloat32Array pattern = MathdotTerrain::skin_pattern(Vector2i(size, size), spacing, stripes, 4);
			REQUIRE(pattern.size() == size * size);
			// Find how strong each wave is that fits into the map, with a slow but simple transform.
			double mean = 0.0;
			for (const float value : pattern) {
				mean += value / pattern.size();
			}
			double weight = 0.0;
			double waves = 0.0;
			const int coarse = size / 80;
			for (int ky = 0; ky < 30; ky++) {
				for (int kx = -29; kx < 30; kx++) {
					double real = 0.0;
					double imaginary = 0.0;
					for (int y = 0; y < size; y += coarse) {
						for (int x = 0; x < size; x += coarse) {
							const double angle = Math::TAU * (kx * x + ky * y) / size;
							real += (pattern[y * size + x] - mean) * Math::cos(angle);
							imaginary += (pattern[y * size + x] - mean) * Math::sin(angle);
						}
					}
					const double strength = Math::pow(real * real + imaginary * imaginary, 2.0);
					weight += strength;
					waves += strength * Math::sqrt((double)(kx * kx + ky * ky));
				}
			}
			const double measured = size / (waves / weight);
			INFO("spacing ", measured);
			CHECK(measured == doctest::Approx(spacing).epsilon(0.05));
		}
	}
	// It can be put side by side without a seam.
	const PackedFloat32Array pattern = MathdotTerrain::skin_pattern(Vector2i(100, 60), 20.0, 0.5, 1);
	REQUIRE(pattern.size() == 6000);
	double inside = 0.0;
	double seam = 0.0;
	for (int y = 0; y < 60; y++) {
		seam += Math::abs(pattern[y * 100] - pattern[y * 100 + 99]) / 60;
		for (int x = 1; x < 100; x++) {
			inside += Math::abs(pattern[y * 100 + x] - pattern[y * 100 + x - 1]) / (60 * 99);
		}
	}
	CHECK(seam < inside * 1.6);
}

TEST_CASE("[Mathdot][Wind] Wind goes around buildings and never into them") {
	const Vector2i size(48, 64);
	PackedByteArray walls;
	walls.resize_initialized(size.x * size.y);
	for (const Rect2i &house : { Rect2i(8, 10, 10, 6), Rect2i(24, 8, 8, 14), Rect2i(10, 30, 6, 20), Rect2i(28, 36, 12, 8), Rect2i(40, 50, 8, 14) }) {
		for (int y = house.position.y; y < house.get_end().y; y++) {
			for (int x = house.position.x; x < house.get_end().x; x++) {
				walls.set(y * size.x + x, 1);
			}
		}
	}
	Ref<MathdotWind> wind;
	wind.instantiate();
	wind->setup(size, 2.0, walls);
	const Vector2 blow(3.0, -1.0);
	double leak = 0.0;
	double through_walls = 0.0;
	double fastest = 0.0;
	for (int y = 0; y < size.y; y++) {
		for (int x = 0; x < size.x; x++) {
			const Vector2 corner = Vector2(x, y) * 2.0;
			const double e = 0.0001;
			const double in_x = wind->sample(corner + Vector2(e, 1), blow).x;
			const double out_x = wind->sample(corner + Vector2(2.0 - e, 1), blow).x;
			const double in_y = wind->sample(corner + Vector2(1, e), blow).y;
			const double out_y = wind->sample(corner + Vector2(1, 2.0 - e), blow).y;
			if (walls[y * size.x + x]) {
				through_walls = MAX(through_walls, MAX(MAX(Math::abs(in_x), Math::abs(out_x)), MAX(Math::abs(in_y), Math::abs(out_y))));
			} else {
				leak = MAX(leak, Math::abs(out_x - in_x + out_y - in_y));
				fastest = MAX(fastest, wind->sample(corner + Vector2(1, 1), blow).length());
			}
		}
	}
	CHECK(leak < 1e-5);
	CHECK(through_walls < 1e-5);
	CHECK(fastest > blow.length() * 1.2); // It has to hurry between the houses.
	CHECK(wind->sample(Vector2(-10, 5), blow) == blow);

	// Leaves that drift with the wind.
	RandomPCG random(6);
	int hits = 0;
	for (int leaf = 0; leaf < 1000; leaf++) {
		Vector2 at(random.random(0.0, 96.0), random.random(0.0, 128.0));
		if (walls[(int)(at.y / 2.0) * size.x + (int)(at.x / 2.0)]) {
			continue;
		}
		for (int step = 0; step < 2000; step++) {
			at += wind->sample(at, blow) * 0.02;
			if (at.x < 0.0 || at.y < 0.0 || at.x >= 96.0 || at.y >= 128.0) {
				break;
			}
			if (walls[(int)(at.y / 2.0) * size.x + (int)(at.x / 2.0)]) {
				hits++;
				break;
			}
		}
	}
	CHECK(hits == 0);
	const Color pixel = wind->make_image()->get_pixel(20, 20);
	CHECK((Vector2(pixel.r, pixel.g) * blow.x + Vector2(pixel.b, pixel.a) * blow.y).distance_to(wind->sample(Vector2(41, 41), blow)) < 0.01);
}

} // namespace TestMathdotTerrain
