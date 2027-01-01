/**************************************************************************/
/*  test_fork_string_match.cpp                                            */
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

TEST_FORCE_LINK(test_fork_string_match)

#include "core/math/random_pcg.h"
#include "core/os/os.h"
#include "core/string/ustring.h"

namespace TestForkStringMatch {

// What the pattern means, word for word.
static bool match_slowly(const char32_t *p_pattern, const char32_t *p_text) {
	if (!*p_pattern) {
		return !*p_text;
	}
	if (*p_pattern == '*') {
		return match_slowly(p_pattern + 1, p_text) || (*p_text && match_slowly(p_pattern, p_text + 1));
	}
	return *p_text && (*p_pattern == '?' ? *p_text != '.' : *p_pattern == *p_text) && match_slowly(p_pattern + 1, p_text + 1);
}

static String make_text(RandomPCG &r_random, const char *p_letters, int p_letter_count, int p_max_length) {
	String text;
	const int length = 1 + r_random.rand(p_max_length);
	for (int i = 0; i < length; i++) {
		text += p_letters[r_random.rand(p_letter_count)];
	}
	return text;
}

TEST_CASE("[String][Fork] Patterns match the same texts as before") {
	RandomPCG random(1);
	int wrong = 0;
	int matches = 0;
	for (int i = 0; i < 300000; i++) {
		const String text = make_text(random, "ab.", 3, 10);
		const String pattern = make_text(random, "ab.?**", 6, 7);
		const bool expected = match_slowly(pattern.get_data(), text.get_data());
		wrong += text.match(pattern) != expected;
		wrong += text.to_upper().matchn(pattern) != expected;
		matches += expected;
	}
	CHECK(wrong == 0);
	CHECK(matches > 10000);
	CHECK_FALSE(String("").match("*"));
	CHECK_FALSE(String("a").match(""));
}

TEST_CASE("[String][Fork] Patterns with many stars are fast") {
	const String text = String("a").repeat(120);
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	CHECK_FALSE(text.match("*a*a*a*a*b"));
	CHECK(OS::get_singleton()->get_ticks_usec() - start < 100000);
	// This used to run out of stack.
	const String long_text = String("a").repeat(200000);
	CHECK(long_text.match("*a"));
	CHECK_FALSE(long_text.match("*b"));
}

} // namespace TestForkStringMatch
