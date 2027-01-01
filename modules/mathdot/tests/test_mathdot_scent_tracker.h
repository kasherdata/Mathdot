/**************************************************************************/
/*  test_mathdot_scent_tracker.h                                          */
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

#include "../mathdot_scent_tracker.h"

#include "tests/test_macros.h"

namespace TestMathdotScentTracker {

TEST_CASE("[Mathdot][ScentTracker] Bayes update handles rare clues and impossible observations") {
	Ref<MathdotScentTracker> search;
	search.instantiate();
	CHECK(search->get_most_likely() == -1);
	CHECK(search->set_prior({ 2.0, 1.0, 1.0 }));
	CHECK(search->get_entropy() == doctest::Approx(1.5));
	CHECK(search->get_most_likely() == 0);
	CHECK(search->observe({ 0.1, 0.2, 0.8 }));
	const PackedFloat64Array posterior = search->get_belief();
	CHECK(posterior[0] == doctest::Approx(1.0 / 6.0));
	CHECK(posterior[1] == doctest::Approx(1.0 / 6.0));
	CHECK(posterior[2] == doctest::Approx(2.0 / 3.0));
	CHECK(search->get_most_likely() == 2);
	CHECK(search->observe({ 1.0, 1.0, 1.0 }, 2));
	CHECK(search->get_belief()[0] == doctest::Approx(0.5));
	CHECK(search->get_belief()[1] == doctest::Approx(0.5));
	CHECK(search->get_belief()[2] == 0.0);
	const PackedFloat64Array before = search->get_belief();
	ERR_PRINT_OFF;
	CHECK_FALSE(search->observe({ 0.0, 0.0, 1.0 }));
	CHECK_FALSE(search->observe({ 1.0, -1.0, 1.0 }));
	CHECK_FALSE(search->observe({ 1.0, 1.0 }));
	CHECK_FALSE(search->set_prior({ 0.0, 0.0 }));
	CHECK_FALSE(search->set_prior({ Math::INF, 1.0 }));
	ERR_PRINT_ON;
	CHECK(search->get_belief() == before);
	CHECK(search->set_prior({ 1e-300, 1.0 }));
	CHECK(search->observe({ 1e-300, 0.0 }));
	CHECK(search->get_belief()[0] == 1.0);
	CHECK(search->get_belief()[1] == 0.0);
	CHECK(search->get_entropy() == 0.0);
	CHECK(search->set_prior({ 1e308, 1e308 }));
	CHECK(search->get_belief()[0] == 0.5);
}

TEST_CASE("[Mathdot][ScentTracker] One-step entropy and distance objectives include terminal mass") {
	Ref<MathdotScentTracker> search;
	search.instantiate();
	REQUIRE(search->set_prior({ 1.0, 1.0 }));
	const PackedFloat64Array no_cue{ 1.0, 1.0 };
	// Visiting the first cell ends the search half the time. Otherwise the
	// source is known to be exactly four steps away, giving log2(4) * 0.5.
	CHECK(search->score_action({ 0.0, 4.0 }, no_cue, 0) == doctest::Approx(1.0));
	CHECK(search->score_action({ 0.0, 4.0 }, no_cue, 0, false) == 0.0);
	CHECK(search->score_action({ 2.0, 4.0 }, no_cue, -1, false) == doctest::Approx(1.0));
	CHECK(search->score_action({ 2.0, 4.0 }, no_cue) == doctest::Approx(Math::log(3.5) / Math::log(2.0)));
	const PackedFloat64Array reveals{ 1.0, 0.0, 0.0, 1.0 };
	CHECK(search->score_action({ 2.0, 4.0 }, reveals, -1, false) == 0.0);
	CHECK(search->score_action({ 2.0, 4.0 }, reveals) == doctest::Approx(1.5));
	const PackedFloat64Array partial{ 0.8, 0.2, 0.2, 0.8 };
	const double h = -0.8 * Math::log(0.8) / Math::log(2.0) - 0.2 * Math::log(0.2) / Math::log(2.0);
	CHECK(search->score_action({ 2.0, 4.0 }, partial, -1, false) == doctest::Approx(h));
	const double uncertainty = 0.5 * (Math::pow(2.0, h) - 1.0);
	const double expected = 0.5 * (Math::log(2.4 + uncertainty) + Math::log(3.6 + uncertainty)) / Math::log(2.0);
	CHECK(search->score_action({ 2.0, 4.0 }, partial) == doctest::Approx(expected));
	ERR_PRINT_OFF;
	CHECK(Math::is_inf(search->score_action({ 2.0, 4.0 }, { 0.7, 0.2, 0.2, 0.8 })));
	CHECK(Math::is_inf(search->score_action({ 0.0, 4.0 }, no_cue)));
	CHECK(Math::is_inf(search->score_action({ 2.0, 4.0 }, no_cue, 2)));
	CHECK(Math::is_inf(search->score_action({ 2.0, 4.0 }, { -1.0, 1.0 })));
	ERR_PRINT_ON;
	CHECK(search->get_belief()[0] == 0.5);
	CHECK(search->get_belief()[1] == 0.5);
}

TEST_CASE("[Mathdot][ScentTracker] Count likelihoods are exhaustive and retain small probabilities") {
	const PackedFloat64Array means{ 0.0, 1e-8, 0.5, 1.0, 3.0, 1000.0 };
	const PackedFloat64Array outcomes = MathdotScentTracker::make_count_likelihoods(means);
	REQUIRE(outcomes.size() == 3 * means.size());
	for (int i = 0; i < means.size(); ++i) {
		CHECK(outcomes[i] >= 0.0);
		CHECK(outcomes[means.size() + i] >= 0.0);
		CHECK(outcomes[2 * means.size() + i] >= 0.0);
		CHECK(outcomes[i] + outcomes[means.size() + i] + outcomes[2 * means.size() + i] == doctest::Approx(1.0));
	}
	CHECK(outcomes[0] == 1.0);
	CHECK(outcomes[2 * means.size() + 1] > 0.0);
	CHECK(outcomes[2 * means.size() + 1] / 5e-17 == doctest::Approx(1.0));
	CHECK(outcomes[2 * means.size() + 3] == doctest::Approx(1.0 - 2.0 * Math::exp(-1.0)));
	CHECK(outcomes[outcomes.size() - 1] == 1.0);
	ERR_PRINT_OFF;
	CHECK(MathdotScentTracker::make_count_likelihoods({ -1.0 }).is_empty());
	CHECK(MathdotScentTracker::make_count_likelihoods({ Math::INF }).is_empty());
	ERR_PRINT_ON;
}

} // namespace TestMathdotScentTracker
