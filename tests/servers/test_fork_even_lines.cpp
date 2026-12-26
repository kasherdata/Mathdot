/**************************************************************************/
/*  test_fork_even_lines.cpp                                              */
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

TEST_FORCE_LINK(test_fork_even_lines)

#include "core/math/random_pcg.h"
#include "modules/modules_enabled.gen.h"
#include "servers/text/text_server.h"

#if defined(MODULE_TEXT_SERVER_ADV_ENABLED) || defined(MODULE_TEXT_SERVER_FB_ENABLED)

#include "scene/resources/font.h"
#include "scene/theme/theme_db.h"

namespace TestForkEvenLines {

static const BitField<TextServer::LineBreakFlag> USUAL = TextServer::BREAK_MANDATORY | TextServer::BREAK_WORD_BOUND | TextServer::BREAK_ADAPTIVE | TextServer::BREAK_TRIM_START_EDGE_SPACES | TextServer::BREAK_TRIM_END_EDGE_SPACES;

struct Text {
	RID rid = TS->create_shaped_text();
	String text;

	Text(const String &p_text) :
			text(p_text) {
		TS->shaped_text_add_string(rid, text, ThemeDB::get_singleton()->get_fallback_font()->get_rids(), 16);
	}
	~Text() { TS->free_rid(rid); }

	double get_width(int p_start, int p_end) const {
		const RID line = TS->shaped_text_substr(rid, p_start, p_end - p_start);
		const double width = TS->shaped_text_get_width(line);
		TS->free_rid(line);
		return width;
	}

	double get_penalty(const PackedInt32Array &p_lines, double p_width) const {
		double sum = 0.0;
		for (int i = 0; i < p_lines.size(); i += 2) {
			sum += Math::pow(p_width - get_width(p_lines[i], p_lines[i + 1]), 2.0);
		}
		return sum;
	}
};

TEST_CASE("[SceneTree][Fork][TextServer] Even lines are as many as usual and leave less empty space") {
	RandomPCG random(1);
	int short_ends_usual = 0;
	int short_ends_even = 0;
	for (int test = 0; test < 200; test++) {
		String string;
		const int words = 8 + random.rand(40);
		for (int i = 0; i < words; i++) {
			const int length = 1 + random.rand(9);
			for (int j = 0; j < length; j++) {
				string += char32_t('a' + random.rand(26));
			}
			if (i < words - 1) {
				string += random.rand(25) == 0 ? "\n" : " ";
			}
		}
		const Text text(string);
		const double width = 150.0 + random.rand(200);
		const PackedInt32Array usual = TS->shaped_text_get_line_breaks(text.rid, width, 0, USUAL);
		const PackedInt32Array even = TS->shaped_text_get_line_breaks(text.rid, width, 0, USUAL | TextServer::BREAK_EVEN_LINES);
		REQUIRE(even.size() == usual.size());
		CHECK(text.get_penalty(even, width) <= text.get_penalty(usual, width) * 1.0001 + 1.0);
		String all;
		for (int i = 0; i < even.size(); i += 2) {
			all += string.substr(even[i], even[i + 1] - even[i]).strip_edges() + " ";
			CHECK(text.get_width(even[i], even[i + 1]) <= width + 0.5);
		}
		// Every word is still there, in the same order.
		CHECK(all.strip_edges() == string.replace("\n", " "));
		const int last = usual.size() - 2;
		short_ends_usual += text.get_width(usual[last], usual[last + 1]) < width / 3.0;
		short_ends_even += text.get_width(even[last], even[last + 1]) < width / 3.0;
	}
	CHECK(short_ends_even * 2 < short_ends_usual);
}

TEST_CASE("[SceneTree][Fork][TextServer] Even lines keep what can't be changed") {
	const BitField<TextServer::LineBreakFlag> flags = USUAL | TextServer::BREAK_EVEN_LINES;
	{
		// A word that is wider than a line.
		const Text text("a pneumonoultramicroscopicsilicovolcanoconiosis b");
		CHECK(TS->shaped_text_get_line_breaks(text.rid, 100, 0, flags) == TS->shaped_text_get_line_breaks(text.rid, 100, 0, USUAL));
	}
	{
		const Text text("one two\n\nthree");
		CHECK(TS->shaped_text_get_line_breaks(text.rid, 500, 0, flags) == TS->shaped_text_get_line_breaks(text.rid, 500, 0, USUAL));
	}
	{
		const Text text("");
		CHECK(TS->shaped_text_get_line_breaks(text.rid, 500, 0, flags) == TS->shaped_text_get_line_breaks(text.rid, 500, 0, USUAL));
	}
}

} // namespace TestForkEvenLines

#endif
