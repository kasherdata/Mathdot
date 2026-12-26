/**************************************************************************/
/*  test_fork_string_similarity.cpp                                       */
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

#include "tests/test_macros.h"

TEST_FORCE_LINK(test_fork_string_similarity)

#include "core/math/random_pcg.h"
#include "core/string/ustring.h"

namespace TestForkStringSimilarity {

TEST_CASE("[String][Fork] Similarity stays between 0 and 1, and has no direction") {
	CHECK(String("aaaa").similarity("aa") == doctest::Approx(0.5));
	CHECK(String("aa").similarity("aaaa") == doctest::Approx(0.5));
	CHECK(String("banana").similarity("ana") == doctest::Approx(4.0 / 7.0));
	CHECK(String("night").similarity("nacht") == doctest::Approx(0.25));
	CHECK(String("same").similarity("same") == 1.0f);
	CHECK(String("abc").similarity("xyz") == 0.0f);
	RandomPCG random(2);
	int wrong = 0;
	for (int i = 0; i < 20000; i++) {
		String texts[2];
		for (String &text : texts) {
			const int length = random.rand(8);
			for (int j = 0; j < length; j++) {
				text += "abc"[random.rand(3)];
			}
		}
		const float score = texts[0].similarity(texts[1]);
		wrong += score != texts[1].similarity(texts[0]) || score < 0.0f || score > 1.0f;
	}
	CHECK(wrong == 0);
}

} // namespace TestForkStringSimilarity
