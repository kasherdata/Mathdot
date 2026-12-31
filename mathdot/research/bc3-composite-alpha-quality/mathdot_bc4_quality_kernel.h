// SPDX-License-Identifier: MIT
// Offline BC4 UNORM single-channel quality kernel. Fixed 4x4 blocks only.
// No engine/default path, allocation or platform-specific GPU assumptions.
#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <limits>

namespace MathdotBC4QualityKernel {
using Block = std::array<uint8_t, 16>;
using Bytes = std::array<uint8_t, 8>;
using Palette = std::array<int, 8>;
constexpr uint32_t MAX_NODES = 4096;
enum class Mode { LOCAL, EXACT };
enum class Status { NATIVE, LOCAL, EXACT, CAPPED_LOCAL };
struct Error {
	int64_t sse = 0;
	int maximum = 0;
};
struct Metrics {
	Error ideal;
	Error floor;
};
struct Choice {
	Bytes bytes{};
	Metrics metrics{};
	Status status = Status::NATIVE;
	uint32_t nodes = 0;
	bool cap_reached = false;
};
struct Endpoint {
	int64_t sse = std::numeric_limits<int64_t>::max();
	int maximum = std::numeric_limits<int>::max();
	int a = 0, b = 0;
};
struct Histogram {
	std::array<int, 16> value{};
	std::array<int, 16> count{};
	int size = 0;
};
inline bool no_worse(const Metrics &a, const Metrics &b) {
	return a.ideal.sse <= b.ideal.sse && a.ideal.maximum <= b.ideal.maximum &&
			a.floor.sse <= b.floor.sse && a.floor.maximum <= b.floor.maximum;
}
inline bool improves(const Metrics &a, const Metrics &b) {
	return no_worse(a, b) && (a.ideal.sse < b.ideal.sse || a.floor.sse < b.floor.sse);
}
inline Palette palette(int a, int b, bool six) {
	Palette p{ 35 * a, 35 * b };
	if (!six) {
		for (int k = 1; k < 7; ++k) {
			p[k + 1] = 5 * ((7 - k) * a + k * b);
		}
	} else {
		for (int k = 1; k < 5; ++k) {
			p[k + 1] = 7 * ((5 - k) * a + k * b);
		}
		p[6] = 0;
		p[7] = 8925;
	}
	return p;
}
inline Histogram histogram(const Block &v) {
	Histogram h;
	for (int x : v) {
		int k = 0;
		while (k < h.size && h.value[k] != 35 * x) {
			++k;
		}
		if (k == h.size) {
			h.value[k] = 35 * x;
			++h.size;
		}
		++h.count[k];
	}
	return h;
}
inline Endpoint score(const Histogram &h, int a, int b) {
	const auto p = palette(a, b, a <= b);
	Endpoint r{ 0, 0, a, b };
	for (int i = 0; i < h.size; ++i) {
		int d = 8925;
		for (int y : p) {
			d = std::min(d, std::abs(h.value[i] - y));
		}
		r.sse += int64_t(d) * d * h.count[i];
		r.maximum = std::max(r.maximum, d);
	}
	return r;
}
inline bool better(const Endpoint &a, const Endpoint &b) {
	return a.sse < b.sse || (a.sse == b.sse && a.maximum < b.maximum);
}
inline Endpoint local(const Histogram &h, int lo, int hi) {
	Endpoint best;
	for (int mode = 0; mode < 2; ++mode) {
		for (int u = std::max(0, hi - 8); u <= std::min(255, hi + 8); ++u) {
			for (int v = std::max(0, lo - 8); v <= std::min(255, lo + 8); ++v) {
				const int a = mode ? v : u, b = mode ? u : v;
				if (mode ? a > b : a <= b) {
					continue;
				}
				const Endpoint z = score(h, a, b);
				if (better(z, best)) {
					best = z;
				}
			}
		}
	}
	return best;
}
struct Node {
	int a, b, c, d;
	bool six;
	int64_t lb;
};
inline int64_t lower(const Histogram &h, const Node &n) {
	const auto p = palette(n.a, n.c, n.six), q = palette(n.b, n.d, n.six);
	int64_t s = 0;
	for (int i = 0; i < h.size; ++i) {
		const int x = h.value[i];
		int d = 8925;
		for (int k = 0; k < 8; ++k) {
			d = std::min(d, x < p[k] ? p[k] - x : x > q[k] ? x - q[k] : 0);
		}
		s += int64_t(d) * d * h.count[i];
	}
	return s;
}
struct Search {
	Endpoint endpoint;
	uint32_t nodes = 0;
	bool complete = true;
};
inline Search exact(const Histogram &h, Endpoint seed, uint32_t budget) {
	Search r{ seed };
	if (seed.sse == 0) {
		return r;
	}
	budget = std::min(budget, MAX_NODES);
	// Maximum 16 binary splits (8 per axis) plus the other root. Fixed stack.
	std::array<Node, 20> stack{};
	int size = 2;
	stack[0] = { 0, 255, 0, 255, false, 0 };
	stack[1] = { 0, 255, 0, 255, true, 0 };
	while (size > 0) {
		if (r.nodes >= budget) {
			r.complete = false;
			return r;
		}
		const Node n = stack[--size];
		++r.nodes;
		if ((n.six ? n.a > n.d : n.b <= n.c) || n.lb > r.endpoint.sse) {
			continue;
		}
		if (n.a == n.b && n.c == n.d) {
			const Endpoint candidate = score(h, n.a, n.c);
			if (better(candidate, r.endpoint)) {
				r.endpoint = candidate;
			}
			if (r.endpoint.sse == 0) {
				return r;
			}
			continue;
		}
		Node p = n, q = n;
		if (n.b - n.a >= n.d - n.c) {
			p.b = (n.a + n.b) / 2;
			q.a = p.b + 1;
		} else {
			p.d = (n.c + n.d) / 2;
			q.c = p.d + 1;
		}
		p.lb = lower(h, p);
		q.lb = lower(h, q);
		if (size + 2 > int(stack.size())) {
			r.complete = false;
			return r;
		}
		if (p.lb < q.lb) {
			stack[size++] = q;
			stack[size++] = p;
		} else {
			stack[size++] = p;
			stack[size++] = q;
		}
	}
	return r;
}
inline uint64_t to_u64(const Bytes &b) {
	uint64_t z = 0;
	for (int i = 0; i < 8; ++i) {
		z |= uint64_t(b[i]) << (8 * i);
	}
	return z;
}
inline Bytes from_u64(uint64_t z) {
	Bytes b{};
	for (int i = 0; i < 8; ++i) {
		b[i] = uint8_t(z >> (8 * i));
	}
	return b;
}
inline Bytes pack(const Block &v, const Endpoint &s) {
	const auto p = palette(s.a, s.b, s.a <= s.b);
	uint64_t q = s.a | (uint64_t(s.b) << 8);
	for (int i = 0; i < 16; ++i) {
		int k = 0;
		for (int j = 1; j < 8; ++j) {
			if (std::abs(35 * v[i] - p[j]) < std::abs(35 * v[i] - p[k])) {
				k = j;
			}
		}
		q |= uint64_t(k) << (16 + 3 * i);
	}
	return from_u64(q);
}
inline Metrics metrics(const Block &v, const Bytes &b) {
	const auto p = palette(b[0], b[1], b[0] <= b[1]);
	const uint64_t q = to_u64(b);
	Metrics m;
	for (int i = 0; i < 16; ++i) {
		const int entry = p[(q >> (16 + 3 * i)) & 7];
		const int d = std::abs(35 * v[i] - entry);
		const int f = std::abs(int(v[i]) - entry / 35);
		m.ideal.sse += int64_t(d) * d;
		m.ideal.maximum = std::max(m.ideal.maximum, d);
		m.floor.sse += f * f;
		m.floor.maximum = std::max(m.floor.maximum, f);
	}
	return m;
}
inline Choice choose(const Block &v, const Bytes &legacy, Mode mode, uint32_t budget = MAX_NODES) {
	Choice out{ legacy, metrics(v, legacy) };
	if (out.metrics.ideal.sse == 0 && out.metrics.floor.sse == 0) {
		return out; // Preserve the original bytes, even on ties.
	}
	const auto h = histogram(v);
	const Endpoint seed = local(h, *std::min_element(v.begin(), v.end()), *std::max_element(v.begin(), v.end()));
	const Bytes candidate = pack(v, seed);
	const Metrics cm = metrics(v, candidate);
	if (improves(cm, out.metrics)) {
		out.bytes = candidate;
		out.metrics = cm;
		out.status = Status::LOCAL;
	}
	if (mode != Mode::EXACT) {
		return out;
	}
	const Search r = exact(h, seed, budget);
	out.nodes = r.nodes;
	if (!r.complete) {
		out.cap_reached = true;
		if (out.status == Status::LOCAL) {
			out.status = Status::CAPPED_LOCAL;
		}
		return out; // No truncated search result is promoted or mislabeled exact.
	}
	const Bytes found = pack(v, r.endpoint);
	const Metrics fm = metrics(v, found);
	if (improves(fm, out.metrics)) {
		out.bytes = found;
		out.metrics = fm;
		out.status = Status::EXACT;
	}
	return out;
}
} // namespace MathdotBC4QualityKernel

