/**************************************************************************/
/*  delaunay_2d.h                                                         */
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

#include "core/math/rect2.h"
#include "core/templates/local_vector.h"
#include "core/templates/vector.h"

#include <cfloat>
#include <cmath>

// Incremental (Bowyer-Watson) Delaunay triangulation. Every geometric decision uses the exact sign of a determinant,
// so rounding can never produce overlapping triangles. The area outside the convex hull is covered by "ghost"
// triangles that share one vertex at infinity.
class Delaunay2D {
public:
	struct Triangle {
		int points[3];
		Triangle() {}
		Triangle(int p_a, int p_b, int p_c) {
			points[0] = p_a;
			points[1] = p_b;
			points[2] = p_c;
		}
	};

private:
	static constexpr int GHOST = -1;
	// Fewer points than this are inserted in the given order. More are sorted, so that neighbors are inserted together.
	static constexpr int SORT_MIN_POINTS = 64;

	// The exact value of a sum of doubles, as non-overlapping terms of increasing magnitude.
	// See Shewchuk, "Adaptive Precision Floating-Point Arithmetic and Fast Robust Geometric Predicates".
	struct Expansion {
		LocalVector<double> terms;

		void add(double p_value) {
			double sum = p_value;
			uint32_t count = 0;
			for (uint32_t i = 0; i < terms.size(); i++) {
				const double term = terms[i];
				const double new_sum = sum + term;
				const double term_part = new_sum - sum;
				const double error = (sum - (new_sum - term_part)) + (term - term_part);
				sum = new_sum;
				if (error != 0.0) {
					terms[count++] = error;
				}
			}
			terms.resize(count);
			if (sum != 0.0) {
				terms.push_back(sum);
			}
		}

		void add_product(const Expansion &p_a, const Expansion &p_b, double p_sign = 1.0) {
			for (const double a : p_a.terms) {
				for (const double b : p_b.terms) {
					const double product = a * b;
					add(p_sign * std::fma(a, b, -product));
					add(p_sign * product);
				}
			}
		}

		static Expansion difference(double p_a, double p_b) {
			Expansion result;
			result.add(p_a);
			result.add(-p_b);
			return result;
		}

		int sign() const {
			return terms.is_empty() ? 0 : (terms[terms.size() - 1] > 0.0 ? 1 : -1);
		}
	};

	static int _sign(double p_value) {
		return p_value > 0.0 ? 1 : (p_value < 0.0 ? -1 : 0);
	}

	// 1 if the points turn counter-clockwise (with Y up), -1 if they turn clockwise, 0 if they are exactly aligned.
	static int _orientation(const Vector2 &p_a, const Vector2 &p_b, const Vector2 &p_c) {
		constexpr double EPSILON = DBL_EPSILON * 0.5;
		constexpr double ERROR_BOUND = (3.0 + 16.0 * EPSILON) * EPSILON;

		const double left = ((double)p_a.x - p_c.x) * ((double)p_b.y - p_c.y);
		const double right = ((double)p_a.y - p_c.y) * ((double)p_b.x - p_c.x);
		const double det = left - right;
		if (std::abs(det) > ERROR_BOUND * (std::abs(left) + std::abs(right))) {
			return _sign(det);
		}

		Expansion exact;
		exact.add_product(Expansion::difference(p_a.x, p_c.x), Expansion::difference(p_b.y, p_c.y));
		exact.add_product(Expansion::difference(p_a.y, p_c.y), Expansion::difference(p_b.x, p_c.x), -1.0);
		return exact.sign();
	}

	// Whether p_d is strictly inside the circle through the counter-clockwise triangle p_a, p_b, p_c.
	static bool _is_in_circle(const Vector2 &p_a, const Vector2 &p_b, const Vector2 &p_c, const Vector2 &p_d) {
		constexpr double EPSILON = DBL_EPSILON * 0.5;
		constexpr double ERROR_BOUND = (10.0 + 96.0 * EPSILON) * EPSILON;

		const Vector2 *corners[3] = { &p_a, &p_b, &p_c };
		double x[3], y[3];
		for (int i = 0; i < 3; i++) {
			x[i] = (double)corners[i]->x - p_d.x;
			y[i] = (double)corners[i]->y - p_d.y;
		}
		double det = 0.0;
		double magnitude = 0.0;
		for (int i = 0; i < 3; i++) {
			const int j = (i + 1) % 3;
			const int k = (i + 2) % 3;
			const double lift = x[i] * x[i] + y[i] * y[i];
			const double left = x[j] * y[k];
			const double right = x[k] * y[j];
			det += lift * (left - right);
			magnitude += lift * (std::abs(left) + std::abs(right));
		}
		if (std::abs(det) > ERROR_BOUND * magnitude) {
			return det > 0.0;
		}

		Expansion exact_x[3], exact_y[3];
		for (int i = 0; i < 3; i++) {
			exact_x[i] = Expansion::difference(corners[i]->x, p_d.x);
			exact_y[i] = Expansion::difference(corners[i]->y, p_d.y);
		}
		Expansion exact;
		for (int i = 0; i < 3; i++) {
			const int j = (i + 1) % 3;
			const int k = (i + 2) % 3;
			Expansion lift, minor;
			lift.add_product(exact_x[i], exact_x[i]);
			lift.add_product(exact_y[i], exact_y[i]);
			minor.add_product(exact_x[j], exact_y[k]);
			minor.add_product(exact_x[k], exact_y[j], -1.0);
			exact.add_product(lift, minor);
		}
		return exact.sign() > 0;
	}

	struct Cell {
		int points[3]; // Counter-clockwise. In a ghost triangle, the last one is GHOST.
		int neighbors[3]; // The cell on the other side of the edge opposite to each point.
		int visited_by = -1; // The last point whose cavity includes this cell.

		bool is_ghost() const { return points[2] == GHOST; }
	};

	struct BoundaryEdge {
		int from;
		int to;
		int outer_cell;
		int outer_edge;
	};

	// Whether inserting p_point has to remove the cell.
	static bool _is_in_conflict(const Cell &p_cell, const Vector2 *p_points, const Vector2 &p_point) {
		const Vector2 &a = p_points[p_cell.points[0]];
		const Vector2 &b = p_points[p_cell.points[1]];
		if (!p_cell.is_ghost()) {
			return _is_in_circle(a, b, p_points[p_cell.points[2]], p_point);
		}
		const int side = _orientation(a, b, p_point);
		if (side != 0) {
			return side > 0;
		}
		// On the line through a hull edge. Only a point on the edge itself splits it.
		if (a.x != b.x) {
			return p_point.x > MIN(a.x, b.x) && p_point.x < MAX(a.x, b.x);
		}
		return p_point.y > MIN(a.y, b.y) && p_point.y < MAX(a.y, b.y);
	}

	// Position along a Hilbert curve through a 65536 * 65536 grid.
	static uint32_t _get_hilbert_index(uint32_t p_x, uint32_t p_y) {
		uint32_t index = 0;
		for (uint32_t s = 1u << 15; s > 0; s >>= 1) {
			const uint32_t rx = (p_x & s) ? 1 : 0;
			const uint32_t ry = (p_y & s) ? 1 : 0;
			index += s * s * ((3 * rx) ^ ry);
			if (ry == 0) {
				if (rx == 1) {
					p_x = 65535 - p_x;
					p_y = 65535 - p_y;
				}
				SWAP(p_x, p_y);
			}
		}
		return index;
	}

	static LocalVector<int> _get_insertion_order(const Vector2 *p_points, int p_count, const Rect2 &p_bounds) {
		LocalVector<int> order;
		order.resize(p_count);
		const double size = MAX(p_bounds.size.x, p_bounds.size.y);
		if (p_count < SORT_MIN_POINTS || size <= 0.0) {
			for (int i = 0; i < p_count; i++) {
				order[i] = i;
			}
			return order;
		}
		LocalVector<uint64_t> keys;
		keys.resize(p_count);
		for (int i = 0; i < p_count; i++) {
			const uint32_t x = CLAMP(((double)p_points[i].x - p_bounds.position.x) / size, 0.0, 1.0) * 65535.0;
			const uint32_t y = CLAMP(((double)p_points[i].y - p_bounds.position.y) / size, 0.0, 1.0) * 65535.0;
			keys[i] = ((uint64_t)_get_hilbert_index(x, y) << 32) | (uint32_t)i;
		}
		keys.sort();
		for (int i = 0; i < p_count; i++) {
			order[i] = (int)(keys[i] & 0xFFFFFFFF);
		}
		return order;
	}

public:
	// Returns no triangles if all points are on one line. Of points at the same position, only one is used.
	static Vector<Triangle> triangulate(const Vector<Vector2> &p_points) {
		Vector<Triangle> triangles;

		const int point_count = p_points.size();
		if (point_count <= 2) {
			return triangles;
		}
		const Vector2 *points = p_points.ptr();

		Rect2 bounds(points[0], Size2());
		for (int i = 0; i < point_count; i++) {
			ERR_FAIL_COND_V_MSG(!points[i].is_finite(), triangles, "Can't triangulate points that are not finite.");
			bounds.expand_to(points[i]);
		}

		LocalVector<int> order = _get_insertion_order(points, point_count, bounds);

		// Start with the first three points that make a triangle, moved to the front.
		int second = 1;
		while (second < point_count && points[order[second]] == points[order[0]]) {
			second++;
		}
		int third = second + 1;
		while (third < point_count && _orientation(points[order[0]], points[order[second]], points[order[third]]) == 0) {
			third++;
		}
		if (third >= point_count) {
			return triangles;
		}
		int start[3] = { order[0], order[second], order[third] };
		if (_orientation(points[start[0]], points[start[1]], points[start[2]]) < 0) {
			SWAP(start[1], start[2]);
		}

		LocalVector<Cell> cells;
		cells.reserve(point_count * 2);
		cells.resize(4);
		for (int i = 0; i < 3; i++) {
			const int next = (i + 1) % 3;
			const int previous = (i + 2) % 3;
			cells[0].points[i] = start[i];
			cells[0].neighbors[i] = 1 + i;
			// The ghost across the edge opposite to point i, which sees that edge the other way around.
			Cell &ghost = cells[1 + i];
			ghost.points[0] = start[previous];
			ghost.points[1] = start[next];
			ghost.points[2] = GHOST;
			ghost.neighbors[0] = 1 + previous;
			ghost.neighbors[1] = 1 + next;
			ghost.neighbors[2] = 0;
		}

		// The new cell whose boundary edge starts or ends at a point. The first entry is for GHOST.
		LocalVector<int> cell_from, cell_to;
		cell_from.resize(point_count + 1);
		cell_to.resize(point_count + 1);
		LocalVector<int> cavity;
		LocalVector<BoundaryEdge> boundary;
		int last_cell = 0;

		for (int order_index = 1; order_index < point_count; order_index++) {
			if (order_index == second || order_index == third) {
				continue;
			}
			const int point_index = order[order_index];
			const Vector2 &point = points[point_index];

			// Walk towards the point, to the triangle that contains it or to the ghost triangle in front of it.
			// This always ends, because in a Delaunay triangulation the walk never returns to a triangle.
			int current = last_cell;
			while (!cells[current].is_ghost()) {
				const Cell &cell = cells[current];
				int next = -1;
				for (int i = 0; i < 3 && next == -1; i++) {
					if (_orientation(points[cell.points[(i + 1) % 3]], points[cell.points[(i + 2) % 3]], point) < 0) {
						next = cell.neighbors[i];
					}
				}
				if (next == -1) {
					break;
				}
				current = next;
			}
			if (!cells[current].is_ghost()) {
				const Cell &cell = cells[current];
				if (point == points[cell.points[0]] || point == points[cell.points[1]] || point == points[cell.points[2]]) {
					continue; // Duplicate.
				}
			}

			// Find all cells whose circle contains the point, and the edges around them.
			cavity.clear();
			boundary.clear();
			cavity.push_back(current);
			cells[current].visited_by = point_index;
			for (uint32_t i = 0; i < cavity.size(); i++) {
				const int cell_index = cavity[i];
				for (int j = 0; j < 3; j++) {
					const int outer = cells[cell_index].neighbors[j];
					if (cells[outer].visited_by == point_index) {
						continue;
					}
					if (_is_in_conflict(cells[outer], points, point)) {
						cells[outer].visited_by = point_index;
						cavity.push_back(outer);
						continue;
					}
					BoundaryEdge edge;
					edge.from = cells[cell_index].points[(j + 1) % 3];
					edge.to = cells[cell_index].points[(j + 2) % 3];
					edge.outer_cell = outer;
					edge.outer_edge = 0;
					while (cells[outer].neighbors[edge.outer_edge] != cell_index) {
						edge.outer_edge++;
					}
					boundary.push_back(edge);
				}
			}

			// Connect the point to every edge. This needs two more cells than were removed.
			while (cavity.size() < boundary.size()) {
				cavity.push_back(cells.size());
				cells.push_back(Cell());
			}
			for (uint32_t i = 0; i < boundary.size(); i++) {
				cell_from[boundary[i].from + 1] = cavity[i];
				cell_to[boundary[i].to + 1] = cavity[i];
			}
			for (uint32_t i = 0; i < boundary.size(); i++) {
				const BoundaryEdge &edge = boundary[i];
				const int new_points[3] = { edge.from, edge.to, point_index };
				const int new_neighbors[3] = { cell_from[edge.to + 1], cell_to[edge.from + 1], edge.outer_cell };
				// Rotate, so that GHOST is last.
				const int shift = edge.from == GHOST ? 1 : (edge.to == GHOST ? 2 : 0);
				Cell &cell = cells[cavity[i]];
				for (int j = 0; j < 3; j++) {
					cell.points[j] = new_points[(j + shift) % 3];
					cell.neighbors[j] = new_neighbors[(j + shift) % 3];
				}
				cells[edge.outer_cell].neighbors[edge.outer_edge] = cavity[i];
				if (!cell.is_ghost()) {
					last_cell = cavity[i];
				}
			}
		}

		for (const Cell &cell : cells) {
			if (!cell.is_ghost()) {
				triangles.push_back(Triangle(cell.points[0], cell.points[1], cell.points[2]));
			}
		}
		return triangles;
	}
};
