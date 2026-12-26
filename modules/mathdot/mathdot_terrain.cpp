/**************************************************************************/
/*  mathdot_terrain.cpp                                                   */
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


#include "mathdot_terrain.h"

#include "core/io/compression.h"
#include "core/io/marshalls.h"
#include "core/math/random_pcg.h"
#include "core/object/class_db.h"
#include "core/templates/sort_array.h"

static constexpr int64_t MAX_CELLS = 1 << 26;

struct Level {
	double height;
	int cell;
	bool operator<(const Level &p_other) const { return height != p_other.height ? height < p_other.height : cell < p_other.cell; }
};

struct HighestFirst {
	bool operator()(const Level &p_a, const Level &p_b) const { return p_b < p_a; }
};

// Raises hollows until water can leave every cell, and sorts the cells from the lowest to the highest.
// (The priority-flood method.) A cell always ends up a tiny bit higher than the one that its water goes to.
static void fill(const Vector2i &p_size, LocalVector<double> &r_heights, LocalVector<int> &r_order, double p_tiny) {
	const int count = p_size.x * p_size.y;
	SortArray<Level, HighestFirst> sorter;
	LocalVector<Level> heap;
	LocalVector<bool> seen;
	seen.resize(count);
	r_order.clear();
	r_order.reserve(count);
	auto push = [&](int p_cell) {
		seen[p_cell] = true;
		heap.push_back({ r_heights[p_cell], p_cell });
		sorter.push_heap(0, heap.size() - 1, 0, heap[heap.size() - 1], heap.ptr());
	};
	for (int i = 0; i < count; i++) {
		seen[i] = false;
	}
	for (int i = 0; i < count; i++) {
		const int x = i % p_size.x;
		const int y = i / p_size.x;
		if (x == 0 || y == 0 || x == p_size.x - 1 || y == p_size.y - 1) {
			push(i);
		}
	}
	while (!heap.is_empty()) {
		const Level level = heap[0];
		sorter.pop_heap(0, heap.size(), heap.ptr());
		heap.resize(heap.size() - 1);
		r_order.push_back(level.cell);
		const int x = level.cell % p_size.x;
		const int y = level.cell / p_size.x;
		for (int oy = MAX(0, y - 1); oy <= MIN(p_size.y - 1, y + 1); oy++) {
			for (int ox = MAX(0, x - 1); ox <= MIN(p_size.x - 1, x + 1); ox++) {
				const int other = oy * p_size.x + ox;
				if (!seen[other]) {
					if (r_heights[other] <= level.height) {
						r_heights[other] = level.height + p_tiny;
					}
					push(other);
				}
			}
		}
	}
}

// Finds the steepest way down from each cell, or -1 at the edge of the map.
static void find_ways(const Vector2i &p_size, const LocalVector<double> &p_heights, LocalVector<int> &r_ways) {
	const int count = p_size.x * p_size.y;
	r_ways.resize(count);
	for (int i = 0; i < count; i++) {
		const int x = i % p_size.x;
		const int y = i / p_size.x;
		r_ways[i] = -1;
		if (x == 0 || y == 0 || x == p_size.x - 1 || y == p_size.y - 1) {
			continue;
		}
		double steepest = 0.0;
		for (int dy = -1; dy <= 1; dy++) {
			for (int dx = -1; dx <= 1; dx++) {
				const int other = i + dy * p_size.x + dx;
				const double slope = (p_heights[i] - p_heights[other]) * (dx != 0 && dy != 0 ? Math::SQRT12 : 1.0);
				if (slope > steepest) {
					steepest = slope;
					r_ways[i] = other;
				}
			}
		}
	}
}

static bool check_heights(const Vector2i &p_size, const PackedFloat32Array &p_heights) {
	ERR_FAIL_COND_V(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS, false);
	ERR_FAIL_COND_V_MSG(p_heights.size() != p_size.x * p_size.y, false, "There must be a height for each cell.");
	for (const float height : p_heights) {
		ERR_FAIL_COND_V_MSG(!Math::is_finite(height), false, "The heights must be finite.");
	}
	return true;
}

// A step that is still there after rounding to 32 bits.
static double find_tiny(const LocalVector<double> &p_heights) {
	double largest = 0.0;
	for (const double height : p_heights) {
		largest = MAX(largest, Math::abs(height));
	}
	return MAX(largest * 2.4e-7, 1e-30);
}

static void to_doubles(const PackedFloat32Array &p_heights, LocalVector<double> &r_heights) {
	r_heights.resize(p_heights.size());
	for (int i = 0; i < p_heights.size(); i++) {
		r_heights[i] = p_heights[i];
	}
}

static PackedFloat32Array to_floats(const LocalVector<double> &p_heights) {
	PackedFloat32Array heights;
	heights.resize(p_heights.size());
	float *w = heights.ptrw();
	for (uint32_t i = 0; i < p_heights.size(); i++) {
		w[i] = p_heights[i];
	}
	return heights;
}

PackedFloat32Array MathdotTerrain::carve_rivers(const Vector2i &p_size, const PackedFloat32Array &p_heights, int p_steps, double p_uplift, double p_strength, double p_softness, double p_cell_size) {
	if (!check_heights(p_size, p_heights)) {
		return PackedFloat32Array();
	}
	ERR_FAIL_COND_V(p_steps < 0 || !(p_uplift >= 0.0) || !(p_strength >= 0.0) || !(p_softness >= 0.0) || !(p_cell_size > 0.0), PackedFloat32Array());
	const int count = p_size.x * p_size.y;
	LocalVector<double> heights;
	LocalVector<double> filled;
	LocalVector<double> area;
	LocalVector<int> order;
	LocalVector<int> ways;
	to_doubles(p_heights, heights);
	area.resize(count);
	for (int step = 0; step < p_steps; step++) {
		filled = heights;
		fill(p_size, filled, order, find_tiny(filled) * 1e-6);
		find_ways(p_size, filled, ways);
		for (double &value : area) {
			value = p_cell_size * p_cell_size;
		}
		for (int i = count - 1; i >= 0; i--) {
			const int cell = order[i];
			if (ways[cell] >= 0) {
				area[ways[cell]] += area[cell];
			}
		}
		// From the mouths of the rivers upward. This way, any step size is stable.
		for (const int cell : order) {
			const int below = ways[cell];
			if (below < 0) {
				continue; // The edge stays as it is.
			}
			const int apart = Math::abs(cell - below);
			const double distance = p_cell_size * (apart == 1 || apart == p_size.x ? 1.0 : Math::SQRT2);
			const double factor = p_strength * Math::sqrt(area[cell]) / distance;
			heights[cell] = (heights[cell] + p_uplift + factor * heights[below]) / (1.0 + factor);
		}
		// Soil creeps downhill, which makes the slopes round.
		const double creep = p_softness / (p_cell_size * p_cell_size);
		const int creep_steps = MIN(1000, (int)Math::ceil(creep * 5.0));
		for (int i = 0; i < creep_steps; i++) {
			filled = heights;
			for (int y = 1; y < p_size.y - 1; y++) {
				for (int x = 1; x < p_size.x - 1; x++) {
					const int cell = y * p_size.x + x;
					heights[cell] += MIN(creep / creep_steps, 0.2) * (filled[cell - 1] + filled[cell + 1] + filled[cell - p_size.x] + filled[cell + p_size.x] - 4.0 * filled[cell]);
				}
			}
		}
	}
	fill(p_size, heights, order, find_tiny(heights));
	return to_floats(heights);
}

PackedFloat32Array MathdotTerrain::fill_hollows(const Vector2i &p_size, const PackedFloat32Array &p_heights) {
	if (!check_heights(p_size, p_heights)) {
		return PackedFloat32Array();
	}
	LocalVector<double> heights;
	LocalVector<int> order;
	to_doubles(p_heights, heights);
	fill(p_size, heights, order, find_tiny(heights));
	return to_floats(heights);
}

PackedFloat32Array MathdotTerrain::drained_cells(const Vector2i &p_size, const PackedFloat32Array &p_heights) {
	if (!check_heights(p_size, p_heights)) {
		return PackedFloat32Array();
	}
	LocalVector<double> heights;
	LocalVector<double> area;
	LocalVector<int> order;
	LocalVector<int> ways;
	to_doubles(p_heights, heights);
	fill(p_size, heights, order, find_tiny(heights) * 1e-6);
	find_ways(p_size, heights, ways);
	area.resize(heights.size());
	for (double &value : area) {
		value = 1.0;
	}
	for (int i = (int)order.size() - 1; i >= 0; i--) {
		if (ways[order[i]] >= 0) {
			area[ways[order[i]]] += area[order[i]];
		}
	}
	return to_floats(area);
}

TypedArray<Dictionary> MathdotTerrain::find_peaks(const Vector2i &p_size, const PackedFloat32Array &p_heights, double p_min_prominence) {
	TypedArray<Dictionary> peaks;
	if (!check_heights(p_size, p_heights)) {
		return peaks;
	}
	const int count = p_size.x * p_size.y;
	LocalVector<Level> levels;
	levels.resize(count);
	for (int i = 0; i < count; i++) {
		levels[i] = { p_heights[i], i };
	}
	levels.sort_custom<HighestFirst>();
	// Let the water sink. Hills appear as islands, and grow together at the passes between them.
	LocalVector<int> group; // The highest cell of a hill is the root of its group.
	group.resize(count);
	for (int &value : group) {
		value = -1;
	}
	auto find = [&](int p_cell) {
		while (group[p_cell] != p_cell) {
			group[p_cell] = group[group[p_cell]];
			p_cell = group[p_cell];
		}
		return p_cell;
	};
	struct Peak {
		double prominence;
		int cell;
		int pass;
		bool operator<(const Peak &p_other) const { return prominence != p_other.prominence ? prominence > p_other.prominence : cell < p_other.cell; }
	};
	LocalVector<Peak> found;
	for (const Level &level : levels) {
		group[level.cell] = level.cell;
		const int x = level.cell % p_size.x;
		const int y = level.cell / p_size.x;
		for (int oy = MAX(0, y - 1); oy <= MIN(p_size.y - 1, y + 1); oy++) {
			for (int ox = MAX(0, x - 1); ox <= MIN(p_size.x - 1, x + 1); ox++) {
				const int other = oy * p_size.x + ox;
				if (group[other] < 0) {
					continue;
				}
				int low = find(level.cell);
				int high = find(other);
				if (low == high) {
					continue;
				}
				if (p_heights[low] > p_heights[high] || (p_heights[low] == p_heights[high] && low > high)) {
					SWAP(low, high);
				}
				const double prominence = (double)p_heights[low] - level.height;
				if (low != level.cell && prominence >= p_min_prominence) {
					found.push_back({ prominence, low, level.cell });
				}
				group[low] = high;
			}
		}
	}
	// Nothing is higher than the last one, so count it from the lowest ground.
	const double relief = levels[0].height - levels[count - 1].height;
	if (relief >= p_min_prominence) {
		found.push_back({ relief, levels[0].cell, -1 });
	}
	found.sort();
	for (const Peak &peak : found) {
		Dictionary entry;
		entry["cell"] = Vector2i(peak.cell % p_size.x, peak.cell / p_size.x);
		entry["height"] = p_heights[peak.cell];
		entry["prominence"] = peak.prominence;
		entry["pass"] = peak.pass < 0 ? Vector2i(-1, -1) : Vector2i(peak.pass % p_size.x, peak.pass / p_size.x);
		peaks.push_back(entry);
	}
	return peaks;
}

// One step of the reversible 5/3 wavelet, for whole numbers. The first half of the result is a coarse version of
// the row, and the second half is what is needed to undo that. It wraps around at 32 bits, which undoes itself too.
static void split_row(const LocalVector<int32_t> &p_row, int p_count, LocalVector<int32_t> &r_row) {
	const int coarse = (p_count + 1) / 2;
	const int fine = p_count / 2;
	for (int i = 0; i < fine; i++) {
		const int64_t left = p_row[i * 2];
		const int64_t right = i * 2 + 2 < p_count ? p_row[i * 2 + 2] : left;
		r_row[coarse + i] = (int32_t)(uint32_t)(p_row[i * 2 + 1] - ((left + right) >> 1));
	}
	for (int i = 0; i < coarse; i++) {
		const int64_t right = fine == 0 ? 0 : r_row[coarse + MIN(i, fine - 1)];
		const int64_t left = i > 0 ? r_row[coarse + i - 1] : right;
		r_row[i] = (int32_t)(uint32_t)(p_row[i * 2] + ((left + right + 2) >> 2));
	}
}

static void join_row(const LocalVector<int32_t> &p_row, int p_count, LocalVector<int32_t> &r_row) {
	const int coarse = (p_count + 1) / 2;
	const int fine = p_count / 2;
	for (int i = 0; i < coarse; i++) {
		const int64_t right = fine == 0 ? 0 : p_row[coarse + MIN(i, fine - 1)];
		const int64_t left = i > 0 ? p_row[coarse + i - 1] : right;
		r_row[i * 2] = (int32_t)(uint32_t)(p_row[i] - ((left + right + 2) >> 2));
	}
	for (int i = 0; i < fine; i++) {
		const int64_t left = r_row[i * 2];
		const int64_t right = i * 2 + 2 < p_count ? r_row[i * 2 + 2] : left;
		r_row[i * 2 + 1] = (int32_t)(uint32_t)(p_row[coarse + i] + ((left + right) >> 1));
	}
}

template <typename F>
static void transform(LocalVector<int32_t> &r_cells, int p_stride, const Vector2i &p_size, bool p_rows, F p_function) {
	const int length = p_rows ? p_size.x : p_size.y;
	const int lines = p_rows ? p_size.y : p_size.x;
	const int step = p_rows ? 1 : p_stride;
	const int next = p_rows ? p_stride : 1;
	LocalVector<int32_t> row;
	LocalVector<int32_t> result;
	row.resize(length);
	result.resize(length);
	for (int i = 0; i < lines; i++) {
		for (int j = 0; j < length; j++) {
			row[j] = r_cells[i * next + j * step];
		}
		p_function(row, length, result);
		for (int j = 0; j < length; j++) {
			r_cells[i * next + j * step] = result[j];
		}
	}
}

static constexpr uint32_t HEIGHTS_MAGIC = 0x3148444d; // "MDH1"
static constexpr int HEIGHTS_HEADER = 28;

static int count_levels(const Vector2i &p_size) {
	int levels = 0;
	for (int length = MAX(p_size.x, p_size.y); length > 8; length = (length + 1) / 2) {
		levels++;
	}
	return levels;
}

static Vector2i size_at(const Vector2i &p_size, int p_level) {
	Vector2i size = p_size;
	for (int i = 0; i < p_level; i++) {
		size = (size + Vector2i(1, 1)) / 2;
	}
	return size;
}

// Goes through the cells from coarse to fine, so that numbers of the same kind are next to each other.
template <typename F>
static void visit_bands(const Vector2i &p_size, F p_function) {
	const int levels = count_levels(p_size);
	Vector2i done;
	for (int level = levels; level >= 0; level--) {
		const Vector2i size = size_at(p_size, level);
		for (int part = 0; part < 3; part++) {
			const Vector2i begin(part == 1 ? 0 : done.x, part == 0 ? 0 : done.y);
			const Vector2i end(part == 1 ? done.x : size.x, part == 0 ? done.y : size.y);
			for (int y = begin.y; y < end.y; y++) {
				for (int x = begin.x; x < end.x; x++) {
					p_function(y * p_size.x + x);
				}
			}
		}
		done = size;
	}
}

PackedByteArray MathdotTerrain::compress_heights(const Vector2i &p_size, const PackedFloat32Array &p_heights, double p_max_error) {
	PackedByteArray data;
	if (!check_heights(p_size, p_heights)) {
		return data;
	}
	ERR_FAIL_COND_V_MSG(!(p_max_error > 0.0), data, "The largest error must be above 0.");
	const int count = p_size.x * p_size.y;
	double low = Math::INF;
	double high = -Math::INF;
	for (const float height : p_heights) {
		low = MIN(low, (double)height);
		high = MAX(high, (double)height);
	}
	// The heights themselves are rounded, so the error can't be larger. All other steps can be undone exactly.
	const double step = p_max_error * 2.0;
	ERR_FAIL_COND_V_MSG((high - low) / step > 1e9, data, "The largest error is too small for these heights.");
	LocalVector<int32_t> cells;
	cells.resize(count);
	for (int i = 0; i < count; i++) {
		cells[i] = (int32_t)Math::round((p_heights[i] - low) / step);
	}
	const int levels = count_levels(p_size);
	for (int level = 0; level < levels; level++) {
		const Vector2i size = size_at(p_size, level);
		transform(cells, p_size.x, size, true, split_row);
		transform(cells, p_size.x, size, false, split_row);
	}
	// Small numbers of either sign become small numbers. Then all lowest bytes come first, and so on.
	PackedByteArray raw;
	raw.resize(count * 4);
	uint8_t *w = raw.ptrw();
	int place = 0;
	uint32_t largest = 0;
	visit_bands(p_size, [&](int p_cell) {
		const uint32_t value = ((uint32_t)cells[p_cell] << 1) ^ (uint32_t)(cells[p_cell] >> 31);
		largest = MAX(largest, value);
		for (int i = 0; i < 4; i++) {
			w[place + i * count] = value >> (8 * i);
		}
		place++;
	});
	const int bytes = largest > 0xffffff ? 4 : (largest > 0xffff ? 3 : (largest > 0xff ? 2 : 1));
	const int64_t most = Compression::get_max_compressed_buffer_size((int64_t)count * bytes, Compression::MODE_ZSTD);
	data.resize(HEIGHTS_HEADER + most);
	uint8_t *target = data.ptrw();
	const int64_t packed = Compression::compress(target + HEIGHTS_HEADER, raw.ptr(), (int64_t)count * bytes, Compression::MODE_ZSTD);
	ERR_FAIL_COND_V(packed < 0, PackedByteArray());
	encode_uint32(HEIGHTS_MAGIC, target);
	encode_uint32(p_size.x, target + 4);
	encode_uint32(p_size.y, target + 8);
	encode_double(low, target + 12);
	encode_float(step, target + 20);
	encode_uint32(bytes, target + 24);
	data.resize(HEIGHTS_HEADER + packed);
	return data;
}

Dictionary MathdotTerrain::decompress_heights(const PackedByteArray &p_data, int p_level) {
	Dictionary result;
	ERR_FAIL_COND_V(p_level < 0, result);
	ERR_FAIL_COND_V_MSG(p_data.size() < HEIGHTS_HEADER || decode_uint32(p_data.ptr()) != HEIGHTS_MAGIC, result, "These aren't compressed heights.");
	const uint8_t *source = p_data.ptr();
	const Vector2i size(decode_uint32(source + 4), decode_uint32(source + 8));
	const double low = decode_double(source + 12);
	const double step = decode_float(source + 20);
	const uint32_t bytes = decode_uint32(source + 24);
	ERR_FAIL_COND_V_MSG(size.x < 1 || size.y < 1 || (int64_t)size.x * size.y > MAX_CELLS || bytes < 1 || bytes > 4, result, "The compressed heights are damaged.");
	const int count = size.x * size.y;
	PackedByteArray raw;
	raw.resize((int64_t)count * bytes);
	ERR_FAIL_COND_V_MSG(Compression::decompress(raw.ptrw(), raw.size(), source + HEIGHTS_HEADER, p_data.size() - HEIGHTS_HEADER, Compression::MODE_ZSTD) != raw.size(), result, "The compressed heights are damaged.");
	LocalVector<int32_t> cells;
	cells.resize(count);
	const uint8_t *r = raw.ptr();
	int place = 0;
	visit_bands(size, [&](int p_cell) {
		uint32_t value = 0;
		for (uint32_t i = 0; i < bytes; i++) {
			value |= (uint32_t)r[place + i * count] << (8 * i);
		}
		cells[p_cell] = (int32_t)((value >> 1) ^ (~(value & 1) + 1));
		place++;
	});
	const int levels = count_levels(size);
	const int wanted = MIN(p_level, levels);
	for (int level = levels - 1; level >= wanted; level--) {
		const Vector2i part = size_at(size, level);
		transform(cells, size.x, part, false, join_row);
		transform(cells, size.x, part, true, join_row);
	}
	const Vector2i part = size_at(size, wanted);
	PackedFloat32Array heights;
	heights.resize(part.x * part.y);
	float *w = heights.ptrw();
	for (int y = 0; y < part.y; y++) {
		for (int x = 0; x < part.x; x++) {
			w[y * part.x + x] = low + step * cells[y * size.x + x];
		}
	}
	result["size"] = part;
	result["heights"] = heights;
	result["cell_scale"] = 1 << wanted;
	return result;
}

PackedFloat32Array MathdotTerrain::skin_pattern(const Vector2i &p_size, double p_spacing, double p_stripes, uint64_t p_seed) {
	ERR_FAIL_COND_V(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS, PackedFloat32Array());
	ERR_FAIL_COND_V_MSG(!(p_spacing >= 2.0), PackedFloat32Array(), "The spacing must be at least 2 cells.");
	// The equation of Swift and Hohenberg: waves of one length grow, longer and shorter ones die out, and u^3 stops the
	// growth. Without u^2, the waves settle as stripes. With it, three waves join up to spots.
	static constexpr int CELLS_PER_WAVE = 8;
	static constexpr float DT = 0.028f;
	static constexpr float GROWTH = 0.3f;
	const float spots = 1.0 - CLAMP(p_stripes, 0.0, 1.0);
	// Always simulate at the same scale, and stretch the result. That is quicker, and it can't get too coarse.
	const Vector2i size(MAX(8, (int)Math::round(p_size.x * CELLS_PER_WAVE / p_spacing)), MAX(8, (int)Math::round(p_size.y * CELLS_PER_WAVE / p_spacing)));
	ERR_FAIL_COND_V_MSG((int64_t)size.x * size.y > (1 << 22), PackedFloat32Array(), "The spacing is too small for a pattern of this size.");
	const int count = size.x * size.y;
	// Scaled so that waves of the wanted length get exactly -1.
	const float scale = 1.0 / (12.0 * (1.0 - Math::cos(Math::TAU / CELLS_PER_WAVE)));
	auto spread = [&](const LocalVector<float> &p_values, LocalVector<float> &r_result) {
		for (int y = 0; y < size.y; y++) {
			const float *row = p_values.ptr() + y * size.x;
			const float *above = p_values.ptr() + (y > 0 ? y - 1 : size.y - 1) * size.x;
			const float *below = p_values.ptr() + (y + 1 < size.y ? y + 1 : 0) * size.x;
			for (int x = 0; x < size.x; x++) {
				const int left = x > 0 ? x - 1 : size.x - 1;
				const int right = x + 1 < size.x ? x + 1 : 0;
				// Nine points, or the grid would show in the pattern.
				r_result[y * size.x + x] = scale * (4.0f * (row[left] + row[right] + above[x] + below[x]) + above[left] + above[right] + below[left] + below[right] - 20.0f * row[x]);
			}
		}
	};
	LocalVector<float> u;
	LocalVector<float> once;
	LocalVector<float> twice;
	u.resize(count);
	once.resize(count);
	twice.resize(count);
	RandomPCG random(p_seed);
	for (float &value : u) {
		value = (random.randf() - 0.5f) * 0.2f;
	}
	for (int step = 0; step < 6000; step++) {
		spread(u, once);
		for (int i = 0; i < count; i++) {
			once[i] += u[i];
		}
		spread(once, twice);
		for (int i = 0; i < count; i++) {
			const float value = u[i];
			u[i] = value + DT * (GROWTH * value - once[i] - twice[i] + spots * value * value - value * value * value);
		}
	}
	float low = u[0];
	float high = u[0];
	for (const float value : u) {
		low = MIN(low, value);
		high = MAX(high, value);
	}
	ERR_FAIL_COND_V(!(high > low), PackedFloat32Array());
	PackedFloat32Array pattern;
	pattern.resize(p_size.x * p_size.y);
	float *w = pattern.ptrw();
	for (int y = 0; y < p_size.y; y++) {
		const double sy = (double)y * size.y / p_size.y;
		const int iy = (int)sy;
		for (int x = 0; x < p_size.x; x++) {
			const double sx = (double)x * size.x / p_size.x;
			const int ix = (int)sx;
			float rows[4];
			for (int i = 0; i < 4; i++) {
				const int row = ((iy + i - 1 + size.y) % size.y) * size.x;
				rows[i] = Math::cubic_interpolate(u[row + ix], u[row + (ix + 1) % size.x], u[row + (ix - 1 + size.x) % size.x], u[row + (ix + 2) % size.x], (float)(sx - ix));
			}
			w[y * p_size.x + x] = CLAMP((Math::cubic_interpolate(rows[1], rows[2], rows[0], rows[3], (float)(sy - iy)) - low) / (high - low), 0.0f, 1.0f);
		}
	}
	return pattern;
}

void MathdotTerrain::_bind_methods() {
	ClassDB::bind_static_method("MathdotTerrain", D_METHOD("carve_rivers", "size", "heights", "steps", "uplift", "strength", "softness", "cell_size"), &MathdotTerrain::carve_rivers, DEFVAL(200), DEFVAL(0.1), DEFVAL(0.1), DEFVAL(0.2), DEFVAL(1.0));
	ClassDB::bind_static_method("MathdotTerrain", D_METHOD("fill_hollows", "size", "heights"), &MathdotTerrain::fill_hollows);
	ClassDB::bind_static_method("MathdotTerrain", D_METHOD("drained_cells", "size", "heights"), &MathdotTerrain::drained_cells);
	ClassDB::bind_static_method("MathdotTerrain", D_METHOD("find_peaks", "size", "heights", "min_prominence"), &MathdotTerrain::find_peaks);
	ClassDB::bind_static_method("MathdotTerrain", D_METHOD("compress_heights", "size", "heights", "max_error"), &MathdotTerrain::compress_heights);
	ClassDB::bind_static_method("MathdotTerrain", D_METHOD("decompress_heights", "data", "level"), &MathdotTerrain::decompress_heights, DEFVAL(0));
	ClassDB::bind_static_method("MathdotTerrain", D_METHOD("skin_pattern", "size", "spacing", "stripes", "seed"), &MathdotTerrain::skin_pattern, DEFVAL(0.0), DEFVAL(0));
}

// MathdotWater

// Below this depth, a cell counts as dry.
static constexpr double DRY = 1e-6;

void MathdotWater::setup(const Vector2i &p_size, double p_cell_size, const PackedFloat32Array &p_ground) {
	ERR_FAIL_COND(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS / 4);
	ERR_FAIL_COND_MSG(!(p_cell_size > 0.0), "The size of the cells must be above 0.");
	const int count = p_size.x * p_size.y;
	ERR_FAIL_COND_MSG(p_ground.size() != count, "There must be a height for each cell.");
	for (const float height : p_ground) {
		ERR_FAIL_COND_MSG(!Math::is_finite(height), "The heights must be finite numbers.");
	}
	size = p_size;
	cell_size = p_cell_size;
	ground.resize(count);
	cells.clear();
	cells.resize(count);
	changes.resize(count);
	for (int i = 0; i < count; i++) {
		ground[i] = p_ground[i];
	}
}

void MathdotWater::fill(double p_height) {
	for (uint32_t i = 0; i < cells.size(); i++) {
		cells[i] = Cell();
		cells[i].depth = MAX(p_height - ground[i], 0.0);
	}
}

void MathdotWater::add_water(const Vector2i &p_cell, double p_depth) {
	ERR_FAIL_COND_MSG(!Rect2i(Vector2i(), size).has_point(p_cell), "The cell is outside of the map.");
	ERR_FAIL_COND(!Math::is_finite(p_depth));
	Cell &cell = cells[p_cell.y * size.x + p_cell.x];
	const double depth = MAX(cell.depth + p_depth, 0.0);
	if (depth < cell.depth) {
		// What is taken out takes its motion along.
		cell.flow[0] *= depth / cell.depth;
		cell.flow[1] *= depth / cell.depth;
	}
	cell.depth = depth;
}

// The flow through the side between two neighbors, or through the edge of the map if one of them is -1.
void MathdotWater::_flow_between(int p_a, int p_b, int p_axis) {
	Cell wall;
	const int inside = p_a >= 0 ? p_a : p_b;
	const Cell &a = p_a >= 0 ? cells[p_a] : wall;
	const Cell &b = p_b >= 0 ? cells[p_b] : wall;
	if (p_a < 0 || p_b < 0) {
		// A mirror image, so that nothing gets through.
		wall = cells[inside];
		wall.flow[p_axis] = -wall.flow[p_axis];
	}
	if (a.depth <= DRY && b.depth <= DRY) {
		return;
	}
	const double ground_a = ground[p_a >= 0 ? p_a : inside];
	const double ground_b = ground[p_b >= 0 ? p_b : inside];
	// The depth at the side is found from the surface and not from the depth, so that a flat surface has no slope.
	const double edge = MAX(ground_a, ground_b);
	const double depth_a = MAX(a.depth + ground_a - edge, 0.0);
	const double depth_b = MAX(b.depth + ground_b - edge, 0.0);
	const double speed_a = a.depth > DRY ? a.flow[p_axis] / a.depth : 0.0;
	const double speed_b = b.depth > DRY ? b.flow[p_axis] / b.depth : 0.0;
	const double side_a = a.depth > DRY ? a.flow[1 - p_axis] / a.depth : 0.0;
	const double side_b = b.depth > DRY ? b.flow[1 - p_axis] / b.depth : 0.0;
	const double fastest = MAX(Math::abs(speed_a) + Math::sqrt(gravity * depth_a), Math::abs(speed_b) + Math::sqrt(gravity * depth_b));
	const double water = 0.5 * (depth_a * speed_a + depth_b * speed_b - fastest * (depth_b - depth_a));
	const double push = 0.5 * (depth_a * speed_a * speed_a + depth_b * speed_b * speed_b + 0.5 * gravity * (depth_a * depth_a + depth_b * depth_b) - fastest * (depth_b * speed_b - depth_a * speed_a));
	const double sideways = 0.5 * (depth_a * speed_a * side_a + depth_b * speed_b * side_b - fastest * (depth_b * side_b - depth_a * side_a));
	if (p_a >= 0) {
		changes[p_a].depth -= water;
		changes[p_a].flow[p_axis] -= push + 0.5 * gravity * (a.depth * a.depth - depth_a * depth_a);
		changes[p_a].flow[1 - p_axis] -= sideways;
	}
	if (p_b >= 0) {
		changes[p_b].depth += water;
		changes[p_b].flow[p_axis] += push + 0.5 * gravity * (b.depth * b.depth - depth_b * depth_b);
		changes[p_b].flow[1 - p_axis] += sideways;
	}
}

double MathdotWater::_get_fastest() const {
	double fastest = 0.0;
	for (const Cell &cell : cells) {
		if (cell.depth > DRY) {
			fastest = MAX(fastest, MAX(Math::abs(cell.flow[0]), Math::abs(cell.flow[1])) / cell.depth + Math::sqrt(gravity * cell.depth));
		}
	}
	return fastest;
}

void MathdotWater::advance(double p_delta) {
	static constexpr int MAX_STEPS = 1000;
	ERR_FAIL_COND_MSG(cells.is_empty(), "Call setup first.");
	ERR_FAIL_COND(!(p_delta >= 0.0) || !Math::is_finite(p_delta));
	double left = p_delta;
	for (int step = 0; step < MAX_STEPS && left > 0.0; step++) {
		// With steps this short, a cell can't lose more water than it has.
		const double longest = 0.25 * cell_size / MAX(_get_fastest(), 1e-9);
		const double delta = longest >= left ? left : MIN(longest, left);
		left -= delta;
		for (Cell &change : changes) {
			change = Cell();
		}
		for (int y = 0; y < size.y; y++) {
			for (int x = 0; x <= size.x; x++) {
				const int i = y * size.x + x;
				_flow_between(x > 0 ? i - 1 : -1, x < size.x ? i : -1, 0);
			}
		}
		for (int y = 0; y <= size.y; y++) {
			for (int x = 0; x < size.x; x++) {
				const int i = y * size.x + x;
				_flow_between(y > 0 ? i - size.x : -1, y < size.y ? i : -1, 1);
			}
		}
		const double scale = delta / cell_size;
		const double slowing = 1.0 / (1.0 + friction * delta);
		for (uint32_t i = 0; i < cells.size(); i++) {
			Cell &cell = cells[i];
			cell.depth = MAX(cell.depth + changes[i].depth * scale, 0.0);
			for (int j = 0; j < 2; j++) {
				cell.flow[j] = cell.depth > DRY ? (cell.flow[j] + changes[i].flow[j] * scale) * slowing : 0.0;
			}
		}
	}
	if (left > 0.0) {
		WARN_PRINT_ONCE("The water is too fast or the cells are too small for this time step, so the water falls behind.");
	}
}

double MathdotWater::get_volume() const {
	double sum = 0.0;
	for (const Cell &cell : cells) {
		sum += cell.depth;
	}
	return sum * cell_size * cell_size;
}

PackedFloat32Array MathdotWater::get_depths() const {
	PackedFloat32Array depths;
	depths.resize(cells.size());
	float *w = depths.ptrw();
	for (uint32_t i = 0; i < cells.size(); i++) {
		w[i] = cells[i].depth;
	}
	return depths;
}

void MathdotWater::set_depths(const PackedFloat32Array &p_depths) {
	ERR_FAIL_COND_MSG(p_depths.size() != (int64_t)cells.size(), "There must be a depth for each cell.");
	for (const float depth : p_depths) {
		ERR_FAIL_COND_MSG(!(depth >= 0.0f) || !Math::is_finite(depth), "Depths can't be negative.");
	}
	for (uint32_t i = 0; i < cells.size(); i++) {
		cells[i] = Cell();
		cells[i].depth = p_depths[i];
	}
}

PackedVector2Array MathdotWater::get_velocities() const {
	PackedVector2Array velocities;
	velocities.resize(cells.size());
	Vector2 *w = velocities.ptrw();
	for (uint32_t i = 0; i < cells.size(); i++) {
		const Cell &cell = cells[i];
		w[i] = cell.depth > DRY ? Vector2(cell.flow[0] / cell.depth, cell.flow[1] / cell.depth) : Vector2();
	}
	return velocities;
}

void MathdotWater::set_gravity(double p_gravity) {
	ERR_FAIL_COND_MSG(!(p_gravity > 0.0), "Gravity must be above 0.");
	gravity = p_gravity;
}

void MathdotWater::set_friction(double p_friction) {
	ERR_FAIL_COND_MSG(!(p_friction >= 0.0), "Friction can't be negative.");
	friction = p_friction;
}

void MathdotWater::_bind_methods() {
	ClassDB::bind_method(D_METHOD("setup", "size", "cell_size", "ground"), &MathdotWater::setup);
	ClassDB::bind_method(D_METHOD("fill", "height"), &MathdotWater::fill);
	ClassDB::bind_method(D_METHOD("add_water", "cell", "depth"), &MathdotWater::add_water);
	ClassDB::bind_method(D_METHOD("advance", "delta"), &MathdotWater::advance);
	ClassDB::bind_method(D_METHOD("get_volume"), &MathdotWater::get_volume);
	ClassDB::bind_method(D_METHOD("get_depths"), &MathdotWater::get_depths);
	ClassDB::bind_method(D_METHOD("set_depths", "depths"), &MathdotWater::set_depths);
	ClassDB::bind_method(D_METHOD("get_velocities"), &MathdotWater::get_velocities);
	ClassDB::bind_method(D_METHOD("set_gravity", "gravity"), &MathdotWater::set_gravity);
	ClassDB::bind_method(D_METHOD("get_gravity"), &MathdotWater::get_gravity);
	ClassDB::bind_method(D_METHOD("set_friction", "friction"), &MathdotWater::set_friction);
	ClassDB::bind_method(D_METHOD("get_friction"), &MathdotWater::get_friction);

	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "gravity"), "set_gravity", "get_gravity");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "friction"), "set_friction", "get_friction");
}

// MathdotWind

void MathdotWind::setup(const Vector2i &p_size, double p_cell_size, const PackedByteArray &p_walls) {
	ERR_FAIL_COND(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS / 4);
	ERR_FAIL_COND_MSG(!(p_cell_size > 0.0), "The size of the cells must be above 0.");
	const int count = p_size.x * p_size.y;
	ERR_FAIL_COND_MSG(p_walls.size() != count, "There must be a number for each cell.");
	size = p_size;
	cell_size = p_cell_size;
	const uint8_t *walls = p_walls.ptr();
	// The sides of cells that wind can go through. Beyond the edge of the map, the wind is free.
	const int across_stride = size.x + 1;
	LocalVector<bool> across_open;
	LocalVector<bool> down_open;
	across_open.resize(across_stride * size.y);
	down_open.resize(size.x * (size.y + 1));
	for (int y = 0; y < size.y; y++) {
		for (int x = 0; x <= size.x; x++) {
			across_open[y * across_stride + x] = !(x > 0 && walls[y * size.x + x - 1]) && !(x < size.x && walls[y * size.x + x]);
		}
	}
	for (int y = 0; y <= size.y; y++) {
		for (int x = 0; x < size.x; x++) {
			down_open[y * size.x + x] = !(y > 0 && walls[(y - 1) * size.x + x]) && !(y < size.y && walls[y * size.x + x]);
		}
	}
	LocalVector<double> diagonal;
	diagonal.resize(count);
	for (int i = 0; i < count; i++) {
		const int x = i % size.x;
		const int y = i / size.x;
		diagonal[i] = (double)across_open[y * across_stride + x] + across_open[y * across_stride + x + 1] + down_open[i] + down_open[i + size.x];
	}
	// What flows out of each cell because of a pressure.
	auto apply = [&](const LocalVector<double> &p_pressure, LocalVector<double> &r_out) {
		for (int y = 0; y < size.y; y++) {
			for (int x = 0; x < size.x; x++) {
				const int i = y * size.x + x;
				double sum = diagonal[i] * p_pressure[i];
				if (x > 0 && across_open[y * across_stride + x]) {
					sum -= p_pressure[i - 1];
				}
				if (x + 1 < size.x && across_open[y * across_stride + x + 1]) {
					sum -= p_pressure[i + 1];
				}
				if (y > 0 && down_open[i]) {
					sum -= p_pressure[i - size.x];
				}
				if (y + 1 < size.y && down_open[i + size.x]) {
					sum -= p_pressure[i + size.x];
				}
				r_out[i] = sum;
			}
		}
	};
	auto dot = [&](const LocalVector<double> &p_a, const LocalVector<double> &p_b) {
		double sum = 0.0;
		for (int i = 0; i < count; i++) {
			sum += p_a[i] * p_b[i];
		}
		return sum;
	};
	LocalVector<double> pressure;
	LocalVector<double> rest;
	LocalVector<double> direction;
	LocalVector<double> applied;
	pressure.resize(count);
	rest.resize(count);
	direction.resize(count);
	applied.resize(count);
	for (int axis = 0; axis < 2; axis++) {
		across[axis].resize(across_open.size());
		down[axis].resize(down_open.size());
		for (uint32_t i = 0; i < across_open.size(); i++) {
			across[axis][i] = axis == 0 && across_open[i] ? 1.0 : 0.0;
		}
		for (uint32_t i = 0; i < down_open.size(); i++) {
			down[axis][i] = axis == 1 && down_open[i] ? 1.0 : 0.0;
		}
		// Find the pressure that pushes away whatever would pile up (the conjugate gradient method).
		for (int i = 0; i < count; i++) {
			const int x = i % size.x;
			const int y = i / size.x;
			pressure[i] = 0.0;
			rest[i] = across[axis][y * across_stride + x] - across[axis][y * across_stride + x + 1] + down[axis][i] - down[axis][i + size.x];
			direction[i] = rest[i];
		}
		double squared = dot(rest, rest);
		const double enough = squared * 1e-26;
		for (int step = 0; step < 20 * (size.x + size.y) + 100 && squared > enough; step++) {
			apply(direction, applied);
			const double curvature = dot(direction, applied);
			if (!(curvature > 0.0)) {
				break;
			}
			const double move = squared / curvature;
			for (int i = 0; i < count; i++) {
				pressure[i] += move * direction[i];
				rest[i] -= move * applied[i];
			}
			const double previous = squared;
			squared = dot(rest, rest);
			for (int i = 0; i < count; i++) {
				direction[i] = rest[i] + direction[i] * (squared / previous);
			}
		}
		for (int y = 0; y < size.y; y++) {
			for (int x = 0; x <= size.x; x++) {
				if (across_open[y * across_stride + x]) {
					across[axis][y * across_stride + x] += (x > 0 ? pressure[y * size.x + x - 1] : 0.0) - (x < size.x ? pressure[y * size.x + x] : 0.0);
				}
			}
		}
		for (int y = 0; y <= size.y; y++) {
			for (int x = 0; x < size.x; x++) {
				if (down_open[y * size.x + x]) {
					down[axis][y * size.x + x] += (y > 0 ? pressure[(y - 1) * size.x + x] : 0.0) - (y < size.y ? pressure[y * size.x + x] : 0.0);
				}
			}
		}
	}
}

Vector2 MathdotWind::sample(const Vector2 &p_position, const Vector2 &p_wind) const {
	ERR_FAIL_COND_V_MSG(across[0].is_empty(), Vector2(), "Call setup() first.");
	const double x = p_position.x / cell_size;
	const double y = p_position.y / cell_size;
	if (!(x >= 0.0 && y >= 0.0 && x < size.x && y < size.y)) {
		return p_wind;
	}
	// Going from one side of the cell to the other in a straight line keeps the wind out of the walls.
	const int cx = (int)x;
	const int cy = (int)y;
	const double fx = x - cx;
	const double fy = y - cy;
	Vector2 result;
	for (int axis = 0; axis < 2; axis++) {
		const int i = cy * (size.x + 1) + cx;
		const int j = cy * size.x + cx;
		result += p_wind[axis] * Vector2(Math::lerp(across[axis][i], across[axis][i + 1], fx), Math::lerp(down[axis][j], down[axis][j + size.x], fy));
	}
	return result;
}

Ref<Image> MathdotWind::make_image() const {
	ERR_FAIL_COND_V_MSG(across[0].is_empty(), Ref<Image>(), "Call setup() first.");
	Ref<Image> image = Image::create_empty(size.x, size.y, false, Image::FORMAT_RGBAH);
	for (int y = 0; y < size.y; y++) {
		for (int x = 0; x < size.x; x++) {
			const Vector2 center = Vector2(x + 0.5, y + 0.5) * cell_size;
			const Vector2 along_x = sample(center, Vector2(1, 0));
			const Vector2 along_y = sample(center, Vector2(0, 1));
			image->set_pixel(x, y, Color(along_x.x, along_x.y, along_y.x, along_y.y));
		}
	}
	return image;
}

void MathdotWind::_bind_methods() {
	ClassDB::bind_method(D_METHOD("setup", "size", "cell_size", "walls"), &MathdotWind::setup);
	ClassDB::bind_method(D_METHOD("sample", "position", "wind"), &MathdotWind::sample);
	ClassDB::bind_method(D_METHOD("make_image"), &MathdotWind::make_image);
}
