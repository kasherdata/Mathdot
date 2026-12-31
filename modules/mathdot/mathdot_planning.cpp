/**************************************************************************/
/*  mathdot_planning.cpp                                                  */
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

#include "mathdot_planning.h"

#include "core/object/class_db.h"
#include "core/templates/hash_map.h"
#include "core/templates/hash_set.h"

// MathdotSchedule

// If every gap is rounded down to a base times 1, 2, 4 and so on, the jobs fit into one lane as soon as the rounded rates add up to at most 1.
// Returns the first base for which they do, or 0.
int64_t MathdotSchedule::_find_base(const LocalVector<Job> &p_jobs) {
	const int64_t smallest = p_jobs[0].gap;
	int64_t last = 0;
	for (const Job &candidate : p_jobs) {
		int64_t base = candidate.gap;
		while (base > smallest) {
			base /= 2;
		}
		if (base == last || base == 0) {
			continue;
		}
		last = base;
		// The sum, in parts of 2^-40 of a slot.
		uint64_t sum = 0;
		const uint64_t limit = (uint64_t)base << 40;
		for (const Job &job : p_jobs) {
			int doublings = 0;
			while ((base << (doublings + 1)) <= job.gap) {
				doublings++;
			}
			sum += 1ull << (40 - doublings);
		}
		if (sum <= limit) {
			return base;
		}
	}
	return 0;
}

void MathdotSchedule::_add_doubling_lane(const LocalVector<Job> &p_jobs, int64_t p_base) {
	Lane lane;
	lane.nodes.resize(p_base);
	lane.ranks.resize(p_base);
	lane.times.resize(p_base);
	for (int64_t i = 0; i < p_base; i++) {
		lane.nodes[i] = -1;
		lane.ranks[i] = 0;
		lane.times[i] = 1;
	}
	uint64_t used = 0; // In parts of 2^-40 of a slot. The jobs come in order of their gaps, so each starts at a multiple of its own part.
	for (const Job &job : p_jobs) {
		int doublings = 0;
		while ((p_base << (doublings + 1)) <= job.gap) {
			doublings++;
		}
		const int64_t slot = used >> 40;
		const uint64_t part = (used & ((1ull << 40) - 1)) >> (40 - doublings);
		used += 1ull << (40 - doublings);
		if (doublings == 0) {
			lane.nodes[slot] = job.node;
			continue;
		}
		if (lane.nodes[slot] < 0) {
			lane.nodes[slot] = nodes.size();
			nodes.push_back(Node());
		}
		int at = lane.nodes[slot];
		for (int i = doublings - 1; i > 0; i--) {
			const int half = (part >> i) & 1;
			if (nodes[at].halves[half] < 0) {
				nodes[at].halves[half] = nodes.size();
				nodes.push_back(Node());
			}
			at = nodes[at].halves[half];
		}
		nodes[at].halves[part & 1] = job.node;
	}
	lanes.push_back(lane);
}

// Tries out orders until one repeats. Only gives up on an order when a job would come too late.
bool MathdotSchedule::_search(const LocalVector<Job> &p_jobs, LocalVector<int> &r_order) {
	static constexpr int MAX_STEPS = 20000;
	const uint32_t count = p_jobs.size();
	struct Step {
		uint64_t hash = 0;
		uint32_t tried = 0;
		int choice = -1;
	};
	LocalVector<Step> path;
	LocalVector<int64_t> states; // In how many frames each job has to run, for every step of the path.
	HashMap<uint64_t, uint32_t> on_path;
	HashSet<uint64_t> dead;

	auto get_hash = [&](uint32_t p_step) {
		uint64_t hash = 0x9e3779b97f4a7c15ull;
		for (uint32_t i = 0; i < count; i++) {
			hash = (hash ^ (uint64_t)states[p_step * count + i]) * 0xd6e8feb86659fd93ull;
			hash ^= hash >> 32;
		}
		return hash;
	};
	for (const Job &job : p_jobs) {
		states.push_back(job.gap);
	}
	path.push_back(Step());
	path[0].hash = get_hash(0);
	on_path[path[0].hash] = 0;

	for (int steps = 0; steps < MAX_STEPS && !path.is_empty(); steps++) {
		const uint32_t last = path.size() - 1;
		Step &step = path[last];
		// Take the most urgent job that wasn't tried yet. If another one can't wait, nothing else is possible.
		int choice = -1;
		int must = 0;
		for (uint32_t i = 0; i < count; i++) {
			const int64_t left = states[last * count + i];
			must += left <= 1;
			if (!(step.tried & (1u << i)) && (choice < 0 || left < states[last * count + choice])) {
				choice = i;
			}
		}
		if (must > 1 || choice < 0 || (must == 1 && states[last * count + choice] > 1)) {
			dead.insert(step.hash);
			on_path.erase(step.hash);
			path.resize(last);
			states.resize(last * count);
			continue;
		}
		step.tried |= 1u << choice;
		step.choice = choice;
		for (uint32_t i = 0; i < count; i++) {
			const int64_t left = states[last * count + i];
			states.push_back((int)i == choice ? p_jobs[i].gap : left - 1);
		}
		const uint64_t hash = get_hash(last + 1);
		HashMap<uint64_t, uint32_t>::Iterator E = on_path.find(hash);
		if (E) {
			bool same = true;
			for (uint32_t i = 0; i < count; i++) {
				same = same && states[E->value * count + i] == states[(last + 1) * count + i];
			}
			if (same) {
				for (uint32_t i = E->value; i <= last; i++) {
					r_order.push_back(path[i].choice);
				}
				return true;
			}
		}
		if (E || dead.has(hash)) {
			states.resize((last + 1) * count);
			continue;
		}
		on_path[hash] = last + 1;
		Step next;
		next.hash = hash;
		path.push_back(next);
	}
	return false;
}

void MathdotSchedule::_add_lane(const LocalVector<Job> &p_jobs) {
	const int64_t base = _find_base(p_jobs);
	if (base > 0) {
		_add_doubling_lane(p_jobs, base);
		return;
	}
	for (uint32_t keep = MIN(6u, p_jobs.size()); keep <= MIN(12u, p_jobs.size()); keep++) {
		// Let the two rarest jobs take turns, as one job that runs twice as often as the shorter gap.
		const uint32_t node_count = nodes.size();
		LocalVector<Job> jobs(p_jobs);
		while (jobs.size() > keep) {
			Node node;
			node.halves[0] = jobs[jobs.size() - 2].node;
			node.halves[1] = jobs[jobs.size() - 1].node;
			Job merged;
			merged.gap = jobs[jobs.size() - 2].gap / 2;
			merged.node = nodes.size();
			nodes.push_back(node);
			jobs.resize(jobs.size() - 2);
			jobs.push_back(merged);
			jobs.sort();
		}
		LocalVector<int> order;
		if (jobs[0].gap > 0 && _search(jobs, order)) {
			Lane lane;
			LocalVector<int> times;
			times.resize(jobs.size());
			for (int &value : times) {
				value = 0;
			}
			for (const int job : order) {
				lane.nodes.push_back(jobs[job].node);
				lane.ranks.push_back(times[job]++);
			}
			for (const int job : order) {
				lane.times.push_back(times[job]);
			}
			lanes.push_back(lane);
			return;
		}
		nodes.resize(node_count);
	}
	// A single job always fits, so this ends.
	LocalVector<Job> halves[2];
	for (uint32_t i = 0; i < p_jobs.size(); i++) {
		halves[i % 2].push_back(p_jobs[i]);
	}
	_add_lane(halves[0]);
	_add_lane(halves[1]);
}

void MathdotSchedule::set_gaps(const PackedInt64Array &p_gaps) {
	static constexpr int64_t MAX_GAP = 1 << 24;
	for (const int64_t gap : p_gaps) {
		ERR_FAIL_COND_MSG(gap < 1 || gap > MAX_GAP, vformat("Every gap must be from 1 to %d frames.", MAX_GAP));
	}
	nodes.clear();
	lanes.clear();
	job_count = p_gaps.size();
	LocalVector<Job> jobs;
	for (int i = 0; i < job_count; i++) {
		Node node;
		node.job = i;
		nodes.push_back(node);
		Job job;
		job.gap = p_gaps[i];
		job.node = i;
		jobs.push_back(job);
	}
	jobs.sort();

	// Jobs whose rates add up to at most 5/6 always fit into one lane. Some others do as well.
	static constexpr int LANES_TO_TRY = 8;
	LocalVector<LocalVector<Job>> groups;
	LocalVector<double> rates;
	for (const Job &job : jobs) {
		const double rate = 1.0 / job.gap;
		int found = -1;
		for (int i = MAX(0, (int)groups.size() - LANES_TO_TRY); i < (int)groups.size() && found < 0; i++) {
			if (rates[i] + rate <= 5.0 / 6.0 + 1e-9) {
				found = i;
			} else if (rates[i] + rate <= 1.0 + 1e-9) {
				groups[i].push_back(job);
				if (_find_base(groups[i]) > 0) {
					found = i;
				}
				groups[i].resize(groups[i].size() - 1);
			}
		}
		if (found < 0) {
			found = groups.size();
			groups.push_back(LocalVector<Job>());
			rates.push_back(0.0);
		}
		groups[found].push_back(job);
		rates[found] += rate;
	}
	for (const LocalVector<Job> &group : groups) {
		_add_lane(group);
	}
}

PackedInt32Array MathdotSchedule::get_jobs(int64_t p_frame) const {
	PackedInt32Array jobs;
	ERR_FAIL_COND_V_MSG(p_frame < 0, jobs, "The frame can't be negative.");
	for (const Lane &lane : lanes) {
		const int64_t place = p_frame % lane.nodes.size();
		int64_t visit = p_frame / lane.nodes.size() * lane.times[place] + lane.ranks[place];
		int node = lane.nodes[place];
		while (node >= 0 && nodes[node].job < 0) {
			node = nodes[node].halves[visit & 1];
			visit >>= 1;
		}
		if (node >= 0) {
			jobs.push_back(nodes[node].job);
		}
	}
	return jobs;
}

void MathdotSchedule::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_gaps", "gaps"), &MathdotSchedule::set_gaps);
	ClassDB::bind_method(D_METHOD("get_job_count"), &MathdotSchedule::get_job_count);
	ClassDB::bind_method(D_METHOD("get_lane_count"), &MathdotSchedule::get_lane_count);
	ClassDB::bind_method(D_METHOD("get_jobs", "frame"), &MathdotSchedule::get_jobs);
}

// MathdotLootTable

void MathdotLootTable::set_weights(const PackedInt64Array &p_weights) {
	uint64_t sum = 0;
	for (const int64_t weight : p_weights) {
		ERR_FAIL_COND_MSG(weight < 0, "Weights can't be negative.");
		sum += weight;
		ERR_FAIL_COND_MSG(sum > (1ull << 62), "The weights add up to too much.");
	}
	ERR_FAIL_COND_MSG(sum == 0, "At least one weight must be above 0.");
	int bits = 0;
	while ((1ull << bits) < sum) {
		bits++;
	}
	const uint64_t again = (1ull << bits) - sum; // The weight of having to start over.
	item_count = p_weights.size();
	outcomes.clear();
	levels.clear();
	for (int i = 0; i <= bits; i++) {
		levels.push_back(outcomes.size());
		for (int j = 0; j < item_count; j++) {
			if (((uint64_t)p_weights[j] >> (bits - i)) & 1) {
				outcomes.push_back(j);
			}
		}
		if ((again >> (bits - i)) & 1) {
			outcomes.push_back(-1);
		}
	}
	levels.push_back(outcomes.size());
}

int MathdotLootTable::_draw() {
	// Flip coins to walk down a tree in which an item with weight 5 = 4 + 1 has one leaf two levels above the lowest, and one at the lowest.
	int level = 0;
	int64_t place = 0;
	while (true) {
		const int here = levels[level + 1] - levels[level];
		if (place < here) {
			const int outcome = outcomes[levels[level] + place];
			if (outcome >= 0) {
				return outcome;
			}
			level = 0;
			place = 0;
			continue;
		}
		if (coins_left == 0) {
			coins = random.rand();
			coins_left = 32;
		}
		place = (place - here) * 2 + (coins & 1);
		coins >>= 1;
		coins_left--;
		level++;
	}
}

void MathdotLootTable::set_seed(uint64_t p_seed) {
	seed = p_seed;
	random.seed(p_seed);
	coins_left = 0;
}

int MathdotLootTable::draw() {
	ERR_FAIL_COND_V_MSG(item_count == 0, -1, "Call set_weights first.");
	return _draw();
}

PackedInt32Array MathdotLootTable::draw_many(int p_count) {
	PackedInt32Array drawn;
	ERR_FAIL_COND_V(p_count < 0, drawn);
	ERR_FAIL_COND_V_MSG(item_count == 0, drawn, "Call set_weights first.");
	drawn.resize(p_count);
	int *w = drawn.ptrw();
	for (int i = 0; i < p_count; i++) {
		w[i] = _draw();
	}
	return drawn;
}

void MathdotLootTable::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_weights", "weights"), &MathdotLootTable::set_weights);
	ClassDB::bind_method(D_METHOD("get_item_count"), &MathdotLootTable::get_item_count);
	ClassDB::bind_method(D_METHOD("set_seed", "seed"), &MathdotLootTable::set_seed);
	ClassDB::bind_method(D_METHOD("get_seed"), &MathdotLootTable::get_seed);
	ClassDB::bind_method(D_METHOD("draw"), &MathdotLootTable::draw);
	ClassDB::bind_method(D_METHOD("draw_many", "count"), &MathdotLootTable::draw_many);

	ADD_PROPERTY(PropertyInfo(Variant::INT, "seed"), "set_seed", "get_seed");
}

// MathdotText

// Counts the typing mistakes between a word and any number of texts. The usual table has a number for each pair of
// characters, and neighbors in it differ by 1 at most. So a whole column fits into the bits of two numbers.
struct TypoCounter {
	static constexpr int BITS = 64;

	const char32_t *word = nullptr;
	int length = 0;
	uint64_t common[128] = {}; // Where each character is in the word.
	HashMap<char32_t, uint64_t> others;
	LocalVector<int> row;

	TypoCounter(const String &p_word) {
		word = p_word.get_data();
		length = p_word.length();
		if (length > BITS) {
			return;
		}
		for (int i = 0; i < length; i++) {
			if (word[i] < 128) {
				common[word[i]] |= uint64_t(1) << i;
			} else {
				others[word[i]] |= uint64_t(1) << i;
			}
		}
	}

	int count(const String &p_text) {
		const char32_t *text = p_text.get_data();
		const int text_length = p_text.length();
		if (length == 0 || text_length == 0) {
			return length + text_length;
		}
		if (length > BITS) {
			// The usual way, one row at a time.
			row.resize(text_length + 1);
			for (int i = 0; i <= text_length; i++) {
				row[i] = i;
			}
			for (int i = 0; i < length; i++) {
				int diagonal = row[0];
				row[0] = i + 1;
				for (int j = 0; j < text_length; j++) {
					const int typos = MIN(MIN(row[j], row[j + 1]) + 1, diagonal + (word[i] != text[j]));
					diagonal = row[j + 1];
					row[j + 1] = typos;
				}
			}
			return row[text_length];
		}
		uint64_t up = ~uint64_t(0); // Where the numbers grow by 1 on the way down the column.
		uint64_t down = 0; // Where they shrink.
		const uint64_t last = uint64_t(1) << (length - 1);
		int typos = length;
		for (int i = 0; i < text_length; i++) {
			uint64_t same = 0;
			if (text[i] < 128) {
				same = common[text[i]];
			} else if (const uint64_t *found = others.getptr(text[i])) {
				same = *found;
			}
			const uint64_t vertical = same | down;
			const uint64_t horizontal = (((same & up) + up) ^ up) | same;
			uint64_t right_up = down | ~(horizontal | up);
			uint64_t right_down = up & horizontal;
			typos += (right_up & last) != 0;
			typos -= (right_down & last) != 0;
			right_up = (right_up << 1) | 1;
			right_down <<= 1;
			up = right_down | ~(vertical | right_up);
			down = right_up & vertical;
		}
		return typos;
	}
};

int MathdotText::count_typos(const String &p_a, const String &p_b) {
	const bool swap = p_a.length() > p_b.length();
	return TypoCounter(swap ? p_b : p_a).count(swap ? p_a : p_b);
}

PackedInt32Array MathdotText::find_closest(const String &p_word, const PackedStringArray &p_words, int p_count) {
	PackedInt32Array result;
	ERR_FAIL_COND_V(p_count < 0, result);
	LocalVector<uint64_t> order; // Typos, then the place in the list.
	order.reserve(p_words.size());
	TypoCounter counter(p_word);
	for (int i = 0; i < p_words.size(); i++) {
		order.push_back(((uint64_t)counter.count(p_words[i]) << 32) | i);
	}
	const int count = MIN(p_count, (int)order.size());
	SortArray<uint64_t> sorter;
	if (count < (int)order.size()) {
		sorter.partial_sort(0, order.size(), count, order.ptr());
	} else {
		order.sort();
	}
	for (int i = 0; i < count; i++) {
		result.push_back(order[i] & 0xffffffff);
	}
	return result;
}

void MathdotText::_bind_methods() {
	ClassDB::bind_static_method("MathdotText", D_METHOD("count_typos", "a", "b"), &MathdotText::count_typos);
	ClassDB::bind_static_method("MathdotText", D_METHOD("find_closest", "word", "words", "count"), &MathdotText::find_closest, DEFVAL(1));
}
