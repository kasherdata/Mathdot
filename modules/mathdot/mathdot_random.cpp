/**************************************************************************/
/*  mathdot_random.cpp                                                    */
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


#include "mathdot_random.h"

#include "core/object/class_db.h"
#include "core/templates/sort_array.h"

static constexpr int64_t MAX_CELLS = 1 << 26;

static int popcount64(uint64_t p_value) {
	p_value -= (p_value >> 1) & 0x5555555555555555ull;
	p_value = (p_value & 0x3333333333333333ull) + ((p_value >> 2) & 0x3333333333333333ull);
	return (((p_value + (p_value >> 4)) & 0x0f0f0f0f0f0f0f0full) * 0x0101010101010101ull) >> 56;
}

// The place of the lowest bit that is set.
static int first_bit(uint64_t p_value) {
	return popcount64((p_value & (~p_value + 1)) - 1);
}

// A number from 0 to p_limit - 1. RandomPCG only does this for 32 bits.
static uint32_t below(RandomPCG &r_random, uint32_t p_limit) {
	return r_random.rand(p_limit);
}

// A number above 0 and at most 1, with all the digits of a double.
static double above_zero(RandomPCG &r_random) {
	const uint64_t high = r_random.rand();
	const uint64_t bits = (high << 21) ^ r_random.rand();
	return (double)((bits & ((1ull << 53) - 1)) + 1) / (double)(1ull << 53);
}

// MathdotRandom

PackedInt32Array MathdotRandom::spanning_tree(int p_point_count, const PackedInt32Array &p_links, const PackedFloat64Array &p_weights, uint64_t p_seed) {
	PackedInt32Array chosen;
	ERR_FAIL_COND_V(p_point_count < 0, chosen);
	ERR_FAIL_COND_V_MSG(p_links.size() % 2 != 0, chosen, "Every link needs two points.");
	const int link_count = p_links.size() / 2;
	ERR_FAIL_COND_V_MSG(!p_weights.is_empty() && p_weights.size() != link_count, chosen, "There must be one weight for each link, or none at all.");
	if (p_point_count < 2) {
		return chosen;
	}
	// The links of each point, one after another.
	LocalVector<int> first;
	first.resize(p_point_count + 1);
	for (int &value : first) {
		value = 0;
	}
	for (int i = 0; i < p_links.size(); i++) {
		ERR_FAIL_INDEX_V(p_links[i], p_point_count, chosen);
		first[p_links[i] + 1]++;
	}
	for (int i = 0; i < link_count && !p_weights.is_empty(); i++) {
		ERR_FAIL_COND_V_MSG(!(p_weights[i] > 0.0) || !Math::is_finite(p_weights[i]), chosen, "The weights must be above 0.");
	}
	for (int i = 0; i < p_point_count; i++) {
		first[i + 1] += first[i];
	}
	LocalVector<int> links;
	LocalVector<double> sums; // Of the weights so far, for every point.
	links.resize(p_links.size());
	sums.resize(p_links.size());
	LocalVector<int> place(first);
	for (int i = 0; i < p_links.size(); i++) {
		links[place[p_links[i]]++] = i;
	}
	for (int i = 0; i < p_point_count; i++) {
		double sum = 0.0;
		for (int j = first[i]; j < first[i + 1]; j++) {
			sum += p_weights.is_empty() ? 1.0 : p_weights[links[j] / 2];
			sums[j] = sum;
		}
	}
	// All points must hang together, or the walk below would never end.
	LocalVector<bool> reached;
	reached.resize(p_point_count);
	for (bool &value : reached) {
		value = false;
	}
	LocalVector<int> open;
	open.push_back(0);
	reached[0] = true;
	for (uint32_t i = 0; i < open.size(); i++) {
		for (int j = first[open[i]]; j < first[open[i] + 1]; j++) {
			const int other = p_links[links[j] ^ 1];
			if (!reached[other]) {
				reached[other] = true;
				open.push_back(other);
			}
		}
	}
	ERR_FAIL_COND_V_MSG((int)open.size() != p_point_count, chosen, "The links don't connect all points.");

	// Wilson's algorithm. Remembering only the last way out of each point erases the loops of the walk.
	RandomPCG random(p_seed);
	LocalVector<int> exit;
	exit.resize(p_point_count);
	for (int i = 0; i < p_point_count; i++) {
		reached[i] = false;
	}
	reached[below(random, p_point_count)] = true;
	for (int i = 0; i < p_point_count; i++) {
		int at = i;
		while (!reached[at]) {
			const int begin = first[at];
			const int end = first[at + 1];
			int pick;
			if (p_weights.is_empty()) {
				pick = begin + below(random, end - begin);
			} else {
				const double target = above_zero(random) * sums[end - 1];
				int low = begin;
				int high = end - 1;
				while (low < high) {
					const int middle = (low + high) / 2;
					if (sums[middle] >= target) {
						high = middle;
					} else {
						low = middle + 1;
					}
				}
				pick = low;
			}
			exit[at] = links[pick];
			at = p_links[links[pick] ^ 1];
		}
		at = i;
		while (!reached[at]) {
			reached[at] = true;
			chosen.push_back(exit[at] / 2);
			at = p_links[exit[at] ^ 1];
		}
	}
	return chosen;
}

PackedByteArray MathdotRandom::maze(const Vector2i &p_size, uint64_t p_seed) {
	PackedByteArray cells;
	ERR_FAIL_COND_V(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS, cells);
	const int count = p_size.x * p_size.y;
	cells.resize_initialized(count);
	uint8_t *w = cells.ptrw();
	const Vector2i sides[4] = { Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1) };
	RandomPCG random(p_seed);
	LocalVector<bool> reached;
	LocalVector<uint8_t> exit;
	reached.resize(count);
	exit.resize(count);
	for (bool &value : reached) {
		value = false;
	}
	reached[below(random, count)] = true;
	for (int i = 0; i < count; i++) {
		int at = i;
		while (!reached[at]) {
			const Vector2i cell(at % p_size.x, at / p_size.x);
			int side;
			Vector2i next;
			do {
				side = random.rand() >> 30;
				next = cell + sides[side];
			} while (next.x < 0 || next.y < 0 || next.x >= p_size.x || next.y >= p_size.y);
			exit[at] = side;
			at = next.y * p_size.x + next.x;
		}
		at = i;
		while (!reached[at]) {
			reached[at] = true;
			const int side = exit[at];
			w[at] |= 1 << side;
			at += sides[side].y * p_size.x + sides[side].x;
			w[at] |= 1 << ((side + 2) % 4);
		}
	}
	return cells;
}

PackedByteArray MathdotRandom::cave(const Vector2i &p_size, const Vector2i &p_entrance, const Vector2i &p_exit, uint64_t p_seed) {
	PackedByteArray cells;
	ERR_FAIL_COND_V(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS, cells);
	const Rect2i area(Vector2i(), p_size);
	ERR_FAIL_COND_V_MSG(!area.has_point(p_entrance) || !area.has_point(p_exit), cells, "The entrance and the exit must be inside.");
	const int count = p_size.x * p_size.y;
	cells.resize_initialized(count);
	uint8_t *w = cells.ptrw();
	LocalVector<int> group;
	LocalVector<int> order;
	group.resize(count);
	order.resize(count);
	for (int i = 0; i < count; i++) {
		group[i] = i;
		order[i] = i;
	}
	auto find = [&](int p_cell) {
		while (group[p_cell] != p_cell) {
			group[p_cell] = group[group[p_cell]];
			p_cell = group[p_cell];
		}
		return p_cell;
	};
	auto open = [&](int p_cell) {
		w[p_cell] = 2;
		const int x = p_cell % p_size.x;
		const int neighbors[4] = { x + 1 < p_size.x ? p_cell + 1 : -1, x > 0 ? p_cell - 1 : -1, p_cell + p_size.x < count ? p_cell + p_size.x : -1, p_cell - p_size.x };
		for (const int neighbor : neighbors) {
			if (neighbor >= 0 && w[neighbor]) {
				group[find(neighbor)] = find(p_cell);
			}
		}
	};
	const int entrance = p_entrance.y * p_size.x + p_entrance.x;
	const int exit = p_exit.y * p_size.x + p_exit.x;
	open(entrance);
	if (exit != entrance) {
		open(exit);
	}
	RandomPCG random(p_seed);
	for (int i = 0; find(entrance) != find(exit); i++) {
		SWAP(order[i], order[i + below(random, count - i)]);
		if (!w[order[i]]) {
			open(order[i]);
		}
	}
	const int root = find(entrance);
	for (int i = 0; i < count; i++) {
		if (w[i] && find(i) == root) {
			w[i] = 1;
		}
	}
	return cells;
}

// A cipher that scrambles the numbers below 4^p_bits among themselves (a Feistel network).
static uint64_t scramble(uint64_t p_value, int p_bits, uint64_t p_seed, bool p_backwards) {
	static constexpr int ROUNDS = 8;
	const uint64_t mask = (1ull << p_bits) - 1;
	uint64_t left = p_value >> p_bits;
	uint64_t right = p_value & mask;
	for (int i = 0; i < ROUNDS; i++) {
		const int round = p_backwards ? ROUNDS - 1 - i : i;
		// The mixing step of SplitMix64.
		uint64_t mixed = (p_backwards ? left : right) + p_seed + (round + 1) * 0x9e3779b97f4a7c15ull;
		mixed = (mixed ^ (mixed >> 30)) * 0xbf58476d1ce4e5b9ull;
		mixed = (mixed ^ (mixed >> 27)) * 0x94d049bb133111ebull;
		mixed ^= mixed >> 31;
		if (p_backwards) {
			const uint64_t old_left = right ^ (mixed & mask);
			right = left;
			left = old_left;
		} else {
			const uint64_t new_right = left ^ (mixed & mask);
			left = right;
			right = new_right;
		}
	}
	return (left << p_bits) | right;
}

static int64_t shuffle(int64_t p_value, int64_t p_count, uint64_t p_seed, bool p_backwards) {
	ERR_FAIL_COND_V_MSG(p_value < 0 || p_value >= p_count, -1, "The number must be from 0 to count - 1.");
	int bits = 1;
	while (bits < 32 && (1ull << (2 * bits)) < (uint64_t)p_count) {
		bits++;
	}
	// Numbers that end up too high are scrambled again. That can't lead to a number that is already taken.
	// The seed is mixed first, or seeds in a row would share most of their rounds.
	uint64_t seed = (p_seed ^ (p_seed >> 32)) * 0xd6e8feb86659fd93ull;
	seed = (seed ^ (seed >> 32)) * 0xd6e8feb86659fd93ull;
	seed ^= seed >> 32;
	uint64_t value = p_value;
	do {
		value = scramble(value, bits, seed, p_backwards);
	} while (value >= (uint64_t)p_count);
	return value;
}

int64_t MathdotRandom::shuffle_at(int64_t p_position, int64_t p_count, uint64_t p_seed) {
	return shuffle(p_position, p_count, p_seed, false);
}

int64_t MathdotRandom::shuffle_find(int64_t p_item, int64_t p_count, uint64_t p_seed) {
	return shuffle(p_item, p_count, p_seed, true);
}

// The part after the point of 0.5 + p_index * p_step / 2^64, in whole numbers, so that it stays exact for any index.
static double even_part(int64_t p_index, uint64_t p_step) {
	const uint64_t part = 0x8000000000000000ull + (uint64_t)p_index * p_step;
	return (double)(part >> 11) / (double)(1ull << 53);
}

static real_t to_real_below_one(double p_value) {
	// Rounding to 32 bits could give 1.
	return MIN((real_t)p_value, (real_t)(1.0 - 1.0 / (1 << 24)));
}

Vector2 MathdotRandom::even_point_2d(int64_t p_index) {
	// 2^64 / p and 2^64 / p^2, where p^3 = p + 1.
	return Vector2(to_real_below_one(even_part(p_index, 0xc13fa9a902a6328full)), to_real_below_one(even_part(p_index, 0x91e10da5c79e7b1dull)));
}

Vector3 MathdotRandom::even_point_3d(int64_t p_index) {
	// 2^64 / q, 2^64 / q^2 and 2^64 / q^3, where q^4 = q + 1.
	return Vector3(to_real_below_one(even_part(p_index, 0xd1b54a32d192ed03ull)), to_real_below_one(even_part(p_index, 0xabc98388fb8fac03ull)), to_real_below_one(even_part(p_index, 0x8cb92ba72f3d8dd7ull)));
}

double MathdotRandom::pity_rate(double p_chance, int64_t p_guarantee) {
	ERR_FAIL_COND_V_MSG(!(p_chance >= 0.0 && p_chance <= 1.0), 0.0, "The chance must be from 0 to 1.");
	ERR_FAIL_COND_V_MSG(p_guarantee < 1, 0.0, "The guarantee must be at roll 1 or later.");
	if (p_chance == 0.0) {
		return 1.0 / p_guarantee;
	}
	if (p_chance == 1.0) {
		return 1.0;
	}
	// 1 - (1 - p)^N, without losing digits for small chances.
	return p_chance / -std::expm1(p_guarantee * std::log1p(-p_chance));
}

double MathdotRandom::pity_chance(double p_rate, int64_t p_guarantee) {
	ERR_FAIL_COND_V_MSG(p_guarantee < 1, 0.0, "The guarantee must be at roll 1 or later.");
	ERR_FAIL_COND_V_MSG(!(p_rate * p_guarantee >= 1.0 && p_rate <= 1.0), 0.0, "The guarantee alone already gives more than this rate.");
	double low = 0.0;
	double high = p_rate;
	for (int i = 0; i < 100; i++) {
		const double middle = (low + high) * 0.5;
		(pity_rate(middle, p_guarantee) < p_rate ? low : high) = middle;
	}
	return (low + high) * 0.5;
}

double MathdotRandom::rising_step(double p_rate) {
	ERR_FAIL_COND_V_MSG(!(p_rate >= 0.00001 && p_rate <= 1.0), 0.0, "The rate must be from 0.00001 to 1.");
	double low = 0.0;
	double high = p_rate;
	for (int i = 0; i < 60; i++) {
		const double middle = (low + high) * 0.5;
		// The average wait is the sum of the chances that there was no success yet.
		double wait = 0.0;
		double unlucky = 1.0;
		for (int64_t miss = 1; unlucky > 1e-18; miss++) {
			wait += unlucky;
			unlucky *= MAX(0.0, 1.0 - miss * middle);
			if (wait * p_rate > 2.0) {
				break; // Long enough to know.
			}
		}
		(wait * p_rate > 1.0 ? low : high) = middle;
	}
	return (low + high) * 0.5;
}

PackedFloat64Array MathdotRandom::best_rolls(int64_t p_count, int p_keep, uint64_t p_seed) {
	PackedFloat64Array rolls;
	ERR_FAIL_COND_V(p_count < 0 || p_keep < 0, rolls);
	const int keep = MIN((int64_t)p_keep, p_count);
	rolls.resize(keep);
	RandomPCG random(p_seed);
	double sum = 0.0;
	for (int i = 0; i < keep; i++) {
		sum += std::log(above_zero(random)) / (double)(p_count - i);
		rolls.set(i, std::exp(sum));
	}
	return rolls;
}

PackedFloat64Array MathdotRandom::burst_times(double p_rate, double p_echo, double p_echo_time, double p_duration, uint64_t p_seed) {
	static constexpr double MAX_EVENTS = 1 << 24;
	PackedFloat64Array times;
	ERR_FAIL_COND_V_MSG(!(p_rate > 0.0) || !(p_echo_time > 0.0) || !(p_duration >= 0.0), times, "The rate and the echo time must be above 0, and the duration can't be negative.");
	ERR_FAIL_COND_V_MSG(!(p_echo >= 0.0 && p_echo <= 0.99), times, "The echo must be from 0 to 0.99, or the events would never stop.");
	// Start early, so that the first moments also have echoes of events before them.
	const double early = 20.0 * p_echo_time / (1.0 - p_echo);
	ERR_FAIL_COND_V_MSG(!(p_rate * (p_duration + early) < MAX_EVENTS), times, "This would be too many events.");
	RandomPCG random(p_seed);
	LocalVector<double> open;
	double time = -early;
	while (true) {
		time -= std::log(above_zero(random)) / (p_rate * (1.0 - p_echo));
		if (time >= p_duration) {
			break;
		}
		// This event, its echoes, their echoes, and so on.
		open.push_back(time);
		while (!open.is_empty()) {
			const double event = open[open.size() - 1];
			open.resize(open.size() - 1);
			if (event >= 0.0) {
				times.push_back(event);
			}
			// The number of echoes has a Poisson distribution: count how many random waits fit into p_echo.
			double waited = -std::log(above_zero(random));
			while (waited < p_echo) {
				const double echo = event - std::log(above_zero(random)) * p_echo_time;
				if (echo < p_duration) {
					open.push_back(echo);
				}
				waited -= std::log(above_zero(random));
			}
		}
	}
	times.sort();
	return times;
}

PackedInt32Array MathdotRandom::matching_cards(int p_symbols_per_card) {
	PackedInt32Array cards;
	const int prime = p_symbols_per_card - 1;
	bool valid = prime >= 2 && prime <= 101;
	for (int i = 2; i * i <= prime; i++) {
		valid = valid && prime % i != 0;
	}
	ERR_FAIL_COND_V_MSG(!valid, cards, "The number of symbols per card must be one more than a prime number up to 101, such as 3, 4, 6, 8, 12 or 14.");
	// The cards are the lines of a finite plane, and the symbols are its points. Any two lines meet in exactly one point.
	// Points (x, y) have the number x * prime + y. The others are where lines with the same slope meet.
	const int far_away = prime * prime;
	for (int slope = 0; slope < prime; slope++) {
		for (int start = 0; start < prime; start++) {
			for (int x = 0; x < prime; x++) {
				cards.push_back(x * prime + (slope * x + start) % prime);
			}
			cards.push_back(far_away + slope);
		}
	}
	for (int x = 0; x < prime; x++) {
		for (int y = 0; y < prime; y++) {
			cards.push_back(x * prime + y);
		}
		cards.push_back(far_away + prime);
	}
	for (int i = 0; i <= prime; i++) {
		cards.push_back(far_away + i);
	}
	return cards;
}

PackedInt32Array MathdotRandom::share_items(const PackedFloat64Array &p_wishes, int p_players) {
	PackedInt32Array owners;
	ERR_FAIL_COND_V(p_players < 1, owners);
	ERR_FAIL_COND_V_MSG(p_wishes.size() % p_players != 0, owners, "There must be one wish for each player and item.");
	const int items = p_wishes.size() / p_players;
	ERR_FAIL_COND_V_MSG(items > 4096, owners, "There can be at most 4096 items.");
	LocalVector<double> wishes; // Each player's add up to 1.
	for (int i = 0; i < p_players; i++) {
		double sum = 0.0;
		for (int j = 0; j < items; j++) {
			const double wish = p_wishes[i * items + j];
			ERR_FAIL_COND_V_MSG(!(wish >= 0.0) || !Math::is_finite(wish), owners, "Wishes can't be negative.");
			sum += wish;
		}
		for (int j = 0; j < items; j++) {
			wishes.push_back(sum > 0.0 ? p_wishes[i * items + j] / sum : 0.0);
		}
	}

	// Take turns.
	owners.resize(items);
	owners.fill(-1);
	int *w = owners.ptrw();
	for (int i = 0; i < items; i++) {
		const int player = i % p_players;
		int best = -1;
		for (int j = 0; j < items; j++) {
			if (w[j] < 0 && (best < 0 || wishes[player * items + j] > wishes[player * items + best])) {
				best = j;
			}
		}
		w[best] = player;
	}
	const PackedInt32Array turns = owners;

	// Move or swap items while the product of what the piles are worth to their owners goes up.
	LocalVector<double> worth;
	worth.resize(p_players);
	for (double &value : worth) {
		value = 0.0;
	}
	for (int j = 0; j < items; j++) {
		worth[w[j]] += wishes[w[j] * items + j];
	}
	auto improves = [&](int p_a, double p_change_a, int p_b, double p_change_b) {
		const double before = worth[p_a] * worth[p_b];
		const double after = (worth[p_a] + p_change_a) * (worth[p_b] + p_change_b);
		return after > before * (1.0 + 1e-9) + 1e-15;
	};
	bool changed = true;
	for (int round = 0; round < 1000 && changed; round++) {
		changed = false;
		for (int j = 0; j < items; j++) {
			for (int i = 0; i < p_players; i++) {
				const int owner = w[j];
				const double loss = -wishes[owner * items + j];
				const double gain = wishes[i * items + j];
				if (i != owner && improves(owner, loss, i, gain)) {
					worth[owner] += loss;
					worth[i] += gain;
					w[j] = i;
					changed = true;
				}
			}
			for (int k = j + 1; k < items; k++) {
				const int a = w[j];
				const int b = w[k];
				if (a == b) {
					continue;
				}
				const double change_a = wishes[a * items + k] - wishes[a * items + j];
				const double change_b = wishes[b * items + j] - wishes[b * items + k];
				if (improves(a, change_a, b, change_b)) {
					worth[a] += change_a;
					worth[b] += change_b;
					w[j] = b;
					w[k] = a;
					changed = true;
				}
			}
		}
	}

	// Nobody may prefer another pile once its best item is taken away. Taking turns always keeps this promise.
	LocalVector<double> sums;
	LocalVector<double> best;
	for (int i = 0; i < p_players; i++) {
		sums.clear();
		best.clear();
		sums.resize_initialized(p_players);
		best.resize_initialized(p_players);
		for (int j = 0; j < items; j++) {
			sums[w[j]] += wishes[i * items + j];
			best[w[j]] = MAX(best[w[j]], wishes[i * items + j]);
		}
		for (int j = 0; j < p_players; j++) {
			if (j != i && sums[j] - best[j] > sums[i] + 1e-9) {
				return turns;
			}
		}
	}
	return owners;
}

PackedFloat64Array MathdotRandom::contest_mix(const PackedFloat64Array &p_payoffs, int p_moves, int p_rounds) {
	PackedFloat64Array mix;
	ERR_FAIL_COND_V(p_moves < 1 || p_rounds < 1, mix);
	ERR_FAIL_COND_V_MSG(p_payoffs.is_empty() || p_payoffs.size() % p_moves != 0, mix, "There must be a payoff for each move against each reply.");
	const int replies = p_payoffs.size() / p_moves;
	for (const double payoff : p_payoffs) {
		ERR_FAIL_COND_V(!Math::is_finite(payoff), mix);
	}
	const double *payoffs = p_payoffs.ptr();
	// Both sides learn from what they regret (regret matching plus), one after the other.
	struct Side {
		LocalVector<double> regrets;
		LocalVector<double> mix;
		LocalVector<double> gains;
		LocalVector<double> sum;

		void setup(int p_count) {
			for (int i = 0; i < p_count; i++) {
				regrets.push_back(0.0);
				mix.push_back(1.0 / p_count);
				gains.push_back(0.0);
				sum.push_back(0.0);
			}
		}
		void learn(double p_weight) {
			double average = 0.0;
			for (uint32_t i = 0; i < mix.size(); i++) {
				average += mix[i] * gains[i];
			}
			double total = 0.0;
			for (uint32_t i = 0; i < mix.size(); i++) {
				regrets[i] = MAX(0.0, regrets[i] + gains[i] - average);
				total += regrets[i];
			}
			for (uint32_t i = 0; i < mix.size(); i++) {
				mix[i] = total > 0.0 ? regrets[i] / total : 1.0 / mix.size();
				sum[i] += mix[i] * p_weight;
			}
		}
	};
	Side own;
	Side other;
	own.setup(p_moves);
	other.setup(replies);
	for (int round = 1; round <= p_rounds; round++) {
		for (int i = 0; i < p_moves; i++) {
			own.gains[i] = 0.0;
			for (int j = 0; j < replies; j++) {
				own.gains[i] += payoffs[i * replies + j] * other.mix[j];
			}
		}
		own.learn(round);
		for (int j = 0; j < replies; j++) {
			other.gains[j] = 0.0;
			for (int i = 0; i < p_moves; i++) {
				other.gains[j] -= payoffs[i * replies + j] * own.mix[i];
			}
		}
		other.learn(round);
	}
	double total = 0.0;
	for (const double part : own.sum) {
		total += part;
	}
	mix.resize(p_moves);
	for (int i = 0; i < p_moves; i++) {
		mix.set(i, own.sum[i] / total);
	}
	return mix;
}

PackedInt32Array MathdotRandom::mix_slides(const Vector2i &p_size, const PackedByteArray &p_walls, uint64_t p_seed) {
	PackedInt32Array result;
	ERR_FAIL_COND_V(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > 4096, result);
	const int count = p_size.x * p_size.y;
	ERR_FAIL_COND_V_MSG(!p_walls.is_empty() && p_walls.size() != count, result, "There must be a number for each cell, or none at all.");
	LocalVector<int> cells;
	for (int i = 0; i < count; i++) {
		if (p_walls.is_empty() || !p_walls[i]) {
			cells.push_back(i);
		}
	}
	auto is_open = [&](int p_x, int p_y) {
		return p_x >= 0 && p_y >= 0 && p_x < p_size.x && p_y < p_size.y && (p_walls.is_empty() || !p_walls[p_y * p_size.x + p_x]);
	};
	static constexpr int SIDES[4][2] = { { 1, 0 }, { 0, 1 }, { -1, 0 }, { 0, -1 } };
	// Every place has to be reachable without going through any one other cell, and the board can't be a mere ring.
	bool good = cells.size() > 4;
	bool ring = true;
	LocalVector<int> seen;
	seen.resize(count);
	for (int &mark : seen) {
		mark = -1;
	}
	LocalVector<int> open;
	for (uint32_t i = 0; i < cells.size() && good; i++) {
		int neighbors = 0;
		for (const auto &side : SIDES) {
			neighbors += is_open(cells[i] % p_size.x + side[0], cells[i] / p_size.x + side[1]);
		}
		ring = ring && neighbors == 2;
		seen[cells[i]] = i;
		open.clear();
		open.push_back(cells[i == 0 ? 1 : 0]);
		seen[open[0]] = i;
		uint32_t reached = 1;
		while (!open.is_empty()) {
			const int cell = open[open.size() - 1];
			open.remove_at(open.size() - 1);
			for (const auto &side : SIDES) {
				const int x = cell % p_size.x + side[0];
				const int y = cell / p_size.x + side[1];
				if (is_open(x, y) && seen[y * p_size.x + x] != (int)i) {
					seen[y * p_size.x + x] = i;
					reached++;
					open.push_back(y * p_size.x + x);
				}
			}
		}
		good = reached == cells.size() - 1;
	}
	ERR_FAIL_COND_V_MSG(!good || ring, result, "The board must stay in one piece without any one of its cells, and it can't be a mere ring.");

	RandomPCG random(p_seed);
	LocalVector<int> order;
	for (uint32_t i = 0; i < cells.size(); i++) {
		order.push_back(i);
	}
	bool odd = false;
	for (int i = (int)cells.size() - 1; i > 0; i--) {
		const int other = below(random, i + 1);
		if (other != i) {
			SWAP(order[i], order[other]);
			odd = !odd;
		}
	}
	// Each move swaps the gap with a piece, and takes it to a cell of the other color of a chessboard.
	const int gap = cells.size() - 1;
	const int gap_place = order.find(gap);
	auto color = [&](int p_place) { return (cells[p_place] % p_size.x + cells[p_place] / p_size.x) % 2; };
	if (odd != (color(gap_place) != color(gap))) {
		SWAP(order[gap_place == 0 ? 1 : 0], order[gap_place <= 1 ? 2 : 1]);
	}
	for (int i = 0; i < count; i++) {
		result.push_back(i);
	}
	for (uint32_t i = 0; i < cells.size(); i++) {
		result.set(cells[i], cells[order[i]]);
	}
	return result;
}

// Specks wander until they touch the shape, and then stick to it. All have a diameter of 1.
PackedVector2Array MathdotRandom::grow_frost(int p_count, uint64_t p_seed) {
	static constexpr double CELL = 2.0;
	static constexpr double CLOSE = 0.001;
	PackedVector2Array specks;
	ERR_FAIL_COND_V(p_count < 1 || p_count > 1000000, specks);
	RandomPCG random(p_seed);
	struct Point {
		double x;
		double y;
	};
	LocalVector<Point> points;
	LocalVector<int> next;
	LocalVector<int> first; // The last speck in each cell of the finest level.
	LocalVector<LocalVector<uint8_t>> levels; // Whether there is anything in a cell. Each level has cells of twice the size.
	int side = 0;
	auto add = [&](int p_index) {
		const int x = Math::floor(points[p_index].x / CELL) + side / 2;
		const int y = Math::floor(points[p_index].y / CELL) + side / 2;
		next[p_index] = first[y * side + x];
		first[y * side + x] = p_index;
		for (uint32_t i = 0; i < levels.size(); i++) {
			levels[i][(y >> i) * (side >> i) + (x >> i)] = 1;
		}
	};
	auto grow = [&](int p_side) {
		side = p_side;
		first.resize(side * side);
		for (int &index : first) {
			index = -1;
		}
		levels.clear();
		for (int i = side; i >= 2; i /= 2) {
			LocalVector<uint8_t> level;
			level.resize_initialized(i * i);
			levels.push_back(std::move(level));
		}
		for (uint32_t i = 0; i < points.size(); i++) {
			add(i);
		}
	};
	points.push_back({ 0.0, 0.0 });
	next.push_back(-1);
	grow(32);
	double radius = 0.0;
	while ((int)points.size() < p_count) {
		const double start = radius + 2.0;
		if (start + 4.0 > side * 0.5 * CELL) {
			grow(side * 2);
		}
		double angle = random.randd() * Math::TAU;
		double x = Math::cos(angle) * start;
		double y = Math::sin(angle) * start;
		while (true) {
			const double distance = Math::sqrt(x * x + y * y);
			if (distance > start * 1.000001) {
				// Where it comes back to the circle is known. Unlike in space, it always comes back.
				angle = Math::atan2(y, x) + 2.0 * Math::atan((distance - start) / (distance + start) * Math::tan(Math::PI * (random.randd() - 0.5)));
				x = Math::cos(angle) * start;
				y = Math::sin(angle) * start;
			}
			const int cell_x = Math::floor(x / CELL) + side / 2;
			const int cell_y = Math::floor(y / CELL) + side / 2;
			double free = 0.0;
			for (uint32_t i = 0; i < levels.size(); i++) {
				const int size = side >> i;
				bool empty = true;
				for (int j = MAX((cell_y >> i) - 1, 0); j <= MIN((cell_y >> i) + 1, size - 1); j++) {
					for (int k = MAX((cell_x >> i) - 1, 0); k <= MIN((cell_x >> i) + 1, size - 1); k++) {
						empty = empty && !levels[i][j * size + k];
					}
				}
				if (!empty) {
					break;
				}
				free = CELL * (1 << i) - 1.0;
			}
			if (free == 0.0) {
				double nearest = CELL;
				int touched = -1;
				for (int j = MAX(cell_y - 1, 0); j <= MIN(cell_y + 1, side - 1); j++) {
					for (int k = MAX(cell_x - 1, 0); k <= MIN(cell_x + 1, side - 1); k++) {
						for (int i = first[j * side + k]; i >= 0; i = next[i]) {
							const double away = Math::sqrt((points[i].x - x) * (points[i].x - x) + (points[i].y - y) * (points[i].y - y));
							if (away < nearest) {
								nearest = away;
								touched = i;
							}
						}
					}
				}
				free = nearest - 1.0;
				if (touched >= 0 && free < CLOSE) {
					break;
				}
			}
			// Nothing is closer than this, so the first point at this distance that it comes to is a random one.
			angle = random.randd() * Math::TAU;
			x += Math::cos(angle) * free;
			y += Math::sin(angle) * free;
		}
		points.push_back({ x, y });
		next.push_back(-1);
		add(points.size() - 1);
		radius = MAX(radius, Math::sqrt(x * x + y * y));
	}
	for (const Point &point : points) {
		specks.push_back(Vector2(point.x, point.y));
	}
	return specks;
}

PackedInt32Array MathdotRandom::rare_events(int64_t p_count, double p_chance, uint64_t p_seed) {
	PackedInt32Array result;
	ERR_FAIL_COND_V(p_count < 0 || p_count > INT32_MAX, result);
	ERR_FAIL_COND_V_MSG(!(p_chance >= 0.0 && p_chance <= 1.0), result, "The chance must be from 0 to 1.");
	if (p_chance == 0.0) {
		return result;
	}
	RandomPCG random(p_seed);
	// How many in a row are skipped has a simple distribution.
	const double scale = p_chance < 1.0 ? 1.0 / Math::log1p(-p_chance) : 0.0;
	for (int64_t i = 0; i < p_count; i++) {
		const double skipped = Math::floor(Math::log(above_zero(random)) * scale);
		if (skipped >= p_count - i) {
			break;
		}
		i += (int64_t)skipped;
		result.push_back(i);
	}
	return result;
}

void MathdotRandom::_bind_methods() {
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("rare_events", "count", "chance", "seed"), &MathdotRandom::rare_events);
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("mix_slides", "size", "walls", "seed"), &MathdotRandom::mix_slides);
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("grow_frost", "count", "seed"), &MathdotRandom::grow_frost);
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("spanning_tree", "point_count", "links", "weights", "seed"), &MathdotRandom::spanning_tree, DEFVAL(0));
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("maze", "size", "seed"), &MathdotRandom::maze, DEFVAL(0));
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("cave", "size", "entrance", "exit", "seed"), &MathdotRandom::cave, DEFVAL(0));
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("shuffle_at", "position", "count", "seed"), &MathdotRandom::shuffle_at, DEFVAL(0));
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("shuffle_find", "item", "count", "seed"), &MathdotRandom::shuffle_find, DEFVAL(0));
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("even_point_2d", "index"), &MathdotRandom::even_point_2d);
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("even_point_3d", "index"), &MathdotRandom::even_point_3d);
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("pity_rate", "chance", "guarantee"), &MathdotRandom::pity_rate);
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("pity_chance", "rate", "guarantee"), &MathdotRandom::pity_chance);
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("rising_step", "rate"), &MathdotRandom::rising_step);
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("best_rolls", "count", "keep", "seed"), &MathdotRandom::best_rolls, DEFVAL(0));
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("burst_times", "rate", "echo", "echo_time", "duration", "seed"), &MathdotRandom::burst_times, DEFVAL(0));
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("matching_cards", "symbols_per_card"), &MathdotRandom::matching_cards);
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("share_items", "wishes", "players"), &MathdotRandom::share_items);
	ClassDB::bind_static_method("MathdotRandom", D_METHOD("contest_mix", "payoffs", "moves", "rounds"), &MathdotRandom::contest_mix, DEFVAL(1000));

	BIND_ENUM_CONSTANT(MAZE_RIGHT);
	BIND_ENUM_CONSTANT(MAZE_DOWN);
	BIND_ENUM_CONSTANT(MAZE_LEFT);
	BIND_ENUM_CONSTANT(MAZE_UP);
}

// MathdotSequence

bool MathdotSequence::build(const Variant &p_start, int p_choices, int p_length, const Callable &p_step, const Callable &p_accept) {
	layers.clear();
	ERR_FAIL_COND_V(p_choices < 1 || p_length < 0, false);
	ERR_FAIL_COND_V_MSG(!p_step.is_valid(), false, "The step must be a function that takes a state and a choice.");
	layers.resize(p_length + 1);
	LocalVector<Variant> states;
	states.push_back(p_start);
	layers[0].resize(1);
	for (int i = 0; i < p_length; i++) {
		HashMap<Variant, uint32_t, HashMapHasherDefault, StringLikeVariantComparator> known;
		LocalVector<Variant> next_states;
		for (uint32_t j = 0; j < states.size(); j++) {
			for (int choice = 0; choice < p_choices; choice++) {
				const Variant next = p_step.call(states[j].duplicate(true), choice);
				if (next.get_type() == Variant::NIL) {
					continue;
				}
				const uint32_t *found = known.getptr(next);
				Link link;
				link.choice = choice;
				if (found) {
					link.next = *found;
				} else {
					ERR_FAIL_COND_V_MSG(next_states.size() >= 10000000, false, "The rules need too many states.");
					link.next = next_states.size();
					known.insert(next, link.next);
					next_states.push_back(next);
				}
				layers[i][j].links.push_back(link);
			}
		}
		layers[i + 1].resize(next_states.size());
		states = std::move(next_states);
	}
	for (uint32_t j = 0; j < states.size(); j++) {
		layers[p_length][j].endings = !p_accept.is_valid() || p_accept.call(states[j]).booleanize() ? 1.0 : 0.0;
	}
	for (int i = p_length - 1; i >= 0; i--) {
		for (State &state : layers[i]) {
			for (const Link &link : state.links) {
				state.endings += layers[i + 1][link.next].endings;
			}
		}
	}
	return get_count() > 0.0;
}

double MathdotSequence::get_count() const {
	return layers.is_empty() ? 0.0 : layers[0][0].endings;
}

PackedInt32Array MathdotSequence::draw(uint64_t p_seed) const {
	PackedInt32Array order;
	ERR_FAIL_COND_V_MSG(!(get_count() > 0.0), order, "There is no order that obeys the rules.");
	ERR_FAIL_COND_V_MSG(!Math::is_finite(get_count()), order, "There are too many orders to count.");
	RandomPCG random(p_seed);
	uint32_t at = 0;
	for (uint32_t i = 0; i + 1 < layers.size(); i++) {
		const State &state = layers[i][at];
		double left = above_zero(random) * state.endings;
		const Link *pick = nullptr;
		for (const Link &link : state.links) {
			const double endings = layers[i + 1][link.next].endings;
			if (endings > 0.0) {
				pick = &link;
				left -= endings;
				if (left <= 0.0) {
					break;
				}
			}
		}
		order.push_back(pick->choice);
		at = pick->next;
	}
	return order;
}

void MathdotSequence::_bind_methods() {
	ClassDB::bind_method(D_METHOD("build", "start", "choices", "length", "step", "accept"), &MathdotSequence::build, DEFVAL(Callable()));
	ClassDB::bind_method(D_METHOD("get_count"), &MathdotSequence::get_count);
	ClassDB::bind_method(D_METHOD("draw", "seed"), &MathdotSequence::draw, DEFVAL(0));
}

// MathdotTiles

int MathdotTiles::add_tile(int p_right, int p_down, int p_left, int p_up, double p_weight) {
	ERR_FAIL_COND_V_MSG(!(p_weight > 0.0) || !Math::is_finite(p_weight), -1, "The weight must be above 0.");
	Tile tile;
	tile.sides[0] = p_right;
	tile.sides[1] = p_down;
	tile.sides[2] = p_left;
	tile.sides[3] = p_up;
	tile.weight = p_weight;
	tiles.push_back(tile);
	return tiles.size() - 1;
}

void MathdotTiles::set_cell(const Vector2i &p_cell, int p_tile) {
	if (p_tile < 0) {
		fixed.erase(p_cell);
		return;
	}
	ERR_FAIL_INDEX(p_tile, (int)tiles.size());
	fixed[p_cell] = p_tile;
}

PackedInt32Array MathdotTiles::fill(const Vector2i &p_size, uint64_t p_seed) {
	PackedInt32Array result;
	impossible = false;
	ERR_FAIL_COND_V(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS / 16, result);
	ERR_FAIL_COND_V_MSG(tiles.is_empty(), result, "Add tiles first.");
	const int count = p_size.x * p_size.y;
	const int tile_count = tiles.size();
	const int words = (tile_count + 63) / 64;
	const Vector2i sides[4] = { Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1) };
	auto neighbor = [&](int p_cell, int p_side) {
		const Vector2i cell = Vector2i(p_cell % p_size.x, p_cell / p_size.x) + sides[p_side];
		return cell.x < 0 || cell.y < 0 || cell.x >= p_size.x || cell.y >= p_size.y ? -1 : cell.y * p_size.x + cell.x;
	};

	// Which tiles fit beside each tile, on each side.
	LocalVector<uint64_t> fits;
	fits.resize(tile_count * 4 * words);
	for (uint64_t &word : fits) {
		word = 0;
	}
	for (int i = 0; i < tile_count; i++) {
		for (int side = 0; side < 4; side++) {
			for (int j = 0; j < tile_count; j++) {
				if (tiles[i].sides[side] == tiles[j].sides[(side + 2) % 4]) {
					fits[(i * 4 + side) * words + j / 64] |= 1ull << (j % 64);
				}
			}
		}
	}

	struct Change {
		int cell;
		int word;
		uint64_t before;
	};
	struct Decision {
		uint32_t changes;
		int cell;
		int tile;
	};
	struct Waiting {
		int left;
		uint32_t luck;
		int cell;
		bool operator<(const Waiting &p_other) const {
			// The heap puts the largest first, and the cell with the fewest tiles left should be next.
			return left != p_other.left ? left > p_other.left : luck > p_other.luck;
		}
	};
	RandomPCG random(p_seed);
	LocalVector<uint64_t> allowed;
	LocalVector<int> left;
	LocalVector<Change> changes;
	LocalVector<Decision> decisions;
	LocalVector<Waiting> heap;
	LocalVector<int> queue;
	LocalVector<bool> queued;
	SortArray<Waiting> sorter;
	allowed.resize(count * words);
	left.resize(count);
	queued.resize(count);
	for (int i = 0; i < count; i++) {
		for (int j = 0; j < words; j++) {
			allowed[i * words + j] = j < words - 1 || tile_count % 64 == 0 ? ~0ull : (1ull << (tile_count % 64)) - 1;
		}
		left[i] = tile_count;
		queued[i] = false;
	}

	auto enter = [&](int p_cell) {
		if (left[p_cell] > 1) {
			heap.push_back({ left[p_cell], random.rand(), p_cell });
			sorter.push_heap(0, heap.size() - 1, 0, heap[heap.size() - 1], heap.ptr());
		}
	};
	auto set_word = [&](int p_cell, int p_word, uint64_t p_value) {
		uint64_t &word = allowed[p_cell * words + p_word];
		if (word == p_value) {
			return;
		}
		changes.push_back({ p_cell, p_word, word });
		left[p_cell] += popcount64(p_value) - popcount64(word);
		word = p_value;
		if (!queued[p_cell]) {
			queued[p_cell] = true;
			queue.push_back(p_cell);
		}
	};
	auto undo = [&](uint32_t p_size_before) {
		while (changes.size() > p_size_before) {
			const Change change = changes[changes.size() - 1];
			changes.resize(changes.size() - 1);
			uint64_t &word = allowed[change.cell * words + change.word];
			left[change.cell] += popcount64(change.before) - popcount64(word);
			word = change.before;
			enter(change.cell);
		}
	};
	// Passes the consequences on. Returns false if nothing fits into some cell.
	LocalVector<uint64_t> possible;
	possible.resize(words);
	auto spread = [&]() {
		bool ok = true;
		for (uint32_t head = 0; head < queue.size(); head++) {
			const int cell = queue[head];
			queued[cell] = false;
			if (!ok) {
				continue;
			}
			if (left[cell] == 0) {
				ok = false;
				continue;
			}
			enter(cell);
			for (int side = 0; side < 4; side++) {
				const int other = neighbor(cell, side);
				if (other < 0) {
					continue;
				}
				for (int j = 0; j < words; j++) {
					possible[j] = 0;
				}
				for (int j = 0; j < words; j++) {
					for (uint64_t word = allowed[cell * words + j]; word; word &= word - 1) {
						const int tile = j * 64 + first_bit(word);
						for (int k = 0; k < words; k++) {
							possible[k] |= fits[(tile * 4 + side) * words + k];
						}
					}
				}
				for (int j = 0; j < words; j++) {
					set_word(other, j, allowed[other * words + j] & possible[j]);
				}
				if (left[other] == 0) {
					ok = false;
					break;
				}
			}
		}
		queue.clear();
		return ok;
	};

	for (int i = 0; i < count; i++) {
		enter(i);
		for (int side = 0; side < 4 && border >= 0; side++) {
			if (neighbor(i, side) >= 0) {
				continue;
			}
			for (int tile = 0; tile < tile_count; tile++) {
				if (tiles[tile].sides[side] != border) {
					set_word(i, tile / 64, allowed[i * words + tile / 64] & ~(1ull << (tile % 64)));
				}
			}
		}
	}
	for (const KeyValue<Vector2i, int> &E : fixed) {
		if (Rect2i(Vector2i(), p_size).has_point(E.key)) {
			const int cell = E.key.y * p_size.x + E.key.x;
			for (int j = 0; j < words; j++) {
				set_word(cell, j, allowed[cell * words + j] & (j == E.value / 64 ? 1ull << (E.value % 64) : 0));
			}
		}
	}

	// Tiles that never fit anywhere next to something are only found when their cell is looked at once.
	for (int i = 0; i < count; i++) {
		if (!queued[i]) {
			queued[i] = true;
			queue.push_back(i);
		}
	}
	bool ok = spread();
	for (int step = 0; step < max_steps; step++) {
		if (!ok) {
			// The last choice was wrong. Go back to before it, and remember that.
			if (decisions.is_empty()) {
				impossible = true;
				return result;
			}
			const Decision decision = decisions[decisions.size() - 1];
			decisions.resize(decisions.size() - 1);
			undo(decision.changes);
			set_word(decision.cell, decision.tile / 64, allowed[decision.cell * words + decision.tile / 64] & ~(1ull << (decision.tile % 64)));
			ok = spread();
			continue;
		}
		int cell = -1;
		while (!heap.is_empty() && cell < 0) {
			const Waiting waiting = heap[0];
			sorter.pop_heap(0, heap.size(), heap.ptr());
			heap.resize(heap.size() - 1);
			if (left[waiting.cell] == waiting.left) {
				cell = waiting.cell;
			}
		}
		if (cell < 0) {
			result.resize(count);
			int *w = result.ptrw();
			for (int i = 0; i < count; i++) {
				for (int j = 0; j < words; j++) {
					if (allowed[i * words + j]) {
						w[i] = j * 64 + first_bit(allowed[i * words + j]);
					}
				}
			}
			return result;
		}
		double total = 0.0;
		for (int j = 0; j < words; j++) {
			for (uint64_t word = allowed[cell * words + j]; word; word &= word - 1) {
				total += tiles[j * 64 + first_bit(word)].weight;
			}
		}
		double target = above_zero(random) * total;
		int tile = -1;
		for (int j = 0; j < words && target > 0.0; j++) {
			for (uint64_t word = allowed[cell * words + j]; word && target > 0.0; word &= word - 1) {
				tile = j * 64 + first_bit(word);
				target -= tiles[tile].weight;
			}
		}
		decisions.push_back({ changes.size(), cell, tile });
		for (int j = 0; j < words; j++) {
			set_word(cell, j, j == tile / 64 ? 1ull << (tile % 64) : 0);
		}
		ok = spread();
	}
	return result;
}

void MathdotTiles::_bind_methods() {
	ClassDB::bind_method(D_METHOD("add_tile", "right", "down", "left", "up", "weight"), &MathdotTiles::add_tile, DEFVAL(1.0));
	ClassDB::bind_method(D_METHOD("get_tile_count"), &MathdotTiles::get_tile_count);
	ClassDB::bind_method(D_METHOD("set_cell", "cell", "tile"), &MathdotTiles::set_cell);
	ClassDB::bind_method(D_METHOD("clear_cells"), &MathdotTiles::clear_cells);
	ClassDB::bind_method(D_METHOD("set_border", "border"), &MathdotTiles::set_border);
	ClassDB::bind_method(D_METHOD("get_border"), &MathdotTiles::get_border);
	ClassDB::bind_method(D_METHOD("set_max_steps", "steps"), &MathdotTiles::set_max_steps);
	ClassDB::bind_method(D_METHOD("get_max_steps"), &MathdotTiles::get_max_steps);
	ClassDB::bind_method(D_METHOD("fill", "size", "seed"), &MathdotTiles::fill, DEFVAL(0));
	ClassDB::bind_method(D_METHOD("is_impossible"), &MathdotTiles::is_impossible);

	ADD_PROPERTY(PropertyInfo(Variant::INT, "border"), "set_border", "get_border");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "max_steps"), "set_max_steps", "get_max_steps");
}
