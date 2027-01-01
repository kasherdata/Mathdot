/**************************************************************************/
/*  mathdot_regex.cpp                                                  */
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

#include "mathdot_regex.h"

#include "core/object/class_db.h"
#include "core/templates/local_vector.h"

namespace {
constexpr int MAX_PATTERN_LENGTH = 2048;
constexpr int MAX_GROUP_DEPTH = 128;
}

struct MathdotRegex::Parser {
	const String &source;
	Vector<State> &states;
	int cursor = 0;
	String error;

	void fail(const String &p_message) {
		if (error.is_empty()) {
			error = vformat("At character %d: %s", cursor, p_message);
		}
	}

	bool has_more() const { return cursor < source.length(); }
	char32_t peek() const { return has_more() ? source[cursor] : U'\0'; }
	char32_t take() { return has_more() ? source[cursor++] : U'\0'; }

	int make(Kind p_kind, int p_first = -1, int p_second = -1) {
		State state;
		state.kind = p_kind;
		state.first = p_first;
		state.second = p_second;
		states.push_back(state);
		return states.size() - 1;
	}

	Fragment atom(Kind p_kind, char32_t p_character = 0, bool p_quantifiable = true) {
		const int end = make(JUMP);
		const int start = make(p_kind, end);
		states.write[start].character = p_character;
		return { start, end, p_quantifiable };
	}

	Fragment empty() {
		const int slot = make(JUMP);
		return { slot, slot, true };
	}

	Fragment concatenate(Fragment p_a, Fragment p_b) {
		states.write[p_a.exit].first = p_b.entry;
		return { p_a.entry, p_b.exit, true };
	}

	Fragment alternate(Fragment p_a, Fragment p_b) {
		const int end = make(JUMP);
		states.write[p_a.exit].first = end;
		states.write[p_b.exit].first = end;
		const int start = make(SPLIT, p_a.entry, p_b.entry);
		return { start, end, true };
	}

	Fragment repeat(Fragment p_fragment, char32_t p_quantifier) {
		const int end = make(JUMP);
		if (p_quantifier == U'?' || p_quantifier == U'*') {
			const int start = make(SPLIT, p_fragment.entry, end);
			if (p_quantifier == U'*') {
				states.write[p_fragment.exit].kind = SPLIT;
				states.write[p_fragment.exit].first = p_fragment.entry;
				states.write[p_fragment.exit].second = end;
			} else {
				states.write[p_fragment.exit].first = end;
			}
			return { start, end, true };
		}
		states.write[p_fragment.exit].kind = SPLIT;
		states.write[p_fragment.exit].first = p_fragment.entry;
		states.write[p_fragment.exit].second = end;
		return { p_fragment.entry, end, true };
	}

	static bool shorthand(char32_t p_code, Vector<Range> &r_ranges, bool &r_inverse) {
		r_inverse = p_code == U'D' || p_code == U'W' || p_code == U'S';
		switch (p_code) {
			case U'd':
			case U'D':
				r_ranges.push_back({ U'0', U'9' });
				return true;
			case U'w':
			case U'W':
				r_ranges.push_back({ U'0', U'9' });
				r_ranges.push_back({ U'A', U'Z' });
				r_ranges.push_back({ U'_', U'_' });
				r_ranges.push_back({ U'a', U'z' });
				return true;
			case U's':
			case U'S':
				r_ranges.push_back({ 9, 13 });
				r_ranges.push_back({ 32, 32 });
				return true;
			default:
				return false;
		}
	}

	static void include_ranges(Vector<Range> &r_target, const Vector<Range> &p_ranges, bool p_inverse) {
		if (!p_inverse) {
			for (const Range &range : p_ranges) {
				r_target.push_back(range);
			}
			return;
		}
		// Shorthand ranges above are sorted, disjoint and within ASCII.
		char32_t start = 0;
		for (const Range &range : p_ranges) {
			if (start < range.first) {
				r_target.push_back({ start, char32_t(range.first - 1) });
			}
			start = range.last + 1;
		}
		r_target.push_back({ start, 0x10ffff });
	}

	static int hex_value(char32_t p_character) {
		if (p_character >= U'0' && p_character <= U'9') {
			return p_character - U'0';
		}
		if (p_character >= U'a' && p_character <= U'f') {
			return p_character - U'a' + 10;
		}
		if (p_character >= U'A' && p_character <= U'F') {
			return p_character - U'A' + 10;
		}
		return -1;
	}

	char32_t escaped_literal(char32_t p_code, bool p_in_class) {
		switch (p_code) {
			case U'a': return 7;
			case U'f': return 12;
			case U'n': return 10;
			case U'r': return 13;
			case U't': return 9;
			case U'b':
				if (p_in_class) {
					return 8;
				}
				break;
			case U'x': {
				uint32_t value = 0;
				if (peek() == U'{') {
					take();
					int digits = 0;
					while (has_more() && peek() != U'}') {
						const int digit = hex_value(take());
						if (digit < 0 || ++digits > 6) {
							fail("Invalid hexadecimal escape.");
							return 0;
						}
						value = value * 16 + digit;
					}
					if (!digits || !has_more() || take() != U'}') {
						fail("Invalid hexadecimal escape.");
						return 0;
					}
				} else {
					for (int i = 0; i < 2; i++) {
						const int digit = hex_value(take());
						if (digit < 0) {
							fail("Expected two hexadecimal digits.");
							return 0;
						}
						value = value * 16 + digit;
					}
				}
				if (value > 0x10ffff || (value >= 0xd800 && value <= 0xdfff)) {
					fail("Hexadecimal escape must be a Unicode scalar value.");
					return 0;
				}
				return char32_t(value);
			}
			default:
				// Escaped punctuation is literal. Unknown alphanumeric escapes,
				// including backreferences, Unicode properties and engine flags,
				// are rejected rather than guessed.
				if (p_code >= 0x21 && p_code <= 0x7e && (p_code == U'_' || !MathdotRegex::_is_word(p_code))) {
					return p_code;
				}
		}
		fail("Unsupported escape.");
		return 0;
	}

	Fragment character_class(const Vector<Range> &p_ranges, bool p_inverse) {
		Fragment f = atom(CHARACTER_CLASS);
		states.write[f.entry].ranges = p_ranges;
		states.write[f.entry].inverted = p_inverse;
		return f;
	}

	struct ClassPart {
		Vector<Range> ranges;
		bool single = false;
		char32_t literal = 0;
	};

	ClassPart class_part() {
		ClassPart part;
		if (!has_more()) {
			fail("Unclosed character class.");
			return part;
		}
		char32_t c = take();
		if (c == U'[') {
			fail("Nested/POSIX classes are unsupported; escape a literal bracket.");
			return part;
		}
		if (c == U'\\') {
			if (!has_more()) {
				fail("Trailing backslash.");
				return part;
			}
			c = take();
			Vector<Range> ranges;
			bool inverse = false;
			if (shorthand(c, ranges, inverse)) {
				include_ranges(part.ranges, ranges, inverse);
				return part;
			}
			c = escaped_literal(c, true);
		}
		part.single = true;
		part.literal = c;
		part.ranges.push_back({ c, c });
		return part;
	}

	Fragment parse_class() {
		bool inverse = false;
		if (peek() == U'^') {
			take();
			inverse = true;
		}
		Vector<Range> ranges;
		bool first = true;
		while (has_more() && error.is_empty()) {
			if (!first && peek() == U']') {
				take();
				return character_class(ranges, inverse);
			}
			ClassPart part = class_part();
			first = false;
			if (peek() == U'-' && cursor + 1 < source.length() && source[cursor + 1] != U']') {
				take();
				ClassPart end = class_part();
				if (!part.single || !end.single || end.literal < part.literal) {
					fail("Character range requires two ordered literal endpoints.");
					return {};
				}
				ranges.push_back({ part.literal, end.literal });
			} else {
				include_ranges(ranges, part.ranges, false);
			}
		}
		fail("Unclosed character class.");
		return {};
	}

	Fragment parse_atom(int p_depth) {
		const char32_t c = take();
		switch (c) {
			case U'(': {
				if (p_depth >= MAX_GROUP_DEPTH) {
					fail("Group nesting exceeds 128.");
					return {};
				}
				if (peek() == U'?') {
					take();
					if (take() != U':') {
						fail("Only ordinary and noncapturing groups are supported.");
						return {};
					}
				}
				Fragment group = expression(p_depth + 1);
				if (!has_more() || take() != U')') {
					fail("Unclosed group.");
					return {};
				}
				group.quantifiable = true;
				return group;
			}
			case U'[': return parse_class();
			case U'.': return atom(ANY);
			case U'^': return atom(START, 0, false);
			case U'$': return atom(END_OR_FINAL_LF, 0, false);
			case U'\\': {
				if (!has_more()) {
					fail("Trailing backslash.");
					return {};
				}
				const char32_t x = take();
				Vector<Range> ranges;
				bool inverse = false;
				if (shorthand(x, ranges, inverse)) {
					return character_class(ranges, inverse);
				}
				switch (x) {
					case U'A': return atom(START, 0, false);
					case U'Z': return atom(END_OR_FINAL_LF, 0, false);
					case U'z': return atom(STRICT_END, 0, false);
					case U'b': return atom(WORD_BOUNDARY, 0, false);
					case U'B': return atom(NOT_WORD_BOUNDARY, 0, false);
					default: return atom(CHARACTER, escaped_literal(x, false));
				}
			}
			case U'*':
			case U'+':
			case U'?':
			case U'{':
			case U'}':
			case U']':
				fail("Unexpected metacharacter or unsupported counted repetition.");
				return {};
			default: return atom(CHARACTER, c);
		}
	}

	Fragment sequence(int p_depth) {
		Fragment result;
		while (has_more() && peek() != U')' && peek() != U'|' && error.is_empty()) {
			Fragment part = parse_atom(p_depth);
			if (!error.is_empty()) {
				return {};
			}
			const char32_t q = peek();
			if (q == U'*' || q == U'+' || q == U'?') {
				take();
				if (!part.quantifiable) {
					fail("An assertion cannot be repeated directly.");
					return {};
				}
				part = repeat(part, q);
				if (peek() == U'*' || peek() == U'+' || peek() == U'?') {
					fail("Stacked, lazy and possessive quantifiers are unsupported.");
					return {};
				}
			}
			result = result.entry < 0 ? part : concatenate(result, part);
		}
		return result.entry < 0 ? empty() : result;
	}

	Fragment expression(int p_depth) {
		Fragment result = sequence(p_depth);
		while (peek() == U'|' && error.is_empty()) {
			take();
			Fragment alternative = sequence(p_depth);
			if (!error.is_empty()) {
				return {};
			}
			result = alternate(result, alternative);
		}
		return result;
	}
};

bool MathdotRegex::_is_word(char32_t p_character) {
	return (p_character >= U'a' && p_character <= U'z') || (p_character >= U'A' && p_character <= U'Z') ||
			(p_character >= U'0' && p_character <= U'9') || p_character == U'_';
}

bool MathdotRegex::_is_character(const State &p_state, char32_t p_character) {
	if (p_state.kind == CHARACTER) {
		return p_character == p_state.character;
	}
	if (p_state.kind == ANY) {
		return p_character != U'\n';
	}
	bool in_class = false;
	for (const Range &range : p_state.ranges) {
		if (p_character >= range.first && p_character <= range.last) {
			in_class = true;
			break;
		}
	}
	return in_class != p_state.inverted;
}

void MathdotRegex::clear() {
	states.clear();
	entry = -1;
	pattern = String();
	error_message = String();
}

Error MathdotRegex::compile(const String &p_pattern) {
	clear();
	pattern = p_pattern;
	if (pattern.length() > MAX_PATTERN_LENGTH) {
		error_message = "Pattern exceeds 2048 characters.";
		return ERR_INVALID_PARAMETER;
	}

	Parser parser{ pattern, states };
	const Fragment fragment = parser.expression(0);
	if (parser.has_more() && parser.error.is_empty()) {
		parser.fail("Unexpected closing group.");
	}
	if (!parser.error.is_empty()) {
		error_message = parser.error;
		states.clear();
		return ERR_PARSE_ERROR;
	}
	states.write[fragment.exit].kind = ACCEPT;
	entry = fragment.entry;
	return OK;
}

MathdotRegex::MatchResult MathdotRegex::search(const String &p_subject, bool p_full_match) const {
	if (!is_valid()) {
		return MATCH_INVALID;
	}
	const int length = p_subject.length();
	LocalVector<int64_t> seen;
	seen.resize_initialized(states.size());
	for (uint32_t i = 0; i < seen.size(); ++i) {
		seen[i] = -1;
	}
	LocalVector<int> buffers[2];
	LocalVector<int> *pending = &buffers[0];
	LocalVector<int> *next = &buffers[1];
	// Each state gets one visit per subject position, regardless of how
	// many paths reached it. Epsilon loops terminate with the same rule.
	for (int64_t position = 0; position <= length; ++position) {
		if (!p_full_match || position == 0) {
			pending->push_back(entry);
		}
		const bool at_end = position == length;
		const char32_t current = at_end ? 0 : p_subject[position];
		const bool boundary = (position > 0 && _is_word(p_subject[position - 1])) != (!at_end && _is_word(current));
		for (uint32_t i = 0; i < pending->size(); ++i) {
			const int index = (*pending)[i];
			if (seen[index] == position) {
				continue;
			}
			seen[index] = position;
			const State &state = states[index];
			switch (state.kind) {
				case ACCEPT:
					if (!p_full_match || at_end) {
						return MATCH_FOUND;
					}
					break;
				case JUMP:
					pending->push_back(state.first);
					break;
				case SPLIT:
					pending->push_back(state.first);
					pending->push_back(state.second);
					break;
				case START:
					if (position == 0) {
						pending->push_back(state.first);
					}
					break;
				case END_OR_FINAL_LF:
					if (at_end || (position == length - 1 && current == U'\n')) {
						pending->push_back(state.first);
					}
					break;
				case STRICT_END:
					if (at_end) {
						pending->push_back(state.first);
					}
					break;
				case WORD_BOUNDARY:
				case NOT_WORD_BOUNDARY:
					if (boundary == (state.kind == WORD_BOUNDARY)) {
						pending->push_back(state.first);
					}
					break;
				case CHARACTER:
				case CHARACTER_CLASS:
				case ANY:
					if (!at_end && _is_character(state, current)) {
						next->push_back(state.first);
					}
					break;
			}
		}
		pending->clear();
		SWAP(pending, next);
		if (p_full_match && pending->is_empty()) {
			return MATCH_NONE;
		}
	}
	return MATCH_NONE;
}

void MathdotRegex::_bind_methods() {
	ClassDB::bind_method(D_METHOD("compile", "pattern"), &MathdotRegex::compile);
	ClassDB::bind_method(D_METHOD("clear"), &MathdotRegex::clear);
	ClassDB::bind_method(D_METHOD("is_valid"), &MathdotRegex::is_valid);
	ClassDB::bind_method(D_METHOD("get_pattern"), &MathdotRegex::get_pattern);
	ClassDB::bind_method(D_METHOD("get_error_message"), &MathdotRegex::get_error_message);
	ClassDB::bind_method(D_METHOD("get_state_count"), &MathdotRegex::get_state_count);
	ClassDB::bind_method(D_METHOD("search", "subject", "full_match"), &MathdotRegex::search, DEFVAL(false));
	BIND_ENUM_CONSTANT(MATCH_INVALID);
	BIND_ENUM_CONSTANT(MATCH_NONE);
	BIND_ENUM_CONSTANT(MATCH_FOUND);
}
