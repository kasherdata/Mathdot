/**************************************************************************/
/*  test_mathdot_groom.h                                                 */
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
#include "../mathdot_groom.h"
#include "core/templates/hash_map.h"
#include "tests/test_macros.h"

namespace TestMathdotGroom {
TEST_CASE("[Mathdot][Groom] Closed sphere direction field has tangent unit directions and total index two") {
	PackedVector3Array v;
	PackedInt32Array f;
	const float t = 1.61803398875;
	for (Vector3 p : { Vector3(-1,t,0),Vector3(1,t,0),Vector3(-1,-t,0),Vector3(1,-t,0),Vector3(0,-1,t),Vector3(0,1,t),Vector3(0,-1,-t),Vector3(0,1,-t),Vector3(t,0,-1),Vector3(t,0,1),Vector3(-t,0,-1),Vector3(-t,0,1) }) {
		v.push_back(p.normalized());
	}
	const int faces[] = {0,11,5,0,5,1,0,1,7,0,7,10,0,10,11,1,5,9,5,11,4,11,10,2,10,7,6,7,1,8,3,9,4,3,4,2,3,2,6,3,6,8,3,8,9,4,9,5,2,4,11,6,2,10,8,6,7,9,8,1};
	for (int i : faces) { f.push_back(i); }
	for (int step = 0; step < 3; step++) {
		HashMap<uint64_t,int> mids;
		auto mid = [&](int a,int b) {
			uint64_t k = (uint64_t(MIN(a,b)) << 32) | uint32_t(MAX(a,b));
			if (!mids.has(k)) { mids.insert(k,v.size()); v.push_back((v[a]+v[b]).normalized()); }
			return mids[k];
		};
		PackedInt32Array next;
		for(int i=0;i<f.size();i+=3){
			int a=f[i],b=f[i+1],c=f[i+2],ab=mid(a,b),bc=mid(b,c),ca=mid(c,a);
			for(int k : {a,ab,ca,b,bc,ab,c,ca,bc,ab,bc,ca}) { next.push_back(k); }
		}
		f=next;
	}
	PackedInt32Array strokes;
	PackedVector3Array d;
	for(int i : {0,4,7,13,28,95}) {
		strokes.push_back(i);
		d.push_back(Vector3(1,0.23,0.31));
	}
	Dictionary got=MathdotGroom::solve(v,f,strokes,d);
	INFO(got);
	REQUIRE(bool(got["ok"]));
	CHECK(int(got["euler_characteristic"])==2);
	CHECK(int(got["ambiguous_faces"])==0);
	CHECK(int(got["index_sum"])==2);
	CHECK(int(got["zero_vertices"])==0);
	PackedVector3Array directions=got["directions"];
	REQUIRE(directions.size()==v.size());
	for(int i=0;i<v.size();i++){
		CHECK(Math::is_equal_approx(directions[i].length(),real_t(1)));
		CHECK(Math::abs(directions[i].dot(v[i]))<0.02);
	}
	f.resize(f.size()-3);
	CHECK_FALSE(bool(MathdotGroom::solve(v,f,strokes,d)["ok"]));
}
} // namespace TestMathdotGroom
