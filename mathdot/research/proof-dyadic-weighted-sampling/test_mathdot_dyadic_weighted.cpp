/**************************************************************************/
/* Native research fixture only; no shipping class or engine edits.       */
/**************************************************************************/
#include "core/math/random_number_generator.h"
#include "core/math/random_pcg.h"
#include "core/object/class_db.h"
#include "core/templates/vector.h"
#include "tests/test_macros.h"

#include <algorithm>
#include <cfenv>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <limits>
#include <initializer_list>

TEST_FORCE_LINK(test_mathdot_dyadic_weighted)

namespace TestMathdotDyadicWeighted {

constexpr uint32_t CAP = 1U << 24;

class PreparedTable {
	Vector<float> weights; // COW value snapshot, never expose mutable storage.
	Vector<float> prefix; // Every admitted cumulative value exactly representable.
	float total = 0;
	int64_t last = -1;
	bool ready = false;
	bool fast = false;

public:
	bool prepare(const Vector<float> &p_weights, int p_k) {
		if (ready || p_weights.is_empty() || p_weights.size() > 65536) {
			return false;
		}
		for (float w : p_weights) {
			if (!std::isfinite(w) || w < 0.0f) {
				return false;
			}
		}
		weights = p_weights;
		ready = true;
		if (p_k < -32 || p_k > 32) {
			return true; // Explicit legacy fallback.
		}
		const double q = std::ldexp(1.0, p_k);
		uint32_t sum = 0;
		prefix.resize(weights.size());
		for (int64_t i = 0; i < weights.size(); ++i) {
			double count = double(weights[i]) / q;
			if (count > CAP || std::floor(count) != count || count > double(CAP - sum)) {
				prefix.clear();
				return true;
			}
			const uint32_t n = uint32_t(count);
			sum += n;
			prefix.write[i] = std::ldexp(float(sum), p_k);
			if (n > 0) {
				last = i;
			}
		}
		total = std::ldexp(float(sum), p_k);
		fast = true;
		return true;
	}

	bool is_fast() const { return fast; }
	bool is_ready() const { return ready; }

	int64_t sample_u(float p_u) const {
		// Only test-directed u or the actual randf output, never arbitrary external input.
		const float d = p_u * total;
		int64_t lo = 0, hi = prefix.size();
		while (lo < hi) {
			const int64_t mid = lo + (hi - lo) / 2;
			if (prefix[mid] > d) {
				hi = mid;
			} else {
				lo = mid + 1;
			}
		}
		return lo < prefix.size() ? lo : last;
	}

	int64_t draw(RandomPCG &rng) const {
		if (!ready) {
			return -1;
		}
		if (!fast) {
			return rng.rand_weighted(weights);
		}
		return sample_u(rng.randf()); // even if total is zero.
	}

	int64_t draw_public(RandomNumberGenerator &rng) const {
		if (!ready) {
			return -1;
		}
		if (!fast) {
			return rng.rand_weighted(weights);
		}
		return sample_u(float(rng.randf())); // real_t public wrapper returns original float.
	}
};

static Vector<float> make_weights(int n, int k, int family, uint64_t seed) {
	RandomPCG gen(seed);
	Vector<float> result;
	result.resize(n);
	uint32_t sum = 0;
	for (int i = 0; i < n; i++) {
		uint32_t v = 1 + (gen.rand() % 64);
		if (family == 1 && gen.rand() % 10 != 0) {
			v = 0;
		}
		if (family == 2) {
			v = 0;
		}
		if (family == 3) {
			v = gen.rand() % 32;
		}
		sum += v;
		result.write[i] = std::ldexp(float(v), k);
	}
	if (family == 3) {
		const int i = n / 2;
		uint32_t v = uint32_t(std::ldexp(result[i], -k));
		result.write[i] = std::ldexp(float(v + CAP - sum), k);
	}
	return result;
}

static Vector<float> vector_of(float a, float b, float c) {
	Vector<float> v;
	v.push_back(a);
	v.push_back(b);
	v.push_back(c);
	return v;
}

static float serial_total(const Vector<float> &w) {
	float s = 0.0f;
	for (float x : w) {
		s += x;
	}
	return s;
}

static int64_t last_positive(const Vector<float> &w) {
	for (int64_t i = w.size() - 1; i >= 0; --i) {
		if (w[i] > 0.0f) {
			return i;
		}
	}
	return -1;
}

static int64_t serial_at_u(const Vector<float> &w, float total, int64_t last, float u) {
	float d = u * total;
	for (int64_t i = 0; i < w.size(); ++i) {
		d -= w[i];
		if (d < 0.0f) {
			return i;
		}
	}
	return last;
}

TEST_CASE("[MathdotWeighted] IEEE native prerequisites and public binding") {
	CHECK(std::numeric_limits<float>::is_iec559);
	CHECK(std::numeric_limits<float>::digits == 24);
	CHECK(std::numeric_limits<float>::radix == 2);
	CHECK(std::fegetround() == FE_TONEAREST);
	CHECK(ClassDB::has_method("RandomNumberGenerator", "rand_weighted"));
	CHECK_FALSE(ClassDB::has_method("RandomNumberGenerator", "rand_weighted_prepared"));
	CHECK_FALSE(ClassDB::class_exists("MathdotPreparedWeightedTable")); // fixture adds no shipping API.
}

TEST_CASE("[MathdotWeighted] Actual PCG state and boundary parity") {
	const int sizes[] = { 16, 64, 512, 4096 };
	const int exponents[] = { -32, -11, 0, 19, 32 };
	const uint64_t seeds[] = { 0xB5826ULL, 0xF31A22ULL };
	uint64_t draws = 0;
	for (uint64_t seed : seeds) {
		for (int n : sizes) {
			for (int k : exponents) {
				for (int family = 0; family < 4; ++family) {
					Vector<float> w = make_weights(n, k, family, seed + n + k + family);
					PreparedTable p;
					REQUIRE(p.prepare(w, k));
					REQUIRE(p.is_fast());
					RandomPCG baseline(seed), candidate(seed);
					for (int i = 0; i < 1024; ++i) {
						CHECK(baseline.rand_weighted(w) == p.draw(candidate));
						CHECK(baseline.get_state() == candidate.get_state());
						++draws;
					}
					const float s = serial_total(w);
					const int64_t last = last_positive(w);
					CHECK(serial_at_u(w, s, last, 0.0f) == p.sample_u(0.0f));
					CHECK(serial_at_u(w, s, last, 1.0f) == p.sample_u(1.0f));
					if (s > 0.0f) {
						float prefix = 0.0f;
						for (int i = 0; i < n; ++i) {
							prefix += w[i];
							if (i % (n / 16) == 0 || i == n - 1) {
								const float u = prefix / s;
								const float boundary[] = { std::nextafter(u, 0.0f), u, std::nextafter(u, 1.0f) };
								for (float v : boundary) {
									CHECK(serial_at_u(w, s, last, v) == p.sample_u(v));
								}
							}
						}
					}
				}
			}
		}
	}
	std::printf("MATHDOT_WEIGHTED_NATIVE_SEQUENCE_DRAWS=%llu\n", (unsigned long long)draws);
	// Independently constructed default-increment PCG states, verified before assertions.
#if defined(CLZ32)
	const uint64_t one_state = 6792046047914391429ULL; // first output 3598256281, second 0xffffffff.
#else
	const uint64_t one_state = 576458553280167936ULL; // first output 0xffffffff.
#endif
	RandomPCG sentinel(123);
	sentinel.set_state(0);
	REQUIRE(sentinel.randf() == 0.0f);
	sentinel.set_state(one_state);
	REQUIRE(sentinel.randf() == 1.0f);
	const Vector<float> w = vector_of(0.0f, 4.0f, 0.0f);
	PreparedTable p;
	REQUIRE(p.prepare(w, 0));
	for (const uint64_t state : { uint64_t(0), one_state }) {
		RandomPCG a(123), b(123);
		a.set_state(state);
		b.set_state(state);
		CHECK(a.rand_weighted(w) == 1);
		CHECK(p.draw(b) == 1);
		CHECK(a.get_state() == b.get_state());
	}
}

TEST_CASE("[MathdotWeighted] Fallback, immutable snapshot and public RNG") {
	const Vector<float> cases[] = { vector_of(0.1f, 0.2f, 0.3f), vector_of(float(CAP), 1.0f, 1.0f), vector_of(1.0f, 2.0f, 0.0f) };
	for (int j = 0; j < 3; ++j) {
		PreparedTable p;
		REQUIRE(p.prepare(cases[j], j == 2 ? 33 : 0));
		REQUIRE_FALSE(p.is_fast());
		RandomPCG a(42), b(42);
		for (int i = 0; i < 4096; ++i) {
			CHECK(a.rand_weighted(cases[j]) == p.draw(b));
			CHECK(a.get_state() == b.get_state());
		}
	}
	Vector<float> mutable_input = vector_of(1.0f, 0.0f, 0.0f);
	PreparedTable p;
	REQUIRE(p.prepare(mutable_input, 0));
	mutable_input.write[0] = 0.0f;
	mutable_input.write[1] = 1.0f;
	CHECK_FALSE(p.prepare(mutable_input, 0));
	RandomPCG state(42);
	CHECK(p.draw(state) == 0);
	CHECK(state.rand_weighted(mutable_input) == 1);
	const Vector<float> unsupported[] = { Vector<float>(), vector_of(-1.0f, 0.0f, 1.0f), vector_of(std::numeric_limits<float>::infinity(), 0.0f, 0.0f), vector_of(std::numeric_limits<float>::quiet_NaN(), 0.0f, 0.0f) };
	for (const Vector<float> &bad : unsupported) {
		PreparedTable x;
		CHECK_FALSE(x.prepare(bad, 0));
		CHECK_FALSE(x.is_ready());
		const uint64_t before = state.get_state();
		CHECK(x.draw(state) == -1);
		CHECK(state.get_state() == before);
	}
	for (int j = 0; j < 3; ++j) {
		PreparedTable table;
		const Vector<float> w = j == 0 ? vector_of(1.0f, 2.0f, 0.0f) : (j == 1 ? vector_of(0.1f, 0.2f, 0.3f) : vector_of(0.0f, 0.0f, 0.0f));
		REQUIRE(table.prepare(w, 0));
		Ref<RandomNumberGenerator> a, b;
		a.instantiate();
		b.instantiate();
		a->set_seed(77);
		b->set_seed(77);
		for (int i = 0; i < 1024; ++i) {
			CHECK(a->rand_weighted(w) == table.draw_public(**b));
			CHECK(a->get_state() == b->get_state());
		}
	}
}

TEST_CASE("[MathdotWeighted] Native repeated-table benchmark") {
	using Clock = std::chrono::steady_clock;
	const int sizes[] = { 16, 64, 512, 4096 };
	for (int n : sizes) {
		for (int family = 0; family <= 2; ++family) {
			Vector<float> w = make_weights(n, 0, family == 2 ? 0 : family, 0xD3119);
			if (family == 2) {
				w.write[n / 2] = 0.1f; // unsupported table: actual legacy dispatch benchmark.
			}
			for (int rep = 0; rep < 5; ++rep) {
				PreparedTable table;
				const auto build_begin = Clock::now();
				const bool prepared = table.prepare(w, 0);
				const auto build_end = Clock::now();
				REQUIRE(prepared);
				REQUIRE(table.is_fast() == (family != 2));
				const auto linear_build_begin = Clock::now();
				const float sum = serial_total(w);
				const int64_t last = last_positive(w);
				const auto linear_build_end = Clock::now();
				uint64_t hash[3] = {}, state[3] = {};
				double elapsed[3] = {};
				constexpr int count = 8192;
				for (int iter = 0; iter < 3; ++iter) {
					const int mode = (iter + rep) % 3;
					RandomPCG warm(0x1247 + rep);
					uint64_t warm_hash = 0;
					for (int j = 0; j < 128; ++j) {
						const int64_t index = mode == 0 ? warm.rand_weighted(w) : (mode == 1 ? serial_at_u(w, sum, last, warm.randf()) : table.draw(warm));
						warm_hash ^= uint64_t(index + 1);
					}
					// Keep warm-up observable without including it in timed region.
					if (warm_hash == UINT64_MAX) std::printf("warm=%llu\\n", (unsigned long long)warm_hash);
					RandomPCG rng(0x7317 + rep);
					uint64_t check = 0;
					const auto begin = Clock::now();
					for (int j = 0; j < count; ++j) {
						const int64_t index = mode == 0 ? rng.rand_weighted(w) : (mode == 1 ? serial_at_u(w, sum, last, rng.randf()) : table.draw(rng));
						check = (check * 1099511628211ULL) ^ uint64_t(index + 1);
					}
					const auto end = Clock::now();
					elapsed[mode] = std::chrono::duration<double, std::nano>(end - begin).count();
					hash[mode] = check;
					state[mode] = rng.get_state();
				}
				REQUIRE(hash[0] == hash[1]);
				REQUIRE(hash[0] == hash[2]);
				REQUIRE(state[0] == state[1]);
				REQUIRE(state[0] == state[2]);
				const double build_ns = std::chrono::duration<double, std::nano>(build_end - build_begin).count();
				const double linear_build_ns = std::chrono::duration<double, std::nano>(linear_build_end - linear_build_begin).count();
				std::printf("MATHDOT_WEIGHTED_BENCH n=%d family=%d rep=%d count=%d legacy_ns=%.0f cached_ns=%.0f prepared_ns=%.0f cached_setup_ns=%.0f prepared_setup_ns=%.0f hash=%llu\n", n, family, rep, count, elapsed[0], elapsed[1], elapsed[2], linear_build_ns, build_ns, (unsigned long long)hash[0]);
			}
		}
	}
}

} // namespace TestMathdotDyadicWeighted
