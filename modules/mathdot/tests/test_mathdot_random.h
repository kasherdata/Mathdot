/**************************************************************************/
/*  test_mathdot_random.h                                                 */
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

#include "../mathdot_random.h"

#include "core/object/callable_mp.h"
#include "core/templates/hash_set.h"
#include "tests/test_macros.h"

namespace TestMathdotRandom {

TEST_CASE("[Mathdot][Random] Every maze is equally likely") {
	// A grid of 3 by 3 has exactly 192 mazes.
	HashMap<String, int> seen;
	for (int seed = 0; seed < 57600; seed++) {
		seen[String::hex_encode_buffer(MathdotRandom::maze(Vector2i(3, 3), seed).ptr(), 9)]++;
	}
	CHECK(seen.size() == 192);
	double chi = 0.0;
	for (const KeyValue<String, int> &E : seen) {
		chi += (E.value - 300.0) * (E.value - 300.0) / 300.0;
	}
	CHECK(chi < 270.0); // 191 is expected, and 270 has a chance of 1 in 7000.

	const Vector2i size(40, 25);
	const PackedByteArray maze = MathdotRandom::maze(size, 1);
	int doors = 0;
	bool valid = true;
	for (int y = 0; y < size.y; y++) {
		for (int x = 0; x < size.x; x++) {
			const int cell = maze[y * size.x + x];
			const bool right = cell & MathdotRandom::MAZE_RIGHT;
			const bool down = cell & MathdotRandom::MAZE_DOWN;
			doors += right + down;
			valid = valid && right == (x + 1 < size.x && (maze[y * size.x + x + 1] & MathdotRandom::MAZE_LEFT));
			valid = valid && down == (y + 1 < size.y && (maze[(y + 1) * size.x + x] & MathdotRandom::MAZE_UP));
		}
	}
	CHECK(valid);
	CHECK(doors == size.x * size.y - 1);
}

TEST_CASE("[Mathdot][Random] Weights make spanning trees likelier in proportion") {
	// A triangle has three trees, each without one link. Its chance is the product of the weights in it.
	const PackedInt32Array links = { 0, 1, 1, 2, 2, 0 };
	int missing[3] = {};
	for (int seed = 0; seed < 55000; seed++) {
		const PackedInt32Array tree = MathdotRandom::spanning_tree(3, links, { 1.0, 2.0, 3.0 }, seed);
		REQUIRE(tree.size() == 2);
		missing[3 - tree[0] - tree[1]]++;
	}
	CHECK(missing[0] == doctest::Approx(30000).epsilon(0.02));
	CHECK(missing[1] == doctest::Approx(15000).epsilon(0.03));
	CHECK(missing[2] == doctest::Approx(10000).epsilon(0.04));
	ERR_PRINT_OFF;
	CHECK(MathdotRandom::spanning_tree(4, links, PackedFloat64Array(), 0).is_empty()); // Point 3 hangs loose.
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Random] Every cave connects its entrance and its exit") {
	const Vector2i size(24, 16);
	int open = 0;
	bool valid = true;
	for (int seed = 0; seed < 1000; seed++) {
		const PackedByteArray cave = MathdotRandom::cave(size, Vector2i(0, 3), Vector2i(23, 9), seed);
		// Flood from the entrance.
		HashSet<int> reached;
		LocalVector<int> queue = { 3 * size.x };
		reached.insert(3 * size.x);
		for (uint32_t i = 0; i < queue.size(); i++) {
			const Vector2i cell(queue[i] % size.x, queue[i] / size.x);
			for (const Vector2i &side : { Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1) }) {
				const Vector2i other = cell + side;
				if (Rect2i(Vector2i(), size).has_point(other) && cave[other.y * size.x + other.x] && !reached.has(other.y * size.x + other.x)) {
					reached.insert(other.y * size.x + other.x);
					queue.push_back(other.y * size.x + other.x);
				}
			}
		}
		valid = valid && reached.has(9 * size.x + 23);
		for (int i = 0; i < cave.size(); i++) {
			open += cave[i] != 0;
			valid = valid && (cave[i] == 1) == reached.has(i);
		}
	}
	CHECK(valid);
	CHECK((double)open / (1000 * size.x * size.y) == doctest::Approx(0.59).epsilon(0.08));
}

TEST_CASE("[Mathdot][Random] A shuffle without a list has every item once") {
	for (const int64_t count : { 1, 2, 3, 52, 1000, 100003 }) {
		CAPTURE(count);
		LocalVector<bool> seen;
		seen.resize(count);
		for (bool &value : seen) {
			value = false;
		}
		bool valid = true;
		for (int64_t i = 0; i < count; i++) {
			const int64_t item = MathdotRandom::shuffle_at(i, count, 7);
			valid = valid && item >= 0 && item < count && !seen[item] && MathdotRandom::shuffle_find(item, count, 7) == i;
			seen[item] = true;
		}
		CHECK(valid);
	}
	const int64_t huge = 9000000000000000000;
	CHECK(MathdotRandom::shuffle_find(MathdotRandom::shuffle_at(123456789, huge, 1), huge, 1) == 123456789);
	// Each of 52 cards is as likely to be first or last, and to come right after the first.
	for (const int position : { 0, 51 }) {
		int counts[52] = {};
		int steps[52] = {};
		for (int seed = 0; seed < 52000; seed++) {
			const int card = MathdotRandom::shuffle_at(position, 52, seed);
			counts[card]++;
			steps[(MathdotRandom::shuffle_at(25, 52, seed) - card + 52) % 52]++;
		}
		double chi = 0.0;
		double step_chi = 0.0;
		for (int i = 0; i < 52; i++) {
			chi += (counts[i] - 1000.0) * (counts[i] - 1000.0) / 1000.0;
			step_chi += i > 0 ? (steps[i] - 52000.0 / 51) * (steps[i] - 52000.0 / 51) / (52000.0 / 51) : 0.0;
		}
		CHECK(chi < 95.0);
		CHECK(step_chi < 95.0);
	}
}

TEST_CASE("[Mathdot][Random] Even points never come close to each other") {
	for (const int64_t start : { (int64_t)0, (int64_t)1000000000000 }) {
		CAPTURE(start);
		double closest = 1.0;
		double closest_3d = 1.0;
		for (int i = 0; i < 1000; i++) {
			const Vector2 a = MathdotRandom::even_point_2d(start + i);
			const Vector3 a_3d = MathdotRandom::even_point_3d(start + i);
			CHECK((a.x >= 0.0 && a.x < 1.0 && a.y >= 0.0 && a.y < 1.0));
			for (int j = 0; j < i; j++) {
				closest = MIN(closest, a.distance_to(MathdotRandom::even_point_2d(start + j)));
				closest_3d = MIN(closest_3d, a_3d.distance_to(MathdotRandom::even_point_3d(start + j)));
			}
		}
		CHECK(closest * Math::sqrt(1000.0) > 0.5);
		CHECK(closest_3d * 10.0 > 0.4);
	}
}

TEST_CASE("[Mathdot][Random] Loot odds are what they say") {
	CHECK(MathdotRandom::pity_rate(0.01, 90) == doctest::Approx(0.0168).epsilon(0.003));
	CHECK(MathdotRandom::pity_rate(0.05, 20) == doctest::Approx(0.0779).epsilon(0.003));
	CHECK(MathdotRandom::pity_rate(0.0, 90) == doctest::Approx(1.0 / 90));
	CHECK(MathdotRandom::pity_chance(0.02, 90) == doctest::Approx(0.01475).epsilon(0.001));
	CHECK(MathdotRandom::rising_step(0.25) == doctest::Approx(0.08474).epsilon(0.001));
	CHECK(MathdotRandom::rising_step(0.05) == doctest::Approx(0.0038).epsilon(0.003));
	CHECK(MathdotRandom::rising_step(0.5) == doctest::Approx(0.3021).epsilon(0.001));
	CHECK(MathdotRandom::rising_step(1.0) == doctest::Approx(1.0));

	// The best three of 1000, against really rolling them.
	double fast[3] = {};
	double slow[3] = {};
	RandomPCG random(1);
	for (int test = 0; test < 20000; test++) {
		const PackedFloat64Array best = MathdotRandom::best_rolls(1000, 3, test);
		REQUIRE((best[0] > best[1] && best[1] > best[2]));
		double rolled[3] = {};
		for (int i = 0; i < 1000; i++) {
			double roll = random.randd();
			for (double &place : rolled) {
				if (roll > place) {
					SWAP(roll, place);
				}
			}
		}
		for (int i = 0; i < 3; i++) {
			fast[i] += (1.0 - best[i]) / 20000;
			slow[i] += (1.0 - rolled[i]) / 20000;
		}
	}
	for (int i = 0; i < 3; i++) {
		CHECK(fast[i] == doctest::Approx((i + 1) / 1001.0).epsilon(0.03));
		CHECK(slow[i] == doctest::Approx(fast[i]).epsilon(0.05));
	}
	CHECK(MathdotRandom::best_rolls(2, 5, 0).size() == 2);
}

TEST_CASE("[Mathdot][Random] Nobody can take advantage of the mix of moves") {
	// Rock, paper, scissors in which a win with rock counts double.
	const PackedFloat64Array mix = MathdotRandom::contest_mix({ 0, -1, 2, 1, 0, -1, -2, 1, 0 }, 3, 2000);
	CHECK(mix[0] == doctest::Approx(0.25).epsilon(0.02));
	CHECK(mix[1] == doctest::Approx(0.5).epsilon(0.02));
	CHECK(mix[2] == doctest::Approx(0.25).epsilon(0.02));
	RandomPCG random(4);
	for (const Vector2i &size : { Vector2i(3, 3), Vector2i(2, 9), Vector2i(20, 20) }) {
		for (int test = 0; test < 20; test++) {
			PackedFloat64Array payoffs;
			PackedFloat64Array mirrored; // The same contest, as the other side sees it.
			mirrored.resize(size.x * size.y);
			for (int i = 0; i < size.x * size.y; i++) {
				payoffs.push_back(random.random(-1.0, 1.0));
				mirrored.set(i % size.y * size.x + i / size.y, -payoffs[i]);
			}
			const PackedFloat64Array own = MathdotRandom::contest_mix(payoffs, size.x, 1000);
			const PackedFloat64Array other = MathdotRandom::contest_mix(mirrored, size.y, 1000);
			double worst = 10.0; // What we get if the other side knows our mix.
			for (int j = 0; j < size.y; j++) {
				double sum = 0.0;
				for (int i = 0; i < size.x; i++) {
					sum += own[i] * payoffs[i * size.y + j];
				}
				worst = MIN(worst, sum);
			}
			double best = -10.0;
			for (int i = 0; i < size.x; i++) {
				double sum = 0.0;
				for (int j = 0; j < size.y; j++) {
					sum += other[j] * payoffs[i * size.y + j];
				}
				best = MAX(best, sum);
			}
			CHECK(best - worst < 0.01);
		}
	}
}

// Rooms: fight, rest, elite. Never two elites in a row, an elite needs a rest somewhere before it, and exactly two elites.
static Variant next_room(const Vector2i &p_state, int p_room) {
	if (p_room == 0) {
		return Vector2i(0, p_state.y);
	}
	if (p_room == 1) {
		return Vector2i(1, p_state.y);
	}
	return p_state.x == 1 && p_state.y < 2 ? Variant(Vector2i(0, p_state.y + 1)) : Variant();
}

static bool is_done(const Vector2i &p_state) {
	return p_state.y == 2;
}

TEST_CASE("[Mathdot][Sequence] Every order that obeys the rules is equally likely") {
	// Count by trying all orders of six rooms.
	int valid = 0;
	for (int i = 0; i < 729; i++) {
		Variant state = Vector2i();
		for (int j = 0, rest = i; j < 6 && state.get_type() != Variant::NIL; j++, rest /= 3) {
			state = next_room(state, rest % 3);
		}
		valid += state.get_type() != Variant::NIL && is_done(state);
	}
	Ref<MathdotSequence> sequence;
	sequence.instantiate();
	REQUIRE(sequence->build(Vector2i(), 3, 6, callable_mp_static(&next_room), callable_mp_static(&is_done)));
	CHECK(sequence->get_count() == valid);
	HashMap<int, int> seen;
	for (int seed = 0; seed < valid * 300; seed++) {
		int code = 0;
		for (const int room : sequence->draw(seed)) {
			code = code * 3 + room;
		}
		seen[code]++;
	}
	CHECK(seen.size() == valid);
	double chi = 0.0;
	for (const KeyValue<int, int> &E : seen) {
		chi += (E.value - 300.0) * (E.value - 300.0) / 300.0;
	}
	CHECK(chi < valid + 4.0 * Math::sqrt(2.0 * valid));
	// Three rooms are too few for two elites that each follow a rest.
	CHECK_FALSE(sequence->build(Vector2i(), 3, 3, callable_mp_static(&next_room), callable_mp_static(&is_done)));
	CHECK(sequence->get_count() == 0.0);
}

TEST_CASE("[Mathdot][Tiles] Tile maps always get finished, or are proven impossible") {
	Ref<MathdotTiles> tiles;
	tiles.instantiate();
	// Pipes: 1 is open and 0 is closed.
	for (int i = 0; i < 16; i++) {
		if (i == 0 || i == 5 || i == 10) {
			continue; // No empty cells and no straight pieces make it hard.
		}
		tiles->add_tile(i & 1, i >> 1 & 1, i >> 2 & 1, i >> 3 & 1, i == 3 || i == 6 || i == 12 || i == 9 ? 5.0 : 1.0);
	}
	tiles->set_border(0);
	for (const Vector2i &size : { Vector2i(2, 2), Vector2i(16, 9), Vector2i(40, 40) }) {
		for (int seed = 0; seed < 20; seed++) {
			const PackedInt32Array map = tiles->fill(size, seed);
			REQUIRE(map.size() == size.x * size.y);
			CHECK(map == tiles->fill(size, seed));
			const int table[13] = { 1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14, 15 };
			bool valid = true;
			for (int y = 0; y < size.y; y++) {
				for (int x = 0; x < size.x; x++) {
					const int cell = table[map[y * size.x + x]];
					valid = valid && (cell & 1) == (x + 1 < size.x ? table[map[y * size.x + x + 1]] >> 2 & 1 : 0);
					valid = valid && (cell >> 1 & 1) == (y + 1 < size.y ? table[map[(y + 1) * size.x + x]] >> 3 & 1 : 0);
					valid = valid && (x > 0 || (cell >> 2 & 1) == 0) && (y > 0 || (cell >> 3 & 1) == 0);
				}
			}
			CHECK(valid);
		}
	}
	tiles->set_cell(Vector2i(1, 1), 12);
	CHECK(tiles->fill(Vector2i(3, 3), 0)[4] == 12);

	// Corner pieces alone can't fill a closed board with an odd side.
	Ref<MathdotTiles> corners;
	corners.instantiate();
	corners->add_tile(1, 1, 0, 0, 1.0);
	corners->add_tile(0, 1, 1, 0, 1.0);
	corners->add_tile(0, 0, 1, 1, 1.0);
	corners->add_tile(1, 0, 0, 1, 1.0);
	corners->set_border(0);
	CHECK(corners->fill(Vector2i(5, 5), 0).is_empty());
	CHECK(corners->is_impossible());
	CHECK(corners->fill(Vector2i(6, 6), 0).size() == 36);
	CHECK_FALSE(corners->is_impossible());

	// More than 64 tiles: colored stripes, where each color may only follow itself or be next to a joint.
	Ref<MathdotTiles> many;
	many.instantiate();
	for (int i = 0; i < 100; i++) {
		many->add_tile(i, 1000, i, 1000, 1.0);
		many->add_tile((i + 1) % 100, 1000, i, 1000, 0.1);
	}
	const PackedInt32Array map = many->fill(Vector2i(30, 5), 3);
	REQUIRE(map.size() == 150);
	bool valid = true;
	for (int i = 0; i < 150; i++) {
		valid = valid && (i % 30 == 29 || (map[i] / 2 + map[i] % 2) % 100 == map[i + 1] / 2);
	}
	CHECK(valid);
}

} // namespace TestMathdotRandom
