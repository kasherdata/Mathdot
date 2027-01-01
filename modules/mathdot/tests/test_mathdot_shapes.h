/**************************************************************************/
/*  test_mathdot_shapes.h                                                 */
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

#include "../mathdot_graphs.h"
#include "../mathdot_shapes.h"

#include "core/math/random_pcg.h"
#include "tests/test_macros.h"

namespace TestMathdotShapes {

TEST_CASE("[Mathdot][Shapes] Hanging cables have the right ends, length and shape") {
	RandomPCG random(1);
	double worst_length = 0.0;
	double worst_step = 0.0;
	double worst_balance = 0.0;
	for (int test = 0; test < 2000; test++) {
		const Vector3 from(random.random(-20.0, 20.0), random.random(-20.0, 20.0), random.random(-20.0, 20.0));
		const Vector3 to = from + Vector3(random.random(-20.0, 20.0), random.random(-20.0, 20.0), random.random(-20.0, 20.0));
		const double gap = from.distance_to(to);
		const double length = gap * (1.0 + Math::pow(10.0, random.random(-4.0, 1.0)));
		const PackedVector3Array cable = MathdotShapes::hanging_cable(from, to, length, 401, Vector3(0, -1, 0));
		REQUIRE(cable.size() == 401);
		CHECK(cable[0] == from);
		CHECK(cable[400] == to);
		double measured = 0.0;
		double shortest = 1e9;
		double longest = 0.0;
		for (int i = 1; i < 401; i++) {
			const double step = cable[i].distance_to(cable[i - 1]);
			measured += step;
			shortest = MIN(shortest, step);
			longest = MAX(longest, step);
		}
		worst_length = MAX(worst_length, Math::abs(measured / length - 1.0));
		// The sideways pull is the same everywhere in a cable that hangs still, and the upward pull grows with its weight.
		// So the slope must grow by the same amount from one tenth to the next.
		if (length > gap * 1.1 && Vector2(to.x - from.x, to.z - from.z).length() > 0.2 * length) {
			worst_step = MAX(worst_step, longest / shortest - 1.0);
			double slopes[10];
			for (int i = 0; i < 10; i++) {
				const Vector3 step = cable[i * 40 + 21] - cable[i * 40 + 19];
				slopes[i] = step.y / Vector2(step.x, step.z).length();
			}
			const double expected = (slopes[9] - slopes[0]) / 9.0;
			for (int i = 1; i < 10; i++) {
				worst_balance = MAX(worst_balance, Math::abs((slopes[i] - slopes[i - 1]) / expected - 1.0));
			}
		}
	}
	CHECK(worst_length < 0.002);
	CHECK(worst_step < 0.02);
	CHECK(worst_balance < 0.02);

	// Straight up, tight, and with another way down.
	const PackedVector3Array loop = MathdotShapes::hanging_cable(Vector3(1, 5, 0), Vector3(1, 7, 0), 6.0, 7, Vector3(0, -1, 0));
	CHECK(loop[2].is_equal_approx(Vector3(1, 3, 0)));
	CHECK(loop[3].is_equal_approx(Vector3(1, 4, 0)));
	const PackedVector3Array tight = MathdotShapes::hanging_cable(Vector3(), Vector3(4, 0, 0), 3.0, 3, Vector3(0, -1, 0));
	CHECK(tight[1].is_equal_approx(Vector3(2, 0, 0)));
	const PackedVector3Array sideways = MathdotShapes::hanging_cable(Vector3(), Vector3(0, 4, 0), 6.0, 3, Vector3(2, 0, 0));
	CHECK(sideways[1].x > 1.5);
	CHECK(sideways[1].y == doctest::Approx(2.0));
}

TEST_CASE("[Mathdot][Shapes] Links between loops are counted") {
	auto make_ring = [](const Vector3 &p_center, const Vector3 &p_x, const Vector3 &p_y, int p_count) {
		PackedVector3Array ring;
		for (int i = 0; i < p_count; i++) {
			ring.push_back(p_center + p_x * Math::cos(Math::TAU * i / p_count) + p_y * Math::sin(Math::TAU * i / p_count));
		}
		return ring;
	};
	const PackedVector3Array ring = make_ring(Vector3(), Vector3(1, 0, 0), Vector3(0, 1, 0), 24);
	CHECK(Math::abs(MathdotShapes::count_links(ring, make_ring(Vector3(1, 0, 0), Vector3(1, 0, 0), Vector3(0, 0, 1), 7))) == 1);
	CHECK(MathdotShapes::count_links(ring, make_ring(Vector3(3, 0, 0), Vector3(1, 0, 0), Vector3(0, 0, 1), 7)) == 0);
	CHECK(MathdotShapes::count_links(ring, make_ring(Vector3(0, 0, 0.1), Vector3(1, 0, 0), Vector3(0, 1, 0), 24)) == 0);
	for (int turns = 1; turns < 7; turns++) {
		// A spiral around the ring.
		PackedVector3Array coil;
		for (int i = 0; i < 200; i++) {
			const double around = Math::TAU * i / 200;
			const double small = turns * around;
			coil.push_back(Vector3(Math::cos(around), Math::sin(around), 0) * (1.0 + 0.3 * Math::cos(small)) + Vector3(0, 0, 0.3 * Math::sin(small)));
		}
		CHECK(Math::abs(MathdotShapes::count_links(ring, coil)) == turns);
		CHECK(MathdotShapes::count_links(ring, coil) == MathdotShapes::count_links(coil, ring));
	}
}

TEST_CASE("[Mathdot][Shapes] Dice show the wanted face, and look the same") {
	const double g = (1.0 + Math::sqrt(5.0)) / 2.0;
	LocalVector<PackedVector3Array> dice;
	dice.push_back({ Vector3(1, 1, 1), Vector3(1, -1, -1), Vector3(-1, 1, -1), Vector3(-1, -1, 1) });
	dice.push_back({ Vector3(0, 1, 0), Vector3(1, 0, 0), Vector3(0, 0, 1), Vector3(0, 0, -1), Vector3(-1, 0, 0), Vector3(0, -1, 0) });
	PackedVector3Array eight;
	PackedVector3Array ten;
	PackedVector3Array twelve;
	PackedVector3Array twenty;
	for (int i = 0; i < 8; i++) {
		eight.push_back(Vector3(i & 1 ? 1 : -1, i & 2 ? 1 : -1, i & 4 ? 1 : -1));
		twenty.push_back(eight[i]);
	}
	for (int i = 0; i < 10; i++) {
		ten.push_back(Vector3(Math::cos(i * Math::TAU / 10), i % 2 ? 0.9 : -0.9, Math::sin(i * Math::TAU / 10)));
	}
	for (int i = 0; i < 4; i++) {
		const double a = i & 1 ? 1 : -1;
		const double b = i & 2 ? 1 : -1;
		for (int axis = 0; axis < 3; axis++) {
			Vector3 pentagon;
			pentagon[axis] = a;
			pentagon[(axis + 1) % 3] = b * g;
			twelve.push_back(pentagon);
			Vector3 triangle;
			triangle[axis] = a / g;
			triangle[(axis + 1) % 3] = b * g;
			twenty.push_back(triangle);
		}
	}
	dice.push_back(eight);
	dice.push_back(ten);
	dice.push_back(twelve);
	dice.push_back(twenty);
	dice.push_back({ Vector3(0, 1, 0), Vector3(0, -1, 0) });
	RandomPCG random(2);
	for (const PackedVector3Array &die : dice) {
		CAPTURE(die.size());
		int right = 0;
		int same = 0;
		for (int test = 0; test < 400; test++) {
			const Basis thrown(Quaternion(random.randfn(0.0, 1.0), random.randfn(0.0, 1.0), random.randfn(0.0, 1.0), random.randfn(0.0, 1.0)).normalized());
			const int wanted = random.rand(die.size());
			const int landed = MathdotShapes::find_die_face(die, thrown, Vector3(0, 1, 0));
			const Basis turn = MathdotShapes::turn_die(die, landed, wanted);
			right += MathdotShapes::find_die_face(die, thrown * turn, Vector3(0, 1, 0)) == wanted;
			bool fits = Math::is_equal_approx(turn.determinant(), (real_t)1.0);
			for (const Vector3 &face : die) {
				bool found = false;
				for (const Vector3 &other : die) {
					found = found || turn.xform(face).distance_to(other) < 0.001;
				}
				fits = fits && found;
			}
			same += fits;
		}
		CHECK(right == 400);
		CHECK(same == 400);
	}
	ERR_PRINT_OFF;
	CHECK(MathdotShapes::turn_die({ Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(1, 1, 1) }, 0, 2) == Basis());
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Shapes] Tiles that are turned copies of each other need one picture") {
	auto turn = [](int p_tile, bool p_mirrored, int p_turns) {
		int result = 0;
		for (int i = 0; i < 8; i++) {
			const int place = ((p_mirrored ? 8 - i : i) + p_turns * 2) % 8;
			result |= ((p_tile >> i) & 1) << place;
		}
		return result;
	};
	for (int kind = 0; kind < 4; kind++) {
		const bool mirror = kind & 1;
		const bool sides_only = kind & 2;
		HashSet<int> pictures;
		HashSet<int> all;
		for (int neighbors = 0; neighbors < 256; neighbors++) {
			if (sides_only && neighbors & 0xaa) {
				continue;
			}
			const Dictionary tile = MathdotShapes::simplify_tile(neighbors, mirror);
			const int rebuilt = turn(tile["tile"], tile["mirrored"], tile["turns"]);
			CHECK((rebuilt & 0x55) == (neighbors & 0x55));
			CHECK((rebuilt & ~neighbors) == 0);
			pictures.insert(tile["tile"]);
			all.insert(rebuilt);
		}
		CHECK((int)all.size() == (sides_only ? 16 : 47));
		CHECK((int)pictures.size() == (sides_only ? 6 : (mirror ? 14 : 15)));
	}
	for (int mirror = 0; mirror < 2; mirror++) {
		HashSet<int> pieces;
		bool fits = true;
		for (int corners = 0; corners < 256; corners++) {
			const Dictionary simple = MathdotShapes::simplify_corners(corners, mirror);
			const Basis basis = simple["basis"];
			const int piece = simple["piece"];
			pieces.insert(piece);
			fits = fits && (mirror || basis.determinant() > 0.0);
			for (int i = 0; i < 8; i++) {
				const Vector3 at = basis.xform(Vector3(i & 1 ? 1 : -1, i & 2 ? 1 : -1, i & 4 ? 1 : -1));
				const int place = (at.x > 0 ? 1 : 0) + (at.y > 0 ? 2 : 0) + (at.z > 0 ? 4 : 0);
				fits = fits && ((piece >> i) & 1) == ((corners >> place) & 1);
			}
		}
		CHECK(fits);
		CHECK((int)pieces.size() == (mirror ? 22 : 23));
	}
}

TEST_CASE("[Mathdot][Shapes] Tiles around a ring stay square") {
	for (int spiral = -3; spiral < 4; spiral++) {
		double worst = 0.0;
		for (int i = 0; i < 200; i++) {
			const Vector2 tile((i % 20) * 0.6 + 0.3, (i / 20) * 0.5);
			const Vector2 at = MathdotShapes::tiles_to_ring(tile, 4.0, 12, spiral);
			const Vector2 right = MathdotShapes::tiles_to_ring(tile + Vector2(0.01, 0), 4.0, 12, spiral) - at;
			const Vector2 up = MathdotShapes::tiles_to_ring(tile + Vector2(0, 0.01), 4.0, 12, spiral) - at;
			worst = MAX(worst, Math::abs(right.length() / up.length() - 1.0));
			worst = MAX(worst, Math::abs(right.normalized().dot(up.normalized())));
			// The way back may be off by whole turns, which the pattern doesn't show.
			const Vector2 back = MathdotShapes::ring_to_tiles(at, 4.0, 12, spiral) - tile;
			const double turns = back.x / 12.0;
			worst = MAX(worst, Math::abs(turns - Math::round(turns)));
			worst = MAX(worst, Math::abs(back.y - turns * spiral));
		}
		CHECK(worst < 0.01);
	}
	CHECK(MathdotShapes::ring_to_tiles(Vector2(4, 0), 4.0, 12, 0).is_zero_approx());
	CHECK(MathdotShapes::ring_to_tiles(Vector2(0, -4), 4.0, 12, 0).is_equal_approx(Vector2(9, 0)));
}

TEST_CASE("[Mathdot][Shapes] Spectres cover an area without gaps, and never mirrored") {
	const PackedVector2Array outline = MathdotShapes::get_spectre_outline();
	for (const Rect2 &area : { Rect2(-3, -2, 6, 5), Rect2(100, 50, 20, 20), Rect2(-20, -20, 60, 50), Rect2(0, 0, 120, 100), Rect2(-300, 10, 450, 400) }) {
		for (const double edge : { 1.0, 0.25 }) {
			CAPTURE(area.size.x);
			const Rect2 scaled(area.position * edge, area.size * edge);
			const TypedArray<Transform2D> tiles = MathdotShapes::place_spectres(scaled, edge);
			// Each side of a tile must be the side of exactly one other tile, unless it is outside the area.
			HashMap<Vector4i, int> sides;
			HashSet<int> angles;
			for (int i = 0; i < tiles.size(); i++) {
				const Transform2D tile = tiles[i];
				CHECK_FALSE(tile.determinant() < 0.0);
				angles.insert(Math::posmod((int)Math::round(Math::rad_to_deg(tile.get_rotation())), 360));
				Vector2i corners[14];
				for (int j = 0; j < 14; j++) {
					corners[j] = Vector2i((tile.xform(outline[j]) / edge * 8.0).round());
				}
				for (int j = 0; j < 14; j++) {
					sides[Vector4i(corners[j].x, corners[j].y, corners[(j + 1) % 14].x, corners[(j + 1) % 14].y)]++;
				}
			}
			int lonely = 0;
			int doubled = 0;
			for (const KeyValue<Vector4i, int> &E : sides) {
				doubled += E.value > 1;
				const Vector2 middle = Vector2(E.key.x + E.key.z, E.key.y + E.key.w) / 16.0;
				if (area.grow(-0.2).has_point(middle)) {
					bool found = false;
					for (int i = 0; i < 81 && !found; i++) { // Rounding may go either way.
						found = sides.has(Vector4i(E.key.z + i % 3 - 1, E.key.w + i / 3 % 3 - 1, E.key.x + i / 9 % 3 - 1, E.key.y + i / 27 - 1));
					}
					lonely += !found;
				}
			}
			CHECK(lonely == 0);
			CHECK(doubled == 0);
			CHECK((int)angles.size() <= 12);
			CHECK(tiles.size() * 8.2 > area.get_area());
			CHECK(tiles.size() * 8.2 < (area.size.x + 10) * (area.size.y + 10));
		}
	}
	ERR_PRINT_OFF;
	CHECK(MathdotShapes::place_spectres(Rect2(0, 0, 1000, 1000), 1.0).is_empty());
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Surface] Distances over a ball are right") {
	double previous = 1.0;
	for (const int rings : { 16, 48 }) {
		// A ball with a seam, where the vertices are double, like the ones that modeling programs make.
		PackedVector3Array vertices;
		PackedInt32Array indices;
		const int around = rings * 2;
		for (int y = 0; y <= rings; y++) {
			for (int x = 0; x <= around; x++) {
				const double a = Math::PI * y / rings;
				const double b = Math::TAU * (x % around) / around;
				vertices.push_back(Vector3((y % rings ? Math::sin(a) : 0.0) * Math::cos(b), Math::cos(a), (y % rings ? Math::sin(a) : 0.0) * Math::sin(b)) * 2.0);
				if (y < rings && x < around) {
					const int i = y * (around + 1) + x;
					for (const int corner : { i, i + 1, i + around + 1, i + 1, i + around + 2, i + around + 1 }) {
						indices.push_back(corner);
					}
				}
			}
		}
		// And a loose piece.
		const int loose = vertices.size();
		vertices.append_array({ Vector3(9, 0, 0), Vector3(10, 0, 0), Vector3(9, 0, 1) });
		indices.append_array({ loose, loose + 1, loose + 2 });
		Ref<MathdotSurface> surface;
		surface.instantiate();
		surface->setup(vertices, indices);
		const int from = (rings / 3) * (around + 1);
		const PackedFloat32Array distances = surface->get_distances({ from });
		REQUIRE(distances.size() == vertices.size());
		double error = 0.0;
		double worst = 0.0;
		for (int i = 0; i < loose; i++) {
			const double exact = 2.0 * vertices[from].angle_to(vertices[i]);
			error += Math::abs(distances[i] - exact) / loose;
			worst = MAX(worst, Math::abs(distances[i] - exact));
		}
		INFO("mean ", error / Math::TAU, " worst ", worst / Math::TAU);
		CHECK(error / Math::TAU < (rings == 16 ? 0.015 : 0.0105));
		CHECK(error < previous);
		CHECK(worst / Math::TAU < 0.04);
		previous = error;
		CHECK(Math::is_inf(distances[loose]));
		CHECK(distances[from] == 0.0f);
		CHECK(distances[from] == distances[from + around]);

		// The directions lead along the shortest way, except close to the start and the far side.
		const PackedVector3Array directions = surface->get_directions(distances);
		double worst_angle = 0.0;
		for (int i = 0; i < loose; i++) {
			if (distances[i] > 1.0 && distances[i] < 5.0) {
				const Vector3 normal = vertices[i].normalized();
				const Vector3 exact = (vertices[from] - normal * vertices[from].dot(normal)).normalized();
				worst_angle = MAX(worst_angle, (double)exact.angle_to(directions[i]));
			}
		}
		CHECK(Math::rad_to_deg(worst_angle) < (rings == 16 ? 12.0 : 7.0));
		CHECK(directions[loose].is_zero_approx());

		const PackedFloat32Array two = surface->get_distances({ from, loose + 1 });
		CHECK(Math::is_finite(two[loose]));
		CHECK(two[loose + 1] == 0.0f);
	}
}

TEST_CASE("[Mathdot][Graphs] Maps have the exact number of doors, and all are equally likely") {
	RandomPCG random(5);
	for (int test = 0; test < 60; test++) {
		const int count = 2 + random.rand(60);
		PackedInt32Array doors;
		doors.resize_initialized(count);
		int links = 0;
		HashSet<int> used;
		auto link = [&](int p_a, int p_b) {
			if (p_a != p_b && !used.has(MIN(p_a, p_b) * count + MAX(p_a, p_b))) {
				used.insert(MIN(p_a, p_b) * count + MAX(p_a, p_b));
				doors.write[p_a]++;
				doors.write[p_b]++;
				links++;
			}
		};
		for (int i = 1; i < count; i++) {
			link(i, random.rand(i));
		}
		for (int i = 0; i < count / 2; i++) {
			link(random.rand(count), random.rand(count));
		}
		const PackedInt32Array map = MathdotGraphs::connect_rooms(doors, test, true);
		REQUIRE(map.size() == links * 2);
		PackedInt32Array found;
		found.resize_initialized(count);
		used.clear();
		LocalVector<int> group;
		for (int i = 0; i < count; i++) {
			group.push_back(i);
		}
		for (int i = 0; i < map.size(); i += 2) {
			found.write[map[i]]++;
			found.write[map[i + 1]]++;
			CHECK(map[i] != map[i + 1]);
			used.insert(MIN(map[i], map[i + 1]) * count + MAX(map[i], map[i + 1]));
			const int old = group[map[i]];
			for (int &value : group) {
				value = value == old ? group[map[i + 1]] : value;
			}
		}
		CHECK(found == doors);
		CHECK((int)used.size() == links);
		bool whole = true;
		for (const int value : group) {
			whole = whole && value == group[0];
		}
		CHECK(whole);
	}
	// All maps for six rooms, by trying everything.
	const PackedInt32Array doors = { 3, 2, 2, 2, 2, 1 };
	for (int one_piece = 0; one_piece < 2; one_piece++) {
		HashMap<int, int> maps;
		for (int bits = 0; bits < 1 << 15; bits++) {
			int left[6] = { 3, 2, 2, 2, 2, 1 };
			int group[6] = { 0, 1, 2, 3, 4, 5 };
			int bit = 0;
			for (int a = 0; a < 6; a++) {
				for (int b = a + 1; b < 6; b++, bit++) {
					if (bits & (1 << bit)) {
						left[a]--;
						left[b]--;
						const int old = group[a];
						for (int &value : group) {
							value = value == old ? group[b] : value;
						}
					}
				}
			}
			bool fits = true;
			for (int a = 0; a < 6; a++) {
				fits = fits && left[a] == 0 && (!one_piece || group[a] == group[0]);
			}
			if (fits) {
				maps[bits] = 0;
			}
		}
		const int samples = maps.size() * 200;
		int unknown = 0;
		for (int i = 0; i < samples; i++) {
			const PackedInt32Array map = MathdotGraphs::connect_rooms(doors, i, one_piece);
			int bits = 0;
			for (int j = 0; j < map.size(); j += 2) {
				const int a = MIN(map[j], map[j + 1]);
				const int b = MAX(map[j], map[j + 1]);
				bits |= 1 << (a * 5 - a * (a - 1) / 2 + b - a - 1);
			}
			if (maps.has(bits)) {
				maps[bits]++;
			} else {
				unknown++;
			}
		}
		CHECK(unknown == 0);
		double chi = 0.0;
		for (const KeyValue<int, int> &E : maps) {
			chi += (E.value - 200.0) * (E.value - 200.0) / 200.0;
		}
		const double freedom = maps.size() - 1.0;
		INFO("maps ", (int)maps.size(), " chi ", chi);
		CHECK(maps.size() > 20);
		CHECK(chi < freedom + 4.0 * Math::sqrt(2.0 * freedom));
	}
	ERR_PRINT_OFF;
	CHECK(MathdotGraphs::connect_rooms({ 3, 3, 1, 1 }, 0, false).is_empty());
	CHECK(MathdotGraphs::connect_rooms({ 2, 1 }, 0, false).is_empty());
	CHECK(MathdotGraphs::connect_rooms({ 1, 1, 1, 1 }, 0, true).is_empty());
	ERR_PRINT_ON;
	CHECK(MathdotGraphs::connect_rooms({ 1, 1, 1, 1 }, 0, false).size() == 4);
}

static bool can_tour(const Vector2i &p_size, const PackedByteArray &p_walls, int p_at, int p_first, int p_seen, int p_all) {
	const int x = p_at % p_size.x;
	const int y = p_at / p_size.x;
	for (const Vector2i &step : { Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1) }) {
		const Vector2i to = Vector2i(x, y) + step;
		if (to.x < 0 || to.y < 0 || to.x >= p_size.x || to.y >= p_size.y || p_walls[to.y * p_size.x + to.x]) {
			continue;
		}
		const int cell = to.y * p_size.x + to.x;
		if (p_seen == p_all && cell == p_first) {
			return true;
		}
		if (!(p_seen & (1 << cell)) && can_tour(p_size, p_walls, cell, p_first, p_seen | (1 << cell), p_all)) {
			return true;
		}
	}
	return false;
}

TEST_CASE("[Mathdot][Graphs] Tours step on every tile once") {
	auto check = [](const Vector2i &p_size, const PackedByteArray &p_walls, const TypedArray<Vector2i> &p_route) {
		int open = 0;
		for (const uint8_t wall : p_walls) {
			open += !wall;
		}
		HashSet<Vector2i> seen;
		for (int i = 0; i < p_route.size(); i++) {
			const Vector2i at = p_route[i];
			const Vector2i step = (Vector2i)p_route[(i + 1) % p_route.size()] - at;
			if (Math::abs(step.x) + Math::abs(step.y) != 1 || p_walls[at.y * p_size.x + at.x]) {
				return false;
			}
			seen.insert(at);
		}
		return (int)seen.size() == open && p_route.size() == open;
	};
	RandomPCG random(8);
	// Small shapes, against a search that tries everything.
	const Vector2i size(5, 5);
	int possible = 0;
	int found = 0;
	for (int test = 0; test < 3000; test++) {
		PackedByteArray walls;
		walls.resize_initialized(25);
		int all = (1 << 25) - 1;
		const int count = 1 + random.rand(9);
		for (int i = 0; i < count; i++) {
			const int cell = random.rand(25);
			walls.set(cell, 1);
			all &= ~(1 << cell);
		}
		int first = 0;
		while (walls[first]) {
			first++;
		}
		const bool exists = can_tour(size, walls, first, first, 1 << first, all);
		const TypedArray<Vector2i> route = MathdotGraphs::find_tour(size, walls, test);
		possible += exists;
		if (!route.is_empty()) {
			found++;
			CHECK(exists);
			CHECK(check(size, walls, route));
		}
	}
	INFO("possible ", possible, " found ", found);
	CHECK(possible > 50);
	CHECK(found == possible);

	// Large maps of blocks of 2 by 2.
	for (int test = 0; test < 20; test++) {
		const Vector2i blocks(10 + random.rand(40), 10 + random.rand(40));
		PackedByteArray walls;
		walls.resize_initialized(blocks.x * blocks.y * 4);
		walls.fill(1);
		LocalVector<Vector2i> made = { blocks / 2 };
		const int count = blocks.x * blocks.y / 2;
		for (int i = 0; i < count; i++) {
			const Vector2i block = made[random.rand(made.size())];
			for (int j = 0; j < 4; j++) {
				walls.set((block.y * 2 + j / 2) * blocks.x * 2 + block.x * 2 + j % 2, 0);
			}
			const Vector2i step = random.rand() & 1 ? Vector2i(random.rand() & 1 ? 1 : -1, 0) : Vector2i(0, random.rand() & 1 ? 1 : -1);
			const Vector2i next = block + step;
			if (next.x >= 0 && next.y >= 0 && next.x < blocks.x && next.y < blocks.y) {
				made.push_back(next);
			}
		}
		const TypedArray<Vector2i> route = MathdotGraphs::find_tour(blocks * 2, walls, test);
		REQUIRE(!route.is_empty());
		CHECK(check(blocks * 2, walls, route));
	}
	CHECK(MathdotGraphs::find_tour(Vector2i(5, 5), PackedByteArray(), 0).is_empty());
	CHECK(MathdotGraphs::find_tour(Vector2i(6, 5), PackedByteArray(), 0).size() == 30);
}

} // namespace TestMathdotShapes
