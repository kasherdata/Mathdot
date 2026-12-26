/**************************************************************************/
/*  test_fork_regex.cpp                                                   */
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

TEST_FORCE_LINK(test_fork_regex)

#include "core/string/regex.h"
#include "tests/test_tools.h"

namespace TestForkRegEx {

TEST_CASE("[RegEx][Fork] A pattern that takes too long doesn't fail silently") {
	// The number of ways to split up the letters doubles with each of them, and none leads to a c.
	RegEx slow("(a+)+c|z");
	REQUIRE(slow.is_valid());
	const String text = String("a").repeat(30) + "z";
	ErrorDetector detector;
	ERR_PRINT_OFF;
	CHECK(slow.search(text).is_null());
	CHECK(detector.has_error);
	detector.clear();
	CHECK(slow.search_all(text).is_empty());
	CHECK(detector.has_error);
	CHECK(slow.sub(text, "x", true) == text);
	ERR_PRINT_ON;
	CHECK(slow.sub("aaz", "x") == "aax");
}

TEST_CASE("[RegEx][Fork] Ordinary searches print no errors") {
	ErrorDetector detector;
	RegEx empty("x*");
	CHECK(empty.search_all("axb").size() == 3 + (empty.search("axb", 3).is_valid() ? 1 : 0));
	CHECK(empty.search_all("").size() == 1);
	RegEx word("dog");
	CHECK(word.search("cat").is_null());
	CHECK(word.search("cat", 3).is_null());
	CHECK(word.search_all("cat").is_empty());
	CHECK(word.sub("cat", "x") == "cat");
	CHECK_FALSE(detector.has_error);
}

} // namespace TestForkRegEx
