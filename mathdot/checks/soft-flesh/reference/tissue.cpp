// Real tissue physics for one movement: nonlinear, nearly incompressible rubber-like flesh around moving bones.
// Tetrahedra with volume averaged at the points (Bonet and Burton 1998, so that they don't lock), small explicit steps.
// Unknown is what is left after skinning, so that a still figure looks the same as in the game.
// g++ -O3 -march=native -fno-math-errno -fopenmp tissue.cpp -o tissue ; tissue IN OUT
#include <omp.h>
#include <xmmintrin.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <algorithm>
typedef float F;
struct V { F x, y, z; };
static V operator+(V a, V b) { return { a.x + b.x, a.y + b.y, a.z + b.z }; }
static V operator-(V a, V b) { return { a.x - b.x, a.y - b.y, a.z - b.z }; }
static V operator*(V a, F s) { return { a.x * s, a.y * s, a.z * s }; }
static F dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return { a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x }; }
template <class T> std::vector<T> read(FILE *f, size_t n) {
	std::vector<T> v(n);
	if (fread(v.data(), sizeof(T), n, f) != n) { puts("short file"); exit(1); }
	return v;
}
int main(int argc, char **argv) {
	FILE *f = fopen(argv[1], "rb");
	std::vector<int> head = read<int>(f, 8);
	int nodes = head[0], tets = head[1], bones = head[2], frames = head[3], every = head[4], per = head[5];
	std::vector<float> k = read<float>(f, 4); // frame time, squeeze, lag, density
	std::vector<V> rest = read<V>(f, nodes);
	std::vector<int> fixed = read<int>(f, nodes), wi = read<int>(f, nodes * 4), tet = read<int>(f, tets * 4);
	std::vector<float> ww = read<float>(f, nodes * 4), stiff = read<float>(f, tets), full = read<float>(f, tets);
	std::vector<float> pose = read<float>(f, size_t(frames) * bones * 12); // rows of 3x4
	// A smooth, flat surface that flesh can't pass, for each frame: its normal and distance, then an edge beyond which it ends (direction and distance).
	std::vector<float> wall = head[6] ? read<float>(f, size_t(frames) * 8) : std::vector<float>();
	// How far each point lies outside of the skin, whose edge runs through the cells.
	std::vector<float> outside = head[7] ? read<float>(f, nodes) : std::vector<float>(nodes, 0.0f);
	fclose(f);
	FILE *out = fopen(argv[2], "wb");
	const F dt = k[0] / per, squeeze = k[1], lag = k[2];
	std::vector<V> u(nodes, V{ 0, 0, 0 }), v = u, a = u, sag = u;
	std::vector<F> mass(nodes, 0), room(nodes, 0), vol(tets), ratio(nodes), J(tets), press(nodes);
	for (int t = 0; t < tets; t++) {
		int *e = &tet[t * 4];
		V p = rest[e[0]], d1 = rest[e[1]] - p, d2 = rest[e[2]] - p, d3 = rest[e[3]] - p;
		F six = dot(d1, cross(d2, d3));
		if (six < 0) { std::swap(e[2], e[3]); six = -six; }
		vol[t] = six / 6 * full[t];
		for (int i = 0; i < 4; i++) { mass[e[i]] += vol[t] * k[3] / 4; room[e[i]] += vol[t] / 4; }
	}
	std::vector<V> dy(size_t(tets) * 3), flat = dy, axis(nodes * 2), skinned(nodes);
	for (int t = 0; t < tets; t++) {
		int *e = &tet[t * 4];
		V p = rest[e[0]], d1 = rest[e[1]] - p, d2 = rest[e[2]] - p, d3 = rest[e[3]] - p;
		F inv = 1 / dot(d1, cross(d2, d3));
		flat[t * 3] = cross(d2, d3) * inv; flat[t * 3 + 1] = cross(d3, d1) * inv; flat[t * 3 + 2] = cross(d1, d2) * inv;
	}
	int threads = omp_get_max_threads();
	std::vector<std::vector<V>> force(threads, std::vector<V>(nodes));
	std::vector<std::vector<F>> gather(threads, std::vector<F>(nodes));
	std::vector<F> now(bones * 12), acc(bones * 12);
	for (int frame = 0; frame + 1 < frames; frame++) {
		for (int s = 0; s < per; s++) {
			F t = F(s) / per, h = k[0];
			const float *p1 = &pose[size_t(frame) * bones * 12], *p2 = p1 + bones * 12, *p0 = frame ? p1 - bones * 12 : p1, *p3 = frame + 2 < frames ? p2 + bones * 12 : p2;
			for (int i = 0; i < bones * 12; i++) { // Smooth curve through the frames, and its acceleration. (Uniform cubic B-spline: no jumps in acceleration.)
				F b0 = (1 - t) * (1 - t) * (1 - t) / 6, b1 = (3 * t * t * t - 6 * t * t + 4) / 6, b2 = (-3 * t * t * t + 3 * t * t + 3 * t + 1) / 6, b3 = t * t * t / 6;
				now[i] = b0 * p0[i] + b1 * p1[i] + b2 * p2[i] + b3 * p3[i];
				acc[i] = ((1 - t) * p0[i] + (3 * t - 2) * p1[i] + (1 - 3 * t) * p2[i] + t * p3[i]) / (h * h);
			}
			float w[8] = {};
			for (int i = 0; i < 8 && !wall.empty(); i++) w[i] = wall[frame * 8 + i] * (1 - t) + wall[(frame + 1) * 8 + i] * t;
#pragma omp parallel
			{
				_mm_setcsr(_mm_getcsr() | 0x8040); // No denormal numbers, they are slow.
				int me = omp_get_thread_num();
				std::vector<V> &fo = force[me];
				std::vector<F> &ga = gather[me];
				std::fill(fo.begin(), fo.end(), V{ 0, 0, 0 });
				std::fill(ga.begin(), ga.end(), F(0));
#pragma omp for
				for (int n = 0; n < nodes; n++) {
					F m[12] = {}, c[12] = {};
					for (int i = 0; i < 4; i++) {
						F w = ww[n * 4 + i];
						if (w > 0) for (int j = 0; j < 12; j++) { m[j] += w * now[wi[n * 4 + i] * 12 + j]; c[j] += w * acc[wi[n * 4 + i] * 12 + j]; }
					}
					V r = rest[n];
					axis[n * 2] = { m[0], m[4], m[8] };
					axis[n * 2 + 1] = { m[1], m[5], m[9] };
					a[n] = { c[0] * r.x + c[1] * r.y + c[2] * r.z + c[3], c[4] * r.x + c[5] * r.y + c[6] * r.z + c[7], c[8] * r.x + c[9] * r.y + c[10] * r.z + c[11] };
					skinned[n] = { m[0] * r.x + m[1] * r.y + m[2] * r.z + m[3], m[4] * r.x + m[5] * r.y + m[6] * r.z + m[7], m[8] * r.x + m[9] * r.y + m[10] * r.z + m[11] };
					// Gravity, less the gravity that the figure was modeled under, which turns with the body.
					V down = { -9.81f * m[1], -9.81f * m[5], -9.81f * m[9] };
					sag[n] = V{ 0, -9.81f, 0 } - down;
				}
#pragma omp for
				for (int e = 0; e < tets; e++) {
					int *q = &tet[e * 4];
					// The tetrahedron at rest, turned the way its skin is turned. (Skinning also squashes it, in armpits even flat. That is not followed.)
					V rx = { 0, 0, 0 }, ry = rx;
					for (int i = 0; i < 4; i++) { rx = rx + axis[q[i] * 2]; ry = ry + axis[q[i] * 2 + 1]; }
					rx = rx * (1 / std::sqrt(dot(rx, rx)));
					ry = ry - rx * dot(rx, ry);
					ry = ry * (1 / std::sqrt(dot(ry, ry)));
					V rz = cross(rx, ry), U[3];
					F M[9]; // D u * inverse(D), to which 1 is added
					for (int l = 0; l < 3; l++) {
						V r = flat[e * 3 + l];
						dy[e * 3 + l] = rx * r.x + ry * r.y + rz * r.z;
						U[l] = u[q[l + 1]] - u[q[0]];
					}
					for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) {
						M[i * 3 + j] = i == j;
						for (int l = 0; l < 3; l++) M[i * 3 + j] += (&U[l].x)[i] * (&dy[e * 3 + l].x)[j];
					}
					J[e] = M[0] * (M[4] * M[8] - M[5] * M[7]) - M[1] * (M[3] * M[8] - M[5] * M[6]) + M[2] * (M[3] * M[7] - M[4] * M[6]);
					for (int i = 0; i < 4; i++) ga[q[i]] += J[e] * vol[e] / 4;
				}
#pragma omp for
				for (int n = 0; n < nodes; n++) {
					F s = 0;
					for (int i = 0; i < threads; i++) s += gather[i][n];
					ratio[n] = room[n] > 0 ? s / room[n] - 1 : 0;
				}
#pragma omp for
				for (int e = 0; e < tets; e++) {
					int *q = &tet[e * 4];
					V *g = &dy[e * 3];
					V U[3] = { u[q[1]] - u[q[0]], u[q[2]] - u[q[0]], u[q[3]] - u[q[0]] }, W[3] = { v[q[1]] - v[q[0]], v[q[2]] - v[q[0]], v[q[3]] - v[q[0]] };
					F A[9], D[9]; // A = F, D = rate
					for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) {
						F s = i == j, r = 0;
						for (int l = 0; l < 3; l++) { s += (&U[l].x)[i] * (&g[l].x)[j]; r += (&W[l].x)[i] * (&g[l].x)[j]; }
						A[i * 3 + j] = s; D[i * 3 + j] = r;
					}
					V r0 = { A[0], A[1], A[2] }, r1 = { A[3], A[4], A[5] }, r2 = { A[6], A[7], A[8] };
					V k0 = cross(r1, r2), k1 = cross(r2, r0), k2 = cross(r0, r1); // cofactors
					F j = dot(r0, k0);
					F safe = j > 0.2f ? j : 0.2f;
					F G = stiff[e], pr = (ratio[q[0]] + ratio[q[1]] + ratio[q[2]] + ratio[q[3]]) / 4 * squeeze * G - G / safe;
					F tr = (D[0] + D[4] + D[8]) * 2 / 3, eta = G * lag;
					F P[9] = { G * r0.x + pr * k0.x + eta * (2 * D[0] - tr), G * r0.y + pr * k0.y + eta * (D[1] + D[3]), G * r0.z + pr * k0.z + eta * (D[2] + D[6]),
						G * r1.x + pr * k1.x + eta * (D[3] + D[1]), G * r1.y + pr * k1.y + eta * (2 * D[4] - tr), G * r1.z + pr * k1.z + eta * (D[5] + D[7]),
						G * r2.x + pr * k2.x + eta * (D[6] + D[2]), G * r2.y + pr * k2.y + eta * (D[7] + D[5]), G * r2.z + pr * k2.z + eta * (2 * D[8] - tr) };
					V sum = { 0, 0, 0 };
					for (int l = 0; l < 3; l++) {
						V h = { P[0] * g[l].x + P[1] * g[l].y + P[2] * g[l].z, P[3] * g[l].x + P[4] * g[l].y + P[5] * g[l].z, P[6] * g[l].x + P[7] * g[l].y + P[8] * g[l].z };
						h = h * -vol[e];
						fo[q[l + 1]] = fo[q[l + 1]] + h;
						sum = sum + h;
					}
					fo[q[0]] = fo[q[0]] - sum;
				}
#pragma omp for
				for (int n = 0; n < nodes; n++) {
					if (fixed[n] || mass[n] <= 0) { u[n] = v[n] = V{ 0, 0, 0 }; continue; }
					V s = { 0, 0, 0 };
					for (int i = 0; i < threads; i++) s = s + force[i][n];
					v[n] = v[n] + (s * (1 / mass[n]) + sag[n] - a[n]) * dt;
					u[n] = u[n] + v[n] * dt;
					if (!wall.empty()) {
						V x = axis[n * 2], y = axis[n * 2 + 1], to = { w[0], w[1], w[2] };
						x = x * (1 / std::sqrt(dot(x, x)));
						y = y - x * dot(x, y);
						y = y * (1 / std::sqrt(dot(y, y)));
						V z = cross(x, y), at = skinned[n] + x * u[n].x + y * u[n].y + z * u[n].z;
						F depth = w[3] - dot(at, to) - outside[n];
						if (depth > 0 && depth < 0.15f && dot(at, V{ w[4], w[5], w[6] }) > w[7]) {
							V own = { dot(x, to), dot(y, to), dot(z, to) };
							u[n] = u[n] + own * std::min(depth, 2 * dt); // At most 2 m/s, so that nothing is thrown.
							F into = dot(v[n], own);
							if (into < 0) v[n] = v[n] - own * into;
						}
					}
				}
			}
		}
		if ((frame + 1) % every == 0) {
			fwrite(u.data(), sizeof(V), nodes, out);
			F most = 0;
			for (V &p : u) most = dot(p, p) <= most ? most : dot(p, p);
			if (!(most < 0.04f)) { printf("blew up at frame %d\n", frame); return 1; }
			if (argc > 3 && frame >= atoi(argv[3])) { printf("%.2f mm\n", std::sqrt(most) * 1000); return 0; }
		}
	}
	fclose(out);
}
