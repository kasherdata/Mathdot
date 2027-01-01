/**************************************************************************/
/*  digit_sort.h                                                          */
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

#include "core/templates/local_vector.h"

// Sorts pointers by keys of 128 bits, digit by digit and without comparing them.
// Pointers with the same key keep their order. This is faster than SortArray from about a few hundred pointers on.
template <typename T>
class DigitSort {
	struct Item {
		uint64_t keys[2]; // The more important one last.
		T *pointer;
	};

	LocalVector<Item> items;
	LocalVector<Item> sorted;

public:
	static constexpr uint32_t WORTH_IT = 256;

	template <typename GetKeys> // Called with a pointer, and the two keys to fill in.
	void sort(T **p_pointers, uint32_t p_count, GetKeys p_get_keys) {
		if (items.size() < p_count) {
			items.resize_uninitialized(p_count);
			sorted.resize_uninitialized(p_count);
		}
		Item *from = items.ptr();
		Item *to = sorted.ptr();

		uint64_t any[2] = { 0, 0 };
		uint64_t all[2] = { ~uint64_t(0), ~uint64_t(0) };
		for (uint32_t i = 0; i < p_count; i++) {
			Item &item = from[i];
			item.pointer = p_pointers[i];
			p_get_keys(item.pointer, item.keys[0], item.keys[1]);
			for (int key = 0; key < 2; key++) {
				any[key] |= item.keys[key];
				all[key] &= item.keys[key];
			}
		}

		for (int key = 0; key < 2; key++) {
			for (int shift = 0; shift < 64; shift += 8) {
				if ((((any[key] ^ all[key]) >> shift) & 255) == 0) {
					continue; // This digit is the same everywhere.
				}
				uint32_t positions[256] = {};
				for (uint32_t i = 0; i < p_count; i++) {
					positions[(from[i].keys[key] >> shift) & 255]++;
				}
				uint32_t position = 0;
				for (uint32_t &entry : positions) {
					const uint32_t count = entry;
					entry = position;
					position += count;
				}
				for (uint32_t i = 0; i < p_count; i++) {
					to[positions[(from[i].keys[key] >> shift) & 255]++] = from[i];
				}
				SWAP(from, to);
			}
		}

		for (uint32_t i = 0; i < p_count; i++) {
			p_pointers[i] = from[i].pointer;
		}
	}
};
