/**************************************************************************/
/*  mathdot_regex.h                                                    */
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

#include "core/object/ref_counted.h"
#include "core/templates/vector.h"
#include "core/variant/type_info.h"

/// A regular-language existence test, without backtracking or capture state.
class MathdotRegex : public RefCounted {
	GDCLASS(MathdotRegex, RefCounted);

public:
	enum MatchResult {
		MATCH_INVALID = -1,
		MATCH_NONE = 0,
		MATCH_FOUND = 1,
	};

private:
	enum Kind {
		JUMP,
		SPLIT,
		CHARACTER,
		CHARACTER_CLASS,
		ANY,
		START,
		END_OR_FINAL_LF,
		STRICT_END,
		WORD_BOUNDARY,
		NOT_WORD_BOUNDARY,
		ACCEPT,
	};
	struct Range {
		char32_t first = 0;
		char32_t last = 0;
	};
	struct State {
		Kind kind = JUMP;
		int first = -1;
		int second = -1;
		char32_t character = 0;
		bool inverted = false;
		Vector<Range> ranges;
	};
	struct Fragment {
		int entry = -1;
		int exit = -1;
		bool quantifiable = true;
	};
	struct Parser;
	Vector<State> states;
	int entry = -1;
	String pattern;
	String error_message;

	static bool _is_word(char32_t p_character);
	static bool _is_character(const State &p_state, char32_t p_character);

protected:
	static void _bind_methods();

public:
	Error compile(const String &p_pattern);
	void clear();
	bool is_valid() const { return entry >= 0; }
	String get_pattern() const { return pattern; }
	String get_error_message() const { return error_message; }
	int get_state_count() const { return states.size(); }
	MatchResult search(const String &p_subject, bool p_full_match = false) const;
};

VARIANT_ENUM_CAST(MathdotRegex::MatchResult);
