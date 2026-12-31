/**************************************************************************/
/*  test_fork_shortest_route.cpp                                          */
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

TEST_FORCE_LINK(test_fork_shortest_route)

#include "modules/modules_enabled.gen.h" // For navigation.

#ifdef MODULE_NAVIGATION_2D_ENABLED

#include "core/math/random_pcg.h"
#include "scene/resources/2d/navigation_polygon.h"
#include "servers/navigation_2d/navigation_path_query_parameters_2d.h"
#include "servers/navigation_2d/navigation_path_query_result_2d.h"
#include "servers/navigation_2d/navigation_server_2d.h"

#ifdef MODULE_NAVIGATION_3D_ENABLED
#include "scene/resources/navigation_mesh.h"
#include "servers/navigation_3d/navigation_path_query_parameters_3d.h"
#include "servers/navigation_3d/navigation_path_query_result_3d.h"
#include "servers/navigation_3d/navigation_server_3d.h"
#endif

namespace TestForkShortestRoute {

struct Point {
	double x = 0.0;
	double y = 0.0;
};

static double cross(const Point &p_a, const Point &p_b, const Point &p_c) {
	return (p_b.x - p_a.x) * (p_c.y - p_a.y) - (p_b.y - p_a.y) * (p_c.x - p_a.x);
}

static double distance(const Point &p_a, const Point &p_b) {
	return Math::sqrt((p_a.x - p_b.x) * (p_a.x - p_b.x) + (p_a.y - p_b.y) * (p_a.y - p_b.y));
}

// A map of convex pieces, some of which are obstacles.
struct Map {
	static constexpr int SIZE = 12;
	LocalVector<LocalVector<Point>> open;
	LocalVector<LocalVector<Point>> blocked;
	LocalVector<Point> corners;

	// Whether the line runs through an obstacle, and not only along it.
	bool is_blocked(const Point &p_from, const Point &p_to, double p_tolerance = 1e-4) const {
		const double length = distance(p_from, p_to);
		if (length < 1e-9) {
			return false;
		}
		for (const LocalVector<Point> &polygon : blocked) {
			double from = 0.0;
			double to = 1.0;
			for (uint32_t i = 0; i < polygon.size() && from < to; i++) {
				const Point &a = polygon[i];
				const Point &b = polygon[(i + 1) % polygon.size()];
				const double edge = distance(a, b);
				const double inside_from = cross(a, b, p_from) / edge - p_tolerance;
				const double inside_to = cross(a, b, p_to) / edge - p_tolerance;
				if (inside_from <= 0.0 && inside_to <= 0.0) {
					to = -1.0;
				} else if (inside_from < 0.0) {
					from = MAX(from, inside_from / (inside_from - inside_to));
				} else if (inside_to < 0.0) {
					to = MIN(to, inside_from / (inside_from - inside_to));
				}
			}
			if (to - from > 1e-9) {
				return true;
			}
		}
		return false;
	}

	// Tries every way to go from corner to corner. Returns infinity if there is none.
	double solve(const Point &p_from, const Point &p_to) const {
		LocalVector<Point> points(corners);
		points.push_back(p_from);
		points.push_back(p_to);
		LocalVector<double> distances;
		LocalVector<bool> done;
		for (uint32_t i = 0; i < points.size(); i++) {
			distances.push_back(i == points.size() - 2 ? 0.0 : Math::INF);
			done.push_back(false);
		}
		while (true) {
			uint32_t best = points.size();
			for (uint32_t i = 0; i < points.size(); i++) {
				if (!done[i] && distances[i] < Math::INF && (best == points.size() || distances[i] < distances[best])) {
					best = i;
				}
			}
			if (best == points.size() || best == points.size() - 1) {
				return distances[points.size() - 1];
			}
			done[best] = true;
			for (uint32_t i = 0; i < points.size(); i++) {
				const double candidate = distances[best] + distance(points[best], points[i]);
				if (!done[i] && candidate < distances[i] && !is_blocked(points[best], points[i])) {
					distances[i] = candidate;
				}
			}
		}
	}

	// Squares or triangles with moved corners. No two obstacles touch at a single point only.
	Map(RandomPCG &r_rng, bool p_triangles, double p_blocked) {
		Point grid[SIZE + 1][SIZE + 1];
		for (int y = 0; y <= SIZE; y++) {
			for (int x = 0; x <= SIZE; x++) {
				grid[y][x] = { x * 100.0, y * 100.0 };
				if (p_triangles && x > 0 && y > 0 && x < SIZE && y < SIZE) {
					grid[y][x].x += r_rng.random(-25, 25);
					grid[y][x].y += r_rng.random(-25, 25);
				}
			}
		}
		// With two halves for each square, which are the same for squares.
		bool walls[SIZE][SIZE][2];
		for (int y = 0; y < SIZE; y++) {
			for (int x = 0; x < SIZE; x++) {
				walls[y][x][0] = r_rng.randd() < p_blocked;
				walls[y][x][1] = p_triangles ? r_rng.randd() < p_blocked : walls[y][x][0];
			}
		}
		// The pieces around a vertex in order. Each square is cut from its first to its third corner.
		const auto get_ring = [&](int p_x, int p_y, bool *(&r_ring)[8]) {
			int count = 0;
			const auto add = [&](int p_square_x, int p_square_y, int p_half) {
				if (p_square_x >= 0 && p_square_y >= 0 && p_square_x < SIZE && p_square_y < SIZE) {
					r_ring[count++] = &walls[p_square_y][p_square_x][p_half];
				}
			};
			add(p_x, p_y, 0);
			add(p_x, p_y, 1);
			add(p_x - 1, p_y, 0);
			add(p_x - 1, p_y - 1, 1);
			add(p_x - 1, p_y - 1, 0);
			add(p_x, p_y - 1, 1);
			return count;
		};
		bool changed = true;
		while (changed) {
			changed = false;
			for (int y = 0; y <= SIZE; y++) {
				for (int x = 0; x <= SIZE; x++) {
					bool *ring[8];
					const int count = get_ring(x, y, ring);
					int switches = 0;
					for (int i = 0; i < count; i++) {
						switches += *ring[i] != *ring[(i + 1) % count];
					}
					const bool is_border = x == 0 || y == 0 || x == SIZE || y == SIZE;
					if (switches > 2 || (is_border && switches > 0)) {
						for (int i = 0; i < count; i++) {
							if (*ring[i]) {
								*ring[i] = false;
								changed = true;
							}
						}
						if (!p_triangles) {
							for (int half_y = MAX(y - 1, 0); half_y <= MIN(y, SIZE - 1); half_y++) {
								for (int half_x = MAX(x - 1, 0); half_x <= MIN(x, SIZE - 1); half_x++) {
									walls[half_y][half_x][0] = false;
									walls[half_y][half_x][1] = false;
								}
							}
						}
					}
				}
			}
		}
		for (int y = 0; y < SIZE; y++) {
			for (int x = 0; x < SIZE; x++) {
				const Point &a = grid[y][x];
				const Point &b = grid[y][x + 1];
				const Point &c = grid[y + 1][x + 1];
				const Point &d = grid[y + 1][x];
				if (p_triangles) {
					LocalVector<Point> first({ a, b, c });
					LocalVector<Point> second({ a, c, d });
					(walls[y][x][0] ? blocked : open).push_back(first);
					(walls[y][x][1] ? blocked : open).push_back(second);
				} else {
					LocalVector<Point> square({ a, b, c, d });
					(walls[y][x][0] ? blocked : open).push_back(square);
				}
			}
		}
		for (const LocalVector<Point> &polygon : blocked) {
			for (const Point &corner : polygon) {
				corners.push_back(corner);
			}
		}
		// Close the seams between obstacles with narrow diamonds.
		const uint32_t count = blocked.size();
		for (uint32_t i = 0; i < count; i++) {
			for (uint32_t j = 0; j < i; j++) {
				LocalVector<Point> shared;
				for (const Point &a : blocked[i]) {
					for (const Point &b : blocked[j]) {
						if (a.x == b.x && a.y == b.y) {
							shared.push_back(a);
						}
					}
				}
				if (shared.size() == 2) {
					const Point a = shared[0];
					const Point b = shared[1];
					const Point middle = { (a.x + b.x) * 0.5, (a.y + b.y) * 0.5 };
					const Point side = { (b.y - a.y) * 0.01, (a.x - b.x) * 0.01 };
					LocalVector<Point> diamond({ a, { middle.x + side.x, middle.y + side.y }, b, { middle.x - side.x, middle.y - side.y } });
					blocked.push_back(diamond);
				}
			}
		}
	}
};

struct Server {
	NavigationServer2D *server = NavigationServer2D::get_singleton();
	RID map = server->map_create();
	LocalVector<RID> regions;
	RID link;

	Server(const Map &p_map, int p_regions) {
		server->map_set_active(map, true);
		server->map_set_use_async_iterations(map, false);
		for (int i = 0; i < p_regions; i++) {
			// Vertical strips, so that some routes cross from region to region.
			Ref<NavigationPolygon> mesh;
			mesh.instantiate();
			Vector<Vector2> vertices;
			HashMap<Vector2, int> ids;
			for (uint32_t polygon_id = 0; polygon_id < p_map.open.size(); polygon_id++) {
				const LocalVector<Point> &polygon = p_map.open[polygon_id];
				if (CLAMP((int)(polygon[0].x + 50.0) / 100 * p_regions / Map::SIZE, 0, p_regions - 1) != i) {
					continue;
				}
				Vector<int> indices;
				for (const Point &point : polygon) {
					const Vector2 vertex(point.x, point.y);
					if (!ids.has(vertex)) {
						ids[vertex] = vertices.size();
						vertices.push_back(vertex);
					}
					indices.push_back(ids[vertex]);
				}
				mesh->add_polygon(indices);
			}
			mesh->set_vertices(vertices);
			RID region = server->region_create();
			server->region_set_use_async_iterations(region, false);
			server->region_set_map(region, map);
			server->region_set_navigation_polygon(region, mesh);
			regions.push_back(region);
		}
		server->physics_process(0.0);
		server->map_force_update(map);
	}

	Vector<Vector2> get_path(const Point &p_from, const Point &p_to, bool p_shortest, int p_max_polygons = 4096) const {
		Ref<NavigationPathQueryParameters2D> parameters;
		parameters.instantiate();
		parameters->set_map(map);
		parameters->set_start_position(Vector2(p_from.x, p_from.y));
		parameters->set_target_position(Vector2(p_to.x, p_to.y));
		parameters->set_path_search_max_polygons(p_max_polygons);
		parameters->set_pathfinding_algorithm(p_shortest ? NavigationPathQueryParameters2D::PATHFINDING_ALGORITHM_SHORTEST_ROUTE : NavigationPathQueryParameters2D::PATHFINDING_ALGORITHM_ASTAR);
		Ref<NavigationPathQueryResult2D> result;
		result.instantiate();
		server->query_path(parameters, result);
		return result->get_path();
	}

	~Server() {
		if (link.is_valid()) {
			server->free_rid(link);
		}
		for (const RID &region : regions) {
			server->free_rid(region);
		}
		server->free_rid(map);
		server->physics_process(0.0);
	}
};

static double get_length(const Vector<Vector2> &p_path) {
	double length = 0.0;
	for (int i = 1; i < p_path.size(); i++) {
		length += p_path[i - 1].distance_to(p_path[i]);
	}
	return length;
}

static Point get_random_point(RandomPCG &r_rng, const Map &p_map) {
	const LocalVector<Point> &polygon = p_map.open[r_rng.rand(p_map.open.size())];
	Point point;
	double sum = 0.0;
	for (const Point &corner : polygon) {
		const double weight = 0.02 + r_rng.randd();
		point.x += corner.x * weight;
		point.y += corner.y * weight;
		sum += weight;
	}
	return { point.x / sum, point.y / sum };
}

TEST_CASE("[SceneTree][Fork][Navigation2D] The shortest route is found on all kinds of maps") {
	RandomPCG rng(7);
	int routes = 0;
	int shorter = 0;
	int wrong = 0;
	for (int i = 0; i < 24; i++) {
		const Map map(rng, i % 2 == 1, 0.15 + 0.05 * (i % 5));
		const Server server(map, i % 3 == 2 ? 3 : 1);
		for (int j = 0; j < 40; j++) {
			// Every fourth route starts and ends right at corners.
			const Point from = j % 4 == 3 ? map.open[rng.rand(map.open.size())][0] : get_random_point(rng, map);
			const Point to = j % 4 == 3 ? map.open[rng.rand(map.open.size())][1] : get_random_point(rng, map);
			const double exact = map.solve(from, to);
			const Vector<Vector2> usual = server.get_path(from, to, false);
			const Vector<Vector2> shortest = server.get_path(from, to, true);
			if (exact == Math::INF) {
				CHECK(usual == shortest); // As close as it gets.
				continue;
			}
			routes++;
			if (Math::abs(get_length(shortest) - exact) > 0.01) {
				wrong++;
				MESSAGE("map ", i, " route ", j, " exact ", exact, " found ", get_length(shortest), " usual ", get_length(usual));
			}
			for (int k = 1; k < shortest.size(); k++) {
				CHECK_FALSE(map.is_blocked({ shortest[k - 1].x, shortest[k - 1].y }, { shortest[k].x, shortest[k].y }, 0.01));
			}
			shorter += get_length(shortest) < get_length(usual) - 0.01;
		}
	}
	CHECK(wrong == 0);
	CHECK(shorter > routes / 10);
}

TEST_CASE("[SceneTree][Fork][Navigation2D] The shortest route isn't used where it isn't the cheapest") {
	RandomPCG rng(3);
	const Map map(rng, false, 0.25);
	Server server(map, 3);
	const auto compare = [&]() {
		for (int i = 0; i < 40; i++) {
			const Point from = get_random_point(rng, map);
			const Point to = get_random_point(rng, map);
			CHECK(server.get_path(from, to, false) == server.get_path(from, to, true));
		}
	};
	SUBCASE("With different costs") {
		server.server->region_set_travel_cost(server.regions[1], 5.0);
		server.server->physics_process(0.0);
		server.server->map_force_update(server.map);
		compare();
	}
	SUBCASE("With a target that can't be reached") {
		Ref<NavigationPolygon> island;
		island.instantiate();
		island->set_vertices(Vector<Vector2>({ Vector2(2000, 0), Vector2(2100, 0), Vector2(2100, 100), Vector2(2000, 100) }));
		island->add_polygon(Vector<int>({ 0, 1, 2, 3 }));
		RID region = server.server->region_create();
		server.regions.push_back(region);
		server.server->region_set_use_async_iterations(region, false);
		server.server->region_set_map(region, server.map);
		server.server->region_set_navigation_polygon(region, island);
		server.server->physics_process(0.0);
		server.server->map_force_update(server.map);
		for (int i = 0; i < 20; i++) {
			const Point from = get_random_point(rng, map);
			const Vector<Vector2> path = server.get_path(from, { 2050, 50 }, true);
			CHECK(path == server.get_path(from, { 2050, 50 }, false));
			CHECK(path[path.size() - 1].x < 1300);
		}
	}
	SUBCASE("With links") {
		server.link = server.server->link_create();
		server.server->link_set_map(server.link, server.map);
		server.server->link_set_start_position(server.link, Vector2(50, 50));
		server.server->link_set_end_position(server.link, Vector2(1150, 1150));
		server.server->physics_process(0.0);
		server.server->map_force_update(server.map);
		compare();
	}
}

#ifdef MODULE_NAVIGATION_3D_ENABLED

TEST_CASE("[SceneTree][Fork][Navigation3D] The shortest route is found on level ground, and never a longer one on hills") {
	NavigationServer3D *server = NavigationServer3D::get_singleton();
	RandomPCG rng(11);
	int routes = 0;
	int shorter[2] = {};
	int wrong = 0;
	for (int i = 0; i < 12; i++) {
		const Map map(rng, i % 4 >= 2, 0.3);
		const bool has_hills = i % 2 == 1;
		// From pixels to meters.
		const auto to_3d = [&](const Point &p_point) {
			const double x = p_point.x * 0.02;
			const double z = p_point.y * 0.02;
			return Vector3(x, has_hills ? 1.5 * Math::sin(x * 0.7) * Math::sin(z * 0.6) : 0.5, z);
		};
		Ref<NavigationMesh> mesh;
		mesh.instantiate();
		Vector<Vector3> vertices;
		for (const LocalVector<Point> &polygon : map.open) {
			Vector<int> indices;
			for (const Point &point : polygon) {
				indices.push_back(vertices.size());
				vertices.push_back(to_3d(point));
			}
			mesh->add_polygon(indices);
		}
		mesh->set_vertices(vertices);
		RID map_rid = server->map_create();
		server->map_set_active(map_rid, true);
		server->map_set_use_async_iterations(map_rid, false);
		RID region = server->region_create();
		server->region_set_use_async_iterations(region, false);
		server->region_set_map(region, map_rid);
		server->region_set_navigation_mesh(region, mesh);
		server->physics_process(0.0);
		server->map_force_update(map_rid);

		for (int j = 0; j < 40; j++) {
			const Point from = get_random_point(rng, map);
			const Point to = get_random_point(rng, map);
			double lengths[2] = {};
			for (int k = 0; k < 2; k++) {
				Ref<NavigationPathQueryParameters3D> parameters;
				parameters.instantiate();
				parameters->set_map(map_rid);
				parameters->set_start_position(to_3d(from));
				parameters->set_target_position(to_3d(to));
				parameters->set_pathfinding_algorithm(k == 1 ? NavigationPathQueryParameters3D::PATHFINDING_ALGORITHM_SHORTEST_ROUTE : NavigationPathQueryParameters3D::PATHFINDING_ALGORITHM_ASTAR);
				Ref<NavigationPathQueryResult3D> result;
				result.instantiate();
				server->query_path(parameters, result);
				const Vector<Vector3> path = result->get_path();
				for (int l = 1; l < path.size(); l++) {
					lengths[k] += path[l - 1].distance_to(path[l]);
				}
			}
			const double exact = map.solve(from, to) * 0.02;
			if (exact == Math::INF) {
				CHECK(lengths[0] == lengths[1]);
				continue;
			}
			routes++;
			shorter[has_hills] += lengths[1] < lengths[0] - 0.001;
			CHECK(lengths[1] < lengths[0] + 0.001);
			if (!has_hills && Math::abs(lengths[1] - exact) > 0.001) {
				wrong++;
			}
		}
		server->free_rid(region);
		server->free_rid(map_rid);
		server->physics_process(0.0);
	}
	CHECK(wrong == 0);
	CHECK(shorter[0] > 10);
	CHECK(shorter[1] > 10);
}

#endif // MODULE_NAVIGATION_3D_ENABLED

} // namespace TestForkShortestRoute

#endif // MODULE_NAVIGATION_2D_ENABLED
