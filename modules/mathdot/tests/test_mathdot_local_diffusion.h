/**************************************************************************/
/*  test_mathdot_local_diffusion.h                                      */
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

#include "../mathdot_local_diffusion.h"
#include "tests/test_macros.h"

namespace TestMathdotLocalDiffusion {

static void chain(int n, PackedInt32Array &rows, PackedInt32Array &neighbors, PackedFloat64Array &weights, PackedFloat64Array &mass) {
	rows.push_back(0);
	for (int i = 0; i < n; ++i) {
		mass.push_back(1.0);
		if (i > 0) {
			neighbors.push_back(i - 1);
			weights.push_back(1.0);
		}
		if (i + 1 < n) {
			neighbors.push_back(i + 1);
			weights.push_back(1.0);
		}
		rows.push_back(neighbors.size());
	}
}

TEST_CASE("[Mathdot][LocalDiffusion] Guarded local correction and matched global oracle") {
	Ref<MathdotLocalDiffusion> s;
	s.instantiate();
	PackedInt32Array rows, neighbors;
	PackedFloat64Array w, mass, b;
	chain(64, rows, neighbors, w, mass);
	REQUIRE(s->configure(rows, neighbors, w, mass, 0.15));
	b.resize(64);
	b.fill(0.0);
	b.set(32, 1.0);
	Dictionary got = s->solve(b);
	Dictionary ref = s->solve(b, 1e-11, true);
	REQUIRE(bool(got["ok"]));
	REQUIRE(bool(ref["ok"]));
	CHECK(bool(got["used_local"]));
	CHECK(String(ref["route"]) == "pcg");
	CHECK(double(got["error_bound"]) <= 1e-4);
	CHECK(double(got["error_bound"]) >= double(got["residual"]));
	CHECK(int64_t(got["local_edge_work"]) <= 4 * neighbors.size());
	PackedFloat64Array x = got["solution"], y = ref["solution"];
	REQUIRE(x.size() == 64);
	REQUIRE(y.size() == 64);
	for (int i = 0; i < 64; ++i) {
		CHECK(Math::abs(x[i] - y[i]) <= double(got["error_bound"]) + double(ref["error_bound"]) + 1e-10);
	}
	b.fill(1.0);
	got = s->solve(b);
	REQUIRE(bool(got["ok"]));
	CHECK_FALSE(bool(got["used_local"]));
	CHECK(String(got["fallback_reason"]) == "support");
	x = got["solution"];
	for (double v : x) {
		CHECK(Math::abs(v - 1.0) <= double(got["error_bound"]) + 1e-10);
	}
	b.fill(0.0);
	got = s->solve(b);
	REQUIRE(bool(got["ok"]));
	CHECK(String(got["route"]) == "zero");
	CHECK(double(got["error_bound"]) == 0.0);
}

TEST_CASE("[Mathdot][LocalDiffusion] Invalid graphs and RHS fail closed") {
	Ref<MathdotLocalDiffusion> s;
	s.instantiate();
	REQUIRE(s->configure({ 0, 1, 2 }, { 1, 0 }, { 0.4, 0.4 }, { 1.0, 1.0 }, 0.5));
	CHECK_FALSE(s->configure({ 0, 1, 2 }, { 1, 0 }, { 0.4, 0.41 }, { 1.0, 1.0 }, 0.5));
	CHECK_FALSE(s->is_configured());
	CHECK_FALSE(bool(s->solve({ 1.0, 0.0 })["ok"]));
	CHECK_FALSE(s->configure({ 0, 2, 4 }, { 1, 1, 0, 0 }, { 1.0, 1.0, 1.0, 1.0 }, { 1.0, 1.0 }, 1.0));
	CHECK_FALSE(s->configure({ 0, 1, 2 }, { 1, 0 }, { -1.0, -1.0 }, { 1.0, 1.0 }, 1.0));
	CHECK_FALSE(s->configure({ 0, 1, 2 }, { 1, 0 }, { 1.0, 1.0 }, { 0.0, 1.0 }, 1.0));
	CHECK_FALSE(s->configure({ 0, 1, 2 }, { 2, 0 }, { 1.0, 1.0 }, { 1.0, 1.0 }, 1.0));
	REQUIRE(s->configure({ 0, 1, 2 }, { 1, 0 }, { 0.0, 0.0 }, { 1.0, 1.0 }, 0.5));
	CHECK_FALSE(bool(s->solve({ 1.0, Math::NaN })["ok"]));
	CHECK_FALSE(bool(s->solve({ 1.0, 0.0 }, 1e-70)["ok"]));
	Dictionary got = s->solve({ 1.0, -1.0 });
	REQUIRE(bool(got["ok"]));
	PackedFloat64Array x = got["solution"];
	CHECK(Math::abs(x[0] - 1.0) <= double(got["error_bound"]));
	CHECK(Math::abs(x[1] + 1.0) <= double(got["error_bound"]));
}

} // namespace TestMathdotLocalDiffusion
