/**************************************************************************/
/*  mathdot_scent_tracker.cpp                                             */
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

#include "mathdot_scent_tracker.h"

#include "mathdot_search_math.h"

#include "core/object/class_db.h"

static constexpr int MATHDOT_MAX_SEARCH_CELLS = 65536;
static constexpr int MATHDOT_MAX_SEARCH_OUTCOMES = 32;

bool MathdotScentTracker::set_prior(const PackedFloat64Array &p_weights) {
	ERR_FAIL_COND_V_MSG(p_weights.is_empty() || p_weights.size() > MATHDOT_MAX_SEARCH_CELLS, false, "Supply between 1 and 65536 possible locations.");
	PackedFloat64Array next;
	ERR_FAIL_COND_V(next.resize(p_weights.size()) != OK, false);
	ERR_FAIL_COND_V_MSG(!MathdotSearchMath::normalize(p_weights.ptr(), p_weights.size(), next.ptrw()), false, "Prior weights must be finite, nonnegative and not all zero.");
	belief = next;
	return true;
}

double MathdotScentTracker::get_entropy() const {
	return MathdotSearchMath::entropy(belief.ptr(), belief.size());
}

int MathdotScentTracker::get_most_likely() const {
	int best = -1;
	for (int i = 0; i < belief.size(); ++i) {
		if (best < 0 || belief[i] > belief[best]) {
			best = i;
		}
	}
	return best;
}

bool MathdotScentTracker::observe(const PackedFloat64Array &p_likelihoods, int p_ruled_out) {
	ERR_FAIL_COND_V_MSG(belief.is_empty() || p_likelihoods.size() != belief.size(), false, "Initialize the search and provide one observation likelihood per location.");
	ERR_FAIL_COND_V_MSG(p_ruled_out < -1 || p_ruled_out >= belief.size(), false, "Invalid ruled-out location.");
	PackedFloat64Array next;
	ERR_FAIL_COND_V(next.resize(belief.size()) != OK, false);
	ERR_FAIL_COND_V_MSG(!MathdotSearchMath::observe(belief.ptr(), p_likelihoods.ptr(), belief.size(), p_ruled_out, next.ptrw()), false, "Likelihoods must be between zero and one, and the observation must be possible under the current belief.");
	belief = next;
	return true;
}

double MathdotScentTracker::score_action(const PackedFloat64Array &p_distances, const PackedFloat64Array &p_outcome_likelihoods, int p_inspected, bool p_distance_aware) const {
	const int count = belief.size();
	ERR_FAIL_COND_V_MSG(count == 0 || p_distances.size() != count || p_outcome_likelihoods.is_empty() || p_outcome_likelihoods.size() % count != 0, Math::INF, "Provide one distance per location and a complete outcome table.");
	const int outcomes = p_outcome_likelihoods.size() / count;
	ERR_FAIL_COND_V_MSG(outcomes > MATHDOT_MAX_SEARCH_OUTCOMES || p_inspected < -1 || p_inspected >= count, Math::INF, "Invalid inspected location or too many outcomes (maximum 32).");
	ERR_FAIL_COND_V_MSG(!MathdotSearchMath::valid_action(p_distances.ptr(), p_outcome_likelihoods.ptr(), count, outcomes, p_inspected), Math::INF, "Distances must be between one and 1e12 steps for all non-inspected locations; outcome likelihoods must be nonnegative and sum to one for each location.");
	return MathdotSearchMath::score(belief.ptr(), p_distances.ptr(), p_outcome_likelihoods.ptr(), count, outcomes, p_inspected, p_distance_aware);
}

PackedFloat64Array MathdotScentTracker::make_count_likelihoods(const PackedFloat64Array &p_means) {
	const int count = p_means.size();
	ERR_FAIL_COND_V_MSG(count == 0 || count > MATHDOT_MAX_SEARCH_CELLS, PackedFloat64Array(), "Supply between 1 and 65536 means.");
	PackedFloat64Array result;
	ERR_FAIL_COND_V(result.resize(3 * count) != OK, PackedFloat64Array());
	double *data = result.ptrw();
	for (int i = 0; i < count; ++i) {
		const double mean = p_means[i];
		ERR_FAIL_COND_V_MSG(!Math::is_finite(mean) || mean < 0.0, PackedFloat64Array(), "Mean clue counts must be nonnegative and finite.");
		MathdotSearchMath::poisson_buckets(mean, data[i], data[count + i], data[2 * count + i]);
	}
	return result;
}

void MathdotScentTracker::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_prior", "weights"), &MathdotScentTracker::set_prior);
	ClassDB::bind_method(D_METHOD("get_belief"), &MathdotScentTracker::get_belief);
	ClassDB::bind_method(D_METHOD("get_entropy"), &MathdotScentTracker::get_entropy);
	ClassDB::bind_method(D_METHOD("get_most_likely"), &MathdotScentTracker::get_most_likely);
	ClassDB::bind_method(D_METHOD("observe", "likelihoods", "ruled_out"), &MathdotScentTracker::observe, DEFVAL(-1));
	ClassDB::bind_method(D_METHOD("score_action", "distances", "outcome_likelihoods", "inspected", "distance_aware"), &MathdotScentTracker::score_action, DEFVAL(-1), DEFVAL(true));
	ClassDB::bind_static_method("MathdotScentTracker", D_METHOD("make_count_likelihoods", "means"), &MathdotScentTracker::make_count_likelihoods);
}
