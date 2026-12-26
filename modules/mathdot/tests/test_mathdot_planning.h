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

#include "../mathdot_network.h"
#include "../mathdot_planning.h"
#include "../mathdot_random.h"
#include "../mathdot_shapes.h"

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

} // namespace TestMathdotPlanning
