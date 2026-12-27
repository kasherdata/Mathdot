/**************************************************************************/
/*  test_mathdot_data.h                                                   */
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

#include "../mathdot_exact.h"
#include "../mathdot_media.h"
#include "../mathdot_network.h"
#include "../mathdot_statistics.h"

#include "core/math/random_pcg.h"
#include "tests/test_macros.h"

namespace TestMathdotData {

static uint64_t get_bits(double p_value) {
	uint64_t bits;
	memcpy(&bits, &p_value, 8);
	return bits;
}

// How many representable numbers two results are apart.
static int64_t get_steps(double p_a, double p_b) {
	const int64_t a = (int64_t)get_bits(p_a);
	const int64_t b = (int64_t)get_bits(p_b);
	return (a < 0) != (b < 0) ? (p_a == p_b ? 0 : INT64_MAX) : Math::abs(a - b);
}

TEST_CASE("[Mathdot][Statistics] Matchup strengths and cyclic counters separate") {
	const auto split = [](const PackedInt64Array &p_wins, int p_count) {
		return MathdotStatistics::split_matchups(p_wins, p_count);
	};
	const double l3 = Math::log(3.0);
	// A beats B, B beats C, C beats A with odds 3:1.
	const Dictionary cycle = split({ 0, 4, 1, 1, 0, 4, 4, 1, 0 }, 3);
	const PackedFloat64Array cycle_strength = cycle["strengths"];
	const PackedFloat64Array cycle_counters = cycle["counters"];
	CHECK(double(cycle["cycle_share"]) == doctest::Approx(1.0));
	for (int i = 0; i < 3; i++) {
		CHECK(cycle_strength[i] == doctest::Approx(0.0));
		CHECK(cycle_counters[i * 3 + (i + 1) % 3] == doctest::Approx(l3));
		CHECK(cycle_counters[i * 3 + (i + 2) % 3] == doctest::Approx(-l3));
	}
	// Pure strength differences 2*log(3), log(3), log(3).
	const Dictionary ranked = split({ 0, 4, 13, 1, 0, 4, 1, 1, 0 }, 3);
	const PackedFloat64Array ranked_strength = ranked["strengths"];
	const PackedFloat64Array ranked_counters = ranked["counters"];
	CHECK(ranked_strength[0] == doctest::Approx(l3));
	CHECK(ranked_strength[1] == doctest::Approx(0.0));
	CHECK(ranked_strength[2] == doctest::Approx(-l3));
	CHECK(double(ranked["cycle_share"]) < 1e-28);
	for (double residual : ranked_counters) {
		CHECK(Math::abs(residual) < 1e-12);
	}
	// Add the above cycle to the pure strengths: A/B and B/C odds 9:1,
	// A/C odds 3:1. Orthogonal cyclic squared norm is exactly one third.
	const Dictionary mixed = split({ 0, 13, 4, 1, 0, 13, 1, 1, 0 }, 3);
	const PackedFloat64Array mixed_strength = mixed["strengths"];
	const PackedFloat64Array mixed_counters = mixed["counters"];
	CHECK(double(mixed["cycle_share"]) == doctest::Approx(1.0 / 3.0));
	for (int i = 0; i < 3; ++i) {
		CHECK(mixed_strength[i] == doctest::Approx(ranked_strength[i]));
		double row_sum = 0.0;
		for (int j = 0; j < 3; ++j) {
			const double residual = mixed_counters[i * 3 + j];
			row_sum += residual;
			CHECK(residual == doctest::Approx(cycle_counters[i * 3 + j]));
			CHECK(residual == -mixed_counters[j * 3 + i]);
		}
		CHECK(Math::abs(row_sum) < 1e-12);
	}
}

TEST_CASE("[Mathdot][Statistics] Matchup split handles missing data and extreme counts") {
	const Dictionary even = MathdotStatistics::split_matchups({ 0, 8, 8, 0 }, 2);
	const PackedFloat64Array even_strength = even["strengths"];
	CHECK(double(even["cycle_share"]) == 0.0);
	CHECK(even_strength[0] == 0.0);
	const Dictionary extreme = MathdotStatistics::split_matchups({ 0, INT64_MAX, 0, 0 }, 2);
	const PackedFloat64Array extreme_strength = extreme["strengths"];
	CHECK(Math::is_finite(extreme_strength[0]));
	CHECK(extreme_strength[0] > 0.0);
	CHECK(extreme_strength[0] == -extreme_strength[1]);
	CHECK(double(extreme["cycle_share"]) == 0.0);
	const Dictionary near = MathdotStatistics::split_matchups({ 0, INT64_MAX, INT64_MAX - 1, 0 }, 2);
	const PackedFloat64Array near_strength = near["strengths"];
	CHECK(near_strength[0] > 0.0);
	ERR_PRINT_OFF;
	CHECK(MathdotStatistics::split_matchups({ 0, 0, 0, 0 }, 2).is_empty());
	CHECK(MathdotStatistics::split_matchups({ 0, -1, 1, 0 }, 2).is_empty());
	CHECK(MathdotStatistics::split_matchups({ 1, 1, 1, 0 }, 2).is_empty());
	CHECK(MathdotStatistics::split_matchups({ 0, 1, 0 }, 2).is_empty());
	CHECK(MathdotStatistics::split_matchups({}, 1).is_empty());
	CHECK(MathdotStatistics::split_matchups({}, INT_MAX).is_empty());
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Exact] Functions are right, and give the same bits everywhere") {
	RandomPCG random(1);
	uint64_t hash = 14695981039346656037ULL;
	auto add = [&](double p_value) {
		hash = (hash ^ get_bits(p_value)) * 1099511628211ULL;
	};
	int64_t worst[6] = {};
	double worst_pow = 0.0;
	for (int i = 0; i < 10000; i++) {
		// Made of whole numbers, so that the inputs are the same everywhere too.
		const double fraction = random.rand() / 4294967296.0 - 0.5;
		const double scales[4] = { 0.001, 1.0, 20.0, 1000.0 };
		const double x = fraction * 2.0 * scales[i % 4];
		const double other = random.rand() / 4294967296.0 - 0.5;
		const double positive = (Math::abs(fraction) + 1e-6) * scales[i % 4];
		const double results[7] = { MathdotExact::sin(x), MathdotExact::cos(x), MathdotExact::atan2(x, other), MathdotExact::exp(x * 0.7), MathdotExact::log(positive), MathdotExact::tan(x), MathdotExact::pow(positive, other * 10.0) };
		for (const double result : results) {
			add(result);
		}
		worst[0] = MAX(worst[0], get_steps(results[0], std::sin(x)));
		worst[1] = MAX(worst[1], get_steps(results[1], std::cos(x)));
		worst[2] = MAX(worst[2], get_steps(results[2], std::atan2(x, other)));
		worst[3] = MAX(worst[3], get_steps(results[3], std::exp(x * 0.7)));
		worst[4] = MAX(worst[4], get_steps(results[4], std::log(positive)));
		worst[5] = MAX(worst[5], get_steps(results[5], std::tan(x)));
		worst_pow = MAX(worst_pow, Math::abs(results[6] / std::pow(positive, other * 10.0) - 1.0));
	}
	// Both sides may be off by up to one.
	CHECK(worst[0] <= 2);
	CHECK(worst[1] <= 2);
	CHECK(worst[2] <= 2);
	CHECK(worst[3] <= 2);
	CHECK(worst[4] <= 2);
	CHECK(worst[5] <= 4);
	CHECK(worst_pow < 2e-14);
	CHECK_MESSAGE(hash == 1389020765408898890ULL, "The bits are different from those on the computer where this was made: ", hash);

	CHECK(MathdotExact::sin(0.0) == 0.0);
	CHECK(MathdotExact::cos(0.0) == 1.0);
	CHECK(MathdotExact::sin(1e300) >= -1.0);
	CHECK(Math::is_nan(MathdotExact::sin(Math::INF)));
	CHECK(get_steps(MathdotExact::sin(Math::PI), std::sin(Math::PI)) <= 1);
	CHECK(MathdotExact::atan2(0.0, 1.0) == 0.0);
	CHECK(MathdotExact::atan2(0.0, -1.0) == Math::PI);
	CHECK(MathdotExact::atan2(-1.0, 0.0) == -Math::PI / 2.0);
	CHECK(MathdotExact::atan2(-1.0, -1.0) == doctest::Approx(-0.75 * Math::PI));
	CHECK(MathdotExact::exp(0.0) == 1.0);
	CHECK(MathdotExact::exp(1000.0) == Math::INF);
	CHECK(MathdotExact::exp(-1000.0) == 0.0);
	CHECK(MathdotExact::exp(-740.0) == doctest::Approx(std::exp(-740.0)));
	CHECK(MathdotExact::exp(709.7) == doctest::Approx(std::exp(709.7)));
	CHECK(MathdotExact::log(1.0) == 0.0);
	CHECK(MathdotExact::log(0.0) == -Math::INF);
	CHECK(MathdotExact::log(5e-324) == doctest::Approx(std::log(5e-324)));
	CHECK(MathdotExact::pow(3.0, 4.0) == 81.0);
	CHECK(MathdotExact::pow(-2.0, 3.0) == -8.0);
	CHECK(MathdotExact::pow(2.0, -2.0) == 0.25);
	CHECK(MathdotExact::pow(0.0, 0.5) == 0.0);
	CHECK(Math::is_nan(MathdotExact::pow(-2.0, 0.5)));
}

TEST_CASE("[Mathdot][Exact] The order of a sum doesn't matter") {
	RandomPCG random(2);
	int plain_same = 0;
	int exact_same = 0;
	for (int test = 0; test < 200; test++) {
		PackedFloat64Array values;
		PackedVector3Array vectors;
		for (int i = 0; i < 30; i++) {
			values.push_back(random.randfn(0.0, 100.0));
			vectors.push_back(Vector3(values[i], random.randfn(0.0, 1.0), random.randfn(0.0, 0.01)));
		}
		HashSet<uint64_t> plain;
		HashSet<uint64_t> exact;
		const Vector3 first = MathdotExact::add_up_vectors(vectors, 1.0 / 65536.0);
		bool same = true;
		double sum = 0.0;
		for (int order = 0; order < 8; order++) {
			sum = 0.0;
			for (const double value : values) {
				sum += value;
			}
			plain.insert(get_bits(sum));
			exact.insert(get_bits(MathdotExact::add_up(values, 1.0 / 65536.0)));
			same = same && MathdotExact::add_up_vectors(vectors, 1.0 / 65536.0) == first;
			for (int i = 29; i > 0; i--) {
				const int j = random.rand(i + 1);
				SWAP(values.write[i], values.write[j]);
				SWAP(vectors.write[i], vectors.write[j]);
			}
		}
		plain_same += plain.size() == 1;
		exact_same += exact.size() == 1 && same;
		CHECK(Math::abs(MathdotExact::add_up(values, 1.0 / 65536.0) - sum) < 0.0003);
	}
	CHECK(plain_same < 20);
	CHECK(exact_same == 200);
	CHECK(MathdotExact::add_up({ 1e10, -3.5, -1e10 }, 0.5) == -3.5);
	ERR_PRINT_OFF;
	CHECK(Math::is_nan(MathdotExact::add_up({ 1.0, Math::INF }, 0.5)));
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Network] States arrive bit for bit, in few bytes, although packets get lost") {
	for (const int delay : { 1, 4, 6 }) {
		CAPTURE(delay);
		RandomPCG random(4);
		const double step = 0.002;
		const double turn_step = Math::TAU / 4096.0;
		Ref<MathdotStateCoder> sender;
		Ref<MathdotStateCoder> receiver;
		sender.instantiate();
		receiver.instantiate();
		for (const Ref<MathdotStateCoder> &coder : { sender, receiver }) {
			coder->setup({ step, step, step, turn_step }, { 0, 0, 0, Math::TAU });
		}
		// People who walk, turn and stop, 20 times a second.
		struct Walker {
			Vector2 at;
			double heading = 0.0;
			double turning = 0.0;
			double speed = 0.0;
		};
		LocalVector<Walker> walkers;
		walkers.resize(64);
		for (Walker &walker : walkers) {
			walker.at = Vector2(random.random(-50.0, 50.0), random.random(-50.0, 50.0));
			walker.heading = random.random(0.0, 6.28);
		}
		struct Mail {
			int arrives;
			PackedByteArray packet;
			int64_t confirms;
		};
		LocalVector<Mail> mails;
		int64_t bytes = 0;
		int packets = 0;
		int arrived = 0;
		int wrong = 0;
		HashMap<int64_t, PackedFloat64Array> truth;
		for (int tick = 0; tick < 600; tick++) {
			PackedFloat64Array values;
			for (Walker &walker : walkers) {
				if (random.randd() < 0.03) {
					walker.turning = random.randd() < 0.5 ? 0.0 : random.random(-2.0, 2.0);
				}
				if (random.randd() < 0.015) {
					walker.speed = walker.speed > 0.0 ? 0.0 : random.random(1.0, 5.0);
				}
				if (walker.speed > 0.0) {
					walker.heading += walker.turning * 0.05;
				}
				walker.at += Vector2(Math::cos(walker.heading), Math::sin(walker.heading)) * walker.speed * 0.05;
				values.append_array({ walker.at.x, 0.0, walker.at.y, walker.heading });
			}
			const PackedByteArray packet = sender->encode(tick, values);
			truth[tick] = sender->get_state(tick);
			if (tick > 20) {
				bytes += packet.size();
				packets++;
			}
			if (random.randd() >= 0.1) {
				mails.push_back({ tick + (delay + 1) / 2, packet, -1 });
			}
			for (uint32_t i = 0; i < mails.size(); i++) {
				if (mails[i].arrives != tick) {
					continue;
				}
				if (mails[i].confirms >= 0) {
					sender->confirm(mails[i].confirms);
					continue;
				}
				const Dictionary state = receiver->decode(mails[i].packet);
				if (state.is_empty()) {
					wrong++;
					continue;
				}
				arrived++;
				wrong += truth[state["tick"]] != PackedFloat64Array(state["values"]);
				if (random.randd() >= 0.1) {
					mails.push_back({ tick + delay / 2, PackedByteArray(), (int64_t)state["tick"] });
				}
			}
			for (int i = 0; i < 256; i++) {
				const double error = Math::abs(truth[tick][i] - (i % 4 == 3 ? Math::fposmod(values[i], Math::TAU) : values[i]));
				CHECK_FALSE((error > (i % 4 == 3 ? turn_step : step) * 0.51 && error < 6.0));
			}
		}
		CHECK(wrong == 0);
		CHECK(arrived > 480);
		const double each = (double)bytes / packets / 64.0;
		INFO("bytes for each walker: ", each);
		CHECK(each < 4.0);
	}

	// Nothing that comes from outside may do harm.
	Ref<MathdotStateCoder> coder;
	coder.instantiate();
	coder->setup({ 0.01, 0.01 }, PackedFloat64Array());
	const PackedByteArray packet = coder->encode(7, { 1.0, -2.5, 1e9, 0.0 });
	Ref<MathdotStateCoder> receiver;
	receiver.instantiate();
	receiver->setup({ 0.01, 0.01 }, PackedFloat64Array());
	const PackedFloat64Array values = receiver->decode(packet)["values"];
	REQUIRE(values.size() == 4);
	CHECK(values[1] == doctest::Approx(-2.5));
	CHECK(values[2] == doctest::Approx(1e9));
	RandomPCG random(5);
	for (int i = 0; i < 5000; i++) {
		PackedByteArray noise;
		noise.resize(random.rand(40));
		for (int j = 0; j < noise.size(); j++) {
			noise.set(j, random.rand());
		}
		receiver->decode(noise);
	}
}

TEST_CASE("[Mathdot][Network] Any lost packets can be rebuilt from repairs") {
	RandomPCG random(6);
	TypedArray<PackedByteArray> packets;
	for (int i = 0; i < 8; i++) {
		PackedByteArray packet;
		packet.resize(i == 3 ? 0 : 1 + random.rand(200));
		for (int j = 0; j < packet.size(); j++) {
			packet.set(j, random.rand());
		}
		packets.push_back(packet);
	}
	const TypedArray<PackedByteArray> repairs = MathdotRepair::make_repairs(packets, 3);
	REQUIRE(repairs.size() == 3);
	int patterns = 0;
	int repaired = 0;
	int refused = 0;
	int hopeless = 0;
	for (int lost = 0; lost < 1 << 11; lost++) {
		Array came;
		Array repairs_came;
		int count = 0;
		for (int i = 0; i < 11; i++) {
			const bool gone = lost & (1 << i);
			count += gone;
			if (i < 8) {
				came.push_back(gone ? Variant() : Variant(packets[i]));
			} else {
				repairs_came.push_back(gone ? Variant() : Variant(repairs[i - 8]));
			}
		}
		const TypedArray<PackedByteArray> restored = MathdotRepair::restore(came, repairs_came);
		int packets_lost = 0;
		for (int i = 0; i < 8; i++) {
			packets_lost += (lost >> i) & 1;
		}
		if (count <= 3) {
			patterns++;
			repaired += restored == packets;
		} else if (packets_lost > 11 - 8 - (count - packets_lost)) {
			hopeless++;
			refused += restored.is_empty();
		}
	}
	CHECK(patterns == 232);
	CHECK(repaired == patterns);
	CHECK(refused == hopeless);

	// The largest group.
	TypedArray<PackedByteArray> many;
	Array came;
	for (int i = 0; i < 200; i++) {
		many.push_back(PackedByteArray({ (uint8_t)i, (uint8_t)(i * 7) }));
		came.push_back(i % 4 == 0 ? Variant() : Variant(many[i]));
	}
	CHECK(MathdotRepair::restore(came, MathdotRepair::make_repairs(many, 56)) == many);
}

TEST_CASE("[Mathdot][Statistics] Waiting lines behave like simulated ones") {
	CHECK(MathdotStatistics::get_queue_wait(0.8, 1.0, 1) == doctest::Approx(4.0));
	CHECK(MathdotStatistics::get_queue_wait(3.6, 1.0, 4) == doctest::Approx(1.969).epsilon(0.001));
	CHECK(MathdotStatistics::get_queue_wait(0.0, 1.0, 4) == 0.0);
	CHECK(Math::is_inf(MathdotStatistics::get_queue_wait(4.0, 1.0, 4)));
	RandomPCG random(7);
	for (const int servers : { 1, 3, 10 }) {
		const double arrivals = 0.8 * servers / 2.0; // Each service takes 2.
		LocalVector<double> free;
		free.resize_initialized(servers);
		double time = 0.0;
		double waited = 0.0;
		const int count = 400000;
		for (int i = 0; i < count; i++) {
			time -= Math::log(1.0 - random.randd()) / arrivals;
			int next = 0;
			for (int j = 1; j < servers; j++) {
				next = free[j] < free[next] ? j : next;
			}
			const double start = MAX(time, free[next]);
			waited += start - time;
			free[next] = start - Math::log(1.0 - random.randd()) * 2.0;
		}
		const double expected = MathdotStatistics::get_queue_wait(arrivals, 2.0, servers);
		CHECK(waited / count == doctest::Approx(expected).epsilon(0.06));
		CHECK(MathdotStatistics::get_queue_length(arrivals, 2.0, servers) == doctest::Approx(expected * arrivals));
	}
}

TEST_CASE("[Mathdot][Statistics] Balance tests stop early, and are rarely wrong") {
	RandomPCG random(8);
	for (const double rate : { 0.45, 0.5, 0.55, 0.6 }) {
		int bad = 0;
		int64_t matches = 0;
		for (int test = 0; test < 2000; test++) {
			int wins = 0;
			int losses = 0;
			int verdict = 0;
			while (verdict == 0) {
				if (random.randd() < rate) {
					wins++;
				} else {
					losses++;
				}
				verdict = MathdotStatistics::judge_early(wins, losses, 0.5, 0.55, 0.05);
			}
			bad += verdict == 1;
			matches += wins + losses;
		}
		CAPTURE(rate);
		if (rate <= 0.5) {
			CHECK(bad < 2000 * 0.06);
		} else {
			CHECK(bad > 2000 * 0.94);
		}
		CHECK(matches / 2000 < (rate == 0.5 || rate == 0.55 ? 620 : 230));
	}
}

TEST_CASE("[Mathdot][Statistics] A few runs cover every pair of settings") {
	auto check = [](const PackedInt32Array &p_choices, const TypedArray<PackedInt32Array> &p_runs, const HashSet<Vector4i> &p_impossible) {
		HashSet<Vector4i> seen;
		for (int i = 0; i < p_runs.size(); i++) {
			const PackedInt32Array run = p_runs[i];
			for (int a = 0; a < run.size(); a++) {
				for (int b = a + 1; b < run.size(); b++) {
					seen.insert(Vector4i(a, run[a], b, run[b]));
				}
			}
		}
		int missing = 0;
		int wrong = 0;
		for (int a = 0; a < p_choices.size(); a++) {
			for (int b = a + 1; b < p_choices.size(); b++) {
				for (int i = 0; i < p_choices[a] * p_choices[b]; i++) {
					const Vector4i pair(a, i % p_choices[a], b, i / p_choices[a]);
					missing += !seen.has(pair) && !p_impossible.has(pair);
					wrong += seen.has(pair) && p_impossible.has(pair);
				}
			}
		}
		return missing == 0 && wrong == 0;
	};
	struct Plan {
		PackedInt32Array choices;
		int most;
	};
	for (const Plan &plan : { Plan{ { 2, 2, 2, 2, 2, 2, 2, 2, 2, 2 }, 9 }, Plan{ { 3, 3, 3, 3, 3, 3, 3, 3 }, 17 }, Plan{ { 4, 4, 4, 4, 4, 4, 4, 4, 4, 4 }, 31 }, Plan{ { 6, 5, 4, 3, 2, 2, 3 }, 34 }, Plan{ { 5, 1 }, 5 } }) {
		const TypedArray<PackedInt32Array> runs = MathdotStatistics::cover_pairs(plan.choices, PackedInt32Array(), 1);
		CAPTURE(runs.size());
		CHECK(check(plan.choices, runs, HashSet<Vector4i>()));
		CHECK(runs.size() <= plan.most);
	}
	const PackedInt32Array choices = { 3, 4, 2, 2 };
	HashSet<Vector4i> impossible;
	impossible.insert(Vector4i(0, 1, 1, 3));
	impossible.insert(Vector4i(0, 1, 2, 0));
	CHECK(check(choices, MathdotStatistics::cover_pairs(choices, { 0, 1, 1, 3, 2, 0, 0, 1 }, 1), impossible));
	CHECK(MathdotStatistics::cover_pairs({ 3 }, PackedInt32Array(), 1).size() == 3);
}

TEST_CASE("[Mathdot][Skill] Levels are found in fewer games than with Elo") {
	RandomPCG random(9);
	double error = 0.0;
	double elo_error = 0.0;
	int covered = 0;
	const int players = 1500;
	for (int player = 0; player < players; player++) {
		const double level = random.randfn(1500.0, 350.0);
		Ref<MathdotSkill> skill;
		skill.instantiate();
		skill->set_drift(0.0);
		double elo = 1500.0;
		for (int game = 0; game < 10; game++) {
			// The opponent is about as good as the player seems to be.
			const double noise = random.randfn(0.0, 100.0);
			auto play = [&](double p_opponent) { return random.randd() < 1.0 / (1.0 + Math::pow(10.0, (p_opponent - level) / 400.0)) ? 1.0 : 0.0; };
			const double opponent = skill->get_level() + noise;
			skill->add_result(opponent, play(opponent), 0.0);
			const double elo_opponent = elo + noise;
			elo += 48.0 * (play(elo_opponent) - 1.0 / (1.0 + Math::pow(10.0, (elo_opponent - elo) / 400.0)));
		}
		error += Math::abs(skill->get_level() - level) / players;
		elo_error += Math::abs(elo - level) / players;
		covered += Math::abs(skill->get_level() - level) < skill->get_uncertainty();
	}
	INFO("error ", error, ", with Elo ", elo_error);
	CHECK(error < elo_error * 0.66);
	CHECK((double)covered / players == doctest::Approx(0.683).epsilon(0.06)); // As for a bell curve.

	Ref<MathdotSkill> skill;
	skill.instantiate();
	CHECK(skill->get_level() == doctest::Approx(1500.0));
	CHECK(skill->get_uncertainty() == doctest::Approx(350.0).epsilon(0.01));
	CHECK(skill->get_win_chance(1500.0) == doctest::Approx(0.5));
	for (int i = 0; i < 300; i++) {
		skill->add_result(1500.0, i % 2, 0.0);
	}
	CHECK(skill->get_uncertainty() > 30.0); // It never gets too sure to notice a change.
	const double before = skill->get_level();
	skill->add_result(1500.0, 0.5, 0.0);
	CHECK(Math::abs(skill->get_level() - before) < 3.0);
	Ref<MathdotSkill> copy;
	copy.instantiate();
	copy->load_state(skill->save_state());
	CHECK(copy->get_level() == doctest::Approx(skill->get_level()));
}

TEST_CASE("[Mathdot][Audio] Bars ring at the right notes") {
	CHECK(MathdotSound::get_bar_note(0.3, 0.01, 200e9, 7850.0) == doctest::Approx(576.0).epsilon(0.01));
	CHECK(MathdotSound::get_bar_note(0.15, 0.01, 200e9, 7850.0) == doctest::Approx(4.0 * MathdotSound::get_bar_note(0.3, 0.01, 200e9, 7850.0)));
	auto measure = [](const PackedByteArray &p_data, double p_note, int p_begin) {
		double real = 0.0;
		double imaginary = 0.0;
		for (int i = p_begin; i < p_begin + 4410; i++) {
			const int16_t value = (int16_t)(p_data[i * 2] | p_data[i * 2 + 1] << 8);
			const double window = 1.0 - Math::cos(Math::TAU * (i - p_begin) / 4410.0);
			real += window * value * Math::cos(Math::TAU * p_note * i / 44100.0);
			imaginary += window * value * Math::sin(Math::TAU * p_note * i / 44100.0);
		}
		return Math::sqrt(real * real + imaginary * imaginary);
	};
	const PackedByteArray data = MathdotSound::make_bar_sound(576.0, 1.0, 0.3, 44100)->get_data();
	REQUIRE(data.size() == 88200);
	const double low = measure(data, 576.0, 0);
	const double second = measure(data, 576.0 * 2.756, 0);
	CHECK(low > 20.0 * measure(data, 1000.0, 0));
	CHECK(second > 20.0 * measure(data, 1100.0, 0));
	CHECK(measure(data, 576.0, 22050) / low == doctest::Approx(Math::pow(10.0, -1.5)).epsilon(0.03));
	CHECK(measure(data, 576.0 * 2.756, 22050) / second < 0.001);
	// Struck in the middle, the second note is silent, because the bar doesn't move there.
	const PackedByteArray middle = MathdotSound::make_bar_sound(576.0, 1.0, 0.5, 44100)->get_data();
	CHECK(measure(middle, 576.0 * 2.756, 0) < 0.01 * measure(middle, 576.0, 0));
}

TEST_CASE("[Mathdot][Texture] Exact squared mask distance with independent periodic axes") {
	const auto check_mask = [](const PackedByteArray &p_mask, int p_w, int p_h) {
		for (int mode = 0; mode < 4; ++mode) {
			const bool wrap_x = (mode & 1) != 0;
			const bool wrap_y = (mode & 2) != 0;
			const PackedInt64Array result = MathdotTexture::distance_squared(p_mask, p_w, p_h, wrap_x, wrap_y);
			REQUIRE(result.size() == p_w * p_h);
			for (int y = 0; y < p_h; ++y) {
				for (int x = 0; x < p_w; ++x) {
					int64_t expected = -1;
					for (int py = 0; py < p_h; ++py) {
						for (int px = 0; px < p_w; ++px) {
							if (!p_mask[py * p_w + px]) {
								continue;
							}
							int dx = ABS(x - px);
							int dy = ABS(y - py);
							if (wrap_x) {
								dx = MIN(dx, p_w - dx);
							}
							if (wrap_y) {
								dy = MIN(dy, p_h - dy);
							}
							const int64_t d = int64_t(dx) * dx + int64_t(dy) * dy;
							if (expected < 0 || d < expected) {
								expected = d;
							}
						}
					}
					CHECK(result[y * p_w + x] == expected);
				}
			}
		}
	};
	for (int bits = 0; bits < 512; ++bits) {
		PackedByteArray mask;
		mask.resize(9);
		uint8_t *m = mask.ptrw();
		for (int i = 0; i < 9; ++i) {
			m[i] = (bits >> i) & 1;
		}
		check_mask(mask, 3, 3);
	}
	const int dims[][2] = { { 1, 17 }, { 21, 1 }, { 13, 19 }, { 32, 47 } };
	const int densities[] = { 0, 3, 50, 100 };
	for (const auto &dim : dims) {
		const int w = dim[0];
		const int h = dim[1];
		uint32_t random = 319121 + w + 131 * h;
		for (int density : densities) {
			PackedByteArray mask;
			mask.resize(w * h);
			uint8_t *m = mask.ptrw();
			for (int i = 0; i < w * h; ++i) {
				random ^= random << 13;
				random ^= random >> 17;
				random ^= random << 5;
				m[i] = random % 100 < uint32_t(density) ? 255 : 0;
			}
			check_mask(mask, w, h);
		}
	}
	PackedByteArray seam = { 1, 0, 0, 0, 0, 0, 0, 0 };
	CHECK(MathdotTexture::distance_squared(seam, 8, 1)[7] == 49);
	CHECK(MathdotTexture::distance_squared(seam, 8, 1, true, false)[7] == 1);
	ERR_PRINT_OFF;
	CHECK(MathdotTexture::distance_squared(seam, 0, 1).is_empty());
	CHECK(MathdotTexture::distance_squared(seam, -1, 1).is_empty());
	CHECK(MathdotTexture::distance_squared(seam, INT64_MAX, INT64_MAX).is_empty());
	CHECK(MathdotTexture::distance_squared(seam, 4294967304LL, 1).is_empty());
	CHECK(MathdotTexture::distance_squared(seam, 8192, 8192).is_empty());
	CHECK(MathdotTexture::distance_squared(seam, 7, 1).is_empty());
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Texture] Mixed textures keep their colors and contrast") {
	// Stones with bright cracks.
	const int size = 128;
	RandomPCG random(10);
	LocalVector<Vector2> stones;
	for (int i = 0; i < 40; i++) {
		stones.push_back(Vector2(random.random(0.0, 128.0), random.random(0.0, 128.0)));
	}
	Ref<Image> image = Image::create_empty(size, size, false, Image::FORMAT_RGB8);
	for (int i = 0; i < size * size; i++) {
		const Vector2 at(i % size, i / size);
		double first = 1e9;
		double second = 1e9;
		for (const Vector2 &stone : stones) {
			const Vector2 away = (at - stone + Vector2(192, 192)).posmod(128) - Vector2(64, 64);
			const double distance = away.length();
			second = MIN(second, MAX(distance, first));
			first = MIN(first, distance);
		}
		const bool crack = second - first < 1.5;
		const double shade = crack ? 0.9 : 0.25 + 0.01 * first + random.random(-0.03, 0.03);
		image->set_pixel(i % size, i / size, Color(shade, shade * 0.8, crack ? 0.4 : shade * 0.6));
	}
	const Dictionary prepared = MathdotTexture::prepare(image, true);
	const Ref<Image> even = prepared["texture"];
	const Ref<Image> table = prepared["table"];
	REQUIRE(even.is_valid());
	REQUIRE(table->get_size() == Vector2i(768, 8));
	auto look_up = [&](const Vector3 &p_even, int p_level) {
		Color result(0, 0, 0);
		for (int channel = 0; channel < 3; channel++) {
			const double place = CLAMP((double)p_even[channel], 0.0, 1.0) * 255.0;
			const int low = MIN((int)place, 254);
			const Color color = table->get_pixel(channel * 256 + low, p_level).lerp(table->get_pixel(channel * 256 + low + 1, p_level), place - low);
			result += Color(color.r, color.g, color.b, 0.0);
		}
		return result;
	};
	struct Look {
		Color mean = Color(0, 0, 0);
		double squares = 0.0;
		double cracks = 0.0;
		int count = 0;
		void add(const Color &p_color) {
			mean += p_color;
			squares += p_color.g * p_color.g;
			cracks += p_color.g > 0.3;
			count++;
		}
		double contrast() const { return Math::sqrt(squares / count - (mean.g / count) * (mean.g / count)); }
	};
	Look original;
	Look back;
	Look plain;
	Look mixed;
	Look small;
	for (int i = 0; i < size * size; i++) {
		original.add(image->get_pixel(i % size, i / size).srgb_to_linear());
		const Color color = even->get_pixel(i % size, i / size);
		back.add(look_up(Vector3(color.r, color.g, color.b), 0));
	}
	for (int i = 0; i < 200000; i++) {
		// Three random places with random shares, like in the shader.
		double weights[3] = { random.randd(), random.randd(), 0.0 };
		if (weights[0] + weights[1] > 1.0) {
			weights[0] = 1.0 - weights[0];
			weights[1] = 1.0 - weights[1];
		}
		weights[2] = 1.0 - weights[0] - weights[1];
		const double length = Math::sqrt(weights[0] * weights[0] + weights[1] * weights[1] + weights[2] * weights[2]);
		Color blended(0, 0, 0);
		Vector3 sum;
		for (const double weight : weights) {
			const int pixel = random.rand(size * size);
			blended += image->get_pixel(pixel % size, pixel / size).srgb_to_linear() * weight;
			const Color color = even->get_pixel(pixel % size, pixel / size);
			sum += Vector3(color.r - 0.5, color.g - 0.5, color.b - 0.5) * weight;
		}
		plain.add(blended);
		mixed.add(look_up(sum / length + Vector3(0.5, 0.5, 0.5), 0));
	}
	// From afar, only the average is left.
	const Color far = look_up(Vector3(0.5, 0.5, 0.5), 7);
	INFO("contrast ", original.contrast(), " plain ", plain.contrast(), " mixed ", mixed.contrast(), " cracks ", original.cracks / original.count, " ", plain.cracks / plain.count, " ", mixed.cracks / mixed.count);
	CHECK(back.contrast() == doctest::Approx(original.contrast()).epsilon(0.02));
	CHECK(plain.contrast() < original.contrast() * 0.8);
	CHECK(mixed.contrast() == doctest::Approx(original.contrast()).epsilon(0.03));
	CHECK(mixed.cracks / mixed.count == doctest::Approx(original.cracks / original.count).epsilon(0.1));
	CHECK(mixed.mean.r / mixed.count == doctest::Approx(original.mean.r / original.count).epsilon(0.02));
	CHECK(mixed.mean.b / mixed.count == doctest::Approx(original.mean.b / original.count).epsilon(0.02));
	CHECK(far.r == doctest::Approx(original.mean.r / original.count).epsilon(0.03));
	CHECK(far.g == doctest::Approx(original.mean.g / original.count).epsilon(0.03));
}

} // namespace TestMathdotData
