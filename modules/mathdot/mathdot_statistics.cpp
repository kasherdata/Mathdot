/**************************************************************************/
/*  mathdot_statistics.cpp                                                */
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


#include "mathdot_statistics.h"

#include "mathdot_matchups.h"
#include "mathdot_sprt_audit.h"

#include "core/math/random_pcg.h"
#include "core/object/class_db.h"

Dictionary MathdotStatistics::split_matchups(const PackedInt64Array &p_wins, int p_characters) {
	ERR_FAIL_COND_V_MSG(p_characters < 2 || p_characters > 2048, Dictionary(), "There must be between 2 and 2048 characters.");
	const int count = p_characters * p_characters;
	ERR_FAIL_COND_V_MSG(p_wins.size() != count, Dictionary(), "The win matrix must contain one entry for every ordered pair.");
	ERR_FAIL_COND_V_MSG(!MathdotMatchups::is_valid(p_wins.ptr(), p_characters), Dictionary(), "Win counts must be non-negative, the diagonal must be zero, and every pair must have at least one decisive match.");
	PackedFloat64Array strengths;
	PackedFloat64Array counters;
	ERR_FAIL_COND_V(strengths.resize(p_characters) != OK || counters.resize(count) != OK, Dictionary());
	strengths.fill(0.0);
	counters.fill(0.0);
	const double share = MathdotMatchups::split(p_wins.ptr(), p_characters, strengths.ptrw(), counters.ptrw());
	Dictionary result;
	result["strengths"] = strengths;
	result["counters"] = counters;
	result["cycle_share"] = share;
	return result;
}

double MathdotStatistics::get_queue_wait(double p_arrivals, double p_service_time, int p_servers) {
	ERR_FAIL_COND_V(!(p_arrivals >= 0.0) || !(p_service_time > 0.0) || p_servers < 1, 0.0);
	const double load = p_arrivals * p_service_time;
	if (load >= p_servers) {
		return Math::INF; // The line grows forever.
	}
	// Erlang's formulas: first the chance that a system without a waiting room is full, then the one that someone waits.
	double full = 1.0;
	for (int i = 1; i <= p_servers; i++) {
		full = load * full / (i + load * full);
	}
	const double busy = load / p_servers;
	const double waits = full / (1.0 - busy * (1.0 - full));
	return waits * p_service_time / (p_servers - load);
}

double MathdotStatistics::get_queue_length(double p_arrivals, double p_service_time, int p_servers) {
	const double wait = get_queue_wait(p_arrivals, p_service_time, p_servers);
	return p_arrivals > 0.0 ? wait * p_arrivals : 0.0;
}

double MathdotStatistics::unload_wait(double p_break_even, double p_roll) {
	ERR_FAIL_COND_V_MSG(!(p_break_even >= 0.0), 0.0, "The time can't be negative.");
	ERR_FAIL_COND_V_MSG(!(p_roll >= 0.0 && p_roll <= 1.0), p_break_even, "The roll must be from 0 to 1.");
	return p_break_even * Math::log1p(p_roll * (Math::E - 1.0));
}

int MathdotStatistics::judge_early(int64_t p_wins, int64_t p_losses, double p_fine_rate, double p_bad_rate, double p_error) {
	ERR_FAIL_COND_V(p_wins < 0 || p_losses < 0, 0);
	ERR_FAIL_COND_V_MSG(!(p_fine_rate > 0.0 && p_fine_rate < 1.0 && p_bad_rate > 0.0 && p_bad_rate < 1.0) || p_fine_rate == p_bad_rate, 0, "The two rates must be different, and between 0 and 1.");
	ERR_FAIL_COND_V_MSG(!(p_error > 0.0 && p_error < 0.5), 0, "The error must be between 0 and 0.5.");
	const double score = p_wins * Math::log(p_bad_rate / p_fine_rate) + p_losses * Math::log((1.0 - p_bad_rate) / (1.0 - p_fine_rate));
	const double enough = Math::log((1.0 - p_error) / p_error);
	return score >= enough ? 1 : (score <= -enough ? -1 : 0);
}

TypedArray<PackedInt32Array> MathdotStatistics::cover_pairs(const PackedInt32Array &p_choices, const PackedInt32Array &p_impossible, uint64_t p_seed) {
	TypedArray<PackedInt32Array> runs;
	const int settings = p_choices.size();
	LocalVector<int> offsets;
	int total = 0;
	for (const int choices : p_choices) {
		ERR_FAIL_COND_V_MSG(choices < 1, runs, "Every setting needs at least one choice.");
		offsets.push_back(total);
		total += choices;
		ERR_FAIL_COND_V_MSG(total > 4096, runs, "There are too many choices.");
	}
	if (settings < 2) {
		for (int i = 0; i < total; i++) {
			runs.push_back(PackedInt32Array({ i }));
		}
		return runs;
	}
	enum { OPEN,
		COVERED,
		IMPOSSIBLE };
	LocalVector<uint8_t> pairs;
	pairs.resize(total * total);
	for (uint8_t &pair : pairs) {
		pair = OPEN;
	}
	ERR_FAIL_COND_V_MSG(p_impossible.size() % 4 != 0, runs, "An impossible pair needs four numbers: a setting and its choice, and another setting and its choice.");
	for (int i = 0; i < p_impossible.size(); i += 4) {
		int places[2];
		for (int j = 0; j < 2; j++) {
			ERR_FAIL_INDEX_V(p_impossible[i + j * 2], settings, runs);
			ERR_FAIL_INDEX_V(p_impossible[i + j * 2 + 1], p_choices[p_impossible[i + j * 2]], runs);
			places[j] = offsets[p_impossible[i + j * 2]] + p_impossible[i + j * 2 + 1];
		}
		pairs[places[0] * total + places[1]] = IMPOSSIBLE;
		pairs[places[1] * total + places[0]] = IMPOSSIBLE;
	}
	RandomPCG random(p_seed);
	LocalVector<int> order;
	for (int i = 0; i < settings; i++) {
		order.push_back(i);
	}
	LocalVector<int> run;
	LocalVector<int> best;
	run.resize(settings);
	for (int a = 0; a < settings; a++) {
		for (int b = a + 1; b < settings; b++) {
			for (int i = 0; i < p_choices[a] * p_choices[b]; i++) {
				const int first = offsets[a] + i % p_choices[a];
				const int second = offsets[b] + i / p_choices[a];
				if (pairs[first * total + second] != OPEN) {
					continue;
				}
				// Fill in the other settings with what covers the most new pairs. Try it often, and keep the best.
				int most = -1;
				for (int attempt = 0; attempt < 60; attempt++) {
					for (int j = settings - 1; j > 0; j--) {
						SWAP(order[j], order[random.rand(j + 1)]);
					}
					for (int &place : run) {
						place = -1;
					}
					run[a] = first;
					run[b] = second;
					int covered = 1;
					bool possible = true;
					for (const int setting : order) {
						if (run[setting] >= 0) {
							continue;
						}
						int best_new = -1;
						int ties = 0;
						for (int choice = 0; choice < p_choices[setting]; choice++) {
							const int place = offsets[setting] + choice;
							int fresh = 0;
							for (const int other : run) {
								if (other >= 0) {
									const uint8_t pair = pairs[place * total + other];
									if (pair == IMPOSSIBLE) {
										fresh = -1;
										break;
									}
									fresh += pair == OPEN;
								}
							}
							if (fresh < 0 || fresh < best_new) {
								continue;
							}
							ties = fresh > best_new ? 1 : ties + 1;
							best_new = fresh;
							if (random.rand(ties) == 0) {
								run[setting] = -2 - place; // Not taken yet.
							}
						}
						if (best_new < 0) {
							possible = false;
							break;
						}
						run[setting] = -2 - run[setting];
						covered += best_new;
					}
					if (possible && covered > most) {
						most = covered;
						best = run;
					}
				}
				if (most < 0) {
					continue; // This pair doesn't go together with anything else.
				}
				PackedInt32Array result;
				for (int j = 0; j < settings; j++) {
					result.push_back(best[j] - offsets[j]);
					for (int k = 0; k < settings; k++) {
						if (j != k) {
							pairs[best[j] * total + best[k]] = COVERED;
						}
					}
				}
				runs.push_back(result);
			}
		}
	}
	return runs;
}

PackedInt32Array MathdotStatistics::rank_votes(const TypedArray<PackedInt32Array> &p_ballots, int p_options, uint64_t p_seed) {
	PackedInt32Array result;
	ERR_FAIL_COND_V(p_options < 1 || p_options > 500, result);
	const int count = p_options;
	LocalVector<int> duels; // How many prefer one option to another one.
	duels.resize_initialized(count * count);
	LocalVector<int> ranks;
	ranks.resize(count);
	for (int i = 0; i < p_ballots.size(); i++) {
		const PackedInt32Array ballot = p_ballots[i];
		for (int &rank : ranks) {
			rank = INT_MAX; // Options that aren't on the ballot share the last place.
		}
		for (int j = 0; j < ballot.size(); j++) {
			ERR_FAIL_INDEX_V(ballot[j], count, result);
			ranks[ballot[j]] = MIN(ranks[ballot[j]], j);
		}
		for (int j = 0; j < count; j++) {
			for (int k = 0; k < count; k++) {
				duels[j * count + k] += ranks[j] < ranks[k];
			}
		}
	}
	// The strongest chain of won duels from one option to another one. A chain is as strong as its weakest duel.
	LocalVector<int> chains;
	chains.resize(count * count);
	for (int i = 0; i < count; i++) {
		for (int j = 0; j < count; j++) {
			chains[i * count + j] = duels[i * count + j] > duels[j * count + i] ? duels[i * count + j] : 0;
		}
	}
	for (int k = 0; k < count; k++) {
		for (int i = 0; i < count; i++) {
			for (int j = 0; j < count; j++) {
				chains[i * count + j] = MAX(chains[i * count + j], MIN(chains[i * count + k], chains[k * count + j]));
			}
		}
	}
	struct Option {
		int beaten = 0;
		uint32_t roll = 0;
		int index = 0;
		bool operator<(const Option &p_other) const {
			if (beaten != p_other.beaten) {
				return beaten > p_other.beaten;
			}
			return roll != p_other.roll ? roll < p_other.roll : index < p_other.index;
		}
	};
	RandomPCG random(p_seed);
	LocalVector<Option> options;
	for (int i = 0; i < count; i++) {
		Option option;
		option.roll = random.rand();
		option.index = i;
		for (int j = 0; j < count; j++) {
			option.beaten += i != j && chains[i * count + j] > chains[j * count + i];
		}
		options.push_back(option);
	}
	options.sort();
	for (const Option &option : options) {
		result.push_back(option.index);
	}
	return result;
}

Dictionary MathdotStatistics::audit_early_judge(double p_fine_rate, double p_bad_rate, double p_alpha, double p_beta, int p_max_trials, double p_true_rate) {
	Dictionary result;
	MathdotSprtAudit::EarlyJudgeAudit audit;
	ERR_FAIL_COND_V_MSG(!MathdotSprtAudit::audit_early_judge(p_fine_rate, p_bad_rate, p_alpha, p_beta, p_max_trials, p_true_rate, audit), result, "Invalid sequential test rates, error bounds or trial limit.");
	result["accept_fine"] = audit.accept_fine;
	result["accept_bad"] = audit.accept_bad;
	result["undecided"] = audit.undecided;
	result["expected_trials"] = audit.expected_trials;
	result["lower_bound"] = audit.lower_bound;
	result["upper_bound"] = audit.upper_bound;
	result["fixed_trials"] = audit.fixed_trials;
	return result;
}

TypedArray<PackedInt32Array> MathdotStatistics::cover_pairs_deterministic(const PackedInt32Array &p_choices, const PackedInt32Array &p_impossible) {
	TypedArray<PackedInt32Array> runs;
	std::vector<std::vector<int32_t>> raw_runs;
	ERR_FAIL_COND_V_MSG(!MathdotSprtAudit::cover_pairs_deterministic(p_choices.ptr(), p_choices.size(), p_impossible.ptr(), p_impossible.size(), raw_runs), runs, "Invalid pairwise choices or impossible constraint tuples.");
	for (const std::vector<int32_t> &raw : raw_runs) {
		PackedInt32Array row;
		ERR_FAIL_COND_V(row.resize(static_cast<int>(raw.size())) != OK, TypedArray<PackedInt32Array>());
		int32_t *w = row.ptrw();
		for (size_t i = 0; i < raw.size(); i++) {
			w[i] = raw[i];
		}
		runs.push_back(row);
	}
	return runs;
}

Dictionary MathdotStatistics::audit_pair_coverage(const TypedArray<PackedInt32Array> &p_runs, const PackedInt32Array &p_choices, const PackedInt32Array &p_impossible, bool p_check_triples) {
	Dictionary result;
	std::vector<std::vector<int32_t>> raw_runs;
	raw_runs.reserve(p_runs.size());
	for (int i = 0; i < p_runs.size(); i++) {
		const PackedInt32Array row = p_runs[i];
		raw_runs.emplace_back(row.ptr(), row.ptr() + row.size());
	}
	MathdotSprtAudit::PairCoverageAudit audit;
	ERR_FAIL_COND_V_MSG(!MathdotSprtAudit::audit_pair_coverage(raw_runs, p_choices.ptr(), p_choices.size(), p_impossible.ptr(), p_impossible.size(), p_check_triples, audit), result, "Invalid pairwise choices or impossible constraint tuples.");
	result["valid_runs"] = audit.valid_runs;
	result["run_count"] = audit.run_count;
	result["forbidden_hits"] = audit.forbidden_hits;
	result["feasible_pairs"] = audit.feasible_pairs;
	result["covered_pairs"] = audit.covered_pairs;
	result["pair_ratio"] = audit.pair_ratio;
	if (audit.has_triples) {
		result["total_triples"] = audit.total_triples;
		result["covered_triples"] = audit.covered_triples;
		result["triple_ratio"] = audit.triple_ratio;
	}
	return result;
}

void MathdotStatistics::_bind_methods() {
	ClassDB::bind_static_method("MathdotStatistics", D_METHOD("split_matchups", "wins", "characters"), &MathdotStatistics::split_matchups);
	ClassDB::bind_static_method("MathdotStatistics", D_METHOD("rank_votes", "ballots", "options", "seed"), &MathdotStatistics::rank_votes, DEFVAL(0));
	ClassDB::bind_static_method("MathdotStatistics", D_METHOD("get_queue_wait", "arrivals", "service_time", "servers"), &MathdotStatistics::get_queue_wait);
	ClassDB::bind_static_method("MathdotStatistics", D_METHOD("get_queue_length", "arrivals", "service_time", "servers"), &MathdotStatistics::get_queue_length);
	ClassDB::bind_static_method("MathdotStatistics", D_METHOD("unload_wait", "break_even", "roll"), &MathdotStatistics::unload_wait, DEFVAL(1.0));
	ClassDB::bind_static_method("MathdotStatistics", D_METHOD("judge_early", "wins", "losses", "fine_rate", "bad_rate", "error"), &MathdotStatistics::judge_early, DEFVAL(0.05));
	ClassDB::bind_static_method("MathdotStatistics", D_METHOD("audit_early_judge", "fine_rate", "bad_rate", "alpha", "beta", "max_trials", "true_rate"), &MathdotStatistics::audit_early_judge);
	ClassDB::bind_static_method("MathdotStatistics", D_METHOD("cover_pairs", "choices", "impossible", "seed"), &MathdotStatistics::cover_pairs, DEFVAL(PackedInt32Array()), DEFVAL(0));
	ClassDB::bind_static_method("MathdotStatistics", D_METHOD("cover_pairs_deterministic", "choices", "impossible"), &MathdotStatistics::cover_pairs_deterministic, DEFVAL(PackedInt32Array()));
	ClassDB::bind_static_method("MathdotStatistics", D_METHOD("audit_pair_coverage", "runs", "choices", "impossible", "check_triples"), &MathdotStatistics::audit_pair_coverage, DEFVAL(PackedInt32Array()), DEFVAL(false));
}

// MathdotSkill

static constexpr int SKILL_LEVELS = 241;
static constexpr double LOG_10 = 2.302585092994046;

static double win_chance(double p_level, double p_opponent) {
	return 1.0 / (1.0 + Math::exp((p_opponent - p_level) * (LOG_10 / 400.0)));
}

void MathdotSkill::setup(double p_average, double p_spread) {
	ERR_FAIL_COND(!Math::is_finite(p_average) || !(p_spread > 0.0) || !Math::is_finite(p_spread));
	step = p_spread * 8.0 / (SKILL_LEVELS - 1);
	lowest = p_average - p_spread * 4.0;
	chances.resize(SKILL_LEVELS);
	double sum = 0.0;
	for (int i = 0; i < SKILL_LEVELS; i++) {
		const double away = i * 8.0 / (SKILL_LEVELS - 1) - 4.0;
		chances[i] = Math::exp(-0.5 * away * away);
		sum += chances[i];
	}
	for (double &chance : chances) {
		chance /= sum;
	}
}

void MathdotSkill::set_drift(double p_drift) {
	ERR_FAIL_COND(!(p_drift >= 0.0) || !Math::is_finite(p_drift));
	drift = p_drift;
}

void MathdotSkill::add_result(double p_opponent, double p_score, double p_opponent_uncertainty) {
	ERR_FAIL_COND(!Math::is_finite(p_opponent) || !(p_opponent_uncertainty >= 0.0));
	ERR_FAIL_COND_MSG(!(p_score >= 0.0 && p_score <= 1.0), "The score must be from 0 for a loss to 1 for a win.");
	// If the opponent's level isn't sure, the result says less.
	const double unsure = p_opponent_uncertainty * LOG_10 / 400.0;
	const double weight = 1.0 / Math::sqrt(1.0 + 3.0 * unsure * unsure / (Math::PI * Math::PI));
	double sum = 0.0;
	for (int i = 0; i < SKILL_LEVELS; i++) {
		const double wins = win_chance((lowest + i * step - p_opponent) * weight, 0.0);
		const double loses = win_chance((p_opponent - lowest - i * step) * weight, 0.0);
		chances[i] *= p_score == 1.0 ? wins : (p_score == 0.0 ? loses : Math::pow(wins, p_score) * Math::pow(loses, 1.0 - p_score));
		sum += chances[i];
	}
	if (!(sum > 1e-200)) {
		return; // So unlikely that it would leave nothing.
	}
	for (double &chance : chances) {
		chance /= sum;
	}
	// People get better and worse, so old results slowly lose their weight.
	const double wanted = drift * drift / (2.0 * step * step);
	const int rounds = (int)MIN(Math::ceil(wanted * 4.0), 1000.0);
	for (int round = 0; round < rounds; round++) {
		const double share = MIN(wanted / rounds, 0.25);
		double before = chances[0];
		for (int i = 0; i < SKILL_LEVELS; i++) {
			const double here = chances[i];
			const double after = i + 1 < SKILL_LEVELS ? chances[i + 1] : here;
			chances[i] = here + share * (before + after - 2.0 * here);
			before = here;
		}
	}
}

double MathdotSkill::get_level() const {
	double sum = 0.0;
	for (int i = 0; i < SKILL_LEVELS; i++) {
		sum += chances[i] * i;
	}
	return lowest + sum * step;
}

double MathdotSkill::get_uncertainty() const {
	const double level = get_level();
	double sum = 0.0;
	for (int i = 0; i < SKILL_LEVELS; i++) {
		const double away = lowest + i * step - level;
		sum += chances[i] * away * away;
	}
	return Math::sqrt(sum);
}

double MathdotSkill::get_win_chance(double p_opponent) const {
	double sum = 0.0;
	for (int i = 0; i < SKILL_LEVELS; i++) {
		sum += chances[i] * win_chance(lowest + i * step, p_opponent);
	}
	return sum;
}

PackedFloat64Array MathdotSkill::save_state() const {
	PackedFloat64Array state = { lowest, step, drift };
	for (const double chance : chances) {
		state.push_back(chance);
	}
	return state;
}

void MathdotSkill::load_state(const PackedFloat64Array &p_state) {
	ERR_FAIL_COND_MSG(p_state.size() != SKILL_LEVELS + 3 || !(p_state[1] > 0.0) || !(p_state[2] >= 0.0), "This isn't the state of a MathdotSkill.");
	double sum = 0.0;
	for (int i = 3; i < p_state.size(); i++) {
		ERR_FAIL_COND_MSG(!(p_state[i] >= 0.0), "This isn't the state of a MathdotSkill.");
		sum += p_state[i];
	}
	ERR_FAIL_COND_MSG(!(sum > 0.0) || !Math::is_finite(sum + p_state[0] + p_state[1] + p_state[2]), "This isn't the state of a MathdotSkill.");
	lowest = p_state[0];
	step = p_state[1];
	drift = p_state[2];
	for (int i = 0; i < SKILL_LEVELS; i++) {
		chances[i] = p_state[i + 3] / sum;
	}
}

void MathdotSkill::_bind_methods() {
	ClassDB::bind_method(D_METHOD("setup", "average", "spread"), &MathdotSkill::setup);
	ClassDB::bind_method(D_METHOD("set_drift", "drift"), &MathdotSkill::set_drift);
	ClassDB::bind_method(D_METHOD("get_drift"), &MathdotSkill::get_drift);
	ClassDB::bind_method(D_METHOD("add_result", "opponent", "score", "opponent_uncertainty"), &MathdotSkill::add_result, DEFVAL(0.0));
	ClassDB::bind_method(D_METHOD("get_level"), &MathdotSkill::get_level);
	ClassDB::bind_method(D_METHOD("get_uncertainty"), &MathdotSkill::get_uncertainty);
	ClassDB::bind_method(D_METHOD("get_win_chance", "opponent"), &MathdotSkill::get_win_chance);
	ClassDB::bind_method(D_METHOD("save_state"), &MathdotSkill::save_state);
	ClassDB::bind_method(D_METHOD("load_state", "state"), &MathdotSkill::load_state);

	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "drift"), "set_drift", "get_drift");
}
