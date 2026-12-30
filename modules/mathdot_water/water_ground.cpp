/**************************************************************************/
/*  water_ground.cpp                                                      */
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

#include "water_ground.h"

#include "core/math/random_pcg.h"
#include "core/templates/sort_array.h"

static const float FAR_TIME = 1e9;
static const float GRAVITY = 9.81;

void MathdotWaterGround::setup(const Rect2 &p_area, int p_resolution) {
	cell = MAX(p_area.size.x, p_area.size.y) / p_resolution;
	width = CLAMP((int)Math::ceil(p_area.size.x / cell), 4, p_resolution);
	height = CLAMP((int)Math::ceil(p_area.size.y / cell), 4, p_resolution);
	corner = p_area.position;
	const int count = width * height;
	columns.clear();
	columns.resize(count);
	for (Column &column : columns) {
		column = Column();
	}
	level.clear();
	along.clear();
	velocity.clear();
	white.clear();
	arrival.clear();
	openness.clear();
}

// Calls p_do with the index of each column whose middle lies under the triangle, and its weights.
template <typename F>
static void _fill_triangle(const Vector2 &a, const Vector2 &b, const Vector2 &c, int p_width, int p_height, F p_do) {
	const float area = (b - a).cross(c - a);
	if (Math::abs(area) < 1e-9f) {
		return;
	}
	const int x0 = MAX(0, (int)Math::floor(MIN(a.x, MIN(b.x, c.x)) - 0.5f));
	const int x1 = MIN(p_width - 1, (int)Math::ceil(MAX(a.x, MAX(b.x, c.x)) - 0.5f));
	const int y0 = MAX(0, (int)Math::floor(MIN(a.y, MIN(b.y, c.y)) - 0.5f));
	const int y1 = MIN(p_height - 1, (int)Math::ceil(MAX(a.y, MAX(b.y, c.y)) - 0.5f));
	const float inv = 1.0f / area;
	const float tolerance = -1e-4f;
	for (int y = y0; y <= y1; y++) {
		for (int x = x0; x <= x1; x++) {
			const Vector2 p(x + 0.5f, y + 0.5f);
			const float wb = (p - a).cross(c - a) * inv;
			const float wc = (b - a).cross(p - a) * inv;
			const float wa = 1.0f - wb - wc;
			if (wa >= tolerance && wb >= tolerance && wc >= tolerance) {
				p_do(y * p_width + x, wa, wb, wc);
			}
		}
	}
}

void MathdotWaterGround::add_river_face(const Vector3 p_points[3], const float p_along[3]) {
	if (level.is_empty()) {
		level.resize(columns.size());
		along.resize(columns.size());
		for (uint32_t i = 0; i < level.size(); i++) {
			level[i] = Math::NaN;
			along[i] = 0.0f;
		}
	}
	Vector2 q[3];
	for (int i = 0; i < 3; i++) {
		q[i] = (Vector2(p_points[i].x, p_points[i].z) - corner) / cell;
	}
	_fill_triangle(q[0], q[1], q[2], width, height, [&](int i, float wa, float wb, float wc) {
		level[i] = p_points[0].y * wa + p_points[1].y * wb + p_points[2].y * wc;
		along[i] = p_along[0] * wa + p_along[1] * wb + p_along[2] * wc;
	});
}

void MathdotWaterGround::add_face(const Face3 &p_face) {
	Vector2 q[3];
	for (int i = 0; i < 3; i++) {
		q[i] = (Vector2(p_face.vertex[i].x, p_face.vertex[i].z) - corner) / cell;
	}
	const bool up = p_face.get_plane().normal.y > 0.0f;
	_fill_triangle(q[0], q[1], q[2], width, height, [&](int i, float wa, float wb, float wc) {
		const float water = level.is_empty() ? 0.0f : level[i];
		if (Math::is_nan(water)) {
			return;
		}
		const float y = p_face.vertex[0].y * wa + p_face.vertex[1].y * wb + p_face.vertex[2].y * wc - water;
		Column &column = columns[i];
		if (y > 0.0f) {
			if (y < column.above) {
				column.above = y;
				column.above_faces_up = up;
			}
		} else {
			column.below = MAX(column.below, y);
		}
	});
}

void MathdotWaterGround::solve_depth(float p_default_depth, bool p_land_outside_level) {
	depth.resize(columns.size());
	for (uint32_t i = 0; i < columns.size(); i++) {
		const Column &column = columns[i];
		if (p_land_outside_level && !level.is_empty() && Math::is_nan(level[i])) {
			depth[i] = -1.0f;
		} else if (column.above < 1e19f && column.above_faces_up) {
			// The first thing above the water faces up, so the water's level is inside something solid.
			// Under a pier or a bridge it faces down, and there the water goes on.
			depth[i] = -column.above;
		} else if (column.below > -1e19f) {
			depth[i] = -column.below;
		} else {
			depth[i] = p_default_depth;
		}
	}
}

// Fast marching: Sethian 1996. Solves |gradient of time| = slowness outward from the known cells.
void MathdotWaterGround::_march(LocalVector<float> &r_time, const LocalVector<float> &p_slowness) const {
	struct Entry {
		float time;
		int index;
		bool operator<(const Entry &p_other) const { return time > p_other.time; } // Smallest first.
	};
	LocalVector<Entry> heap;
	SortArray<Entry> sorter;
	LocalVector<uint8_t> done;
	done.resize(r_time.size());
	for (uint32_t i = 0; i < r_time.size(); i++) {
		done[i] = 0;
		if (r_time[i] < FAR_TIME) {
			heap.push_back({ r_time[i], (int)i });
		}
	}
	sorter.make_heap(0, heap.size(), heap.ptr());
	const int dx[4] = { 1, -1, 0, 0 };
	const int dy[4] = { 0, 0, 1, -1 };
	while (!heap.is_empty()) {
		const Entry entry = heap[0];
		sorter.pop_heap(0, heap.size(), heap.ptr());
		heap.resize(heap.size() - 1);
		if (done[entry.index]) {
			continue;
		}
		done[entry.index] = 1;
		const int x = entry.index % width;
		const int y = entry.index / width;
		for (int i = 0; i < 4; i++) {
			const int nx = x + dx[i];
			const int ny = y + dy[i];
			if (nx < 0 || ny < 0 || nx >= width || ny >= height) {
				continue;
			}
			const int n = _at(nx, ny);
			const float slow = p_slowness[n] * cell;
			if (done[n] || slow >= FAR_TIME) {
				continue;
			}
			float a = FAR_TIME;
			float b = FAR_TIME;
			if (nx > 0 && done[n - 1]) {
				a = r_time[n - 1];
			}
			if (nx < width - 1 && done[n + 1]) {
				a = MIN(a, r_time[n + 1]);
			}
			if (ny > 0 && done[n - width]) {
				b = r_time[n - width];
			}
			if (ny < height - 1 && done[n + width]) {
				b = MIN(b, r_time[n + width]);
			}
			float time;
			if (Math::abs(a - b) >= slow) {
				time = MIN(a, b) + slow;
			} else {
				time = 0.5f * (a + b + Math::sqrt(2.0f * slow * slow - (a - b) * (a - b)));
			}
			if (time < r_time[n]) {
				r_time[n] = time;
				heap.push_back({ time, n });
				sorter.push_heap(0, heap.size() - 1, 0, heap[heap.size() - 1], heap.ptr());
			}
		}
	}
}

void MathdotWaterGround::solve_shore() {
	shore.resize(depth.size());
	LocalVector<float> slowness;
	slowness.resize(depth.size());
	for (int y = 0; y < height; y++) {
		for (int x = 0; x < width; x++) {
			const int i = _at(x, y);
			slowness[i] = 1.0f;
			shore[i] = FAR_TIME;
			const float d = depth[i];
			// Where the depth crosses zero between two cells is known better than to one cell.
			float gx = FAR_TIME;
			float gy = FAR_TIME;
			const auto cross = [&](int p_other, float &r_best) {
				const float o = depth[p_other];
				if ((o > 0.0f) != (d > 0.0f)) {
					r_best = MIN(r_best, cell * Math::abs(d) / MAX(Math::abs(d) + Math::abs(o), 1e-6f));
				}
			};
			if (x > 0) {
				cross(i - 1, gx);
			}
			if (x < width - 1) {
				cross(i + 1, gx);
			}
			if (y > 0) {
				cross(i - width, gy);
			}
			if (y < height - 1) {
				cross(i + width, gy);
			}
			if (gx < FAR_TIME && gy < FAR_TIME) {
				shore[i] = gx * gy / MAX(Math::sqrt(gx * gx + gy * gy), 1e-6f);
			} else if (gx < FAR_TIME || gy < FAR_TIME) {
				shore[i] = MIN(gx, gy);
			}
		}
	}
	_march(shore, slowness);
	for (uint32_t i = 0; i < shore.size(); i++) {
		shore[i] = MIN(shore[i], 1000.0f);
		if (depth[i] <= 0.0f) {
			shore[i] = -shore[i];
		}
	}
}

void MathdotWaterGround::solve_swell(const Vector2 &p_direction, float p_period) {
	const float omega = Math::TAU / MAX(p_period, 0.5f);
	const float k0 = omega * omega / GRAVITY;
	const float deep_speed = omega / k0;
	LocalVector<float> slowness;
	slowness.resize(depth.size());
	arrival.resize(depth.size());
	for (int y = 0; y < height; y++) {
		for (int x = 0; x < width; x++) {
			const int i = _at(x, y);
			arrival[i] = FAR_TIME;
			if (depth[i] <= 0.0f) {
				slowness[i] = FAR_TIME;
				continue;
			}
			// Speed of a wave with this period over this depth: Eckart 1952.
			const float d = MAX(depth[i], 0.15f);
			slowness[i] = 1.0f / (deep_speed * Math::sqrt(Math::tanh(k0 * d)));
			if (x == 0 || y == 0 || x == width - 1 || y == height - 1) {
				arrival[i] = (Vector2(x + 0.5f, y + 0.5f) * cell).dot(p_direction) / deep_speed;
			}
		}
	}
	_march(arrival, slowness);
	// Carry the last values onto the land, so that nothing jumps at the waterline.
	for (int pass = 0; pass < 6; pass++) {
		LocalVector<float> next(arrival);
		for (int y = 1; y < height - 1; y++) {
			for (int x = 1; x < width - 1; x++) {
				const int i = _at(x, y);
				if (arrival[i] < FAR_TIME) {
					continue;
				}
				float sum = 0.0f;
				int count = 0;
				for (int n : { i - 1, i + 1, i - width, i + width }) {
					if (arrival[n] < FAR_TIME) {
						sum += arrival[n];
						count++;
					}
				}
				if (count > 0) {
					next[i] = sum / count;
				}
			}
		}
		arrival = std::move(next);
	}
	for (float &t : arrival) {
		if (t >= FAR_TIME) {
			t = 0.0f;
		}
	}
}

// How much of the wind's side a place can see across open water. Behind a breakwater it is little.
void MathdotWaterGround::solve_openness(const Vector2 &p_direction) {
	openness.resize(depth.size());
	const int block = MAX(1, MAX(width, height) / 160);
	const int cw = (width + block - 1) / block;
	const int ch = (height + block - 1) / block;
	LocalVector<float> coarse;
	coarse.resize(cw * ch);
	const int RAYS = 15;
	for (int cy = 0; cy < ch; cy++) {
		for (int cx = 0; cx < cw; cx++) {
			const Vector2 start = Vector2((cx + 0.5f) * block, (cy + 0.5f) * block);
			float sum = 0.0f;
			float total = 0.0f;
			for (int r = 0; r < RAYS; r++) {
				const float angle = Math::lerp(-1.35f, 1.35f, r / float(RAYS - 1));
				const Vector2 dir = (-p_direction).rotated(angle);
				const float weight = Math::cos(angle) * Math::cos(angle);
				total += weight;
				Vector2 p = start;
				bool open = true;
				while (true) {
					const int x = (int)Math::floor(p.x);
					const int y = (int)Math::floor(p.y);
					if (x < 0 || y < 0 || x >= width || y >= height) {
						break;
					}
					if (depth[_at(x, y)] <= 0.0f) {
						open = false;
						break;
					}
					p += dir * 0.8f;
				}
				if (open) {
					sum += weight;
				}
			}
			coarse[cy * cw + cx] = sum / total;
		}
	}
	// Waves also bend around corners a little, so blur what the straight rays found.
	for (int pass = 0; pass < 3; pass++) {
		LocalVector<float> next(coarse);
		for (int y = 0; y < ch; y++) {
			for (int x = 0; x < cw; x++) {
				const int px = MIN(width - 1, x * block + block / 2);
				const int py = MIN(height - 1, y * block + block / 2);
				if (depth[_at(px, py)] <= 0.0f) {
					continue;
				}
				float sum = 0.0f;
				float total = 0.0f;
				for (int oy = -1; oy <= 1; oy++) {
					for (int ox = -1; ox <= 1; ox++) {
						const int nx = x + ox;
						const int ny = y + oy;
						if (nx < 0 || ny < 0 || nx >= cw || ny >= ch) {
							continue;
						}
						if (depth[_at(MIN(width - 1, nx * block + block / 2), MIN(height - 1, ny * block + block / 2))] <= 0.0f) {
							continue;
						}
						sum += coarse[ny * cw + nx];
						total += 1.0f;
					}
				}
				next[y * cw + x] = total > 0.0f ? sum / total : 0.0f;
			}
		}
		coarse = std::move(next);
	}
	for (int y = 0; y < height; y++) {
		for (int x = 0; x < width; x++) {
			const float fx = CLAMP((x + 0.5f) / block - 0.5f, 0.0f, cw - 1.0f);
			const float fy = CLAMP((y + 0.5f) / block - 0.5f, 0.0f, ch - 1.0f);
			const int x0 = MIN((int)fx, cw - 1);
			const int y0 = MIN((int)fy, ch - 1);
			const int x1 = MIN(x0 + 1, cw - 1);
			const int y1 = MIN(y0 + 1, ch - 1);
			const float a = Math::lerp(coarse[y0 * cw + x0], coarse[y0 * cw + x1], fx - x0);
			const float b = Math::lerp(coarse[y1 * cw + x0], coarse[y1 * cw + x1], fx - x0);
			openness[_at(x, y)] = Math::lerp(a, b, fy - y0);
		}
	}
}

// A steady river: friction balances the slope (Manning), so the flow through a place is
// depth^(5/3) times the slope of the water's head, and what flows in flows out. The current then
// finds its own way around rocks.
void MathdotWaterGround::solve_flow(float p_speed) {
	const int count = width * height;
	velocity.resize(count);
	white.resize(count);
	for (int i = 0; i < count; i++) {
		velocity[i] = Vector2();
		white[i] = 0.0f;
	}
	if (along.is_empty()) {
		return;
	}
	LocalVector<float> carry; // depth^(5/3)
	LocalVector<float> head;
	LocalVector<uint8_t> kind; // 0: no water, 1: unknown, 2: fixed
	carry.resize(count);
	head.resize(count);
	kind.resize(count);
	for (int i = 0; i < count; i++) {
		const bool wet = depth[i] > 0.03f && !Math::is_nan(level[i]);
		kind[i] = !wet ? 0 : ((along[i] < 0.01f || along[i] > 0.99f) ? 2 : 1);
		carry[i] = wet ? Math::pow(MIN(depth[i], 6.0f), 5.0f / 3.0f) : 0.0f;
		head[i] = 1.0f - along[i];
	}
	const auto link = [&](int a, int b) -> float {
		return kind[a] && kind[b] ? 2.0f * carry[a] * carry[b] / (carry[a] + carry[b]) : 0.0f;
	};
	const auto apply = [&](const LocalVector<float> &p_x, LocalVector<float> &r_y, bool p_fixed) {
		for (int y = 1; y < height - 1; y++) {
			for (int x = 1; x < width - 1; x++) {
				const int i = _at(x, y);
				r_y[i] = 0.0f;
				if (kind[i] != 1) {
					continue;
				}
				float sum = 0.0f;
				for (int n : { i - 1, i + 1, i - width, i + width }) {
					const float w = link(i, n);
					if (w > 0.0f) {
						sum += w * (p_x[i] - ((kind[n] == 2 && !p_fixed) ? 0.0f : p_x[n]));
					}
				}
				r_y[i] = sum;
			}
		}
	};
	// Conjugate gradients with the diagonal as a helper.
	LocalVector<float> r, z, p, q, diagonal;
	for (LocalVector<float> *v : { &r, &z, &p, &q, &diagonal }) {
		v->resize(count);
		for (float &f : *v) {
			f = 0.0f;
		}
	}
	apply(head, r, true);
	double rz = 0.0;
	for (int y = 1; y < height - 1; y++) {
		for (int x = 1; x < width - 1; x++) {
			const int i = _at(x, y);
			if (kind[i] != 1) {
				continue;
			}
			diagonal[i] = link(i, i - 1) + link(i, i + 1) + link(i, i - width) + link(i, i + width);
			r[i] = -r[i];
			z[i] = diagonal[i] > 0.0f ? r[i] / diagonal[i] : 0.0f;
			p[i] = z[i];
			rz += double(r[i]) * z[i];
		}
	}
	const double first = rz;
	for (int step = 0; step < 1500 && rz > first * 1e-8 && rz > 1e-20; step++) {
		apply(p, q, false);
		double pq = 0.0;
		for (int i = 0; i < count; i++) {
			pq += double(p[i]) * q[i];
		}
		if (pq <= 0.0) {
			break;
		}
		const float a = rz / pq;
		double next = 0.0;
		for (int i = 0; i < count; i++) {
			if (kind[i] != 1 || diagonal[i] <= 0.0f) {
				continue;
			}
			head[i] += a * p[i];
			r[i] -= a * q[i];
			z[i] = r[i] / diagonal[i];
			next += double(r[i]) * z[i];
		}
		const float b = next / rz;
		rz = next;
		for (int i = 0; i < count; i++) {
			p[i] = z[i] + b * p[i];
		}
	}

	double sum = 0.0;
	double sum_weight = 0.0;
	for (int y = 1; y < height - 1; y++) {
		for (int x = 1; x < width - 1; x++) {
			const int i = _at(x, y);
			if (!kind[i]) {
				continue;
			}
			const auto slope = [&](int a, int b) -> float {
				float s = 0.0f;
				int parts = 0;
				if (kind[a]) {
					s += head[i] - head[a];
					parts++;
				}
				if (kind[b]) {
					s += head[b] - head[i];
					parts++;
				}
				return parts ? s / 2.0f : 0.0f; // A wall on one side also halves the flow toward it.
			};
			const float w = Math::pow(MIN(depth[i], 6.0f), 2.0f / 3.0f);
			velocity[i] = -Vector2(slope(i - 1, i + 1), slope(i - width, i + width)) * w;
			sum += velocity[i].length();
			sum_weight += 1.0;
		}
	}
	if (sum <= 0.0) {
		return;
	}
	const float scale = p_speed / (sum / sum_weight);
	for (Vector2 &v : velocity) {
		// Real rivers raise their level before a shallow stretch, which this doesn't. So keep the extremes closer together.
		const float ratio = v.length() * scale / MAX(p_speed, 0.01f);
		if (ratio > 1e-4f) {
			v *= scale * MIN(Math::pow(ratio, -0.4f), 3.0f);
		}
	}

	// White water is made where the current outruns its own waves or is torn sideways, and drifts down from there.
	LocalVector<float> source;
	source.resize(count);
	for (int i = 0; i < count; i++) {
		source[i] = 0.0f;
	}
	for (int y = 1; y < height - 1; y++) {
		for (int x = 1; x < width - 1; x++) {
			const int i = _at(x, y);
			if (!kind[i]) {
				continue;
			}
			const float speed = velocity[i].length();
			const float froude = speed / Math::sqrt(GRAVITY * MAX(depth[i], 0.05f));
			float shear = 0.0f; // How much the speed changes within a meter, compared with the river's speed.
			for (int n : { i - 1, i + 1, i - width, i + width }) {
				if (kind[n]) {
					shear = MAX(shear, Math::abs(velocity[n].length() - speed) / (cell * MAX(p_speed, 0.1f)));
				}
			}
			const float rapids = Math::smoothstep(0.75f, 1.9f, froude) * Math::smoothstep(0.05f, 0.25f, depth[i]);
			const float torn = Math::smoothstep(2.0f, 6.0f, shear) * Math::smoothstep(0.8f, 1.8f, speed / MAX(p_speed, 0.1f));
			source[i] = MAX(rapids * 0.8f, torn * 0.85f);
		}
	}
	for (int y = 1; y < height - 1; y++) {
		for (int x = 1; x < width - 1; x++) {
			const int i = _at(x, y);
			if (!kind[i]) {
				continue;
			}
			Vector2 p2(x + 0.5f, y + 0.5f);
			float best = source[i];
			float age = 0.0f;
			for (int step = 0; step < 48; step++) {
				const int px = (int)p2.x;
				const int py = (int)p2.y;
				if (px < 1 || py < 1 || px >= width - 1 || py >= height - 1 || !kind[_at(px, py)]) {
					break;
				}
				const Vector2 v = velocity[_at(px, py)];
				const float speed = v.length();
				if (speed < 0.02f) {
					break;
				}
				best = MAX(best, source[_at(px, py)] * Math::exp(-age / 1.1f));
				p2 -= v / speed;
				age += cell / speed;
			}
			white[i] = best;
		}
	}
}

Vector4 MathdotWaterGround::get_rect() const {
	return Vector4(corner.x, corner.y, 1.0f / (width * cell), 1.0f / (height * cell));
}

Ref<Image> MathdotWaterGround::get_bed_image() const {
	PackedByteArray bytes;
	bytes.resize(width * height * 16);
	float *w = (float *)bytes.ptrw();
	for (int i = 0; i < width * height; i++) {
		*w++ = depth[i];
		*w++ = shore.is_empty() ? 1000.0f : shore[i];
		*w++ = arrival.is_empty() ? 0.0f : arrival[i];
		*w++ = openness.is_empty() ? 1.0f : openness[i];
	}
	return Image::create_from_data(width, height, false, Image::FORMAT_RGBAF, bytes);
}

Ref<Image> MathdotWaterGround::get_flow_image() const {
	Ref<Image> image = Image::create_empty(width, height, false, Image::FORMAT_RGBAH);
	for (int y = 0; y < height; y++) {
		for (int x = 0; x < width; x++) {
			const int i = _at(x, y);
			image->set_pixel(x, y, velocity.is_empty() ? Color(0, 0, 0, 0) : Color(velocity[i].x, velocity[i].y, white[i], 1.0f));
		}
	}
	return image;
}

float MathdotWaterGround::get_depth_at(const Vector2 &p_point) const {
	const Vector2 p = (p_point - corner) / cell;
	const int x = CLAMP((int)p.x, 0, width - 1);
	const int y = CLAMP((int)p.y, 0, height - 1);
	return depth[_at(x, y)];
}

Vector2 MathdotWaterGround::get_velocity_at(const Vector2 &p_point) const {
	const Vector2 p = (p_point - corner) / cell;
	if (velocity.is_empty() || p.x < 0 || p.y < 0 || p.x >= width || p.y >= height) {
		return Vector2();
	}
	return velocity[_at((int)p.x, (int)p.y)];
}

// ---------------------------------------------------------------- pattern

struct MathdotWaterCells {
	int side;
	LocalVector<Vector2> points;

	MathdotWaterCells(int p_side, uint64_t p_seed) {
		side = p_side;
		RandomPCG random(p_seed);
		points.resize(side * side);
		for (Vector2 &p : points) {
			p = Vector2(random.randf(), random.randf());
		}
	}

	// Distance to the closest point and to the border between the two closest ones.
	Vector2 at(Vector2 p) const {
		p *= side;
		const Vector2 base = p.floor();
		const Vector2 f = p - base;
		float best = 1e9;
		Vector2 closest;
		int cx = 0;
		int cy = 0;
		for (int pass = 0; pass < 2; pass++) {
			float border = 1e9;
			for (int y = -2; y <= 2; y++) {
				for (int x = -2; x <= 2; x++) {
					const int ix = Math::posmod((int)base.x + x, side);
					const int iy = Math::posmod((int)base.y + y, side);
					const Vector2 to = Vector2(x, y) + points[iy * side + ix] - f;
					if (pass == 0) {
						if (to.length_squared() < best) {
							best = to.length_squared();
							closest = to;
							cx = x;
							cy = y;
						}
					} else if (x != cx || y != cy) {
						const Vector2 between = to - closest;
						const float length = between.length();
						if (length > 1e-5f) {
							border = MIN(border, (closest + to).dot(between) / (2.0f * length));
						}
					}
				}
			}
			if (pass == 1) {
				return Vector2(Math::sqrt(best), border);
			}
		}
		return Vector2();
	}
};

struct MathdotWaterNoise {
	int side;
	LocalVector<float> values;

	MathdotWaterNoise(int p_side, uint64_t p_seed) {
		side = p_side;
		RandomPCG random(p_seed);
		values.resize(side * side);
		for (float &v : values) {
			v = random.randf();
		}
	}

	float at(Vector2 p) const {
		p *= side;
		const int x = (int)Math::floor(p.x);
		const int y = (int)Math::floor(p.y);
		Vector2 f = p - Vector2(x, y);
		f = f * f * f * (f * (f * 6.0f - Vector2(15, 15)) + Vector2(10, 10));
		const auto v = [&](int ix, int iy) { return values[Math::posmod(iy, side) * side + Math::posmod(ix, side)]; };
		return Math::lerp(Math::lerp(v(x, y), v(x + 1, y), f.x), Math::lerp(v(x, y + 1), v(x + 1, y + 1), f.x), f.y);
	}
};

static void _rank(LocalVector<float> &r_values) {
	struct Item {
		float value;
		uint32_t index;
		bool operator<(const Item &p_other) const { return value < p_other.value; }
	};
	LocalVector<Item> items;
	items.resize(r_values.size());
	for (uint32_t i = 0; i < r_values.size(); i++) {
		items[i] = { r_values[i], i };
	}
	SortArray<Item> sorter;
	sorter.sort(items.ptr(), items.size());
	for (uint32_t i = 0; i < items.size(); i++) {
		r_values[items[i].index] = i / float(items.size() - 1);
	}
}

Ref<Image> mathdot_water_make_pattern(int p_size) {
	const int count = p_size * p_size;
	LocalVector<float> lace, net, slow;
	lace.resize(count);
	net.resize(count);
	slow.resize(count);
	const MathdotWaterCells big(7, 11), middle(17, 12), small(41, 13), drawn(6, 14);
	const MathdotWaterNoise bend_x(5, 21), bend_y(5, 22), bend_x2(13, 23), bend_y2(13, 24);
	const MathdotWaterNoise n1(4, 31), n2(9, 32), n3(19, 33), n4(37, 34);
	for (int y = 0; y < p_size; y++) {
		for (int x = 0; x < p_size; x++) {
			const int i = y * p_size + x;
			const Vector2 p = (Vector2(x, y) + Vector2(0.5f, 0.5f)) / p_size;
			const Vector2 bent = p + Vector2(bend_x.at(p) - 0.5f, bend_y.at(p) - 0.5f) * 0.12f + Vector2(bend_x2.at(p) - 0.5f, bend_y2.at(p) - 0.5f) * 0.035f;
			// Foam is a net of bubble walls inside a net of bubble walls.
			const float a = big.at(bent).y;
			const float b = middle.at(bent).y;
			const float c = small.at(p).y;
			lace[i] = Math::sqrt(MAX(a, 0.0f)) * 1.0f + Math::sqrt(MAX(b, 0.0f)) * 0.7f + Math::sqrt(MAX(c, 0.0f)) * 0.35f + n2.at(p) * 0.5f;
			const Vector2 soft = p + Vector2(bend_x.at(p) - 0.5f, bend_y.at(p) - 0.5f) * 0.07f;
			net[i] = drawn.at(soft).y;
			slow[i] = n1.at(p) * 0.5f + n2.at(p) * 0.27f + n3.at(p) * 0.15f + n4.at(p) * 0.08f;
		}
	}
	_rank(lace);
	_rank(slow);
	Ref<Image> image = Image::create_empty(p_size, p_size, false, Image::FORMAT_RGBA8);
	for (int y = 0; y < p_size; y++) {
		for (int x = 0; x < p_size; x++) {
			const int i = y * p_size + x;
			image->set_pixel(x, y, Color(lace[i], CLAMP(net[i], 0.0f, 1.0f), slow[i], 1.0f));
		}
	}
	image->generate_mipmaps();
	return image;
}
