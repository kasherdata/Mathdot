/**************************************************************************/
/*  test_mathdot_triangle_barycentric.h                                   */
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
#include "../mathdot_triangle_barycentric.h"
#include "../mathdot_triangle_barycentric_math.h"
#include "mathdot_barycentric_fixtures_0.h"
#include "mathdot_barycentric_fixtures_1.h"
#include "mathdot_barycentric_fixtures_2.h"
#include "mathdot_barycentric_fixtures_3.h"
#include "tests/test_macros.h"

namespace TestMathdotTriangleBarycentric {
using namespace mathdot_barycentric;
static void check_bounds(const BaryResult &r,const std::array<double,3> &lo,const std::array<double,3> &hi) {
	for(int k=0;k<3;++k){
		CHECK(r.bounds[k].lo<=lo[k]);
		CHECK(r.bounds[k].hi>=hi[k]);
		CHECK(r.midpoint[k]>=r.bounds[k].lo);
		CHECK(r.midpoint[k]<=r.bounds[k].hi);
	}
}
TEST_CASE("[Mathdot][TriangleBarycentric] Fast rounding steps equal the plain ones") {
	const double inf=std::numeric_limits<double>::infinity();
	const auto same=[](double a,double b){uint64_t x=0,y=0;std::memcpy(&x,&a,8);std::memcpy(&y,&b,8);return x==y||(a!=a&&b!=b);};
	uint64_t state=20261229;
	const auto next=[&](){state^=state<<13;state^=state>>7;state^=state<<17;return state;};
	const auto number=[&](uint64_t bits){double a=0;std::memcpy(&a,&bits,8);return a;};
	int wrong=0;
	for(int i=0;i<300000;++i){
		// Random bits reach every size, the smallest numbers, infinities and NaN.
		const uint64_t edge[]={0,1,0x000fffffffffffff,0x0010000000000000,0x7fefffffffffffff,0x7ff0000000000000,0x7ff8000000000000};
		const double a=number(i<14?edge[i/2]|(uint64_t(i%2)<<63):next());
		wrong+=!same(up(a),std::nextafter(a,inf))||!same(down(a),std::nextafter(a,-inf));
	}
	CHECK(wrong==0);
	for(int i=0;i<100000;++i){
		// Ordinary sizes with every combination of signs, and some products that overflow.
		const int size=i%10==0?700:20;
		double v[4];
		for(double &x:v)x=std::ldexp(double(int64_t(next()))*0x1p-63,int(next()%(2*size))-size);
		if(i%7==0)v[next()%4]=0.0;
		const Interval a={min2(v[0],v[1]),max2(v[0],v[1])},b={min2(v[2],v[3]),max2(v[2],v[3])};
		Ops fast,plain;
		const Interval r=fast.mul(a,b);
		Interval e;
		if(!zero(a)&&!zero(b)){
			const double t[4]={a.lo*b.lo,a.lo*b.hi,a.hi*b.lo,a.hi*b.hi};
			e=plain.hull(min2(min2(t[0],t[1]),min2(t[2],t[3])),max2(max2(t[0],t[1]),max2(t[2],t[3])));
		}
		wrong+=fast.valid!=plain.valid||r.lo!=e.lo||r.hi!=e.hi;
	}
	CHECK(wrong==0);
}
TEST_CASE("[Mathdot][TriangleBarycentric] Skinny source witnesses and scale"){
	REQUIRE(mathdot_cubic_arc_length::arc_supported_arithmetic());
	const std::array<double,3> expected={0.25,0.5,0.25};
	for(double L:{1.0,10000.0,1000000000.0}){
		const Points p={0,0,0,L,0,0,L,1,0,0.75*L,0.25,0};
		const BaryResult r=query(p,true,1e-6);
		REQUIRE(r.status==BaryStatus::OK);
		check_bounds(r,expected,expected);
		for(double radius:r.radius)CHECK(radius<=1e-6);
	}
	for(int k:{-700,-300,0,300,700}){
		const double s=std::ldexp(1.0,k);
		const Points p={0,0,0,s,0,0,s,s,0,0.75*s,0.25*s,0};
		const BaryResult r=query(p,true,1e-6);
		REQUIRE(r.status==BaryStatus::OK);
		check_bounds(r,expected,expected);
	}
	// Normal rescaling should keep a very high aspect but axis-aligned
	// represented triangle from squaring a subnormal determinant.
	const double L=std::ldexp(1.0,700);
	const Points needle={0,0,0,L,0,0,L,1,0,0.75*L,0.25,0};
	const BaryResult r=query(needle,true,1e-6);
	if(r.status==BaryStatus::OK||r.status==BaryStatus::REFUSED_TOLERANCE)check_bounds(r,expected,expected);
}
TEST_CASE("[Mathdot][TriangleBarycentric] Orthogonal plane projection and honest refusal"){
	REQUIRE(mathdot_cubic_arc_length::arc_supported_arithmetic());
	const Points offplane={0,0,0,2,0,0,1,2,1,1,1,3};
	const BaryResult r=query(offplane,true,1e-6);
	REQUIRE(r.status==BaryStatus::OK);
	const std::array<double,3> exact={0.0,0.0,1.0};
	check_bounds(r,exact,exact);
	const Points outside={0,0,0,1,0,0,0,1,0,2,3,0};
	const BaryResult b=query(outside,true,1e-6);
	REQUIRE(b.status==BaryStatus::OK);
	const std::array<double,3> outside_exact={-4.0,2.0,3.0};
	check_bounds(b,outside_exact,outside_exact);
	const Points flat={0,0,0,1,1,1,2,2,2,1,2,3};
	CHECK(query(flat,true,1e-6).status==BaryStatus::DEGENERATE_OR_UNCERTAIN);
	const Points huge={0,0,0,1,0,0,1,3*std::ldexp(1.0,-70),0,0.1,0.1,0.5};
	CHECK(query(huge,true,1e-6).status!=BaryStatus::OK);
	CHECK(query(offplane,false,1e-6).status==BaryStatus::INVALID_INPUT);
	Points bad=offplane;bad[0]=std::numeric_limits<double>::infinity();
	CHECK(query(bad,true,1e-6).status==BaryStatus::INVALID_INPUT);
	Points collapsed={0,0,0,1,0,0,0,1,0,0.25,0.25,0};
	for(double &x:collapsed)x+=std::ldexp(1.0,54);
	CHECK(query(collapsed,true,1e-6).status==BaryStatus::DEGENERATE_OR_UNCERTAIN);
	const int initial=std::fegetround();
	if(initial==FE_TONEAREST&&std::fesetround(FE_DOWNWARD)==0){
		const BaryResult bad_round=query(offplane,true,1e-6);
		const int after=std::fegetround();
		const int restored=std::fesetround(initial);
		CHECK(restored==0);CHECK(after==FE_DOWNWARD);
		CHECK(bad_round.status==BaryStatus::UNSUPPORTED_ARITHMETIC);
	}
}
TEST_CASE("[Mathdot][TriangleBarycentric] Independent exact rational fixtures"){
	REQUIRE(mathdot_cubic_arc_length::arc_supported_arithmetic());
	int accepted=0,checked=0;
	auto test=[&](const Fixture &f){
		const BaryResult r=query(f.p,true,1e-6);
		if(r.status==BaryStatus::OK||r.status==BaryStatus::REFUSED_TOLERANCE){
			REQUIRE(f.valid);
			++checked;check_bounds(r,f.lo,f.hi);
			if(r.status==BaryStatus::OK){++accepted;for(double v:r.radius)CHECK(v<=1e-6);}
		}else{CHECK((r.status==BaryStatus::DEGENERATE_OR_UNCERTAIN||r.status==BaryStatus::UNSUPPORTED_ARITHMETIC));}
	};
	for(const Fixture &f:fixtures_0)test(f);
	for(const Fixture &f:fixtures_1)test(f);
	for(const Fixture &f:fixtures_2)test(f);
	for(const Fixture &f:fixtures_3)test(f);
	// Native interval-only route may refuse more than the offline fallback.
	// Prevent vacuity; exact native acceptance counts require execution.
	CHECK(checked>=72);
	CHECK(accepted>=64);
}
TEST_CASE("[Mathdot][TriangleBarycentric] Script-facing packed binary64 contract"){
	Ref<MathdotTriangleBarycentric> x;
	x.instantiate();
	const PackedFloat64Array p={0,0,0,1000000000,0,0,1000000000,1,0,750000000,0.25,0};
	const Dictionary good=x->query(p,true,1e-6);
	REQUIRE(bool(good["ok"]));
	CHECK(String(good["status"])=="OK");
	const PackedFloat64Array lo=good["lower"],hi=good["upper"];
	REQUIRE(lo.size()==3);REQUIRE(hi.size()==3);
	CHECK(lo[0]<=0.25);CHECK(hi[0]>=0.25);
	CHECK(lo[1]<=0.5);CHECK(hi[1]>=0.5);
	CHECK_FALSE(bool(x->query(p,false,1e-6)["ok"]));
}
}
