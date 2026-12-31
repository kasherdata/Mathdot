/**************************************************************************/
/*  mathdot_random.h                                                      */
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

#include "core/math/random_pcg.h"
#include "core/object/ref_counted.h"
#include "core/templates/hash_map.h"
#include "core/templates/local_vector.h"
#include "core/variant/typed_array.h"

// Random things with odds that are exactly right. The same seed always gives the same result.
class MathdotRandom : public RefCounted {
	GDCLASS(MathdotRandom, RefCounted);

protected:
	static void _bind_methods();

public:
	enum MazeSide {
		MAZE_RIGHT = 1,
		MAZE_DOWN = 2,
		MAZE_LEFT = 4,
		MAZE_UP = 8,
	};

	static PackedInt32Array spanning_tree(int p_point_count, const PackedInt32Array &p_links, const PackedFloat64Array &p_weights, uint64_t p_seed);
	static PackedByteArray maze(const Vector2i &p_size, uint64_t p_seed);
	static PackedByteArray cave(const Vector2i &p_size, const Vector2i &p_entrance, const Vector2i &p_exit, uint64_t p_seed);

	static int64_t shuffle_at(int64_t p_position, int64_t p_count, uint64_t p_seed);
	static int64_t shuffle_find(int64_t p_item, int64_t p_count, uint64_t p_seed);

	static Vector2 even_point_2d(int64_t p_index);
	static Vector3 even_point_3d(int64_t p_index);

	static double pity_rate(double p_chance, int64_t p_guarantee);
	static double pity_chance(double p_rate, int64_t p_guarantee);
	static double rising_step(double p_rate);
	static PackedFloat64Array best_rolls(int64_t p_count, int p_keep, uint64_t p_seed);

	static PackedFloat64Array burst_times(double p_rate, double p_echo, double p_echo_time, double p_duration, uint64_t p_seed);
	static PackedInt32Array matching_cards(int p_symbols_per_card);
	static PackedInt32Array share_items(const PackedFloat64Array &p_wishes, int p_players);

	static PackedInt32Array rare_events(int64_t p_count, double p_chance, uint64_t p_seed);
	static PackedInt32Array mix_slides(const Vector2i &p_size, const PackedByteArray &p_walls, uint64_t p_seed);
	static PackedVector2Array grow_frost(int p_count, uint64_t p_seed);

	static PackedFloat64Array contest_mix(const PackedFloat64Array &p_payoffs, int p_moves, int p_rounds);
};

VARIANT_ENUM_CAST(MathdotRandom::MazeSide);

// Random orders that always obey a set of rules, each as likely as any other.
class MathdotSequence : public RefCounted {
	GDCLASS(MathdotSequence, RefCounted);

	struct Link {
		int choice = 0;
		uint32_t next = 0;
	};
	struct State {
		LocalVector<Link> links;
		double endings = 0.0; // How many good endings there are from here.
	};

	LocalVector<LocalVector<State>> layers;

protected:
	static void _bind_methods();

public:
	bool build(const Variant &p_start, int p_choices, int p_length, const Callable &p_step, const Callable &p_accept);
	double get_count() const;
	PackedInt32Array draw(uint64_t p_seed) const;
};

// Fills a grid with tiles whose sides fit together. It never gets stuck: it goes back and tries something else.
class MathdotTiles : public RefCounted {
	GDCLASS(MathdotTiles, RefCounted);

	struct Tile {
		int sides[4] = {};
		double weight = 1.0;
	};

	LocalVector<Tile> tiles;
	HashMap<Vector2i, int> fixed;
	int border = -1;
	int max_steps = 1000000;
	bool impossible = false;

protected:
	static void _bind_methods();

public:
	int add_tile(int p_right, int p_down, int p_left, int p_up, double p_weight);
	int get_tile_count() const { return tiles.size(); }
	void set_cell(const Vector2i &p_cell, int p_tile);
	void clear_cells() { fixed.clear(); }
	void set_border(int p_border) { border = p_border; }
	int get_border() const { return border; }
	void set_max_steps(int p_steps) { max_steps = p_steps; }
	int get_max_steps() const { return max_steps; }

	PackedInt32Array fill(const Vector2i &p_size, uint64_t p_seed);
	bool is_impossible() const { return impossible; }
};
