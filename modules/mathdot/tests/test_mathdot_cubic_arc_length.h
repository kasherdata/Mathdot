/**************************************************************************/
/*  test_mathdot_cubic_arc_length.h                                       */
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

#include "../mathdot_cubic_arc_length.h"
#include "../mathdot_cubic_arc_length_math.h"
#include "mathdot_cubic_arc_length_fixtures.h"
#include "tests/test_macros.h"

#if defined(__SSE2_MATH__) || defined(_M_X64) || (defined(_M_IX86_FP) && _M_IX86_FP >= 2)
#include <xmmintrin.h>
#define MATHDOT_ARC_TEST_MXCSR
#endif

namespace TestMathdotCubicArcLength {
using namespace mathdot_cubic_arc_length;
static constexpr Points loop = {0,0,0,1,1,0,-1,1,0,0,0,0};
static constexpr Points reversal = {0,0,0,1,0,0,-1,0,0,0,0,0};
static constexpr Points diagonal = {0,0,0,1,2,3,2,4,6,3,6,9};
static constexpr Points line = {0,0,0,0.3,0,0,0.7,0,0,1,0,0};
static void verify(const ArcResult &r, double ref, double slack) {
	REQUIRE(r.status == ArcStatus::OK);
	CHECK(r.length.lo <= ref + slack);
	CHECK(r.length.hi >= ref - slack);
	CHECK(r.midpoint >= r.length.lo);
	CHECK(r.midpoint <= r.length.hi);
}
TEST_CASE("[Mathdot][CubicArcLength] Analytic and coincident endpoints") {
	REQUIRE(arc_supported_arithmetic());
	ArcResult a = query(loop,true,1e-5,0.0,20,20001);
	verify(a,2.036693895484153,1e-12);
	CHECK(a.radius <= 1e-5);
	a = query(reversal,true,1e-6,0.0,20,20001);
	verify(a,2.0/std::sqrt(3.0),1e-12);
	CHECK(a.valid_projections == 0);
	a = query(diagonal,true,1e-9,0.0,20,20001);
	verify(a,std::sqrt(126.0),1e-13);
	CHECK(a.line);
	CHECK(a.nodes == 1);
	a = query(line,true,1e-9,0.0,20,20001);
	verify(a,1.0,1e-14);
	CHECK(a.line);
	const Points point = {1e300,1,0,1e300,1,0,1e300,1,0,1e300,1,0};
	a = query(point,true,0.0,0.0,20,20001);
	CHECK(a.status == ArcStatus::OK);
	CHECK(a.point);
	CHECK(a.radius == 0.0);
}
TEST_CASE("[Mathdot][CubicArcLength] Fresh reference and bounded work") {
	REQUIRE(arc_supported_arithmetic());
	int64_t ordinary_nodes = 0, projected_nodes = 0;
	for (const Fixture &f : fixtures) {
		const ArcResult a = query(f.p,true,f.tolerance,0.0,20,20001,false);
		const ArcResult b = query(f.p,true,f.tolerance,0.0,20,20001,true);
		const ArcResult c = query(f.p,true,0.2*f.tolerance,1e-6,20,20001,true);
		verify(a,f.reference,1e-8);
		verify(b,f.reference,1e-8);
		verify(c,f.reference,1e-8);
		CHECK(a.radius <= f.tolerance);
		CHECK(b.radius <= f.tolerance);
		CHECK(c.radius <= 0.2*f.tolerance+1e-6*c.length.lo);
		CHECK(a.nodes <= 20001);
		CHECK(b.nodes <= 20001);
		ordinary_nodes += a.nodes;
		projected_nodes += b.nodes;
	}
	// Proxy only; don't imply CPU speed or compare with native cache.
	CHECK(projected_nodes < ordinary_nodes);
}
TEST_CASE("[Mathdot][CubicArcLength] Extreme scale and explicit refusal") {
	REQUIRE(arc_supported_arithmetic());
	for (int k : {-1000,-700,-300,-100,0,100,300,700,1000}) {
		Points p = loop;
		for (double &x : p) x = std::ldexp(x,k);
		const ArcResult r = query(p,true,0.0,1e-5,20,20001);
		REQUIRE(r.status == ArcStatus::OK);
		CHECK(std::ldexp(r.length.lo,-k) <= 2.036693895484153+1e-12);
		CHECK(std::ldexp(r.length.hi,-k) >= 2.036693895484153-1e-12);
	}
	CHECK(query(loop,false,1e-6,0.0,20,20001).status == ArcStatus::INVALID_INPUT);
	CHECK(query(loop,true,1e-12,0.0,0,20001).status == ArcStatus::REFUSED_TOLERANCE);
	const ArcResult cap = query(loop,true,0.0,0.0,20,2001);
	CHECK(cap.status != ArcStatus::OK);
	CHECK(cap.nodes <= 2001);
	const double tiny = std::numeric_limits<double>::denorm_min();
	Points subnormal = {0,0,0,0,0,0,tiny,0,0,tiny,0,0};
	const ArcResult t = query(subnormal,true,1e-7,0.0,20,20001);
	if (t.status == ArcStatus::OK) { CHECK(t.length.lo <= tiny); CHECK(t.length.hi >= tiny); }
	CHECK(query(subnormal,true,0.0,1e-7,20,20001).status != ArcStatus::OK);
	Points overflow = loop;
	for (double &x : overflow) x *= 1e308;
	CHECK(query(overflow,true,1e-7,1e-6,20,20001).status != ArcStatus::OK);
	Points bad = loop;
	bad[0] = std::numeric_limits<double>::infinity();
	CHECK(query(bad,true,1e-7,1e-6,20,20001).status == ArcStatus::INVALID_INPUT);
	Points collapsed = loop;
	for (double &x : collapsed) x += std::ldexp(1.0,54);
	CHECK(query(collapsed,false,1e-7,1e-6,20,20001).status == ArcStatus::INVALID_INPUT);
	// Incorrect attestation cannot recover prior lost precision.
	CHECK(query(collapsed,true,1e-7,1e-6,20,20001).point);
}
TEST_CASE("[Mathdot][CubicArcLength] Refuses unsupported rounding mode without changing it") {
	const int initial = std::fegetround();
	if (initial == FE_TONEAREST && std::fesetround(FE_DOWNWARD) == 0) {
		const ArcResult bad = query(loop,true,1e-5,0.0,20,20001);
		const int after = std::fegetround();
		const int restored = std::fesetround(initial);
		CHECK(restored == 0);
		CHECK(after == FE_DOWNWARD);
		CHECK(bad.status == ArcStatus::UNSUPPORTED_ARITHMETIC);
	}
}
#ifdef MATHDOT_ARC_TEST_MXCSR
TEST_CASE("[Mathdot][CubicArcLength] Rejects effective FTZ and MXCSR upward modes") {
	REQUIRE(arc_supported_arithmetic());
	const unsigned int initial = _mm_getcsr();
	constexpr unsigned int daz = 1u << 6;
	constexpr unsigned int ftz = 1u << 15;
	constexpr unsigned int rounding = 3u << 13;
	constexpr unsigned int mode_mask = daz | ftz | rounding;
	// SSE supports FTZ. DAZ itself can be optional on older x86 CPUs, so
	// only clear DAZ here; do not set an unverified reserved MXCSR bit.
	const unsigned int ftz_only = (initial & ~daz) | ftz;
	_mm_setcsr(ftz_only);
	const ArcResult bad_ftz = query(loop, true, 1e-5, 0.0, 20, 20001);
	const unsigned int after_ftz = _mm_getcsr();
	_mm_setcsr(initial);
	CHECK(bad_ftz.status == ArcStatus::UNSUPPORTED_ARITHMETIC);
	CHECK((after_ftz & mode_mask) == (ftz_only & mode_mask));

	// Explicitly change effective SSE rounding, even on platforms where
	// fegetround() may report only another floating-point control register.
	const unsigned int upward = (initial & ~rounding) | (2u << 13);
	_mm_setcsr(upward);
	const ArcResult bad_upward = query(loop, true, 1e-5, 0.0, 20, 20001);
	const unsigned int after_upward = _mm_getcsr();
	_mm_setcsr(initial);
	const unsigned int restored = _mm_getcsr();
	CHECK(bad_upward.status == ArcStatus::UNSUPPORTED_ARITHMETIC);
	CHECK((after_upward & mode_mask) == (upward & mode_mask));
	CHECK(restored == initial);
}
#undef MATHDOT_ARC_TEST_MXCSR
#endif
TEST_CASE("[Mathdot][CubicArcLength] Script-facing contract") {
	Ref<MathdotCubicArcLength> x;
	x.instantiate();
	PackedFloat64Array p;
	for (double v : loop) p.push_back(v);
	const Dictionary good = x->query(p,true,1e-5);
	REQUIRE(bool(good["ok"]));
	CHECK(String(good["status"]) == "OK");
	CHECK(double(good["lower"]) <= 2.036693895484153);
	CHECK(double(good["upper"]) >= 2.036693895484153);
	CHECK_FALSE(bool(x->query(p,false,1e-5)["ok"]));
	CHECK_FALSE(bool(x->query(p,true,1e-5,0.0,20,std::numeric_limits<int64_t>::max())["ok"]));
}
}
