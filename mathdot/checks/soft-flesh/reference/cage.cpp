// The live cage, on the processor: the same steps as the graphics card takes, to compare with real tissue physics.
// Cubes of flesh with one point each, and springs against the ways of bending that this one point can't see.
// g++ -O3 -march=native -fno-math-errno -fopenmp cage.cpp -o cage ; cage IN OUT
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
typedef float F;
struct V { F x, y, z; };
static V operator+(V a, V b) { return { a.x + b.x, a.y + b.y, a.z + b.z }; }
static V operator-(V a, V b) { return { a.x - b.x, a.y - b.y, a.z - b.z }; }
static V operator*(V a, F s) { return { a.x * s, a.y * s, a.z * s }; }
static F dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return { a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x }; }
template <class T> std::vector<T> read(FILE *f, size_t n) { std::vector<T> v(n); if (fread(v.data(), sizeof(T), n, f) != n) puts("short"); return v; }
int main(int, char **argv) {
	FILE *f = fopen(argv[1], "rb");
	std::vector<int> hd = read<int>(f, 6);
	int nodes = hd[0], cells = hd[1], bones = hd[2], frames = hd[3], subs = hd[4];
	std::vector<float> k = read<float>(f, 4); // frame time, squeeze, lag, cell size
	std::vector<V> rest = read<V>(f, nodes);
	std::vector<int> wi = read<int>(f, nodes * 4), cell = read<int>(f, cells * 8);
	std::vector<float> ww = read<float>(f, nodes * 4), mass = read<float>(f, nodes), hold = read<float>(f, nodes), stiff = read<float>(f, cells);
	std::vector<float> pose = read<float>(f, size_t(frames) * bones * 12);
	fclose(f);
	FILE *out = fopen(argv[2], "wb");
	const F dt = k[0], h = k[3], ds = dt / subs;
	std::vector<V> u(nodes, V{ 0, 0, 0 }), v = u, last = u, speed = u, pull = u, y = u;
	std::vector<V> force(cells * 8);
	std::vector<std::vector<int>> at(nodes);
	for (int i = 0; i < cells * 8; i++) at[cell[i]].push_back(i);
	for (int fr = 0; fr < frames; fr++) {
		const float *b = &pose[size_t(fr) * bones * 12];
#pragma omp parallel for
		for (int n = 0; n < nodes; n++) {
			F m[12] = {};
			for (int i = 0; i < 4; i++) for (int j = 0; j < 12; j++) m[j] += ww[n * 4 + i] * b[wi[n * 4 + i] * 12 + j];
			V r = rest[n], p = { m[0] * r.x + m[1] * r.y + m[2] * r.z + m[3], m[4] * r.x + m[5] * r.y + m[6] * r.z + m[7], m[8] * r.x + m[9] * r.y + m[10] * r.z + m[11] };
			V ax = { m[0], m[4], m[8] }, ay = { m[1], m[5], m[9] };
			ax = ax * (1 / std::sqrt(dot(ax, ax)));
			ay = ay - ax * dot(ax, ay);
			ay = ay * (1 / std::sqrt(dot(ay, ay)));
			V az = cross(ax, ay);
			V now = fr ? (p - last[n]) * (1 / dt) : V{ 0, 0, 0 };
			V a = V{ 0, -9.81f, 0 } - (now - speed[n]) * (1 / dt);
			pull[n] = V{ dot(ax, a), dot(ay, a), dot(az, a) } - V{ 0, -9.81f, 0 };
			last[n] = p;
			speed[n] = now;
		}
		for (int s = 0; s < subs; s++) {
#pragma omp parallel for
			for (int c = 0; c < cells; c++) {
				int *q = &cell[c * 8];
				F G = stiff[c];
				V *fo = &force[c * 8];
				V d[3] = {}, w[3] = {}, hg[4] = {};
				for (int i = 0; i < 8; i++) {
					F sx = i & 4 ? 1 : -1, sy = i & 2 ? 1 : -1, sz = i & 1 ? 1 : -1;
					V a = u[q[i]], r = v[q[i]];
					d[0] = d[0] + a * sx; d[1] = d[1] + a * sy; d[2] = d[2] + a * sz;
					w[0] = w[0] + r * sx; w[1] = w[1] + r * sy; w[2] = w[2] + r * sz;
					V z = a + r * k[2];
					hg[0] = hg[0] + z * (sx * sy); hg[1] = hg[1] + z * (sy * sz); hg[2] = hg[2] + z * (sz * sx); hg[3] = hg[3] + z * (sx * sy * sz);
				}
				F g = 1 / (4 * h);
				for (int i = 0; i < 3; i++) { d[i] = d[i] * g; w[i] = w[i] * (g * k[2]); }
				d[0].x += 1; d[1].y += 1; d[2].z += 1; // columns of F
				V c0 = cross(d[1], d[2]), c1 = cross(d[2], d[0]), c2 = cross(d[0], d[1]);
				F J = dot(d[0], c0), safe = std::max(J, 0.2f), tr = (w[0].x + w[1].y + w[2].z);
				F p = k[1] * (J - 1) - 1 / safe, t = tr / 3; // One third of the lag for volume.
				V P0 = d[0] + c0 * p + V{ 2 * w[0].x + t, w[0].y + w[1].x, w[0].z + w[2].x };
				V P1 = d[1] + c1 * p + V{ w[1].x + w[0].y, 2 * w[1].y + t, w[1].z + w[2].y };
				V P2 = d[2] + c2 * p + V{ w[2].x + w[0].z, w[2].y + w[1].z, 2 * w[2].z + t };
				F scale = -G * h * h / 4, bend = -G * h / 64;
				for (int i = 0; i < 8; i++) {
					F sx = i & 4 ? 1 : -1, sy = i & 2 ? 1 : -1, sz = i & 1 ? 1 : -1;
					fo[i] = (P0 * sx + P1 * sy + P2 * sz) * scale + (hg[0] * (3 * sx * sy) + hg[1] * (3 * sy * sz) + hg[2] * (3 * sz * sx) + hg[3] * (1.5f * sx * sy * sz)) * bend;
				}
			}
#pragma omp parallel for
			for (int n = 0; n < nodes; n++) {
				V sum = { 0, 0, 0 };
				for (int i : at[n]) sum = sum + force[i];
				// The hold of the bone is solved for the end of the step, so that it can't overshoot.
				v[n] = (v[n] + (sum * (1 / mass[n]) + pull[n]) * ds - u[n] * (ds * hold[n])) * (1 / (1 + ds * ds * hold[n] + ds * k[2] * hold[n]));
				u[n] = u[n] + v[n] * ds;
			}
		}
		fwrite(u.data(), sizeof(V), nodes, out);
	}
}
