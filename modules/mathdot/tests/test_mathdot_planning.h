/**************************************************************************/
/*  test_mathdot_planning.h                                               */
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

#include "../mathdot_motion.h"
#include "../mathdot_network.h"
#include "../mathdot_planning.h"
#include "../mathdot_random.h"
#include "../mathdot_shapes.h"
#include "../mathdot_statistics.h"
#include "../mathdot_terrain.h"

#include "core/math/geometry_2d.h"
#include "core/os/os.h"
#include "core/templates/hash_set.h"
#include "tests/test_macros.h"

namespace TestMathdotPlanning {

// The most jobs in one frame, or -1 if any job comes too late.
static int check_schedule(const PackedInt64Array &p_gaps, const Ref<MathdotSchedule> &p_schedule, int64_t p_frames) {
	LocalVector<int64_t> last;
	for (int i = 0; i < p_gaps.size(); i++) {
		last.push_back(-1);
	}
	int most = 0;
	for (int64_t frame = 0; frame < p_frames; frame++) {
		const PackedInt32Array jobs = p_schedule->get_jobs(frame);
		most = MAX(most, jobs.size());
		for (const int job : jobs) {
			if (frame - last[job] > p_gaps[job]) {
				return -1;
			}
			last[job] = frame;
		}
	}
	for (int i = 0; i < p_gaps.size(); i++) {
		if (p_frames - last[i] > p_gaps[i]) {
			return -1;
		}
	}
	return most;
}

TEST_CASE("[Mathdot][Schedule] No job is late, and no frame gets more jobs than there are lanes") {
	Ref<MathdotSchedule> schedule;
	schedule.instantiate();
	RandomPCG random(1);

	// Lists whose rates add up to at most 5/6 fit into a single lane. This was only proved in 2026.
	int single = 0;
	bool valid = true;
	for (int i = 0; i < 300; i++) {
		PackedInt64Array gaps;
		const double target = 0.7 + 0.13 * i / 300.0;
		double rate = 0.0;
		while (true) {
			const int gap = 2 + (int)(Math::pow(random.randd(), 2.0) * 60.0);
			if (rate + 1.0 / gap > target) {
				break;
			}
			rate += 1.0 / gap;
			gaps.push_back(gap);
		}
		schedule->set_gaps(gaps);
		single += schedule->get_lane_count() == 1;
		const int most = check_schedule(gaps, schedule, 3000);
		valid = valid && most >= 0 && most <= schedule->get_lane_count();
	}
	CHECK(valid);
	MESSAGE("One lane was enough for ", single, " of 300 lists.");
	CHECK(single >= 295);

	// 200 enemies that think every 4 to 60 frames.
	PackedInt64Array gaps;
	double rate = 0.0;
	for (int i = 0; i < 200; i++) {
		gaps.push_back(4 + (int)(random.randd() * 57.0));
		rate += 1.0 / gaps[i];
	}
	schedule->set_gaps(gaps);
	const int most = check_schedule(gaps, schedule, 5000);
	MESSAGE("On average, ", rate, " jobs per frame are needed. At most ", most, " run at once.");
	CHECK(most > 0);
	CHECK(most <= Math::ceil(rate * 1.2) + 1);
}

TEST_CASE("[Mathdot][Schedule] Special cases") {
	Ref<MathdotSchedule> schedule;
	schedule.instantiate();
	CHECK(schedule->get_jobs(0).is_empty());
	schedule->set_gaps({ 1, 1, 2, 2, 4, 4, 8, 8 });
	CHECK(schedule->get_lane_count() == 4);
	CHECK(check_schedule({ 1, 1, 2, 2, 4, 4, 8, 8 }, schedule, 1000) == 4);
	schedule->set_gaps({ 2, 3, 1000000 }); // No single lane can do this, however rare the last job is.
	CHECK(schedule->get_lane_count() == 2);
	CHECK(check_schedule({ 2, 3, 1000000 }, schedule, 3000000) > 0);
	PackedInt64Array many;
	for (int i = 0; i < 5000; i++) {
		many.push_back(1 + i % 300);
	}
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	schedule->set_gaps(many);
	MESSAGE("5,000 jobs took ", (OS::get_singleton()->get_ticks_usec() - start) / 1000.0, " ms.");
	CHECK(check_schedule(many, schedule, 2000) > 0);
	ERR_PRINT_OFF;
	schedule->set_gaps({ 3, 0 });
	ERR_PRINT_ON;
	CHECK(schedule->get_job_count() == 5000);
}

TEST_CASE("[Mathdot][LootTable] The odds are exact") {
	Ref<MathdotLootTable> table;
	table.instantiate();
	const PackedInt64Array weights = { 5, 0, 1, 14, 30 };
	table->set_weights(weights);
	table->set_seed(3);
	const PackedInt32Array drawn = table->draw_many(1000000);
	int64_t counts[5] = {};
	for (const int item : drawn) {
		counts[item]++;
	}
	CHECK(counts[1] == 0);
	double chi = 0.0;
	for (int i = 0; i < 5; i++) {
		if (weights[i] > 0) {
			const double expected = weights[i] * 20000.0;
			chi += (counts[i] - expected) * (counts[i] - expected) / expected;
		}
	}
	CHECK(chi < 16.3); // 3 is expected, and 16.3 has a chance of 1 in 1000.
	table->set_seed(3);
	bool same = true;
	for (int i = 0; i < 1000; i++) {
		same = same && table->draw() == drawn[i];
	}
	CHECK(same);
	table->set_weights({ 0, 7 });
	CHECK(table->draw() == 1);

	// A long table takes about as long as a short one.
	PackedInt64Array many;
	PackedFloat32Array floats;
	for (int i = 0; i < 10000; i++) {
		many.push_back(1 + (i * 7919) % 1000);
		floats.push_back(many[i]);
	}
	table->set_weights(many);
	uint64_t start = OS::get_singleton()->get_ticks_usec();
	table->draw_many(1000000);
	const double fast = (OS::get_singleton()->get_ticks_usec() - start) / 1000.0;
	RandomPCG random(1);
	start = OS::get_singleton()->get_ticks_usec();
	int64_t sum = 0;
	for (int i = 0; i < 1000; i++) {
		sum += random.rand_weighted(floats);
	}
	const double slow = OS::get_singleton()->get_ticks_usec() - start;
	MESSAGE("One draw of 10,000 items took ", fast, " ns, and ", slow, " ns with rand_weighted (", sum, ").");
}

TEST_CASE("[Mathdot][StateDiff] Finds every difference") {
	RandomPCG random(5);
	for (const int changes : { 0, 1, 10, 100, 1000 }) {
		PackedInt64Array here;
		PackedInt64Array there;
		HashSet<int64_t> only_here;
		HashSet<int64_t> only_there;
		for (int i = 0; i < 5000; i++) {
			const int64_t item = MathdotStateDiff::make_item(i, { (uint8_t)i, 1 });
			here.push_back(item);
			// Half of the changes are different states, and the others are objects that only one side has.
			if (i < changes / 3) {
				const int64_t other = MathdotStateDiff::make_item(i, { (uint8_t)i, 2 });
				there.push_back(other);
				only_there.insert(other);
				only_here.insert(item);
			} else if (i < changes / 3 + changes - changes / 3 * 2) {
				only_here.insert(item);
			} else {
				there.push_back(item);
			}
		}
		Ref<MathdotStateDiff> host;
		Ref<MathdotStateDiff> player;
		host.instantiate();
		player.instantiate();
		host->set_items(there, 99);
		player->set_items(here, 99);
		int64_t bytes = 0;
		while (!player->is_done() && bytes < 200000) {
			const PackedByteArray cells = host->get_cells(player->get_read_count(), 1);
			bytes += cells.size();
			player->read_cells(cells);
		}
		MESSAGE(changes, " differences took ", bytes, " bytes.");
		CHECK(player->is_done());
		bool right = player->get_missing().size() == (int64_t)only_there.size() && player->get_extra().size() == (int64_t)only_here.size();
		for (const int64_t item : player->get_missing()) {
			right = right && only_there.has(item);
		}
		for (const int64_t item : player->get_extra()) {
			right = right && only_here.has(item) && MathdotStateDiff::get_item_id(item) < changes;
		}
		CHECK(right);
		CHECK(bytes <= 15 * 3 * MAX(changes, 1) + 15);
	}
}

TEST_CASE("[Mathdot][StateDiff] Random bytes can't break it") {
	RandomPCG random(6);
	ERR_PRINT_OFF;
	for (int i = 0; i < 300; i++) {
		Ref<MathdotStateDiff> diff;
		diff.instantiate();
		diff->set_items({ 1, 2, 3 }, 0);
		PackedByteArray bytes;
		for (uint32_t j = random.rand() % 400; j > 0; j--) {
			bytes.push_back(random.rand() % 3 == 0 ? random.rand() : random.rand() % 2);
		}
		diff->read_cells(bytes);
	}
	Ref<MathdotStateDiff> diff;
	diff.instantiate();
	diff->set_items({ 1, 1 }, 0);
	ERR_PRINT_ON;
	CHECK(diff->get_cells(0, 1).size() == 13);
}

TEST_CASE("[Mathdot][Random] Bursts keep their average rate") {
	int64_t plain = 0;
	int64_t bursts = 0;
	int plain_quiet = 0;
	int bursts_quiet = 0;
	for (int seed = 0; seed < 200; seed++) {
		for (const bool burst : { false, true }) {
			const PackedFloat64Array times = MathdotRandom::burst_times(0.2, burst ? 0.8 : 0.0, 2.0, 1000.0, seed);
			(burst ? bursts : plain) += times.size();
			int at = 0;
			bool sorted = true;
			for (int i = 0; i < 100; i++) {
				const int before = at;
				while (at < times.size() && times[at] < (i + 1) * 10.0) {
					sorted = sorted && times[at] >= i * 10.0;
					at++;
				}
				(burst ? bursts_quiet : plain_quiet) += at == before;
			}
			CHECK(sorted);
			CHECK(at == times.size());
		}
	}
	// 40,000 events are expected. The spread of the bursts is 1 / (1 - 0.8) times larger.
	CHECK(plain == doctest::Approx(40000).epsilon(0.02));
	CHECK(bursts == doctest::Approx(40000).epsilon(0.08));
	MESSAGE("Quiet stretches of 10 seconds: ", plain_quiet / 200.0, "% without bursts, ", bursts_quiet / 200.0, "% with them.");
	CHECK(plain_quiet / 200.0 == doctest::Approx(13.5).epsilon(0.1));
	CHECK(bursts_quiet > plain_quiet * 3);
}

TEST_CASE("[Mathdot][Random] Any two matching cards share exactly one symbol") {
	for (const int size : { 3, 4, 6, 8, 12 }) {
		const PackedInt32Array cards = MathdotRandom::matching_cards(size);
		const int count = size * size - size + 1;
		REQUIRE(cards.size() == count * size);
		bool valid = true;
		for (int i = 0; i < count; i++) {
			for (int j = 0; j < i; j++) {
				int shared = 0;
				for (int a = 0; a < size; a++) {
					for (int b = 0; b < size; b++) {
						shared += cards[i * size + a] == cards[j * size + b];
					}
				}
				valid = valid && shared == 1;
			}
		}
		for (const int symbol : cards) {
			valid = valid && symbol >= 0 && symbol < count;
		}
		CHECK(valid);
	}
	ERR_PRINT_OFF;
	CHECK(MathdotRandom::matching_cards(7).is_empty());
	CHECK(MathdotRandom::matching_cards(0).is_empty());
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Random] Shared items are fair up to one item") {
	RandomPCG random(2);
	int fair = 0;
	int no_envy = 0;
	for (int round = 0; round < 1000; round++) {
		const int players = 4;
		const int items = 12;
		PackedFloat64Array wishes;
		for (int i = 0; i < players * items; i++) {
			wishes.push_back(random.rand() % 5 == 0 ? 0.0 : random.randd());
		}
		const PackedInt32Array owners = MathdotRandom::share_items(wishes, players);
		REQUIRE(owners.size() == items);
		bool up_to_one = true;
		bool none = true;
		for (int i = 0; i < players; i++) {
			double sums[4] = {};
			double best[4] = {};
			for (int j = 0; j < items; j++) {
				sums[owners[j]] += wishes[i * items + j];
				best[owners[j]] = MAX(best[owners[j]], wishes[i * items + j]);
			}
			for (int j = 0; j < players; j++) {
				up_to_one = up_to_one && (i == j || sums[j] - best[j] <= sums[i] + 1e-6);
				none = none && sums[j] <= sums[i] + 1e-6;
			}
		}
		fair += up_to_one;
		no_envy += none;
	}
	CHECK(fair == 1000);
	MESSAGE("Nobody preferred another pile in ", no_envy, " of 1000 cases.");
	CHECK(no_envy > 800);
	CHECK(MathdotRandom::share_items({ 1, 0, 0, 1 }, 2) == PackedInt32Array({ 0, 1 }));
	CHECK(MathdotRandom::share_items({ 0, 0, 0, 0 }, 2).size() == 2);
}

TEST_CASE("[Mathdot][Shapes] Packed rectangles don't overlap, and need no more room than before") {
	RandomPCG random(4);
	for (const int count : { 20, 60, 200 }) {
		int smaller = 0;
		int larger = 0;
		bool valid = true;
		for (int round = 0; round < 20; round++) {
			PackedVector2Array sizes;
			Vector<Size2i> old_sizes;
			for (int i = 0; i < count; i++) {
				const Vector2i size(8 + random.rand() % 120, 8 + random.rand() % 120);
				sizes.push_back(size);
				old_sizes.push_back(size);
			}
			const Dictionary packed = MathdotShapes::pack_rects(sizes);
			const PackedVector2Array points = packed["points"];
			const Vector2i sheet = packed["size"];
			for (int i = 0; i < count; i++) {
				const Rect2i rect(points[i], sizes[i]);
				valid = valid && Rect2i(Vector2i(), sheet).encloses(rect);
				for (int j = 0; j < i; j++) {
					valid = valid && !rect.intersects(Rect2i(points[j], sizes[j]));
				}
			}
			Vector<Point2i> old_points;
			Size2i old_sheet;
			Geometry2D::make_atlas(old_sizes, old_points, old_sheet);
			const int64_t old_area = (int64_t)Math::next_power_of_2((uint32_t)old_sheet.x) * Math::next_power_of_2((uint32_t)old_sheet.y);
			const int64_t area = (int64_t)sheet.x * sheet.y;
			smaller += area < old_area;
			larger += area > old_area;
		}
		CHECK(valid);
		CHECK(larger == 0);
		MESSAGE("With ", count, " rectangles, the sheet was smaller than with make_atlas in ", smaller, " of 20 cases.");
	}
	CHECK(Vector2i(MathdotShapes::pack_rects({ Vector2(64, 64), Vector2(64, 64), Vector2(64, 64), Vector2(64, 64) })["size"]) == Vector2i(128, 128));
	CHECK(Vector2i(MathdotShapes::pack_rects(PackedVector2Array())["size"]) == Vector2i(1, 1));
	ERR_PRINT_OFF;
	CHECK(MathdotShapes::pack_rects({ Vector2(0, 5) }).is_empty());
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Motion] Curves are exact at any frame rate") {
	const Vector3 start(12, 6, 3);
	const Vector3 gravity(0, -9.8, 0);
	for (const Vector3 &turning : { Vector3(0, 0, 0), Vector3(0.001, 0, 0.002), Vector3(1, 12, -2) }) {
		// Many tiny steps of a simple method, as a reference.
		{
			double x[3] = {};
			double v[3] = { start.x, start.y, start.z };
			const double w[3] = { turning.x, turning.y, turning.z };
			const int steps = 400000;
			const double h = 2.0 / steps;
			for (int i = 0; i < steps; i++) {
				// The midpoint method.
				double middle[3];
				for (int j = 0; j < 3; j++) {
					const int k = (j + 1) % 3;
					const int l = (j + 2) % 3;
					middle[j] = v[j] + h * 0.5 * (w[k] * v[l] - w[l] * v[k] + gravity[j]);
				}
				for (int j = 0; j < 3; j++) {
					const int k = (j + 1) % 3;
					const int l = (j + 2) % 3;
					v[j] += h * (w[k] * middle[l] - w[l] * middle[k] + gravity[j]);
					x[j] += h * middle[j];
				}
			}
			for (const int rate : { 1, 30, 144 }) {
				Vector3 place;
				Vector3 velocity = start;
				for (int i = 0; i < rate * 2; i++) {
					const PackedVector3Array moved = MathdotMotion::curve(velocity, gravity, turning, 1.0 / rate);
					place += moved[0];
					velocity = moved[1];
				}
				CHECK(place.distance_to(Vector3(x[0], x[1], x[2])) < 0.001);
				CHECK(velocity.distance_to(Vector3(v[0], v[1], v[2])) < 0.001);
			}
		}
	}
	Vector3 velocity = start;
	for (int i = 0; i < 36000; i++) {
		velocity = MathdotMotion::curve(velocity, Vector3(), Vector3(0, 12, 0), 1.0 / 60.0)[1];
	}
	CHECK(velocity.length() == doctest::Approx(start.length()).epsilon(0.001));
}

TEST_CASE("[Mathdot][Motion] Nobody falls into a pit") {
	RandomPCG random(8);
	int fell = 0;
	int fell_without = 0;
	double deepest = 0.0;
	int changed = 0;
	int ticks = 0;
	for (int run = 0; run < 200; run++) {
		// Twelve round pits, with room between them.
		LocalVector<Vector3> pits;
		while (pits.size() < 12) {
			const Vector3 pit(random.randd() * 40.0 - 20.0, 0, random.randd() * 40.0 - 20.0);
			bool free = pit.length() > 5.0;
			for (const Vector3 &other : pits) {
				free = free && pit.distance_to(other) > 6.0;
			}
			if (free) {
				pits.push_back(pit);
			}
		}
		for (const bool safe : { false, true }) {
			Vector3 place;
			Vector3 velocity;
			Vector3 wanted;
			bool dead = false;
			const double delta = run % 2 ? 1.0 / 60.0 : 1.0 / 20.0;
			for (int i = 0; i * delta < 30.0 && !dead; i++) {
				if (random.rand() % 20 == 0) {
					wanted = Vector3(random.randd() - 0.5, 0, random.randd() - 0.5).normalized() * 20.0 - velocity - place * 0.2;
					wanted = wanted.limit_length(20.0);
				}
				Vector3 push = wanted;
				if (safe) {
					PackedVector3Array directions;
					PackedFloat64Array gaps;
					for (const Vector3 &pit : pits) {
						directions.push_back(place.direction_to(pit));
						gaps.push_back(place.distance_to(pit) - 1.5);
					}
					push = MathdotMotion::stay_safe(wanted, velocity, directions, gaps, 16.0, 20.0, delta);
					CHECK(push.length() < 20.001);
					ticks++;
					changed += push.distance_to(wanted) > 0.01;
				}
				velocity += push * delta;
				place += velocity * delta;
				for (const Vector3 &pit : pits) {
					// Stopping at the very edge is fine, except for rounding.
					dead = dead || place.distance_to(pit) < 1.4999;
					if (safe) {
						deepest = MAX(deepest, 1.5 - place.distance_to(pit));
					}
				}
			}
			(safe ? fell : fell_without) += dead;
		}
	}
	MESSAGE("Fell in: ", fell_without, " of 200 without help, and ", fell, " with it. The push was changed in ", 100.0 * changed / ticks, "% of all ticks. The furthest over the edge was ", deepest * 1000.0, " mm.");
	CHECK(fell == 0);
	CHECK(fell_without > 100);
	CHECK(MathdotMotion::stay_safe(Vector3(1, 2, 3), Vector3(), PackedVector3Array(), PackedFloat64Array(), 1.0, 10.0, 0.1) == Vector3(1, 2, 3));
}

TEST_CASE("[Mathdot][Statistics] Waiting before unloading never costs more than twice the best choice") {
	CHECK(MathdotStatistics::unload_wait(30.0, 1.0) == doctest::Approx(30.0));
	CHECK(MathdotStatistics::unload_wait(30.0, 0.0) == 0.0);
	for (const double needed : { 1.0, 10.0, 29.0, 31.0, 100.0, 1000.0 }) {
		const double best = MIN(needed, 30.0);
		double sum = 0.0;
		for (int i = 0; i < 10000; i++) {
			const double wait = MathdotStatistics::unload_wait(30.0, (i + 0.5) / 10000.0);
			sum += needed <= wait ? needed : wait + 30.0;
		}
		CHECK(sum / 10000.0 <= best * 1.583);
	}
}

TEST_CASE("[Mathdot][Water] A lake with islands stays still, and no water gets lost") {
	const Vector2i size(64, 64);
	PackedFloat32Array ground;
	for (int y = 0; y < size.y; y++) {
		for (int x = 0; x < size.x; x++) {
			ground.push_back(2.0 * Math::sin(x * 0.3) * Math::cos(y * 0.23) + 0.02 * x);
		}
	}
	Ref<MathdotWater> water;
	water.instantiate();
	water->setup(size, 1.0, ground);
	water->fill(1.0);
	const double volume = water->get_volume();
	const PackedFloat32Array before = water->get_depths();
	int islands = 0;
	for (const float depth : before) {
		islands += depth == 0.0f;
	}
	CHECK(islands > 100);
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	for (int i = 0; i < 6000; i++) {
		water->advance(0.1);
	}
	MESSAGE("Ten minutes of a lake took ", (OS::get_singleton()->get_ticks_usec() - start) / 1000.0, " ms.");
	float fastest = 0.0f;
	for (const Vector2 &velocity : water->get_velocities()) {
		fastest = MAX(fastest, velocity.length());
	}
	CHECK(fastest < 1e-6);
	CHECK(water->get_volume() == doctest::Approx(volume).epsilon(1e-12));

	// A dam breaks over dry hills.
	PackedFloat32Array depths;
	for (int i = 0; i < size.x * size.y; i++) {
		depths.push_back(i % size.x < 16 ? 4.0f : 0.0f);
	}
	water->set_depths(depths);
	const double dam = water->get_volume();
	bool valid = true;
	for (int i = 0; i < 600; i++) {
		water->advance(1.0 / 20.0);
		for (const float depth : water->get_depths()) {
			valid = valid && depth >= 0.0f && depth < 8.0f;
		}
	}
	CHECK(valid);
	CHECK(water->get_volume() == doctest::Approx(dam).epsilon(1e-9));
	CHECK(water->get_depths()[size.x * 32 + 62] > 0.0f);
	fastest = 0.0f;
	for (const Vector2 &velocity : water->get_velocities()) {
		fastest = MAX(fastest, velocity.length());
	}
	CHECK(fastest > 0.01f);
	CHECK(fastest < 30.0f);
}

TEST_CASE("[Mathdot][Water] A dam break on flat ground has the right shape") {
	// The exact solution for a long channel is known (Stoker, 1957).
	PackedFloat32Array ground;
	ground.resize_initialized(400 * 1);
	Ref<MathdotWater> water;
	water.instantiate();
	water->setup(Vector2i(400, 1), 0.25, ground);
	PackedFloat32Array depths;
	for (int i = 0; i < 400; i++) {
		depths.push_back(i < 200 ? 2.0f : 1.0f);
	}
	water->set_depths(depths);
	water->set_gravity(10.0);
	water->advance(5.0);
	// Between the two waves, the depth is where both relations between depth and speed meet.
	double low = 1.0;
	double high = 2.0;
	for (int i = 0; i < 60; i++) {
		const double middle = (low + high) * 0.5;
		const double falling = 2.0 * (Math::sqrt(20.0) - Math::sqrt(10.0 * middle));
		const double rising = (middle - 1.0) * Math::sqrt(5.0 * (middle + 1.0) / middle);
		(falling > rising ? low : high) = middle;
	}
	CHECK(water->get_depths()[200] == doctest::Approx(low).epsilon(0.01));
	CHECK(water->get_velocities()[200].x == doctest::Approx(2.0 * (Math::sqrt(20.0) - Math::sqrt(10.0 * low))).epsilon(0.02));
}

TEST_CASE("[Mathdot][Graphs] Dodge spots agree with a full search of the chase") {
	RandomPCG random(4);
	int safe = 0;
	for (int run = 0; run < 300; run++) {
		const int count = 4 + random.rand(9);
		PackedInt32Array links;
		LocalVector<bool> linked;
		linked.resize_initialized(count * count);
		for (int i = 0; i < count; i++) {
			linked[i * count + i] = true;
			for (int j = 0; j < i; j++) {
				// Always in one piece.
				if (j == i - 1 || random.randd() < 0.3) {
					links.push_back(i);
					links.push_back(j);
					linked[i * count + j] = true;
					linked[j * count + i] = true;
				}
			}
		}
		// Whether the chaser wins with the runner to move, worked out backwards.
		LocalVector<bool> won;
		won.resize_initialized(count * count);
		for (int i = 0; i < count; i++) {
			won[i * count + i] = true;
		}
		bool changed = true;
		while (changed) {
			changed = false;
			for (int chaser = 0; chaser < count; chaser++) {
				for (int runner = 0; runner < count; runner++) {
					if (won[chaser * count + runner]) {
						continue;
					}
					bool caught = true;
					for (int to = 0; to < count && caught; to++) {
						if (!linked[runner * count + to]) {
							continue;
						}
						bool answer = false;
						for (int step = 0; step < count && !answer; step++) {
							answer = linked[chaser * count + step] && won[step * count + to];
						}
						caught = answer;
					}
					if (caught) {
						won[chaser * count + runner] = true;
						changed = true;
					}
				}
			}
		}
		bool always = false;
		for (int chaser = 0; chaser < count; chaser++) {
			bool all = true;
			for (int runner = 0; runner < count; runner++) {
				all = all && won[chaser * count + runner];
			}
			always = always || all;
		}
		CHECK(MathdotGraphs::find_dodge_spots(count, links).is_empty() == always);
		safe += !always;
	}
	CHECK(safe > 30);
	CHECK(safe < 270);
}

TEST_CASE("[Mathdot][Graphs] Frames are as stiff as an exact calculation says") {
	RandomPCG random(5);
	for (int run = 0; run < 500; run++) {
		const int count = 2 + random.rand(9);
		const int beam_count = random.rand(count * 3);
		PackedInt32Array beams;
		LocalVector<double> places;
		for (int i = 0; i < count; i++) {
			places.push_back(random.randd() * 10.0);
			places.push_back(random.randd() * 10.0);
		}
		LocalVector<LocalVector<double>> rows;
		for (int i = 0; i < beam_count; i++) {
			const int a = random.rand(count);
			const int b = (a + 1 + random.rand(count - 1)) % count;
			beams.push_back(a);
			beams.push_back(b);
			LocalVector<double> row;
			row.resize_initialized(count * 2);
			for (int k = 0; k < 2; k++) {
				row[a * 2 + k] = places[a * 2 + k] - places[b * 2 + k];
				row[b * 2 + k] = -row[a * 2 + k];
			}
			rows.push_back(std::move(row));
		}
		// Which beams don't add anything to the ones before them, by elimination.
		PackedInt32Array spares;
		LocalVector<LocalVector<double>> kept;
		LocalVector<int> pivots;
		for (int i = 0; i < beam_count; i++) {
			LocalVector<double> row(rows[i]);
			for (uint32_t j = 0; j < kept.size(); j++) {
				const double factor = row[pivots[j]] / kept[j][pivots[j]];
				for (int k = 0; k < count * 2; k++) {
					row[k] -= factor * kept[j][k];
				}
				row[pivots[j]] = 0.0;
			}
			int largest = 0;
			for (int k = 0; k < count * 2; k++) {
				if (Math::abs(row[k]) > Math::abs(row[largest])) {
					largest = k;
				}
			}
			if (Math::abs(row[largest]) < 1e-7) {
				spares.push_back(i);
			} else {
				kept.push_back(std::move(row));
				pivots.push_back(largest);
			}
		}
		const Dictionary result = MathdotGraphs::test_frame(count, beams);
		CHECK((int)result["wobbles"] == count * 2 - 3 - (int)kept.size());
		CHECK((PackedInt32Array)result["spares"] == spares);
	}
}

TEST_CASE("[Mathdot][Random] Sliding puzzles can always be solved") {
	// Every position that can be reached, for a full board, and for one with a missing corner.
	for (const PackedByteArray &walls : { PackedByteArray(), PackedByteArray({ 0, 0, 1, 0, 0, 0, 0, 0, 0 }) }) {
		const Vector2i size(3, 3);
		const int count = size.x * size.y;
		auto pack = [&](const PackedInt32Array &p_board) {
			uint64_t key = 0;
			for (const int piece : p_board) {
				key = key * 16 + piece;
			}
			return key;
		};
		PackedInt32Array board;
		int home = 0;
		for (int i = 0; i < count; i++) {
			board.push_back(i);
			if (walls.is_empty() || !walls[i]) {
				home = i;
			}
		}
		HashSet<uint64_t> reached;
		LocalVector<PackedInt32Array> open;
		open.push_back(board);
		reached.insert(pack(board));
		for (uint32_t i = 0; i < open.size(); i++) {
			const PackedInt32Array now = open[i];
			const int gap = now.find(home);
			for (const Vector2i &side : { Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1) }) {
				const Vector2i to = Vector2i(gap % size.x, gap / size.x) + side;
				if (!Rect2i(Vector2i(), size).has_point(to) || (!walls.is_empty() && walls[to.y * size.x + to.x])) {
					continue;
				}
				PackedInt32Array after = now;
				after.set(gap, now[to.y * size.x + to.x]);
				after.set(to.y * size.x + to.x, home);
				if (!reached.has(pack(after))) {
					reached.insert(pack(after));
					open.push_back(after);
				}
			}
		}
		// Half of all orders.
		CHECK(reached.size() == (walls.is_empty() ? 181440 : 20160));
		HashSet<uint64_t> found;
		bool solvable = true;
		for (int seed = 0; seed < 5000; seed++) {
			const uint64_t key = pack(MathdotRandom::mix_slides(size, walls, seed));
			solvable = solvable && reached.has(key);
			found.insert(key);
		}
		CHECK(solvable);
		// About 4,932 and 4,429 for an even choice.
		CHECK(found.size() > (walls.is_empty() ? 4800 : 4300));
	}
	ERR_PRINT_OFF;
	CHECK(MathdotRandom::mix_slides(Vector2i(2, 2), PackedByteArray(), 1).is_empty());
	CHECK(MathdotRandom::mix_slides(Vector2i(9, 1), PackedByteArray(), 1).is_empty());
	CHECK(MathdotRandom::mix_slides(Vector2i(3, 3), PackedByteArray({ 0, 0, 0, 0, 1, 0, 0, 0, 0 }), 1).is_empty());
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Random] Frost grows with the known density") {
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	double slope = 0.0;
	for (int seed = 0; seed < 4; seed++) {
		const PackedVector2Array specks = MathdotRandom::grow_frost(30000, seed);
		REQUIRE(specks.size() == 30000);
		// The typical distance from the middle grows with a fixed power of the number of specks.
		double sizes[2] = {};
		double sum = 0.0;
		Vector2 middle;
		for (int i = 0; i < specks.size(); i++) {
			middle += specks[i];
			sum += specks[i].length_squared();
			if (i + 1 == 1000 || i + 1 == 30000) {
				sizes[i + 1 == 30000] = Math::sqrt(sum / (i + 1) - (middle / (i + 1)).length_squared());
			}
		}
		slope += Math::log(sizes[1] / sizes[0]) / Math::log(30.0) / 4.0;
		if (seed == 0) {
			bool touching = true;
			bool overlapping = false;
			for (int i = 1; i < 3000; i++) {
				real_t nearest = 100.0;
				for (int j = 0; j < i; j++) {
					nearest = MIN(nearest, specks[i].distance_to(specks[j]));
				}
				touching = touching && nearest < 1.002;
				overlapping = overlapping || nearest < 0.999;
			}
			CHECK(touching);
			CHECK_FALSE(overlapping);
		}
	}
	MESSAGE("30,000 specks took ", (OS::get_singleton()->get_ticks_usec() - start) / 4000.0, " ms, and the power is ", slope, ".");
	CHECK(slope == doctest::Approx(0.585).epsilon(0.04));
	CHECK(MathdotRandom::grow_frost(100, 3) == MathdotRandom::grow_frost(100, 3));
}

TEST_CASE("[Mathdot][Statistics] Votes pick what wins every duel") {
	// A well-known example of Schulze's method, with a circle of duels.
	TypedArray<PackedInt32Array> ballots;
	const struct {
		int count;
		const char *order;
	} groups[] = { { 5, "ACBED" }, { 5, "ADECB" }, { 8, "BEDAC" }, { 3, "CABED" }, { 7, "CAEBD" }, { 2, "CBADE" }, { 7, "DCEBA" }, { 8, "EBADC" } };
	for (const auto &group : groups) {
		for (int i = 0; i < group.count; i++) {
			PackedInt32Array ballot;
			for (int j = 0; j < 5; j++) {
				ballot.push_back(group.order[j] - 'A');
			}
			ballots.push_back(ballot);
		}
	}
	CHECK(MathdotStatistics::rank_votes(ballots, 5, 1) == PackedInt32Array({ 4, 0, 2, 1, 3 }));

	RandomPCG random(6);
	int winners = 0;
	for (int run = 0; run < 1000; run++) {
		ballots.clear();
		int duels[4][4] = {};
		for (int i = 0; i < 9; i++) {
			PackedInt32Array ballot = { 0, 1, 2, 3 };
			for (int j = 3; j > 0; j--) {
				const int other = random.rand(j + 1);
				const int piece = ballot[j];
				ballot.set(j, ballot[other]);
				ballot.set(other, piece);
			}
			ballot.resize(1 + random.rand(4));
			for (int j = 0; j < 4; j++) {
				for (int k = 0; k < 4; k++) {
					const int place = ballot.find(j);
					const int other = ballot.find(k);
					duels[j][k] += place >= 0 && (other < 0 || place < other);
				}
			}
			ballots.push_back(ballot);
		}
		const PackedInt32Array ranking = MathdotStatistics::rank_votes(ballots, 4, run);
		REQUIRE(ranking.size() == 4);
		for (int i = 0; i < 4; i++) {
			bool wins = true;
			for (int j = 0; j < 4; j++) {
				wins = wins && (i == j || duels[i][j] > duels[j][i]);
			}
			if (wins) {
				winners++;
				CHECK(ranking[0] == i);
			}
		}
	}
	CHECK(winners > 300);
	// Without votes, the seed decides.
	CHECK(MathdotStatistics::rank_votes(TypedArray<PackedInt32Array>(), 5, 1).size() == 5);
}

TEST_CASE("[Mathdot][Text] Typos are counted like in the usual way") {
	CHECK(MathdotText::count_typos("kitten", "sitting") == 3);
	CHECK(MathdotText::count_typos("", "abc") == 3);
	CHECK(MathdotText::count_typos("", "") == 0);
	CHECK(MathdotText::count_typos(U"Žižek", U"Zižka") == 3);
	RandomPCG random(9);
	int wrong = 0;
	for (int run = 0; run < 3000; run++) {
		String words[2];
		// Around the length of 64, the method changes.
		const int longest = run % 3 == 0 ? 80 : 12;
		for (String &word : words) {
			const int length = random.rand(longest);
			for (int i = 0; i < length; i++) {
				word += U"abcž"[random.rand(4)];
			}
		}
		const int width = words[1].length() + 1;
		LocalVector<int> table;
		table.resize((words[0].length() + 1) * width);
		for (int i = 0; i <= words[0].length(); i++) {
			for (int j = 0; j < width; j++) {
				int typos = MAX(i, j);
				if (i > 0 && j > 0) {
					typos = MIN(MIN(table[(i - 1) * width + j], table[i * width + j - 1]) + 1, table[(i - 1) * width + j - 1] + (words[0][i - 1] != words[1][j - 1]));
				}
				table[i * width + j] = typos;
			}
		}
		const int expected = table[words[0].length() * width + width - 1];
		wrong += MathdotText::count_typos(words[0], words[1]) != expected;
		wrong += MathdotText::count_typos(words[1], words[0]) != expected;
		wrong += MathdotText::find_closest(words[0], { words[1], words[0] }, 1) != PackedInt32Array({ expected == 0 ? 0 : 1 });
	}
	CHECK(wrong == 0);

	PackedStringArray names;
	for (int i = 0; i < 100000; i++) {
		String name;
		for (int j = 0; j < 12; j++) {
			name += char32_t('a' + random.rand(26));
		}
		names.push_back(name);
	}
	String typed = names[777];
	typed[3] = '#';
	typed = typed.substr(1);
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	const PackedInt32Array closest = MathdotText::find_closest(typed, names, 5);
	MESSAGE("Searching 100,000 names took ", (OS::get_singleton()->get_ticks_usec() - start) / 1000.0, " ms.");
	REQUIRE(closest.size() == 5);
	CHECK(closest[0] == 777);
}

TEST_CASE("[Mathdot][Random] Rare events have the right odds") {
	for (const double chance : { 0.0001, 0.01, 0.7 }) {
		double sum = 0.0;
		double low_half = 0.0;
		int neighbors = 0;
		const int runs = 200;
		for (int seed = 0; seed < runs; seed++) {
			const PackedInt32Array events = MathdotRandom::rare_events(100000, chance, seed);
			sum += events.size();
			for (int i = 0; i < events.size(); i++) {
				low_half += events[i] < 50000;
				neighbors += i > 0 && events[i] == events[i - 1] + 1;
				if (i > 0 && events[i] <= events[i - 1]) {
					FAIL("The events must be in order.");
				}
			}
		}
		const double expected = 100000.0 * chance * runs;
		CHECK(Math::abs(sum - expected) < 5.0 * Math::sqrt(expected * (1.0 - chance)));
		CHECK(Math::abs(low_half - expected / 2.0) < 5.0 * Math::sqrt(expected / 2.0));
		// Whether one happens says nothing about the next one.
		CHECK(Math::abs(neighbors - expected * chance) < 10.0 * Math::sqrt(expected * chance) + 3.0);
	}
	CHECK(MathdotRandom::rare_events(5, 1.0, 1) == PackedInt32Array({ 0, 1, 2, 3, 4 }));
	CHECK(MathdotRandom::rare_events(5, 0.0, 1).is_empty());
}

} // namespace TestMathdotPlanning
