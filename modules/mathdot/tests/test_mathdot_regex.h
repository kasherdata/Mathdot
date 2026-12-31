/**************************************************************************/
/*  test_mathdot_regex.h                                                   */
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

#include "../mathdot_regex.h"

#include "core/math/random_pcg.h"
#include "core/os/os.h"
#include "core/string/regex.h"
#include "tests/test_macros.h"

namespace TestMathdotRegex {

TEST_CASE("[Mathdot][Regex] Nested repeated patterns find genuine matches") {
	Ref<MathdotRegex> regex;
	regex.instantiate();
	CHECK(regex->search("x") == MathdotRegex::MATCH_INVALID);
	REQUIRE(regex->compile("(a+)+c|z") == OK);
	for (int length : { 20, 22, 40, 1000, 10000, 100000, 1000000 }) {
		const String prefix = String("a").repeat(length);
		const uint64_t begin = OS::get_singleton()->get_ticks_usec();
		CHECK(regex->search(prefix + "z") == MathdotRegex::MATCH_FOUND);
		CHECK(regex->search(prefix + "x") == MathdotRegex::MATCH_NONE);
		MESSAGE("Regex positive + negative, ", length, " characters: ", OS::get_singleton()->get_ticks_usec() - begin, " us");
	}
	REQUIRE(regex->compile("^(\\w+,?)+;|!") == OK);
	CHECK(regex->search(String("a").repeat(100000) + "!") == MathdotRegex::MATCH_FOUND);
	CHECK(regex->search(String("a").repeat(100000) + ":") == MathdotRegex::MATCH_NONE);
	REQUIRE(regex->compile("((a?)*)*b") == OK);
	CHECK(regex->search(String("a").repeat(100000)) == MathdotRegex::MATCH_NONE);
	CHECK(regex->search("b", true) == MathdotRegex::MATCH_FOUND);
}

TEST_CASE("[Mathdot][Regex] Supported syntax and explicit invalid status") {
	Ref<MathdotRegex> regex;
	regex.instantiate();
	struct Example {
		const char *pattern;
		const char *subject;
		bool search;
		bool full;
	};
	const Example examples[] = {
		{ "", "", true, true },
		{ "", "a", true, false },
		{ "a", "ba", true, false },
		{ "a|", "", true, true },
		{ "^(?:cat|dog)+$", "catdog", true, true },
		{ "^(?:cat|dog)+$", "catdog\n", true, false },
		{ "\\Acat\\z", "cat\n", false, false },
		{ "\\bcat\\b", "cat nap", true, false },
		{ "\\bcat\\b", "bobcat", false, false },
		{ "\\Bcat", "bobcat", true, false },
		{ "[a-c\\d]+", "abc123", true, true },
		{ "[^a-c]+", "xyz", true, true },
		{ "[\\D]+", "漢字", true, true },
		{ "[\\D\\d]+", "a1", true, true },
		{ "[^\\D]", "5", true, true },
		{ "[a-]+", "a--", true, true },
		{ "[]]+", "]]", true, true },
		{ "\\x41\\x{03a9}", "AΩ", true, true },
		{ "a.b", "a\nb", false, false },
		{ "\\w+", "Ω", false, false },
		{ "\\s+", "\t\n\v ", true, true },
		{ "a\\+b", "a+b", true, true },
		{ "(a?)*", "", true, true },
	};
	for (const Example &example : examples) {
		const String pattern = String::utf8(example.pattern);
		const String subject = String::utf8(example.subject);
		CAPTURE(pattern);
		CAPTURE(subject);
		REQUIRE(regex->compile(pattern) == OK);
		CHECK(regex->get_state_count() > 0);
		CHECK((regex->search(subject) == MathdotRegex::MATCH_FOUND) == example.search);
		CHECK((regex->search(subject, true) == MathdotRegex::MATCH_FOUND) == example.full);
	}
	for (const char *invalid : { "(", ")", "[", "[z-a]", "[a-\\d]", "[[:alpha:]]", "a{2}", "a++", "a??", "(a)\\1", "(?=a)", "(?i)a", "\\q", "\\p{L}", "\\xGG", "\\x{110000}", "^*", "\\" }) {
		CAPTURE(invalid);
		REQUIRE(regex->compile("a") == OK);
		CHECK(regex->compile(invalid) != OK);
		CHECK_FALSE(regex->is_valid());
		CHECK_FALSE(regex->get_error_message().is_empty());
		CHECK(regex->get_state_count() == 0);
		CHECK(regex->search("a") == MathdotRegex::MATCH_INVALID);
	}
	CHECK(regex->compile(String("a").repeat(2049)) != OK);
	CHECK(regex->compile(String("(").repeat(129) + "a" + String(")").repeat(129)) != OK);
	regex->clear();
	CHECK(regex->search("") == MathdotRegex::MATCH_INVALID);
}

static String random_pattern(RandomPCG &r_random, int p_depth) {
	const char *atoms[] = { "a", "b", "c", ".", "[a-c]", "[^b]", "\\w", "\\d", "\\s", "\\D", "Ω", "\\x61", "" };
	if (p_depth == 0 || r_random.rand(4) == 0) {
		return String::utf8(atoms[r_random.rand(13)]);
	}
	switch (r_random.rand(4)) {
		case 0: return random_pattern(r_random, p_depth - 1) + random_pattern(r_random, p_depth - 1);
		case 1: return "(?:" + random_pattern(r_random, p_depth - 1) + "|" + random_pattern(r_random, p_depth - 1) + ")";
		case 2: return "(?:" + random_pattern(r_random, p_depth - 1) + ")" + String::chr(U"*+?"[r_random.rand(3)]);
		default: return "(?:" + random_pattern(r_random, p_depth - 1) + ")";
	}
}

TEST_CASE("[Mathdot][Regex] Random supported languages agree with RegEx for existence and full match") {
	RandomPCG random(96);
	Ref<MathdotRegex> regex;
	regex.instantiate();
	const char32_t alphabet[] = { U'a', U'b', U'c', U'1', U'_', U'Ω', U'\n', U' ' };
	for (int i = 0; i < 600; ++i) {
		String pattern = random_pattern(random, 3);
		if (i % 4 == 0) {
			pattern = "^(?:" + pattern + ")$";
		} else if (i % 4 == 1) {
			pattern = "(?:" + pattern + ")\\b";
		}
		CAPTURE(pattern);
		REQUIRE(regex->compile(pattern) == OK);
		Ref<RegEx> pcre = RegEx::create_from_string(pattern, false);
		Ref<RegEx> pcre_full = RegEx::create_from_string("\\A(?:" + pattern + ")\\z", false);
		REQUIRE(pcre->is_valid());
		REQUIRE(pcre_full->is_valid());
		for (int j = 0; j < 50; ++j) {
			String subject;
			const int length = random.rand(12);
			for (int k = 0; k < length; ++k) {
				subject += String::chr(alphabet[random.rand(8)]);
			}
			CAPTURE(subject);
			CHECK((regex->search(subject) == MathdotRegex::MATCH_FOUND) == pcre->search(subject).is_valid());
			CHECK((regex->search(subject, true) == MathdotRegex::MATCH_FOUND) == pcre_full->search(subject).is_valid());
		}
	}
}

} // namespace TestMathdotRegex
