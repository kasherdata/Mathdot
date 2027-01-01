/**************************************************************************/
/*  test_mathdot_stained_glass.h                                          */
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

#include "../mathdot_stained_glass.h"

#include "tests/test_macros.h"

namespace TestMathdotStainedGlass {

static Transform3D make_glass(real_t p_turn) {
	return Transform3D(Basis(Vector3(0, 1, 0), p_turn), Vector3(3, 5, -7));
}

static Vector3 sun_from(real_t p_elevation, real_t p_azimuth) {
	const real_t e = Math::deg_to_rad(p_elevation), a = Math::deg_to_rad(p_azimuth);
	return Vector3(Math::cos(e) * Math::sin(a), -Math::sin(e), Math::cos(e) * Math::cos(a)); // Azimuth 0 shines along +Z.
}

TEST_CASE("[Mathdot][StainedGlass] Colors land where parallel sun rays put them") {
	// A window of 4 by 8 colored fields, so that every color can be told from the others.
	constexpr int W = 4, H = 8;
	Vector<uint8_t> bytes;
	bytes.resize(W * H * 3 * sizeof(float));
	float *pixels = reinterpret_cast<float *>(bytes.ptrw());
	for (int i = 0; i < W * H; i++) {
		pixels[i * 3 + 0] = (i % W + 1) / (float)W;
		pixels[i * 3 + 1] = (i / W + 1) / (float)H;
		pixels[i * 3 + 2] = (i % 3) * 0.5f;
	}
	const Ref<Image> source = Image::create_from_data(W, H, false, Image::FORMAT_RGBF, bytes);
	const Vector2 size(1.4, 3.6);
	const real_t spacing = 2.6;
	constexpr int N = 512;

	for (const int columns : { 1, 2, 5 }) {
		for (const Vector2 &angles : { Vector2(35, 0), Vector2(20, 50), Vector2(60, -35) }) {
			const Transform3D glass = make_glass(0.7);
			const Vector3 sun = glass.basis.xform(sun_from(angles.x, angles.y));
			MathdotStainedGlass::View view;
			REQUIRE(MathdotStainedGlass::make_view(glass, size, columns, spacing, 3.4, sun, 0.0, view));
			const Ref<Image> picture = MathdotStainedGlass::make_picture(source, glass, size, columns, spacing, view, N);

			real_t worst = 0.0;
			bool inside_cone = true;
			for (int column = 0; column < columns; column++) {
				for (int i = 0; i < W * H; i++) {
					// The middle of a field, followed along the sun to the floor.
					const Vector3 local((column - (columns - 1) * 0.5) * spacing + ((i % W + 0.5) / W - 0.5) * size.x, (0.5 - (i / W + 0.5) / H) * size.y, 0.0);
					const Vector3 floor = glass.xform(local) + sun * view.floor_distance;
					// Where the light projects that point. The light opens a little, which the picture has to allow for.
					const Vector3 seen = view.light.affine_inverse().xform(floor);
					const real_t reach = -seen.z * Math::tan(Math::deg_to_rad(view.angle));
					const Vector2 uv(0.5 + 0.5 * seen.x / reach, 0.5 - 0.5 * seen.y / reach);
					inside_cone = inside_cone && Vector2(seen.x, seen.y).length() < reach * 0.97;
					const Color found = picture->get_pixel(uv.x * N, uv.y * N).srgb_to_linear();
					worst = MAX(worst, (real_t)MAX(MAX(Math::abs(found.r - pixels[i * 3]), Math::abs(found.g - pixels[i * 3 + 1])), Math::abs(found.b - pixels[i * 3 + 2])));
				}
			}
			CHECK(inside_cone);
			CHECK(worst < 0.02);

			// No light between the panes, or beside them.
			if (columns > 1) {
				const Vector3 seen = view.light.affine_inverse().xform(glass.xform(Vector3(columns % 2 ? spacing * 0.5 : 0.0, 0, 0)) + sun * view.floor_distance);
				const real_t reach = -seen.z * Math::tan(Math::deg_to_rad(view.angle));
				CHECK(picture->get_pixel((0.5 + 0.5 * seen.x / reach) * N, (0.5 - 0.5 * seen.y / reach) * N).get_luminance() == 0.0f);
			}
			CHECK(picture->get_pixel(0, 0).get_luminance() == 0.0f);
		}
	}
}

TEST_CASE("[Mathdot][StainedGlass] The size of the sun softens edges and keeps the light") {
	const Transform3D glass = make_glass(0.0);
	const Vector3 sun = sun_from(35, 20);
	double totals[2] = {};
	int half_lit[2] = {};
	for (int soft = 0; soft < 2; soft++) {
		MathdotStainedGlass::View view;
		REQUIRE(MathdotStainedGlass::make_view(glass, Vector2(1, 2), 1, 2.0, 3.0, sun, Math::deg_to_rad(soft ? 1.0 : 0.0), view));
		const Ref<Image> picture = MathdotStainedGlass::make_picture(Ref<Image>(), glass, Vector2(1, 2), 1, 2.0, view, 256);
		for (int y = 0; y < 256; y++) {
			for (int x = 0; x < 256; x++) {
				const float c = picture->get_pixel(x, y).srgb_to_linear().g;
				totals[soft] += c * view.half_size * view.half_size;
				half_lit[soft] += c > 0.1f && c < 0.9f;
			}
		}
	}
	CHECK(totals[1] == doctest::Approx(totals[0]).epsilon(0.01));
	CHECK(half_lit[1] > half_lit[0] * 4);
}

TEST_CASE("[Mathdot][StainedGlass] Only a sun that shines into the room lights it") {
	MathdotStainedGlass::View view;
	const Transform3D glass = make_glass(0.0);
	CHECK(MathdotStainedGlass::make_view(glass, Vector2(1, 2), 1, 2.0, 2.0, sun_from(35, 0), 0.01, view));
	CHECK(MathdotStainedGlass::make_view(glass, Vector2(1, 2), 1, 2.0, 2.0, Vector3(0.0, -0.02, 1.0), 0.01, view)); // On the horizon.
	CHECK(Math::is_finite(view.angle));
	CHECK(view.angle < 5.0);
	CHECK_FALSE(MathdotStainedGlass::make_view(glass, Vector2(1, 2), 1, 2.0, 2.0, sun_from(35, 180), 0.01, view));
	CHECK_FALSE(MathdotStainedGlass::make_view(glass, Vector2(1, 2), 1, 2.0, 2.0, sun_from(35, 90), 0.01, view));
	CHECK_FALSE(MathdotStainedGlass::make_view(glass, Vector2(1, 2), 1, 2.0, 2.0, Vector3(0, -1, 0), 0.01, view));
}

TEST_CASE("[Mathdot][StainedGlass] Glass lets less of a slanting sun through") {
	CHECK(MathdotStainedGlass::glass_transmission(1.0) == doctest::Approx(1.0));
	CHECK(MathdotStainedGlass::glass_transmission(0.0) == doctest::Approx(0.0));
	CHECK(MathdotStainedGlass::glass_transmission(Math::cos(Math::deg_to_rad(60.0))) == doctest::Approx(0.915).epsilon(0.01));
	real_t last = 0.0;
	for (int i = 1; i <= 100; i++) {
		const real_t now = MathdotStainedGlass::glass_transmission(i * 0.01);
		CHECK(now >= last - 0.001);
		last = now;
	}
}

TEST_CASE("[Mathdot][StainedGlass] The wall keeps back a share of the daylight") {
	CHECK(MathdotStainedGlass::wall_transmission(Vector2(3, 5), 0.0) == 1.0);
	CHECK(MathdotStainedGlass::wall_transmission(Vector2(1, 1), 1.0) == doctest::Approx(0.1998).epsilon(0.001)); // Two faces of a cube.
	CHECK(MathdotStainedGlass::wall_transmission(Vector2(3, 5), 0.45) == doctest::Approx(0.797).epsilon(0.002));
	CHECK(MathdotStainedGlass::wall_transmission(Vector2(3, 5), 0.45) == doctest::Approx(MathdotStainedGlass::wall_transmission(Vector2(5, 3), 0.45)));
}

TEST_CASE("[Mathdot][StainedGlass] A window passes on the part of the sky that it sees") {
	const Ref<Image> even = Image::create_empty(64, 32, false, Image::FORMAT_RGBAF);
	even->fill(Color(0.5, 1.0, 2.0));
	const Ref<Image> halves = Image::create_empty(64, 32, false, Image::FORMAT_RGBAF); // Bright above, dark below.
	halves->fill_rect(Rect2i(0, 0, 64, 16), Color(1, 1, 1));
	const Vector3 no_sun(0, 0, 0);
	const Vector3 side(0, 0, -1);
	for (const Vector3 &outward : { side, Vector3(0, 1, 0), Vector3(1, 0, 0), Vector3(0.6, 0.8, 0) }) {
		const Vector3 seen = MathdotStainedGlass::sky_through_glass(even, outward, no_sun, 0.5);
		CHECK(seen.y == doctest::Approx(0.92).epsilon(0.02)); // The reflections of the glass.
		CHECK(seen.x == doctest::Approx(seen.y * 0.5));
		CHECK(seen.z == doctest::Approx(seen.y * 2.0));
	}
	const real_t up = MathdotStainedGlass::sky_through_glass(halves, Vector3(0, 1, 0), no_sun, 1.0).x;
	CHECK(MathdotStainedGlass::sky_through_glass(halves, side, no_sun, 1.0).x == doctest::Approx(up * 0.5).epsilon(0.05));
	CHECK(MathdotStainedGlass::sky_through_glass(halves, side, no_sun, 0.0).x == doctest::Approx(up).epsilon(0.02));
	CHECK(MathdotStainedGlass::sky_through_glass(halves, Vector3(0, -1, 0), no_sun, 0.5).x < 0.02);

	// The sun's disk has a light of its own.
	halves->fill_rect(Rect2i(0, 7, 1, 2), Color(5000, 5000, 5000));
	const real_t theta = 7.5 * Math::PI / 32.0;
	const Vector3 to_sun(0, Math::cos(theta), -Math::sin(theta));
	CHECK(MathdotStainedGlass::sky_through_glass(halves, side, to_sun, 0.0).x == doctest::Approx(up).epsilon(0.02));
}

TEST_CASE("[Mathdot][StainedGlass] Only a sun outside lights up the glass") {
	const Vector3 sun(1, 0.9, 0.8);
	CHECK(MathdotStainedGlass::sun_in_glass(sun, -0.5, 0.3) == Vector3());
	CHECK(MathdotStainedGlass::sun_in_glass(sun, 1.0, 0.3).is_equal_approx(sun * 0.3));
	CHECK(MathdotStainedGlass::sun_in_glass(sun, 0.01, 0.3).x < 0.001);
}

TEST_CASE("[Mathdot][StainedGlass] The panes that stop the white sun never stop their own light") {
	MathdotStainedGlass *glass = memnew(MathdotStainedGlass);
	glass->set_shadow_caster_mask(0xFFFFFFFF);
	CHECK(glass->get_shadow_caster_mask() == (0xFFFFFFFF & ~MathdotStainedGlass::PANE_LAYER));
	glass->set_columns(0);
	CHECK(glass->get_columns() == 1);
	glass->set_size(Vector2(0, -1));
	CHECK(glass->get_size().x > 0);
	CHECK(glass->get_size().y > 0);
	memdelete(glass);
}

} // namespace TestMathdotStainedGlass
