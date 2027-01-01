/**************************************************************************/
/*  nav_shortest_route.h                                                  */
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

#include "core/math/math_funcs.h"
#include "core/templates/hash_map.h"
#include "core/templates/hashfuncs.h"
#include "core/templates/local_vector.h"
#include "core/templates/sort_array.h"

// Finds the shortest route over a mesh of convex polygons, which is used by both 2D and 3D navigation.
// It is based on "Compromise-free Pathfinding on a Navigation Mesh" by M. Cui, D. Harabor and A. Grastien (IJCAI 2017).
//
// A shortest route only bends at the corners of obstacles. So instead of single points, this searches over pieces of the edges
// between polygons, each together with its root: the last bend, from which all of the piece can be seen.
//
// MESH has to provide:
// - Polygon and Connection, a connection being the piece of a polygon's edge that leads to another polygon.
// - Vec2 get_start(const Connection &), Vec2 get_end(const Connection &)
// - const Polygon *get_polygon(const Connection &)
// - uint32_t get_vertex_count(const Polygon *), Vec2 get_vertex(const Polygon *, uint32_t)
// - void for_each_connection(const Polygon *, F), which calls F with every connection of the polygon that may be used.
template <typename MESH>
class NavShortestRoute {
	using Polygon = typename MESH::Polygon;
	using Connection = typename MESH::Connection;

public:
	// Positions relative to the start, which keeps them precise in large worlds.
	struct Vec2 {
		double x = 0.0;
		double y = 0.0;

		Vec2 operator+(const Vec2 &p_other) const { return { x + p_other.x, y + p_other.y }; }
		Vec2 operator-(const Vec2 &p_other) const { return { x - p_other.x, y - p_other.y }; }
		Vec2 operator*(double p_scale) const { return { x * p_scale, y * p_scale }; }
		bool operator==(const Vec2 &p_other) const { return x == p_other.x && y == p_other.y; }
		double cross(const Vec2 &p_other) const { return x * p_other.y - y * p_other.x; }
		double dot(const Vec2 &p_other) const { return x * p_other.x + y * p_other.y; }
		double length() const { return Math::sqrt(x * x + y * y); }
		double distance_to(const Vec2 &p_other) const { return (p_other - *this).length(); }
	};

	struct Step {
		const Polygon *polygon = nullptr; // The one that is entered.
		const Connection *connection = nullptr;
	};

private:
	static constexpr uint32_t NONE = UINT32_MAX;

	struct Node {
		const Polygon *polygon = nullptr;
		const Connection *connection = nullptr;
		Vec2 root;
		Vec2 left;
		Vec2 right;
		double root_distance = 0.0;
		uint32_t root_corner = NONE;
		uint32_t parent = NONE;
		// Whether the piece ends there because the edge does, and not because the rest can't be seen.
		bool is_left_end = false;
		bool is_right_end = false;
		bool is_finished = false;
	};

	struct OpenNode {
		double cost = 0.0;
		uint32_t node = 0;

		// The cheapest one has to be the first one in the heap. Equal ones are taken in a fixed order.
		bool operator<(const OpenNode &p_other) const {
			return cost != p_other.cost ? cost > p_other.cost : node < p_other.node;
		}
	};

	// A vertex as seen from the polygons around it that are connected with each other there.
	// Where two obstacles touch at a single point, each side of it is a corner of its own.
	struct Corner {
		double distance = Math::INF; // The shortest one from the start that is known.
		bool can_bend = false;
	};

	struct CornerKey {
		const Polygon *polygon = nullptr;
		Vec2 position;

		static uint32_t hash(const CornerKey &p_key) {
			return hash_murmur3_one_64((uint64_t)p_key.polygon, hash_murmur3_one_double(p_key.position.x, hash_murmur3_one_double(p_key.position.y)));
		}
		bool operator==(const CornerKey &p_other) const { return polygon == p_other.polygon && position == p_other.position; }
	};

	LocalVector<Node> nodes;
	LocalVector<OpenNode> open;
	SortArray<OpenNode> sorter;
	LocalVector<Corner> corners;
	HashMap<CornerKey, uint32_t, CornerKey> corner_ids;
	LocalVector<CornerKey> fan;

	static double _get_tolerance(const Vec2 &p_position) {
		return 1e-6 * (1.0 + Math::abs(p_position.x) + Math::abs(p_position.y));
	}

	// The angle that the polygon covers at that point, which is on its outline. Also returns the polygon's own version of the point.
	static double _get_angle(const MESH &p_mesh, const Polygon *p_polygon, Vec2 &r_position) {
		const uint32_t count = p_mesh.get_vertex_count(p_polygon);
		const double tolerance = _get_tolerance(r_position);
		for (uint32_t i = 0; i < count; i++) {
			const Vec2 vertex = p_mesh.get_vertex(p_polygon, i);
			if (vertex.distance_to(r_position) <= tolerance) {
				const Vec2 a = p_mesh.get_vertex(p_polygon, (i + 1) % count) - vertex;
				const Vec2 b = p_mesh.get_vertex(p_polygon, (i + count - 1) % count) - vertex;
				r_position = vertex;
				return Math::abs(Math::atan2(a.cross(b), a.dot(b)));
			}
		}
		return Math::PI;
	}

	static bool _touches(const Vec2 &p_a, const Vec2 &p_b, const Vec2 &p_position) {
		const Vec2 edge = p_b - p_a;
		const double length_squared = edge.dot(edge);
		const double t = length_squared > 0.0 ? CLAMP((p_position - p_a).dot(edge) / length_squared, 0.0, 1.0) : 0.0;
		return (p_a + edge * t).distance_to(p_position) <= _get_tolerance(p_position);
	}

	uint32_t _get_corner(const MESH &p_mesh, const Polygon *p_polygon, const Vec2 &p_position) {
		if (const uint32_t *id = corner_ids.getptr({ p_polygon, p_position })) {
			return *id;
		}
		const uint32_t id = corners.size();
		corners.push_back(Corner());
		corner_ids.insert({ p_polygon, p_position }, id);

		// If the polygons around the vertex leave no gap, then there is no obstacle, and nothing to bend around.
		double angle = 0.0;
		fan.clear();
		fan.push_back({ p_polygon, p_position });
		for (uint32_t i = 0; i < fan.size() && i < 64; i++) {
			CornerKey key = fan[i];
			angle += _get_angle(p_mesh, key.polygon, key.position);
			corner_ids.insert(key, id);
			p_mesh.for_each_connection(key.polygon, [&](const Connection &p_connection) {
				if (!_touches(p_mesh.get_start(p_connection), p_mesh.get_end(p_connection), key.position)) {
					return;
				}
				const Polygon *neighbor = p_mesh.get_polygon(p_connection);
				for (const CornerKey &other : fan) {
					if (other.polygon == neighbor) {
						return;
					}
				}
				fan.push_back({ neighbor, key.position });
			});
		}
		corners[id].can_bend = angle < Math::TAU - 1e-4;
		return id;
	}

	// The length of the shortest route from the root to the target through the piece, if there is nothing else in the way.
	static double _get_remaining(const Node &p_node, Vec2 p_target) {
		const Vec2 edge = p_node.right - p_node.left;
		const double side_root = edge.cross(p_node.root - p_node.left);
		double side_target = edge.cross(p_target - p_node.left);
		if ((side_root > 0.0) == (side_target > 0.0)) {
			const double length_squared = edge.dot(edge);
			if (length_squared > 0.0) {
				p_target = p_target - Vec2{ -edge.y, edge.x } * (2.0 * side_target / length_squared);
				side_target = -side_target;
			}
		}
		const double sides = Math::abs(side_root) + Math::abs(side_target);
		const double t_root = (p_node.root - p_node.left).dot(edge);
		const double t_target = (p_target - p_node.left).dot(edge);
		if (sides > 0.0) {
			const double t = t_root + (t_target - t_root) * (Math::abs(side_root) / sides);
			if (t >= 0.0 && t <= edge.dot(edge)) {
				return p_node.root.distance_to(p_target);
			}
			const Vec2 &end = t < 0.0 ? p_node.left : p_node.right;
			return p_node.root.distance_to(end) + end.distance_to(p_target);
		}
		return MIN(p_node.root.distance_to(p_node.left) + p_node.left.distance_to(p_target), p_node.root.distance_to(p_node.right) + p_node.right.distance_to(p_target));
	}

	void _push(const Node &p_node, double p_cost) {
		open.push_back({ p_cost, nodes.size() });
		nodes.push_back(p_node);
		sorter.push_heap(0, open.size() - 1, 0, open[open.size() - 1], open.ptr());
	}

	// Bends the route at the end of a piece. Returns false if that can't be a part of the shortest route.
	bool _bend(const MESH &p_mesh, const Node &p_node, bool p_left, Node &r_node) {
		if (!(p_left ? p_node.is_left_end : p_node.is_right_end)) {
			return false;
		}
		const Vec2 &position = p_left ? p_node.left : p_node.right;
		const uint32_t corner = _get_corner(p_mesh, p_node.polygon, position);
		const double distance = p_node.root_distance + p_node.root.distance_to(position);
		if (!corners[corner].can_bend || distance > corners[corner].distance * (1.0 + 1e-12)) {
			return false;
		}
		corners[corner].distance = MIN(corners[corner].distance, distance);
		r_node.root = position;
		r_node.root_distance = distance;
		r_node.root_corner = corner;
		return true;
	}

public:
	// The polygons between the two points in the order in which they are entered, without the first one.
	LocalVector<Step> steps;

	// Returns false if there is no route, or if it takes more than p_max_nodes steps to find it. Zero means no limit.
	bool search(const MESH &p_mesh, const Polygon *p_start_polygon, const Vec2 &p_start, const Polygon *p_target_polygon, const Vec2 &p_target, uint32_t p_max_nodes) {
		nodes.clear();
		open.clear();
		corners.clear();
		corner_ids.clear();
		steps.clear();

		Node start;
		start.polygon = p_start_polygon;
		start.root = p_start;
		// Everything in the first polygon can be seen, so it is entered through nothing.
		start.left = p_start;
		start.right = p_start;
		nodes.push_back(start);

		uint32_t current = 0;
		uint32_t count = 0;
		while (true) {
			const Node node = nodes[current];
			if (node.is_finished) {
				for (uint32_t i = node.parent; nodes[i].parent != NONE; i = nodes[i].parent) {
					steps.push_back({ nodes[i].polygon, nodes[i].connection });
				}
				steps.reverse();
				return true;
			}
			if (node.root_corner == NONE || node.root_distance <= corners[node.root_corner].distance * (1.0 + 1e-12)) {
				if (p_max_nodes > 0 && ++count > p_max_nodes) {
					return false;
				}
				_expand(p_mesh, node, current, p_target_polygon, p_target);
			}
			if (open.is_empty()) {
				return false;
			}
			current = open[0].node;
			sorter.pop_heap(0, open.size(), open.ptr());
			open.resize(open.size() - 1);
		}
	}

private:
	void _expand(const MESH &p_mesh, const Node &p_node, uint32_t p_index, const Polygon *p_target_polygon, const Vec2 &p_target) {
		const bool is_start = p_node.parent == NONE;
		const Vec2 ray_left = p_node.left - p_node.root;
		const Vec2 ray_right = p_node.right - p_node.root;

		// The route may bend at either end of the piece. This is only looked up when it is needed.
		Node bends[2];
		int8_t bend_state[2] = { -1, -1 };
		const auto get_bend = [&](int p_side) -> const Node * {
			if (bend_state[p_side] == -1) {
				bend_state[p_side] = _bend(p_mesh, p_node, p_side == 0, bends[p_side]);
			}
			return bend_state[p_side] == 1 ? &bends[p_side] : nullptr;
		};

		if (p_node.polygon == p_target_polygon) {
			Node finished = p_node;
			finished.is_finished = true;
			finished.parent = p_index;
			const Vec2 ray = p_target - p_node.root;
			// The target is on the outline of the polygon more often than not, for example if it is outside of the mesh.
			const double tolerance = 1e-9 * ray.length();
			if (is_start || (ray_left.cross(ray) >= -tolerance * ray_left.length() && ray.cross(ray_right) >= -tolerance * ray_right.length())) {
				_push(finished, p_node.root_distance + ray.length());
			} else if (const Node *bend = get_bend(ray_left.cross(ray) < 0.0 ? 0 : 1)) {
				_push(finished, bend->root_distance + bend->root.distance_to(p_target));
			}
		}

		Vec2 center;
		const uint32_t vertex_count = p_mesh.get_vertex_count(p_node.polygon);
		for (uint32_t i = 0; i < vertex_count; i++) {
			center = center + p_mesh.get_vertex(p_node.polygon, i) * (1.0 / vertex_count);
		}
		const Polygon *previous = is_start ? nullptr : nodes[p_node.parent].polygon;

		p_mesh.for_each_connection(p_node.polygon, [&](const Connection &p_connection) {
			const Polygon *neighbor = p_mesh.get_polygon(p_connection);
			if (neighbor == previous) {
				return;
			}
			Vec2 a = p_mesh.get_start(p_connection);
			Vec2 b = p_mesh.get_end(p_connection);
			if (a == b) {
				return;
			}
			if (a == p_node.root || b == p_node.root) {
				// Everything around the root can be seen from it, so don't go around it forever.
				for (uint32_t i = p_index; i != NONE && nodes[i].root == p_node.root; i = nodes[i].parent) {
					if (nodes[i].polygon == neighbor) {
						return;
					}
				}
			}
			if ((a - center).cross(b - center) < 0.0) {
				SWAP(a, b);
			}

			Node next;
			next.polygon = neighbor;
			next.connection = &p_connection;
			next.parent = p_index;

			// Cut the edge where the view from the root ends on either side.
			const double left_a = is_start ? 0.0 : ray_left.cross(a - p_node.root);
			const double left_b = is_start ? 0.0 : ray_left.cross(b - p_node.root);
			const double right_a = is_start ? 0.0 : (a - p_node.root).cross(ray_right);
			const double right_b = is_start ? 0.0 : (b - p_node.root).cross(ray_right);
			double cuts[4] = { 0.0, 1.0, 1.0, 1.0 };
			int cut_count = 1;
			const auto add_cut = [&](double p_a, double p_b) {
				if ((p_a < 0.0) != (p_b < 0.0)) {
					const double t = p_a / (p_a - p_b);
					if (t > 1e-9 && t < 1.0 - 1e-9) {
						cuts[cut_count++] = t;
					}
				}
			};
			add_cut(left_a, left_b);
			add_cut(right_a, right_b);
			if (cut_count == 3 && cuts[1] > cuts[2]) {
				SWAP(cuts[1], cuts[2]);
			}
			cuts[cut_count] = 1.0;

			for (int i = 0; i < cut_count; i++) {
				if (cuts[i + 1] - cuts[i] < 1e-9) {
					continue;
				}
				// Ends of the edge keep their exact position, so that they are recognized as the same corner later.
				next.is_left_end = i == 0;
				next.is_right_end = i == cut_count - 1;
				next.left = next.is_left_end ? a : a + (b - a) * cuts[i];
				next.right = next.is_right_end ? b : a + (b - a) * cuts[i + 1];
				const double middle = 0.5 * (cuts[i] + cuts[i + 1]);
				const double from_left = Math::lerp(left_a, left_b, middle);
				const double from_right = Math::lerp(right_a, right_b, middle);
				if (from_left >= 0.0 && from_right >= 0.0) {
					next.root = p_node.root;
					next.root_distance = p_node.root_distance;
					next.root_corner = p_node.root_corner;
				} else if (const Node *bend = get_bend(from_left < 0.0 ? 0 : 1)) {
					next.root = bend->root;
					next.root_distance = bend->root_distance;
					next.root_corner = bend->root_corner;
				} else {
					continue;
				}
				_push(next, next.root_distance + _get_remaining(next, p_target));
			}
		});
	}
};
