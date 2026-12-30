// Checks the cloth solver against school physics, without the engine around it.
//
// g++ -O2 -std=c++17 -I. -Iplatform/linuxbsd mathdot/research/cloth/test_solver.cpp core/math/vector3.cpp -o /tmp/test_solver && /tmp/test_solver

#include "scene/3d/mathdot_cloth_solver.h"

#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <functional>

// The few things of the engine that the solver's list of numbers needs.
template <bool Z> void *Memory::alloc_static(size_t p_bytes, bool p_pad_align) { return malloc(p_bytes); }
void *Memory::realloc_static(void *p_memory, size_t p_bytes, bool p_pad_align) { return realloc(p_memory, p_bytes); }
void Memory::free_static(void *p_ptr, bool p_pad_align) { free(p_ptr); }
void _err_print_error(const char *, const char *, int, const char *, bool, ErrorHandlerType) {}
void _err_print_error(const char *, const char *, int, const char *, const char *, bool, ErrorHandlerType) {}
void _err_print_index_error(const char *, const char *, int, int64_t, int64_t, const char *, const char *, const char *, bool, bool) { abort(); }
void _err_flush_stdout() {}
bool is_print_verbose_enabled() { return false; }
String itos(int64_t) { return String(); }

static int failed = 0;

static void expect(const char *p_what, double p_value, double p_low, double p_high) {
	const bool good = p_value >= p_low && p_value <= p_high;
	failed += !good;
	printf("%-62s %9.4f  (%g to %g) %s\n", p_what, p_value, p_low, p_high, good ? "ok" : "WRONG");
}

// A sheet of cloth, held where p_reach says 0.
static MathdotClothSolver make_sheet(int p_columns, int p_rows, const std::function<Vector3(float, float)> &p_shape, const std::function<float(int, int)> &p_reach, float p_bend = 5e-4f) {
	MathdotClothSolver s;
	s.follow = 0.0f;
	auto at = [&](int x, int y) { return uint32_t(y * p_columns + x); };
	for (int y = 0; y < p_rows; y++) {
		for (int x = 0; x < p_columns; x++) {
			s.target.push_back(p_shape(x / float(p_columns - 1), y / float(p_rows - 1)));
			s.reach.push_back(p_reach(x, y));
			s.held_by.push_back(UINT32_MAX);
			s.held_length.push_back(0.0f);
		}
	}
	s.position.resize(s.target.size());
	s.previous.resize(s.target.size());
	s.target_from.resize(s.target.size());
	auto link = [&](uint32_t a, uint32_t b, float p_give, bool p_bend_link = false) {
		MathdotClothSolver::Link l;
		l.a = a;
		l.b = b;
		l.give = p_give;
		l.length = s.target[a].distance_to(s.target[b]);
		if (!s.is_held(a) || !s.is_held(b)) {
			(p_bend_link ? s.bends : s.links).push_back(l);
		}
	};
	for (int y = 0; y < p_rows; y++) {
		for (int x = 0; x < p_columns; x++) {
			if (x + 1 < p_columns) {
				link(at(x, y), at(x + 1, y), 0);
			}
			if (y + 1 < p_rows) {
				link(at(x, y), at(x, y + 1), 0);
			}
			if (x + 1 < p_columns && y + 1 < p_rows) {
				link(at(x + 1, y), at(x, y + 1), 0);
				for (uint32_t i : { at(x, y), at(x + 1, y), at(x, y + 1), at(x + 1, y), at(x + 1, y + 1), at(x, y + 1) }) {
					s.triangles.push_back(i);
				}
			}
		}
	}
	for (int y = 0; y + 1 < p_rows; y++) {
		for (int x = 0; x + 1 < p_columns; x++) {
			link(at(x, y), at(x + 1, y + 1), p_bend, true);
			if (x + 2 < p_columns) {
				link(at(x + 2, y), at(x, y + 1), p_bend, true);
			}
			if (y + 2 < p_rows) {
				link(at(x + 1, y), at(x, y + 2), p_bend, true);
			}
		}
	}
	// The way to the nearest held point, as the node finds it (straight, because the sheets are flat).
	for (uint32_t i = 0; i < s.target.size(); i++) {
		float best = 1e20f;
		for (uint32_t j = 0; j < s.target.size(); j++) {
			if (s.is_held(j) && s.target[i].distance_to(s.target[j]) < best) {
				best = s.target[i].distance_to(s.target[j]);
				s.held_by[i] = j;
				s.held_length[i] = best * 1.02f;
			}
		}
	}
	s.reset();
	return s;
}

static float most_stretch(const MathdotClothSolver &s) {
	float most = 0;
	for (const MathdotClothSolver::Link &l : s.links) {
		most = MAX(most, s.position[l.a].distance_to(s.position[l.b]) / l.length - 1.0f);
	}
	return most;
}

static float usual_stretch(const MathdotClothSolver &s) { // 99 of 100 threads are below it.
	LocalVector<float> all;
	for (const MathdotClothSolver::Link &l : s.links) {
		all.push_back(s.position[l.a].distance_to(s.position[l.b]) / l.length - 1.0f);
	}
	all.sort();
	return all[all.size() * 99 / 100];
}

int main() {
	const float frame = 1.0f / 60.0f;
	const float free_reach = 100.0f;

	{ // Hangs still from its top edge.
		MathdotClothSolver s = make_sheet(20, 30, [](float x, float y) { return Vector3(x * 0.8f, -y * 1.2f, 0); }, [&](int x, int y) { return y == 0 ? 0.0f : free_reach; });
		for (int i = 0; i < 300; i++) {
			s.step(frame);
		}
		expect("sheet that hangs: lowest point, m", s.position[29 * 20 + 10].y, -1.23, -1.19);
		expect("sheet that hangs: most stretched thread", most_stretch(s), 0, 0.05);
	}
	{ // Falls from level, like a door on its hinge. A thin strip is a chain, whose slowest swing is known (Bernoulli): 2 pi / 1.2024 * sqrt(L / g).
		const float length = 1.0f, tilt = 0.08f;
		MathdotClothSolver s = make_sheet(3, 30, [&](float x, float y) { return Vector3(x * 0.07f, -y * length * cosf(tilt), y * length * sinf(tilt)); }, [&](int x, int y) { return y == 0 ? 0.0f : free_reach; }, 1.0f);
		s.wind_grip = 0;
		s.damping = 0.4f;
		int crossings = 0;
		float first = 0, last = 0, before = 1, now = 0;
		for (int i = 0; i < 1200; i++) {
			s.step(frame);
			now += frame;
			float z = 0;
			for (const Vector3 &p : s.position) {
				z += p.z;
			}
			if ((z > 0) != (before > 0)) {
				last = now;
				first = crossings++ == 0 ? now : first;
			}
			before = z;
		}
		expect("strip that swings: seconds per swing over theory", 2.0 * (last - first) / (crossings - 1) / (2 * Math::PI / 1.2024 * sqrt(length / 9.8)), 0.96, 1.04);
	}
	{ // Wind from the front holds a light sheet at an angle, where its push equals gravity along the arc.
		MathdotClothSolver s = make_sheet(3, 3, [](float x, float y) { return Vector3(x * 0.5f, -y * 0.5f, 0); }, [&](int x, int y) { return y == 0 ? 0.0f : free_reach; }, 0);
		s.wind = Vector3(0, 0, 5);
		s.wind_grip = 1;
		s.damping = 2;
		for (int i = 0; i < 1200; i++) {
			s.step(frame);
		}
		const Vector3 end = s.position[7];
		const double angle = atan2(end.z, -end.y);
		// Per mass: grip * wind * cos(angle) = gravity * sin(angle).
		expect("sheet in the wind: tangent of its angle", tan(angle), 5 / 9.8 * 0.9, 5 / 9.8 * 1.1);
	}
	{ // Drops over a round bar.
		MathdotClothSolver s = make_sheet(30, 30, [](float x, float y) { return Vector3(x - 0.5f, 0.3f, y - 0.5f); }, [&](int x, int y) { return free_reach; });
		s.capsules.resize(1);
		s.capsules[0].from[0] = s.capsules[0].to[0] = Vector3(-2, 0, 0);
		s.capsules[0].from[1] = s.capsules[0].to[1] = Vector3(2, 0, 0);
		for (uint32_t i = 0; i < s.position.size(); i++) {
			s.room.push_back(0.15f);
		}
		s.friction = 0.5f;
		float deepest = 0;
		s.capsules[0].radius[0] = s.capsules[0].radius[1] = 0.15f;
		for (int i = 0; i < 180; i++) {
			s.step(frame);
			for (const Vector3 &p : s.position) {
				deepest = MAX(deepest, 0.15f - Math::sqrt(p.y * p.y + p.z * p.z));
			}
		}
		expect("sheet over a bar: deepest point in it, mm", deepest * 1000, -1, 0.1);
		expect("sheet over a bar: middle stays on top, m", s.position[15 * 30 + 15].y, 0.145, 0.16);
		expect("sheet over a bar: most stretched thread", most_stretch(s), 0, 0.05);
	}
	{ // Held along its top like a cape, and shaken hard.
		MathdotClothSolver s = make_sheet(24, 32, [](float x, float y) { return Vector3(x, -y * 1.3f, 0); }, [&](int x, int y) { return y == 0 ? 0.0f : free_reach; });
		const LocalVector<Vector3> home(s.target);
		float most = 0, farthest = 0;
		for (int i = 0; i < 600; i++) {
			for (uint32_t j = 0; j < s.target.size(); j++) {
				s.target[j] = home[j] + Vector3(sinf(i * 0.1f), 0, sinf(i * 0.13f)) * 0.5f;
			}
			s.step(frame);
			most += usual_stretch(s) / 600;
			for (const Vector3 &p : s.position) {
				farthest = MAX(farthest, p.length());
			}
		}
		expect("shaken at 3 m/s: 99 of 100 threads stretch less than, mean", most, 0, 0.2);
		expect("shaken: farthest point, m (it doesn't fly apart)", farthest, 0, 3);
	}
	{ // Time for a cape of a usual size.
		MathdotClothSolver s = make_sheet(41, 48, [](float x, float y) { return Vector3(x * 0.8f, -y * 1.3f, 0.02f * sinf(x * 30)); }, [&](int x, int y) { return y == 0 ? 0.0f : 0.6f; });
		s.capsules.resize(8);
		for (int j = 0; j < 8; j++) {
			s.capsules[j].from[0] = s.capsules[j].to[0] = Vector3(0.1f * j, 0, -0.3f);
			s.capsules[j].from[1] = s.capsules[j].to[1] = Vector3(0.1f * j, -1, -0.3f);
			s.capsules[j].radius[0] = s.capsules[j].radius[1] = 0.1f;
		}
		for (uint32_t i = 0; i < s.position.size() * 8; i++) {
			s.room.push_back(0.1f);
		}
		const auto start = std::chrono::steady_clock::now();
		for (int i = 0; i < 300; i++) {
			s.step(frame);
		}
		const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count() / 300;
		printf("%zu points, %zu links, 8 capsules: %.3f ms per frame on this computer\n", (size_t)s.position.size(), (size_t)s.links.size(), ms);
	}
	printf(failed ? "%d WRONG\n" : "all ok\n", failed);
	return failed != 0;
}
