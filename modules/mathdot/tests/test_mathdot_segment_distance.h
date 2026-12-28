/**************************************************************************/
/*  test_mathdot_segment_distance.h                                       */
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
#include "../mathdot_segment_distance.h"
#include "../mathdot_segment_distance_math.h"
#include "mathdot_segment_distance_fixtures_0.h"
#include "mathdot_segment_distance_fixtures_1.h"
#include "mathdot_segment_distance_fixtures_2.h"
#include "mathdot_segment_distance_fixtures_3.h"
#include "tests/test_macros.h"

namespace TestMathdotSegmentDistance {
using namespace mathdot_segment_distance;
static void check_bounds(const SegmentResult &r,double lo,double hi) {
	CHECK(r.distance.lo<=lo);
	CHECK(r.distance.hi>=hi);
	CHECK(r.midpoint>=r.distance.lo);
	CHECK(r.midpoint<=r.distance.hi);
	CHECK(r.certificate_count<=2);
	CHECK(r.candidate_count<=6);
}
TEST_CASE("[Mathdot][SegmentDistance] Crossing and lifted skew source witnesses") {
	REQUIRE(mathdot_cubic_arc_length::arc_supported_arithmetic());
	for(double L:{1.0,10.0,100.0,1000.0,10000.0,100000.0,1000000.0})for(double z:{0.0,1.0}){
		const Points p={0,0,0,L,0,0,0,-1,z,L,1,z};
		const SegmentResult r=query(p,true,1e-7,0.0);
		REQUIRE(r.status==SegmentStatus::OK);
		check_bounds(r,z,z);
		CHECK(r.radius<=1e-7);
	}
	const Points crossing={0,0,0,1000000,0,0,0,-1,0,1000000,1,0};
	const SegmentResult strict=query(crossing,true,0.0,1e-7);
	CHECK(strict.status!=SegmentStatus::OK);
	const Points coincident={0,0,0,1,2,3,1,2,3,4,5,6};
	const SegmentResult exact_zero=query(coincident,true,0.0,0.0);
	REQUIRE(exact_zero.status==SegmentStatus::OK);
	CHECK(exact_zero.route==Route::COINCIDENT_ENDPOINT);
	CHECK(exact_zero.radius==0.0);
}
TEST_CASE("[Mathdot][SegmentDistance] Independent exact binary64 oracle and finite refusal") {
	REQUIRE(mathdot_cubic_arc_length::arc_supported_arithmetic());
	int accepted=0,checked=0;
	auto test=[&](const Fixture &f){
		const SegmentResult r=query(f.p,true,f.abs,f.rel);
		if(r.status==SegmentStatus::OK||r.status==SegmentStatus::REFUSED_TOLERANCE){
			++checked;
			check_bounds(r,f.lo,f.hi); // exact rational oracle's adjacent float bounds
			if(r.status==SegmentStatus::OK){++accepted;CHECK(r.radius<=f.abs+f.rel*r.distance.lo);}
		}else{CHECK(r.status==SegmentStatus::UNSUPPORTED_ARITHMETIC);}
	};
	for(const Fixture &f:fixtures_0)test(f);
	for(const Fixture &f:fixtures_1)test(f);
	for(const Fixture &f:fixtures_2)test(f);
	for(const Fixture &f:fixtures_3)test(f);
	// Acceptance may be more conservative than JS; prevent vacuous success.
	CHECK(checked>=64);
	CHECK(accepted>=64);
}
TEST_CASE("[Mathdot][SegmentDistance] Explicit provenance, cancellation and nonfinite") {
	REQUIRE(mathdot_cubic_arc_length::arc_supported_arithmetic());
	const Points p={0,0,0,1000000,0,0,0,-1,0,1000000,1,0};
	CHECK(query(p,false,1e-6,0.0).status==SegmentStatus::INVALID_INPUT);
	CHECK(query(p,true,-1.0,0.0).status==SegmentStatus::INVALID_INPUT);
	Points bad=p;bad[2]=std::numeric_limits<double>::infinity();
	CHECK(query(bad,true,1e-6,0.0).status==SegmentStatus::INVALID_INPUT);
	const double M=std::numeric_limits<double>::max()/2;
	const Points extreme={0,0,0,M,0,0,0,1,1,M,-1,1};
	const SegmentResult huge=query(extreme,true,1e-6,1e-5);
	// Tight answer is optional; no tolerance-qualified wrong distance.
	if(huge.status==SegmentStatus::OK||huge.status==SegmentStatus::REFUSED_TOLERANCE)check_bounds(huge,1.0,1.0);
	const int initial=std::fegetround();
	if(initial==FE_TONEAREST&&std::fesetround(FE_DOWNWARD)==0){
		const SegmentResult unsupported=query(p,true,1e-6,0.0);
		const int after=std::fegetround();
		const int restored=std::fesetround(initial);
		CHECK(restored==0);CHECK(after==FE_DOWNWARD);
		CHECK(unsupported.status==SegmentStatus::UNSUPPORTED_ARITHMETIC);
	}
}
TEST_CASE("[Mathdot][SegmentDistance] Script-facing scalar query") {
	Ref<MathdotSegmentDistance> x;
	x.instantiate();
	const PackedFloat64Array p={0,0,0,1000000,0,0,0,-1,1,1000000,1,1};
	const Dictionary good=x->query(p,true,1e-7);
	REQUIRE(bool(good["ok"]));
	CHECK(String(good["status"])=="OK");
	CHECK(double(good["lower"])<=1.0);
	CHECK(double(good["upper"])>=1.0);
	CHECK_FALSE(bool(x->query(p,false,1e-7)["ok"]));
}
}
