/**************************************************************************/
/*  test_mathdot_research_flow.h                                          */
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

#include "../mathdot_deadline_walk.h"
#include "../mathdot_surface_flow.h"

#include "tests/test_macros.h"

namespace TestMathdotResearchFlow {

TEST_CASE("[Mathdot][DeadlineWalk] Exact conditioning and transactional validation") {
	Ref<MathdotDeadlineWalk> walk;
	walk.instantiate();
	REQUIRE(walk->configure({ 0, 2, 3 }, { 0, 1, 1 }, { 0.5, 0.5, 1.0 }, { 1 }, 2));
	CHECK(Math::exp(walk->get_log_arrival_probability(0, 0)) == doctest::Approx(0.75));
	PackedFloat64Array p = walk->get_transition_probabilities(0, 0);
	REQUIRE(p.size() == 2);
	CHECK(p[0] == doctest::Approx(1.0 / 3.0));
	CHECK(p[1] == doctest::Approx(2.0 / 3.0));
	CHECK(walk->can_arrive(0, 0));
	CHECK_FALSE(walk->can_arrive(2, 0));
	CHECK(walk->get_transition_probabilities(2, 1).is_empty());
	CHECK(walk->sample_next(0, 0, 0.0) == 0);
	CHECK(walk->sample_next(0, 0, 0.9) == 1);
	CHECK(walk->sample_next(0, 0, 1.0) == -1);
	ERR_PRINT_OFF;
	CHECK_FALSE(walk->configure({ 0, 2, 3 }, { 0, 1, 1 }, { 0.6, 0.6, 1.0 }, { 1 }, 2));
	CHECK_FALSE(walk->configure({ 0, 2, 3 }, { 0, 1, 2 }, { 0.5, 0.5, 1.0 }, { 1 }, 2));
	ERR_PRINT_ON;
	CHECK(walk->get_transition_probabilities(0, 0) == p);
	REQUIRE(walk->configure({ 0, 1 }, { 0 }, { 1e-200 }, { 0 }, 400));
	CHECK(walk->can_arrive(0, 0));
	CHECK(walk->sample_next(0, 0, 0.9) == 0);
	CHECK(walk->get_log_arrival_probability(0, 0) == doctest::Approx(400.0 * Math::log(1e-200)));
}

TEST_CASE("[Mathdot][SurfaceFlow] Curved closed flow evolves conservatively and rejects invalid edits") {
	Ref<MathdotSurfaceFlow> flow;
	flow.instantiate();
	const PackedVector3Array v{ Vector3(1, 1, 1.6), Vector3(-1, -1, 1), Vector3(-1, 1, -1), Vector3(1, -1, -1) };
	const PackedInt32Array f{ 0, 2, 1, 0, 1, 3, 0, 3, 2, 1, 2, 3 };
	REQUIRE(flow->setup(v, f, { 1.0, 2.0, -1.0, -2.0 }));
	const PackedFloat64Array initial = flow->get_spin();
	const double energy = flow->get_energy();
	REQUIRE(energy > 0.0);
	CHECK(flow->get_minimum_altitude() > 0.0);
	for (int i = 0; i < 1000; ++i) {
		REQUIRE(flow->step(0.01, 0.005));
		CHECK(Math::abs(flow->get_energy() / energy - 1.0) < 1e-3);
	}
	const PackedFloat64Array evolved = flow->get_spin();
	CHECK_FALSE(evolved == initial);
	CHECK_FALSE(flow->step(1e8, 0.0));
	CHECK(flow->get_spin() == evolved);
	ERR_PRINT_OFF;
	CHECK_FALSE(flow->setup(v, { 0, 2, 1, 0, 1, 3, 0, 3, 2, 1, 2, 2 }, { 1.0, 2.0, -1.0, -2.0 }));
	CHECK_FALSE(flow->set_spin({ 1.0 }));
	ERR_PRINT_ON;
	CHECK(flow->get_spin() == evolved);
	const PackedVector3Array velocity = flow->get_face_velocities();
	REQUIRE(velocity.size() == 4);
	for (int t = 0; t < 4; ++t) {
		Vector3 normal = (v[f[3 * t + 1]] - v[f[3 * t]]).cross(v[f[3 * t + 2]] - v[f[3 * t]]).normalized();
		CHECK(Math::abs(normal.dot(velocity[t])) < 1e-6);
	}
	REQUIRE(flow->set_spin({ 1.0, 1.0, 1.0, 1.0 }));
	CHECK(Math::abs(flow->get_energy()) < 1e-12);
	CHECK(Math::abs(flow->get_enstrophy()) < 1e-12);
}

} // namespace TestMathdotResearchFlow
