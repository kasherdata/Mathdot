/**************************************************************************/
/*  mathdot_shapes.cpp                                                    */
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


#include "mathdot_shapes.h"

#include "mathdot_tile_symmetry.h"

#include "core/object/class_db.h"

// The logarithm of sinh(x) / x, without overflow and exact near 0.
static double log_sinhc(double p_x) {
	if (p_x < 0.02) {
		const double squared = p_x * p_x;
		return squared / 6.0 - squared * squared / 180.0;
	}
	return p_x + Math::log1p(-Math::exp(-2.0 * p_x)) - Math::log(2.0 * p_x);
}

PackedVector3Array MathdotShapes::hanging_cable(const Vector3 &p_from, const Vector3 &p_to, double p_length, int p_point_count, const Vector3 &p_down) {
	PackedVector3Array points;
	ERR_FAIL_COND_V(p_point_count < 2, points);
	ERR_FAIL_COND_V(!p_from.is_finite() || !p_to.is_finite() || !Math::is_finite(p_length), points);
	ERR_FAIL_COND_V_MSG(!p_down.is_finite() || p_down.is_zero_approx(), points, "The way down can't be zero.");
	points.resize(p_point_count);
	Vector3 *w = points.ptrw();
	const Vector3 up = -p_down.normalized();
	const Vector3 gap = p_to - p_from;
	const double rise = up.dot(gap);
	const Vector3 flat = gap - up * rise;
	const double width = flat.length();
	const double distance = Math::sqrt(rise * rise + width * width);
	const int last = p_point_count - 1;
	if (p_length <= distance * (1.0 + 1e-9) || p_length <= 0.0) {
		// It is tight.
		for (int i = 0; i <= last; i++) {
			w[i] = p_from.lerp(p_to, (double)i / last);
		}
		return points;
	}
	if (width < p_length * 1e-6) {
		// It hangs straight down and comes back up.
		const double lowest = (p_length - rise) * 0.5;
		for (int i = 0; i <= last; i++) {
			const double along = p_length * i / last;
			w[i] = p_from + flat * ((double)i / last) + up * (along < lowest ? -along : along - 2.0 * lowest);
		}
		w[last] = p_to;
		return points;
	}
	// A cable hangs in the shape of cosh. Find the one that is as long as asked, with Newton's method.
	const double wanted = 0.5 * Math::log((p_length - rise) * (p_length + rise)) - Math::log(width);
	double x = wanted < 1.0 ? Math::sqrt(6.0 * MAX(wanted, 0.0)) : wanted + Math::log(2.0 * wanted + 2.0);
	for (int i = 0; i < 30 && x > 0.0; i++) {
		const double slope = x < 0.02 ? x / 3.0 : 1.0 / Math::tanh(x) - 1.0 / x;
		const double change = (log_sinhc(x) - wanted) / slope;
		x = MAX(x - change, x * 0.1);
		if (Math::abs(change) < 1e-15 * x) {
			break;
		}
	}
	if (x < 1e-7) {
		x = 1e-7;
	}
	const double a = width / (2.0 * x);
	const double middle = width * 0.5 - a * Math::atanh(rise / p_length);
	const double start = Math::sinh(-middle / a);
	const double start_height = Math::sqrt(1.0 + start * start);
	for (int i = 0; i <= last; i++) {
		// Points at equal distances along the cable.
		const double here = start + p_length * i / last / a;
		const double along = middle + a * Math::asinh(here);
		// The same as sqrt(1 + here^2) - start_height, but it stays exact for cables that are nearly tight.
		const double height = a * (here - start) * (here + start) / (Math::sqrt(1.0 + here * here) + start_height);
		w[i] = p_from + flat * (along / width) + up * height;
	}
	w[0] = p_from;
	w[last] = p_to;
	return points;
}

int MathdotShapes::count_links(const PackedVector3Array &p_loop_a, const PackedVector3Array &p_loop_b) {
	const int count_a = p_loop_a.size();
	const int count_b = p_loop_b.size();
	if (count_a < 3 || count_b < 3) {
		return 0;
	}
	struct Exact {
		double x, y, z;
		Exact(const Vector3 &p_a, const Vector3 &p_b) :
				x((double)p_b.x - p_a.x), y((double)p_b.y - p_a.y), z((double)p_b.z - p_a.z) {}
		double dot(const Exact &p_v) const { return x * p_v.x + y * p_v.y + z * p_v.z; }
		double length() const { return Math::sqrt(dot(*this)); }
		// How much space the three vectors span, with a sign.
		static double span(const Exact &p_a, const Exact &p_b, const Exact &p_c) {
			return p_a.x * (p_b.y * p_c.z - p_b.z * p_c.y) + p_a.y * (p_b.z * p_c.x - p_b.x * p_c.z) + p_a.z * (p_b.x * p_c.y - p_b.y * p_c.x);
		}
	};
	// The formula of Gauss, as the solid angle that each two pieces make.
	double sum = 0.0;
	for (int i = 0; i < count_a; i++) {
		const Vector3 &a0 = p_loop_a[i];
		const Vector3 &a1 = p_loop_a[(i + 1) % count_a];
		for (int j = 0; j < count_b; j++) {
			const Vector3 &b0 = p_loop_b[j];
			const Vector3 &b1 = p_loop_b[(j + 1) % count_b];
			const Exact a(a0, b0);
			const Exact b(a1, b0);
			const Exact c(a1, b1);
			const Exact d(a0, b1);
			const double la = a.length();
			const double lb = b.length();
			const double lc = c.length();
			const double ld = d.length();
			sum += Math::atan2(Exact::span(a, b, c), la * lb * lc + a.dot(b) * lc + b.dot(c) * la + c.dot(a) * lb);
			sum += Math::atan2(Exact::span(a, c, d), la * lc * ld + a.dot(c) * ld + c.dot(d) * la + d.dot(a) * lc);
		}
	}
	return (int)Math::round(sum / Math::TAU);
}

int MathdotShapes::find_die_face(const PackedVector3Array &p_faces, const Basis &p_basis, const Vector3 &p_up) {
	int best = -1;
	double highest = -Math::INF;
	for (int i = 0; i < p_faces.size(); i++) {
		const double height = p_basis.xform(p_faces[i].normalized()).dot(p_up);
		if (height > highest) {
			highest = height;
			best = i;
		}
	}
	return best;
}

Basis MathdotShapes::turn_die(const PackedVector3Array &p_faces, int p_landed, int p_wanted) {
	ERR_FAIL_INDEX_V(p_landed, p_faces.size(), Basis());
	ERR_FAIL_INDEX_V(p_wanted, p_faces.size(), Basis());
	if (p_landed == p_wanted) {
		return Basis();
	}
	LocalVector<Vector3> faces;
	for (const Vector3 &face : p_faces) {
		ERR_FAIL_COND_V_MSG(!face.is_finite() || face.is_zero_approx(), Basis(), "The faces must have a direction.");
		faces.push_back(face.normalized());
	}
	const Vector3 landed = faces[p_landed];
	const Vector3 wanted = faces[p_wanted];
	auto make_frame = [](const Vector3 &p_first, const Vector3 &p_second) {
		const Vector3 side = (p_second - p_first * p_second.dot(p_first)).normalized();
		return Basis(p_first, side, p_first.cross(side));
	};
	// Any face that isn't in line with the wanted one, to try all ways to turn around it.
	int other = -1;
	for (uint32_t i = 0; i < faces.size() && other < 0; i++) {
		if (Math::abs(faces[i].dot(wanted)) < 0.99) {
			other = i;
		}
	}
	if (other < 0) {
		// A coin. Flip it around any line that lies in it.
		const Vector3 side = wanted.get_any_perpendicular();
		return Basis(side, Math::PI).orthonormalized();
	}
	const Basis from = make_frame(wanted, faces[other]).transposed();
	for (uint32_t i = 0; i < faces.size(); i++) {
		if (Math::abs(faces[i].dot(landed) - faces[other].dot(wanted)) > 0.002) {
			continue;
		}
		const Basis turn = make_frame(landed, faces[i]) * from;
		// Every face must land on a face, or people would see the difference.
		bool fits = true;
		for (uint32_t j = 0; j < faces.size() && fits; j++) {
			const Vector3 turned = turn.xform(faces[j]);
			bool found = false;
			for (uint32_t k = 0; k < faces.size() && !found; k++) {
				found = turned.distance_squared_to(faces[k]) < 0.0001;
			}
			fits = found;
		}
		if (fits) {
			return turn.orthonormalized();
		}
	}
	ERR_FAIL_V_MSG(Basis(), "This die isn't even enough: no turn takes one of these faces to the other.");
}

static int turn_neighbors(int p_neighbors, int p_quarters) {
	const int shift = p_quarters * 2;
	return ((p_neighbors << shift) | (p_neighbors >> (8 - shift))) & 255;
}

static int mirror_neighbors(int p_neighbors) {
	int result = 0;
	for (int i = 0; i < 8; i++) {
		result |= ((p_neighbors >> i) & 1) << ((8 - i) % 8);
	}
	return result;
}

Dictionary MathdotShapes::simplify_tile(int p_neighbors, bool p_mirror) {
	Dictionary result;
	ERR_FAIL_COND_V(p_neighbors < 0 || p_neighbors > 255, result);
	int neighbors = p_neighbors;
	for (int i = 1; i < 8; i += 2) {
		// A corner only shows if both sides next to it are there.
		if (!((p_neighbors >> (i - 1)) & (p_neighbors >> ((i + 1) % 8)) & 1)) {
			neighbors &= ~(1 << i);
		}
	}
	int best = 256;
	for (int mirrored = 0; mirrored <= (int)p_mirror; mirrored++) {
		for (int turns = 0; turns < 4; turns++) {
			int tile = turn_neighbors(neighbors, (4 - turns) % 4);
			if (mirrored) {
				tile = mirror_neighbors(tile);
			}
			if (tile < best) {
				best = tile;
				result["tile"] = tile;
				result["turns"] = turns;
				result["mirrored"] = mirrored == 1;
			}
		}
	}
	return result;
}

Dictionary MathdotShapes::simplify_corners(int p_corners, bool p_mirror) {
	Dictionary result;
	ERR_FAIL_COND_V(p_corners < 0 || p_corners > 255, result);
	static constexpr int ORDERS[6][3] = { { 0, 1, 2 }, { 1, 2, 0 }, { 2, 0, 1 }, { 0, 2, 1 }, { 2, 1, 0 }, { 1, 0, 2 } };
	int best = 256;
	for (int pass = 0; pass <= (int)p_mirror; pass++) {
		for (int order = 0; order < 6; order++) {
			for (int flips = 0; flips < 8; flips++) {
				const bool mirrored = (order >= 3) != (((flips ^ (flips >> 1) ^ (flips >> 2)) & 1) == 1);
				if (mirrored != (pass == 1)) {
					continue;
				}
				// This turn takes axis i of the piece to axis ORDERS[order][i] of the wanted corners.
				int piece = 0;
				for (int corner = 0; corner < 8; corner++) {
					int place = 0;
					for (int axis = 0; axis < 3; axis++) {
						place |= (((corner >> axis) ^ (flips >> axis)) & 1) << ORDERS[order][axis];
					}
					piece |= ((p_corners >> place) & 1) << corner;
				}
				if (piece < best) {
					best = piece;
					Basis basis;
					for (int axis = 0; axis < 3; axis++) {
						Vector3 column;
						column[ORDERS[order][axis]] = (flips >> axis) & 1 ? -1.0 : 1.0;
						basis.set_column(axis, column);
					}
					result["piece"] = piece;
					result["basis"] = basis;
				}
			}
		}
	}
	return result;
}

Vector2 MathdotShapes::ring_to_tiles(const Vector2 &p_position, double p_inner_radius, int p_around, int p_spiral) {
	ERR_FAIL_COND_V(!(p_inner_radius > 0.0) || p_around < 1, Vector2());
	const double radius = Math::sqrt((double)p_position.x * p_position.x + (double)p_position.y * p_position.y);
	ERR_FAIL_COND_V_MSG(!(radius > 0.0), Vector2(), "The center of a ring has no place in the tiles.");
	double angle = Math::atan2((double)p_position.y, (double)p_position.x);
	if (angle < 0.0) {
		angle += Math::TAU;
	}
	const double steps = Math::log(radius / p_inner_radius);
	return Vector2((p_around * angle - p_spiral * steps) / Math::TAU, (p_spiral * angle + p_around * steps) / Math::TAU);
}

Vector2 MathdotShapes::tiles_to_ring(const Vector2 &p_tiles, double p_inner_radius, int p_around, int p_spiral) {
	ERR_FAIL_COND_V(!(p_inner_radius > 0.0) || p_around < 1, Vector2());
	const double scale = Math::TAU / ((double)p_around * p_around + (double)p_spiral * p_spiral);
	const double angle = scale * (p_around * (double)p_tiles.x + p_spiral * (double)p_tiles.y);
	const double steps = scale * (p_around * (double)p_tiles.y - p_spiral * (double)p_tiles.x);
	const double radius = p_inner_radius * Math::exp(steps);
	return Vector2(radius * Math::cos(angle), radius * Math::sin(angle));
}

// The spectre, a tile that covers the plane without ever repeating.

static constexpr double H = 0.8660254037844386; // sqrt(3) / 2.
static constexpr double SPECTRE[14][2] = {
	{ 0, 0 }, { 1, 0 }, { 1.5, -H }, { 1.5 + H, 0.5 - H }, { 1.5 + H, 1.5 - H }, { 2.5 + H, 1.5 - H }, { 3 + H, 1.5 },
	{ 3, 2 }, { 3 - H, 1.5 }, { 2.5 - H, 1.5 + H }, { 1.5 - H, 1.5 + H }, { 0.5 - H, 1.5 + H }, { -H, 1.5 }, { 0, 1 }
};

struct Placement {
	double xx = 1.0, yx = 0.0, x = 0.0;
	double xy = 0.0, yy = 1.0, y = 0.0;

	Placement operator*(const Placement &p_b) const {
		Placement r;
		r.xx = xx * p_b.xx + yx * p_b.xy;
		r.yx = xx * p_b.yx + yx * p_b.yy;
		r.x = xx * p_b.x + yx * p_b.y + x;
		r.xy = xy * p_b.xx + yy * p_b.xy;
		r.yy = xy * p_b.yx + yy * p_b.yy;
		r.y = xy * p_b.x + yy * p_b.y + y;
		return r;
	}
	static Placement turn(double p_degrees) {
		Placement r;
		r.xx = r.yy = Math::cos(Math::deg_to_rad(p_degrees));
		r.xy = Math::sin(Math::deg_to_rad(p_degrees));
		r.yx = -r.xy;
		return r;
	}
	static Placement move(double p_x, double p_y) {
		Placement r;
		r.x = p_x;
		r.y = p_y;
		return r;
	}
};

struct SpectreBuilder {
	static constexpr int MAX_ROUNDS = 6;
	// What each of the nine kinds of tile turns into, by the paper. The first kind is two tiles that belong together.
	// The order is: Gamma, Delta, Theta, Lambda, Xi, Pi, Sigma, Phi, Psi.
	static constexpr int8_t RULES[9][8] = {
		{ 5, 1, -1, 2, 6, 4, 7, 0 },
		{ 4, 1, 4, 7, 6, 5, 7, 0 },
		{ 8, 1, 5, 7, 6, 5, 7, 0 },
		{ 8, 1, 4, 7, 6, 5, 7, 0 },
		{ 8, 1, 5, 7, 6, 8, 7, 0 },
		{ 8, 1, 4, 7, 6, 8, 7, 0 },
		{ 4, 1, 4, 7, 6, 5, 3, 0 },
		{ 8, 1, 8, 7, 6, 5, 7, 0 },
		{ 8, 1, 8, 7, 6, 8, 7, 0 },
	};
	// The largest circle without holes after each number of rounds: its center and its radius.
	static constexpr double CIRCLES[MAX_ROUNDS + 1][3] = {
		{ 0, 0, 0 }, { 0, 0, 0 },
		{ 8.215, -5.873, 7.0 }, { -14.207, -26.141, 17.5 }, { 56.852, -67.532, 46.3 }, { -114.416, -221.488, 127.9 }, { 447.046, -550.232, 353.5 }
	};

	Placement places[MAX_ROUNDS + 1][8];
	double reach[MAX_ROUNDS + 1]; // No tile is farther from the origin of its group.
	Rect2 area;
	double edge = 1.0;
	Placement view;
	TypedArray<Transform2D> *result = nullptr;

	void setup(int p_rounds) {
		static constexpr int CORNERS[4] = { 3, 5, 7, 11 };
		static constexpr int STEPS[7][3] = { { 60, 3, 1 }, { 0, 2, 0 }, { 60, 3, 1 }, { 60, 3, 1 }, { 0, 2, 0 }, { 60, 3, 1 }, { -120, 3, 3 } };
		Placement corners[4];
		for (int i = 0; i < 4; i++) {
			corners[i] = Placement::move(SPECTRE[CORNERS[i]][0], SPECTRE[CORNERS[i]][1]);
		}
		Placement mirror;
		mirror.xx = -1.0;
		reach[0] = 8.0; // For two tiles.
		for (int round = 1; round <= p_rounds; round++) {
			int degrees = 0;
			for (int i = 0; i < 7; i++) {
				degrees += STEPS[i][0];
				const Placement turn = Placement::turn(degrees);
				const Placement to = places[round][i] * corners[STEPS[i][1]];
				const Placement from = turn * corners[STEPS[i][2]];
				places[round][i + 1] = Placement::move(to.x - from.x, to.y - from.y) * turn;
			}
			reach[round] = 0.0;
			for (Placement &place : places[round]) {
				place = mirror * place;
				reach[round] = MAX(reach[round], Math::sqrt(place.x * place.x + place.y * place.y) + reach[round - 1]);
			}
			const Placement next[4] = { places[round][6] * corners[2], places[round][5] * corners[1], places[round][3] * corners[2], places[round][0] * corners[1] };
			for (int i = 0; i < 4; i++) {
				corners[i] = Placement::move(next[i].x, next[i].y);
			}
		}
	}

	bool is_near(const Placement &p_place, double p_reach) const {
		const double x = CLAMP(p_place.x, (double)area.position.x / edge, (double)area.get_end().x / edge) - p_place.x;
		const double y = CLAMP(p_place.y, (double)area.position.y / edge, (double)area.get_end().y / edge) - p_place.y;
		return x * x + y * y <= p_reach * p_reach;
	}

	void add_tile(const Placement &p_place) {
		Rect2 bounds;
		for (int i = 0; i < 14; i++) {
			const Placement corner = p_place * Placement::move(SPECTRE[i][0], SPECTRE[i][1]);
			const Vector2 point = Vector2(corner.x * edge, corner.y * edge);
			if (i == 0) {
				bounds.position = point;
			} else {
				bounds.expand_to(point);
			}
		}
		if (bounds.intersects(area)) {
			result->push_back(Transform2D(p_place.xx * edge, p_place.xy * edge, p_place.yx * edge, p_place.yy * edge, p_place.x * edge, p_place.y * edge));
		}
	}

	void add(int p_round, int p_kind, const Placement &p_place) {
		if (!is_near(p_place, reach[p_round])) {
			return;
		}
		if (p_round == 0) {
			add_tile(p_place);
			if (p_kind == 0) {
				add_tile(p_place * Placement::move(SPECTRE[8][0], SPECTRE[8][1]) * Placement::turn(30));
			}
			return;
		}
		for (int i = 0; i < 8; i++) {
			if (RULES[p_kind][i] >= 0) {
				add(p_round - 1, RULES[p_kind][i], p_place * places[p_round][i]);
			}
		}
	}
};

PackedVector2Array MathdotShapes::get_spectre_outline() {
	PackedVector2Array outline;
	for (const double(&corner)[2] : SPECTRE) {
		outline.push_back(Vector2(corner[0], corner[1]));
	}
	return outline;
}

TypedArray<Transform2D> MathdotShapes::place_spectres(const Rect2 &p_area, double p_edge) {
	TypedArray<Transform2D> tiles;
	ERR_FAIL_COND_V(!p_area.is_finite() || !(p_edge > 0.0), tiles);
	const Rect2 area = p_area.abs();
	const Vector2 center = area.get_center();
	const double radius = area.size.length() * 0.5 / p_edge;
	int rounds = 2;
	while (rounds <= SpectreBuilder::MAX_ROUNDS && SpectreBuilder::CIRCLES[rounds][2] < radius) {
		rounds++;
	}
	ERR_FAIL_COND_V_MSG(rounds > SpectreBuilder::MAX_ROUNDS, tiles, vformat("The area is too large. It may be up to %d edges across.", (int)(SpectreBuilder::CIRCLES[SpectreBuilder::MAX_ROUNDS][2] * 2.0)));
	SpectreBuilder builder;
	builder.setup(rounds);
	builder.area = area;
	builder.edge = p_edge;
	builder.result = &tiles;
	Placement start = Placement::move(center.x / p_edge - SpectreBuilder::CIRCLES[rounds][0], center.y / p_edge - SpectreBuilder::CIRCLES[rounds][1]);
	if (rounds % 2 == 1) {
		// Every round mirrors the pattern. Tiles must never be mirrored in the end.
		Placement mirror;
		mirror.xx = -1.0;
		start = start * mirror;
	}
	builder.add(rounds, 1, start);
	return tiles;
}

// Puts each rectangle where it leaves the least room on its tighter side. Keeps all the largest free areas, which may overlap.
static bool pack_into(const Vector2i &p_sheet, const PackedVector2Array &p_sizes, const LocalVector<int> &p_order, PackedVector2Array &r_points) {
	LocalVector<Rect2i> open;
	LocalVector<Rect2i> pieces;
	open.push_back(Rect2i(Vector2i(), p_sheet));
	Vector2 *w = r_points.ptrw();
	for (const int index : p_order) {
		const Vector2i size = p_sizes[index];
		Vector2i best(INT32_MAX, INT32_MAX);
		Rect2i place;
		for (const Rect2i &area : open) {
			const Vector2i rest = area.size - size;
			if (rest.x < 0 || rest.y < 0) {
				continue;
			}
			const Vector2i score(MIN(rest.x, rest.y), MAX(rest.x, rest.y));
			if (score < best) {
				best = score;
				place = Rect2i(area.position, size);
			}
		}
		if (best.x == INT32_MAX) {
			return false;
		}
		w[index] = place.position;
		const Vector2i end = place.get_end();
		pieces.clear();
		for (uint32_t i = 0; i < open.size();) {
			const Rect2i area = open[i];
			if (!area.intersects(place)) {
				i++;
				continue;
			}
			const Vector2i area_end = area.get_end();
			if (place.position.x > area.position.x) {
				pieces.push_back(Rect2i(area.position, Vector2i(place.position.x - area.position.x, area.size.y)));
			}
			if (end.x < area_end.x) {
				pieces.push_back(Rect2i(end.x, area.position.y, area_end.x - end.x, area.size.y));
			}
			if (place.position.y > area.position.y) {
				pieces.push_back(Rect2i(area.position, Vector2i(area.size.x, place.position.y - area.position.y)));
			}
			if (end.y < area_end.y) {
				pieces.push_back(Rect2i(area.position.x, end.y, area.size.x, area_end.y - end.y));
			}
			open.remove_at_unordered(i);
		}
		// Only keep pieces that aren't inside another free area. The older ones can't be inside a piece.
		const uint32_t old_count = open.size();
		for (uint32_t i = 0; i < pieces.size(); i++) {
			bool inside = false;
			for (uint32_t j = 0; j < old_count && !inside; j++) {
				inside = open[j].encloses(pieces[i]);
			}
			for (uint32_t j = 0; j < pieces.size() && !inside; j++) {
				inside = j != i && pieces[j].encloses(pieces[i]) && (pieces[i] != pieces[j] || j < i);
			}
			if (!inside) {
				open.push_back(pieces[i]);
			}
		}
	}
	return true;
}

Dictionary MathdotShapes::pack_rects(const PackedVector2Array &p_sizes) {
	static constexpr int MAX_SIDE = 16384;
	Dictionary result;
	Vector2i largest(1, 1);
	int64_t area = 0;
	for (const Vector2 &size : p_sizes) {
		ERR_FAIL_COND_V_MSG(!(size.x >= 1 && size.y >= 1 && size.x <= MAX_SIDE && size.y <= MAX_SIDE) || size != size.floor(), result, vformat("The sizes must be whole numbers from 1 to %d.", MAX_SIDE));
		largest = largest.max(Vector2i(size));
		area += (int64_t)size.x * (int64_t)size.y;
	}
	LocalVector<int> orders[3];
	for (int i = 0; i < 3; i++) {
		LocalVector<Vector3i> keys;
		for (int j = 0; j < p_sizes.size(); j++) {
			const Vector2i size = p_sizes[j];
			const int shorter = MIN(size.x, size.y);
			const int longer = MAX(size.x, size.y);
			keys.push_back(i == 0 ? Vector3i(-longer, -shorter, j) : (i == 1 ? Vector3i(-size.x * size.y, -longer, j) : Vector3i(-shorter, -longer, j)));
		}
		keys.sort();
		for (const Vector3i &key : keys) {
			orders[i].push_back(key.z);
		}
	}
	// Try all sheets whose sides are powers of 2: the smallest first, and the squarest of those with the same area.
	struct Sheet {
		Vector2i size;
		bool operator<(const Sheet &p_other) const {
			const int64_t a = (int64_t)size.x * size.y;
			const int64_t b = (int64_t)p_other.size.x * p_other.size.y;
			const int side_a = MAX(size.x, size.y);
			const int side_b = MAX(p_other.size.x, p_other.size.y);
			return a != b ? a < b : (side_a != side_b ? side_a < side_b : size.x > p_other.size.x);
		}
	};
	LocalVector<Sheet> sheets;
	for (int x = 1; x <= MAX_SIDE; x *= 2) {
		for (int y = 1; y <= MAX_SIDE; y *= 2) {
			if (x >= largest.x && y >= largest.y && (int64_t)x * y >= area) {
				sheets.push_back({ Vector2i(x, y) });
			}
		}
	}
	sheets.sort();
	PackedVector2Array points;
	points.resize(p_sizes.size());
	for (const Sheet &sheet : sheets) {
		for (const LocalVector<int> &order : orders) {
			if (pack_into(sheet.size, p_sizes, order, points)) {
				result["points"] = points;
				result["size"] = sheet.size;
				return result;
			}
		}
	}
	ERR_FAIL_V_MSG(result, vformat("The rectangles don't fit into %d by %d pixels.", MAX_SIDE, MAX_SIDE));
}

Dictionary MathdotShapes::canonical_tile_grid(const PackedInt32Array &p_cells, int p_side, bool p_mirror) {
	Dictionary result;
	ERR_FAIL_COND_V_MSG(p_side < 1 || p_side > MathdotTileSymmetry::MAX_SIDE || p_cells.size() != p_side * p_side, result, "The side must be from 1 to 256, and cells must contain side * side values.");
	MathdotTileSymmetry::CanonicalGridResult canon;
	ERR_FAIL_COND_V(!MathdotTileSymmetry::canonical_tile_grid(p_cells.ptr(), p_cells.size(), p_side, p_mirror, canon), result);
	PackedInt32Array cells;
	ERR_FAIL_COND_V(cells.resize(static_cast<int>(canon.cells.size())) != OK, result);
	int32_t *w = cells.ptrw();
	for (size_t i = 0; i < canon.cells.size(); i++) {
		w[i] = canon.cells[i];
	}
	result["cells"] = cells;
	result["op"] = canon.op;
	result["stabilizer_mask"] = canon.stabilizer_mask;
	result["orbit_size"] = canon.orbit_size;
	return result;
}

Dictionary MathdotShapes::canonical_wang_edges(const PackedInt32Array &p_edges, bool p_mirror) {
	Dictionary result;
	ERR_FAIL_COND_V_MSG(p_edges.size() != 4, result, "Wang edges need 4 values: north, east, south and west.");
	MathdotTileSymmetry::CanonicalWangResult canon;
	ERR_FAIL_COND_V(!MathdotTileSymmetry::canonical_wang_edges(p_edges.ptr(), p_edges.size(), p_mirror, canon), result);
	PackedInt32Array edges;
	ERR_FAIL_COND_V(edges.resize(4) != OK, result);
	int32_t *w = edges.ptrw();
	for (int i = 0; i < 4; i++) {
		w[i] = canon.labels[i];
	}
	result["edges"] = edges;
	result["op"] = canon.op;
	result["stabilizer_mask"] = canon.stabilizer_mask;
	result["orbit_size"] = canon.orbit_size;
	return result;
}

Dictionary MathdotShapes::canonical_wang_corners(const PackedInt32Array &p_corners, bool p_mirror) {
	Dictionary result;
	ERR_FAIL_COND_V_MSG(p_corners.size() != 4, result, "Wang corners need 4 values: north-west, north-east, south-east and south-west.");
	MathdotTileSymmetry::CanonicalWangResult canon;
	ERR_FAIL_COND_V(!MathdotTileSymmetry::canonical_wang_corners(p_corners.ptr(), p_corners.size(), p_mirror, canon), result);
	PackedInt32Array corners;
	ERR_FAIL_COND_V(corners.resize(4) != OK, result);
	int32_t *w = corners.ptrw();
	for (int i = 0; i < 4; i++) {
		w[i] = canon.labels[i];
	}
	result["corners"] = corners;
	result["op"] = canon.op;
	result["stabilizer_mask"] = canon.stabilizer_mask;
	result["orbit_size"] = canon.orbit_size;
	return result;
}

int64_t MathdotShapes::count_wang_orbits(int64_t p_colors, bool p_mirror) {
	const int64_t orbits = MathdotTileSymmetry::count_wang_orbits(p_colors, p_mirror);
	ERR_FAIL_COND_V_MSG(orbits < 0, -1, "The color count is negative or exceeds 64-bit signed limits.");
	return orbits;
}

void MathdotShapes::_bind_methods() {
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("pack_rects", "sizes"), &MathdotShapes::pack_rects);
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("hanging_cable", "from", "to", "length", "point_count", "down"), &MathdotShapes::hanging_cable, DEFVAL(Vector3(0, -1, 0)));
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("count_links", "loop_a", "loop_b"), &MathdotShapes::count_links);
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("find_die_face", "faces", "basis", "up"), &MathdotShapes::find_die_face, DEFVAL(Vector3(0, 1, 0)));
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("turn_die", "faces", "landed", "wanted"), &MathdotShapes::turn_die);
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("simplify_tile", "neighbors", "mirror"), &MathdotShapes::simplify_tile, DEFVAL(false));
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("simplify_corners", "corners", "mirror"), &MathdotShapes::simplify_corners, DEFVAL(false));
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("canonical_tile_grid", "cells", "side", "mirror"), &MathdotShapes::canonical_tile_grid, DEFVAL(true));
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("canonical_wang_edges", "edges", "mirror"), &MathdotShapes::canonical_wang_edges, DEFVAL(true));
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("canonical_wang_corners", "corners", "mirror"), &MathdotShapes::canonical_wang_corners, DEFVAL(true));
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("count_wang_orbits", "colors", "mirror"), &MathdotShapes::count_wang_orbits, DEFVAL(true));
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("ring_to_tiles", "position", "inner_radius", "around", "spiral"), &MathdotShapes::ring_to_tiles, DEFVAL(0));
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("tiles_to_ring", "tiles", "inner_radius", "around", "spiral"), &MathdotShapes::tiles_to_ring, DEFVAL(0));
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("get_spectre_outline"), &MathdotShapes::get_spectre_outline);
	ClassDB::bind_static_method("MathdotShapes", D_METHOD("place_spectres", "area", "edge"), &MathdotShapes::place_spectres, DEFVAL(1.0));
}

// MathdotSurface

void MathdotSurface::setup(const PackedVector3Array &p_vertices, const PackedInt32Array &p_indices) {
	const int vertex_count = p_vertices.size();
	const int index_count = p_indices.is_empty() ? vertex_count : p_indices.size();
	ERR_FAIL_COND_MSG(index_count % 3 != 0, "Every triangle needs three corners.");
	for (const int index : p_indices) {
		ERR_FAIL_INDEX(index, vertex_count);
	}
	welded.resize(vertex_count);
	points.clear();
	triangles.clear();
	heat = MathdotSparseSolver();
	potential = MathdotSparseSolver();
	HashMap<Vector3, int> known;
	for (int i = 0; i < vertex_count; i++) {
		const Vector3 vertex = p_vertices[i] + Vector3(); // Makes -0 to 0.
		HashMap<Vector3, int>::Iterator E = known.find(vertex);
		if (!E) {
			E = known.insert(vertex, points.size());
			points.push_back(vertex);
		}
		welded[i] = E->value;
	}
	const int count = points.size();
	MathdotGroups joined(count);
	areas.resize(count);
	for (double &area : areas) {
		area = 0.0;
	}
	LocalVector<double> weights;
	double edge_sum = 0.0;
	double area_sum = 0.0;
	for (int i = 0; i < index_count; i += 3) {
		int corners[3];
		for (int j = 0; j < 3; j++) {
			corners[j] = welded[p_indices.is_empty() ? i + j : p_indices[i + j]];
		}
		const Vector3 &a = points[corners[0]];
		const Vector3 &b = points[corners[1]];
		const Vector3 &c = points[corners[2]];
		const double twice_area = (b - a).cross(c - a).length();
		const double longest = MAX(a.distance_squared_to(b), MAX(b.distance_squared_to(c), c.distance_squared_to(a)));
		if (!(twice_area > longest * 1e-6)) {
			continue; // It has no surface.
		}
		for (int j = 0; j < 3; j++) {
			const Vector3 &tip = points[corners[j]];
			const Vector3 &left = points[corners[(j + 1) % 3]];
			const Vector3 &right = points[corners[(j + 2) % 3]];
			weights.push_back(0.5 * (left - tip).dot(right - tip) / twice_area);
			edge_sum += left.distance_to(right);
			areas[corners[j]] += twice_area / 6.0;
			triangles.push_back(corners[j]);
		}
		area_sum += twice_area * 0.5;
		joined.join(corners[0], corners[1]);
		joined.join(corners[1], corners[2]);
	}
	groups.resize(count);
	for (int i = 0; i < count; i++) {
		groups[i] = joined.find(i);
	}
	if (triangles.is_empty()) {
		return;
	}
	// How long the heat spreads. This is what the paper recommends.
	const double edge = edge_sum / triangles.size();
	const double time = edge * edge;
	heat.setup(count);
	potential.setup(count);
	for (int i = 0; i < count; i++) {
		// Points without a triangle get a 1, which keeps them out of everything.
		heat.diagonal[i] = areas[i] > 0.0 ? areas[i] : 1.0;
		potential.diagonal[i] = areas[i] > 0.0 ? 1e-9 * areas[i] * count / area_sum : 1.0;
	}
	for (uint32_t i = 0; i < triangles.size(); i += 3) {
		for (int j = 0; j < 3; j++) {
			const int left = triangles[i + (j + 1) % 3];
			const int right = triangles[i + (j + 2) % 3];
			heat.connect(left, right, weights[i + j] * time);
			potential.connect(left, right, weights[i + j]);
		}
	}
	heat.factor();
	potential.factor();
}

PackedFloat32Array MathdotSurface::get_distances(const PackedInt32Array &p_from) const {
	PackedFloat32Array distances;
	ERR_FAIL_COND_V_MSG(triangles.is_empty(), distances, "Call setup() with a mesh first.");
	const int count = points.size();
	LocalVector<double> warmth;
	LocalVector<double> result;
	LocalVector<double> nearest;
	warmth.resize(count);
	result.resize(count);
	nearest.resize(count);
	for (int i = 0; i < count; i++) {
		warmth[i] = 0.0;
		result[i] = 0.0;
		nearest[i] = Math::INF;
	}
	for (const int from : p_from) {
		ERR_FAIL_INDEX_V(from, (int)welded.size(), distances);
		warmth[welded[from]] = 1.0;
	}
	LocalVector<double> sources(warmth);
	// Touch the surface with something hot, and see where the heat goes.
	heat.solve(warmth);
	for (uint32_t i = 0; i < triangles.size(); i += 3) {
		const int *corners = &triangles[i];
		const double most = MAX(Math::abs(warmth[corners[0]]), MAX(Math::abs(warmth[corners[1]]), Math::abs(warmth[corners[2]])));
		if (!(most > 0.0)) {
			continue;
		}
		const Vector3 normal = (points[corners[1]] - points[corners[0]]).cross(points[corners[2]] - points[corners[0]]);
		const double twice_area = normal.length();
		const Vector3 up = normal / twice_area;
		Vector3 away;
		for (int j = 0; j < 3; j++) {
			const Vector3 opposite = points[corners[(j + 2) % 3]] - points[corners[(j + 1) % 3]];
			away -= up.cross(opposite) * (warmth[corners[j]] / most);
		}
		away.normalize();
		// Distance grows by 1 for each step in this direction. Collect what that says about each corner.
		for (int j = 0; j < 3; j++) {
			const Vector3 opposite = points[corners[(j + 2) % 3]] - points[corners[(j + 1) % 3]];
			result[corners[j]] += 0.5 * up.cross(opposite).dot(away);
		}
	}
	potential.solve(result);
	for (int i = 0; i < count; i++) {
		if (sources[i] > 0.0) {
			// The nearest place to start from is at 0.
			nearest[groups[i]] = Math::is_inf(nearest[groups[i]]) ? result[i] : MIN(nearest[groups[i]], result[i]);
		}
	}
	distances.resize(welded.size());
	float *w = distances.ptrw();
	for (uint32_t i = 0; i < welded.size(); i++) {
		const int point = welded[i];
		const double start = nearest[groups[point]];
		w[i] = Math::is_inf(start) ? Math::INF : (sources[point] > 0.0 ? 0.0 : MAX(0.0, result[point] - start));
	}
	return distances;
}

PackedVector3Array MathdotSurface::get_directions(const PackedFloat32Array &p_distances) const {
	PackedVector3Array directions;
	ERR_FAIL_COND_V_MSG(triangles.is_empty(), directions, "Call setup() with a mesh first.");
	ERR_FAIL_COND_V_MSG(p_distances.size() != (int)welded.size(), directions, "There must be a distance for each vertex.");
	LocalVector<double> values;
	LocalVector<Vector3> sums;
	values.resize(points.size());
	sums.resize_initialized(points.size());
	for (uint32_t i = 0; i < welded.size(); i++) {
		values[welded[i]] = p_distances[i];
	}
	for (uint32_t i = 0; i < triangles.size(); i += 3) {
		const int *corners = &triangles[i];
		if (!Math::is_finite(values[corners[0]] + values[corners[1]] + values[corners[2]])) {
			continue;
		}
		const Vector3 normal = (points[corners[1]] - points[corners[0]]).cross(points[corners[2]] - points[corners[0]]);
		const Vector3 up = normal.normalized();
		Vector3 closer;
		for (int j = 0; j < 3; j++) {
			closer -= up.cross(points[corners[(j + 2) % 3]] - points[corners[(j + 1) % 3]]) * (values[corners[j]] - values[corners[0]]);
		}
		for (int j = 0; j < 3; j++) {
			sums[corners[j]] += closer;
		}
	}
	directions.resize(welded.size());
	Vector3 *w = directions.ptrw();
	for (uint32_t i = 0; i < welded.size(); i++) {
		w[i] = p_distances[i] > 0.0f ? sums[welded[i]].normalized() : Vector3();
	}
	return directions;
}

void MathdotSurface::_bind_methods() {
	ClassDB::bind_method(D_METHOD("setup", "vertices", "indices"), &MathdotSurface::setup, DEFVAL(PackedInt32Array()));
	ClassDB::bind_method(D_METHOD("get_distances", "from"), &MathdotSurface::get_distances);
	ClassDB::bind_method(D_METHOD("get_directions", "distances"), &MathdotSurface::get_directions);
}
