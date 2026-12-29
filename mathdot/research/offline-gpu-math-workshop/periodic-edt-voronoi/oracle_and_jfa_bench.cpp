// Standalone C++17 verification oracle, 32-bit GLSL 450 shader-ALU emulator,
// constructive int32_t boundary witness, periodic Jump Flooding (JFA / JFA+1 /
// 1+JFA) negative control, and 1-thread vs 4-thread CPU timing baseline for
// the Lane-1 offline periodic Euclidean feature transform demonstrator.
//
// Build (both debug-enabled and -DNDEBUG release modes keep all checks live):
//   g++ -std=c++17 -O2 -Wall -Wextra -Werror -pthread oracle_and_jfa_bench.cpp -o oracle_and_jfa_bench
//   g++ -std=c++17 -O2 -DNDEBUG -Wall -Wextra -Werror -pthread oracle_and_jfa_bench.cpp -o oracle_and_jfa_bench_ndebug

#include <algorithm>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <functional>
#include <limits>
#include <mutex>
#include <random>
#include <string>
#include <thread>
#include <utility>
#include <vector>

namespace {

constexpr int MAX_AXIS = 8192;
constexpr int64_t MAX_PIXELS = 4194304;
constexpr int64_t EMPTY64 = -1;
constexpr int32_t EMPTY32 = -1;
constexpr int32_t NEG_INF32 = std::numeric_limits<int32_t>::min();
constexpr int64_t NEG_INF64 = std::numeric_limits<int64_t>::min();
constexpr uint32_t BASE_SEED = 0x20261229u;
constexpr double PI_VAL = 3.14159265358979323846;

// Live check active in both regular and -DNDEBUG builds.
void require_live(bool ok, const char *what, int a = 0, int b = 0, int64_t extra = 0) {
	if (!ok) {
		std::fprintf(stderr, "VERIFICATION_FAILED [%s] (a=%d, b=%d, extra=%lld)\n",
				what, a, b, static_cast<long long>(extra));
		std::exit(EXIT_FAILURE);
	}
}

int pos_mod(int a, int m) {
	int r = a % m;
	return (r < 0) ? (r + m) : r;
}

int floor_div_int(int a, int b) {
	int q = a / b;
	int r = a % b;
	if (r != 0 && ((r < 0) != (b < 0))) {
		--q;
	}
	return q;
}

// UB-free two's-complement 32-bit integer ALU matching SPIR-V OpIAdd/OpISub/OpIMul/OpSDiv.
inline int32_t u32_to_i32(uint32_t u) {
	int32_t s = 0;
	std::memcpy(&s, &u, sizeof(s));
	return s;
}

inline int32_t alu_add32(int32_t a, int32_t b) {
	return u32_to_i32(static_cast<uint32_t>(a) + static_cast<uint32_t>(b));
}

inline int32_t alu_sub32(int32_t a, int32_t b) {
	return u32_to_i32(static_cast<uint32_t>(a) - static_cast<uint32_t>(b));
}

inline int32_t alu_mul32(int32_t a, int32_t b) {
	return u32_to_i32(static_cast<uint32_t>(a) * static_cast<uint32_t>(b));
}

inline int32_t alu_div32(int32_t num, int32_t denom) {
	require_live(denom > 0, "positive denominator in alu_div32", num, denom);
	return num / denom;
}

struct AluAudit32 {
	int64_t max_pass1_sum_qp = 0;
	int64_t max_pass1_horiz_cost = 0;
	int64_t max_pass2_num = 0;
	int64_t min_pass2_num = 0;
	int64_t max_abs_pass2_num = 0;
	int64_t max_pass2_denom = 0;
	int64_t max_dist_sq = 0;
	int64_t overflow_events = 0;

	void check_i64(int64_t exact_val) {
		if (exact_val < static_cast<int64_t>(std::numeric_limits<int32_t>::min()) ||
				exact_val > static_cast<int64_t>(std::numeric_limits<int32_t>::max())) {
			++overflow_events;
		}
	}
};

struct FeatureOutput {
	std::vector<int32_t> sites;
	std::vector<int32_t> offset_x;
	std::vector<int32_t> offset_y;
	std::vector<int64_t> distance_squared;

	explicit FeatureOutput(size_t n = 0) :
			sites(n, -1), offset_x(n, 0), offset_y(n, 0), distance_squared(n, EMPTY64) {}
};

// Reusable thread pool so 1-thread vs 4-thread benchmarks measure computation
// rather than repeated OS thread spawn/teardown syscalls.
class BarrierThreadPool {
public:
	explicit BarrierThreadPool(int num_threads) :
			thread_count_(std::max(1, num_threads)) {
		if (thread_count_ > 1) {
			workers_.reserve(static_cast<size_t>(thread_count_ - 1));
			for (int t = 1; t < thread_count_; ++t) {
				workers_.emplace_back([this, t]() { worker_loop(t); });
			}
		}
	}

	~BarrierThreadPool() {
		if (thread_count_ > 1) {
			{
				std::lock_guard<std::mutex> lk(mu_);
				stop_ = true;
				++generation_;
			}
			cv_start_.notify_all();
			for (auto &th : workers_) {
				th.join();
			}
		}
	}

	int thread_count() const { return thread_count_; }

	void parallel_for_chunks(int total_items, const std::function<void(int, int, int)> &fn) {
		if (total_items <= 0) {
			return;
		}
		if (thread_count_ == 1 || total_items == 1) {
			fn(0, 0, total_items);
			return;
		}
		{
			std::lock_guard<std::mutex> lk(mu_);
			task_fn_ = &fn;
			total_items_ = total_items;
			remaining_ = thread_count_ - 1;
			++generation_;
		}
		cv_start_.notify_all();

		const int begin0 = 0;
		const int end0 = total_items / thread_count_;
		if (begin0 < end0) {
			fn(0, begin0, end0);
		}

		std::unique_lock<std::mutex> lk(mu_);
		cv_done_.wait(lk, [this]() { return remaining_ == 0; });
	}

private:
	void worker_loop(int tid) {
		uint64_t seen_gen = 0;
		while (true) {
			const std::function<void(int, int, int)> *fn = nullptr;
			int total = 0;
			{
				std::unique_lock<std::mutex> lk(mu_);
				cv_start_.wait(lk, [this, seen_gen]() { return generation_ != seen_gen; });
				seen_gen = generation_;
				if (stop_) {
					return;
				}
				fn = task_fn_;
				total = total_items_;
			}
			const int begin = static_cast<int>((int64_t(tid) * total) / thread_count_);
			const int end = static_cast<int>((int64_t(tid + 1) * total) / thread_count_);
			if (begin < end) {
				(*fn)(tid, begin, end);
			}
			{
				std::lock_guard<std::mutex> lk(mu_);
				--remaining_;
				if (remaining_ == 0) {
					cv_done_.notify_one();
				}
			}
		}
	}

	int thread_count_ = 1;
	std::vector<std::thread> workers_;
	std::mutex mu_;
	std::condition_variable cv_start_;
	std::condition_variable cv_done_;
	uint64_t generation_ = 0;
	int remaining_ = 0;
	int total_items_ = 0;
	bool stop_ = false;
	const std::function<void(int, int, int)> *task_fn_ = nullptr;
};

// ---------------------------------------------------------------------------
// 1. Exhaustive 2D Torus Brute-Force Oracle (64-bit)
// ---------------------------------------------------------------------------

bool lex_less(int64_t d_a, int32_t id_a, int32_t dy_a, int32_t dx_a,
		int64_t d_b, int32_t id_b, int32_t dy_b, int32_t dx_b) {
	if (d_a != d_b) {
		return d_a < d_b;
	}
	if (id_a != id_b) {
		return id_a < id_b;
	}
	if (dy_a != dy_b) {
		return dy_a < dy_b;
	}
	return dx_a < dx_b;
}

FeatureOutput brute_force_features_64(const std::vector<uint8_t> &mask, int w, int h,
		bool wrap_x, bool wrap_y, int64_t wx, int64_t wy) {
	const size_t total = static_cast<size_t>(w) * static_cast<size_t>(h);
	FeatureOutput out(total);
	std::vector<int32_t> active_sites;
	for (int i = 0; i < w * h; ++i) {
		if (mask[static_cast<size_t>(i)] != 0) {
			active_sites.push_back(i);
		}
	}
	if (active_sites.empty()) {
		return out;
	}
	const int min_mx = wrap_x ? -1 : 0;
	const int max_mx = wrap_x ? 1 : 0;
	const int min_my = wrap_y ? -1 : 0;
	const int max_my = wrap_y ? 1 : 0;

	for (int y = 0; y < h; ++y) {
		for (int x = 0; x < w; ++x) {
			int64_t best_d2 = -1;
			int32_t best_site = -1;
			int32_t best_dx = 0;
			int32_t best_dy = 0;
			for (int32_t sid : active_sites) {
				const int sx = sid % w;
				const int sy = sid / w;
				for (int my = min_my; my <= max_my; ++my) {
					const int32_t dy = y - (sy + my * h);
					for (int mx = min_mx; mx <= max_mx; ++mx) {
						const int32_t dx = x - (sx + mx * w);
						const int64_t d2 = wx * int64_t(dx) * dx + wy * int64_t(dy) * dy;
						if (best_site < 0 || lex_less(d2, sid, dy, dx, best_d2, best_site, best_dy, best_dx)) {
							best_d2 = d2;
							best_site = sid;
							best_dx = dx;
							best_dy = dy;
						}
					}
				}
			}
			const size_t idx = static_cast<size_t>(y * w + x);
			out.sites[idx] = best_site;
			out.offset_x[idx] = best_dx;
			out.offset_y[idx] = best_dy;
			out.distance_squared[idx] = best_d2;
		}
	}
	return out;
}

// ---------------------------------------------------------------------------
// 2. Exact 64-Bit Separable Periodic Feature Transform (1-Thread & N-Thread)
// ---------------------------------------------------------------------------

struct StackNode64 {
	int64_t pos;
	int64_t cost;
	int64_t start;
	int32_t site_id;
};

struct Pass1Cell64 {
	int64_t cost;
	int32_t site_id;
	int32_t dx;
};

inline int64_t ceil_div64(int64_t num, int64_t denom) {
	const int64_t q = num / denom;
	const int64_t r = num - q * denom;
	return q + (r > 0 ? 1 : 0);
}

void feature_transform_64bit(const uint8_t *mask, int w, int h,
		bool wrap_x, bool wrap_y, int64_t wx, int64_t wy,
		FeatureOutput &out, BarrierThreadPool *pool = nullptr) {
	const size_t total = static_cast<size_t>(w) * static_cast<size_t>(h);
	out.sites.resize(total);
	out.offset_x.resize(total);
	out.offset_y.resize(total);
	out.distance_squared.resize(total);

	const int copies_x = wrap_x ? 3 : 1;
	const int copies_y = wrap_y ? 3 : 1;
	const int qbase_x = wrap_x ? w : 0;
	const int qbase_y = wrap_y ? h : 0;
	const int nthreads = (pool != nullptr) ? pool->thread_count() : 1;

	std::vector<Pass1Cell64> pass1(total);
	std::vector<std::vector<StackNode64>> stacks(static_cast<size_t>(nthreads));
	const size_t max_line_stack = static_cast<size_t>(std::max(copies_x * w, copies_y * h));
	for (int t = 0; t < nthreads; ++t) {
		stacks[static_cast<size_t>(t)].resize(max_line_stack);
	}
	std::vector<uint8_t> thread_has_site(static_cast<size_t>(nthreads), 0);

	auto pass1_fn = [&](int tid, int y_begin, int y_end) {
		StackNode64 *st = stacks[static_cast<size_t>(tid)].data();
		uint8_t local_any = 0;
		for (int y = y_begin; y < y_end; ++y) {
			const int row_off = y * w;
			int count = 0;
			for (int copy = 0; copy < copies_x; ++copy) {
				const int64_t base_q = int64_t(copy) * w;
				for (int sx = 0; sx < w; ++sx) {
					if (mask[row_off + sx] == 0) {
						continue;
					}
					const int64_t q = base_q + sx;
					const int32_t sid = row_off + sx;
					int64_t start = NEG_INF64;
					while (count > 0) {
						const StackNode64 &prev = st[count - 1];
						const int64_t num = wx * (q * q - prev.pos * prev.pos);
						const int64_t denom = 2 * wx * (q - prev.pos);
						const int64_t q_div = num / denom;
						const int64_t rem = num - q_div * denom;
						start = q_div + (rem > 0 ? 1 : 0) + ((rem == 0 && sid > prev.site_id) ? 1 : 0);
						if (start > prev.start) {
							break;
						}
						--count;
					}
					if (count == 0) {
						start = NEG_INF64;
					}
					st[count++] = { q, 0, start, sid };
				}
			}
			if (count == 0) {
				for (int x = 0; x < w; ++x) {
					pass1[static_cast<size_t>(row_off + x)] = { EMPTY64, -1, 0 };
				}
				continue;
			}
			local_any = 1;
			int active = 0;
			for (int x = 0; x < w; ++x) {
				const int64_t qx = int64_t(qbase_x) + x;
				while (active + 1 < count && st[active + 1].start <= qx) {
					++active;
				}
				const int32_t dx = static_cast<int32_t>(qx - st[active].pos);
				pass1[static_cast<size_t>(row_off + x)] = {
					wx * int64_t(dx) * dx, st[active].site_id, dx
				};
			}
		}
		thread_has_site[static_cast<size_t>(tid)] = local_any;
	};

	if (pool != nullptr) {
		pool->parallel_for_chunks(h, pass1_fn);
	} else {
		pass1_fn(0, 0, h);
	}

	bool any_site = false;
	for (uint8_t flag : thread_has_site) {
		if (flag != 0) {
			any_site = true;
			break;
		}
	}
	if (!any_site) {
		std::fill(out.sites.begin(), out.sites.end(), -1);
		std::fill(out.offset_x.begin(), out.offset_x.end(), 0);
		std::fill(out.offset_y.begin(), out.offset_y.end(), 0);
		std::fill(out.distance_squared.begin(), out.distance_squared.end(), EMPTY64);
		return;
	}

	auto pass2_fn = [&](int tid, int x_begin, int x_end) {
		StackNode64 *st = stacks[static_cast<size_t>(tid)].data();
		for (int x = x_begin; x < x_end; ++x) {
			int count = 0;
			for (int copy = 0; copy < copies_y; ++copy) {
				const int64_t base_q = int64_t(copy) * h;
				for (int sy = 0; sy < h; ++sy) {
					const Pass1Cell64 &cell = pass1[static_cast<size_t>(sy * w + x)];
					if (cell.cost == EMPTY64) {
						continue;
					}
					const int64_t q = base_q + sy;
					const int32_t sid = cell.site_id;
					int64_t start = NEG_INF64;
					while (count > 0) {
						const StackNode64 &prev = st[count - 1];
						const int64_t num = (cell.cost - prev.cost) + wy * (q * q - prev.pos * prev.pos);
						const int64_t denom = 2 * wy * (q - prev.pos);
						const int64_t q_div = num / denom;
						const int64_t rem = num - q_div * denom;
						start = q_div + (rem > 0 ? 1 : 0) + ((rem == 0 && sid > prev.site_id) ? 1 : 0);
						if (start > prev.start) {
							break;
						}
						--count;
					}
					if (count == 0) {
						start = NEG_INF64;
					}
					st[count++] = { q, cell.cost, start, sid };
				}
			}
			int active = 0;
			for (int y = 0; y < h; ++y) {
				const int64_t qy = int64_t(qbase_y) + y;
				while (active + 1 < count && st[active + 1].start <= qy) {
					++active;
				}
				const StackNode64 &win = st[active];
				const int win_sy = win.site_id / w;
				const int32_t win_dx = pass1[static_cast<size_t>(win_sy * w + x)].dx;
				const int32_t dy = static_cast<int32_t>(qy - win.pos);
				const size_t out_idx = static_cast<size_t>(y * w + x);
				out.sites[out_idx] = win.site_id;
				out.offset_x[out_idx] = win_dx;
				out.offset_y[out_idx] = dy;
				out.distance_squared[out_idx] = win.cost + wy * int64_t(dy) * dy;
			}
		}
	};

	if (pool != nullptr) {
		pool->parallel_for_chunks(w, pass2_fn);
	} else {
		pass2_fn(0, 0, w);
	}
}

// ---------------------------------------------------------------------------
// 3. Exact 32-Bit GLSL 450 Shader-ALU Emulator (edt_pass1_32bit & edt_pass2_32bit)
// ---------------------------------------------------------------------------

// 8-byte ivec2 envelope stack entry matching Stack1Buf / Stack2Buf:
//   - Pass 1: x = (q << 14) | sx, y = start
//   - Pass 2: x = (q << 15) | (dx + 8192), y = start
struct StackEntry32 {
	int32_t x;
	int32_t y;
};
static_assert(sizeof(StackEntry32) == 8, "StackEntry32 must be 8 bytes (ivec2)");

// 8-byte ivec2 Pass-1 output cell matching Pass1OutBuf / Pass1InBuf:
//   - site_id (-1 if empty row), dx (0 if empty row)
struct Pass1Cell32 {
	int32_t site_id;
	int32_t dx;
};
static_assert(sizeof(Pass1Cell32) == 8, "Pass1Cell32 must be 8 bytes (ivec2)");

inline int32_t alu_shr_nonneg32(int32_t v, uint32_t shift) {
	require_live(v >= 0 && shift < 31u, "non-negative logical/arithmetic shift", v, static_cast<int>(shift));
	return u32_to_i32(static_cast<uint32_t>(v) >> shift);
}

inline int32_t alu_pack_p1(int32_t q, int32_t sx) {
	return u32_to_i32((static_cast<uint32_t>(q) << 14u) | static_cast<uint32_t>(sx));
}

inline int32_t alu_pack_p2(int32_t q, int32_t biased_dx) {
	return u32_to_i32((static_cast<uint32_t>(q) << 15u) | static_cast<uint32_t>(biased_dx));
}

void feature_transform_32bit_alu(const uint8_t *mask, int32_t w, int32_t h,
		bool wrap_x, bool wrap_y, int32_t wx, int32_t wy,
		FeatureOutput &out, AluAudit32 *audit = nullptr,
		BarrierThreadPool *pool = nullptr,
		bool bug_mutation_negative_mod = false,
		bool bug_mutation_no_seam_wrap_sx = false) {
	const size_t total = static_cast<size_t>(w) * static_cast<size_t>(h);
	out.sites.resize(total);
	out.offset_x.resize(total);
	out.offset_y.resize(total);
	out.distance_squared.resize(total);

	const int32_t copies_x = wrap_x ? 3 : 1;
	const int32_t copies_y = wrap_y ? 3 : 1;
	const int32_t qbase_x = wrap_x ? w : 0;
	const int32_t qbase_y = wrap_y ? h : 0;
	const int32_t two_h = alu_add32(h, h);
	const int nthreads = (pool != nullptr && audit == nullptr) ? pool->thread_count() : 1;

	std::vector<Pass1Cell32> pass1(total);
	std::vector<std::vector<StackEntry32>> stacks(static_cast<size_t>(nthreads));
	const size_t max_line_stack = static_cast<size_t>(std::max(copies_x * w, copies_y * h));
	for (int t = 0; t < nthreads; ++t) {
		stacks[static_cast<size_t>(t)].resize(max_line_stack);
	}

	// Pass 1: exact instruction mirror of edt_pass1_32bit.comp (8-byte ivec2 stack, zero divisions).
	auto pass1_fn = [&](int tid, int y_begin, int y_end) {
		StackEntry32 *st = stacks[static_cast<size_t>(tid)].data();
		for (int32_t y = y_begin; y < y_end; ++y) {
			const int32_t row_off = alu_mul32(y, w);
			int32_t count = 0;
			for (int32_t copy = 0; copy < copies_x; ++copy) {
				const int32_t copy_off = alu_mul32(copy, w);
				for (int32_t sx = 0; sx < w; ++sx) {
					if (mask[static_cast<size_t>(row_off + sx)] == 0) {
						continue;
					}
					const int32_t q = alu_add32(copy_off, sx);
					const int32_t site_id = alu_add32(row_off, sx);
					int32_t start = NEG_INF32;

					if (audit != nullptr) {
						if (q < 0 || q >= 32768 || sx < 0 || sx >= 8192) {
							++audit->overflow_events;
						}
					}

					while (count > 0) {
						const StackEntry32 &prev = st[count - 1];
						const int32_t prev_p = alu_shr_nonneg32(prev.x, 14u);
						const int32_t prev_sx = prev.x & 16383;
						const int32_t prev_start = prev.y;
						const int32_t prev_id = alu_add32(row_off, prev_sx);

						const int32_t sum_qp = alu_add32(q, prev_p);
						if (audit != nullptr) {
							const int64_t sum64 = int64_t(q) + int64_t(prev_p);
							audit->check_i64(sum64 + 1);
							audit->max_pass1_sum_qp = std::max(audit->max_pass1_sum_qp, sum64);
						}
						const int32_t ceil_q = alu_shr_nonneg32(alu_add32(sum_qp, 1), 1u);
						start = alu_add32(ceil_q, (((sum_qp & 1) == 0 && site_id > prev_id) ? 1 : 0));

						if (start > prev_start) {
							break;
						}
						--count;
					}

					if (count == 0) {
						start = NEG_INF32;
					}
					st[count++] = { alu_pack_p1(q, sx), start };
				}
			}

			if (count == 0) {
				for (int32_t x = 0; x < w; ++x) {
					pass1[static_cast<size_t>(row_off + x)] = { EMPTY32, 0 };
				}
				continue;
			}

			int32_t active = 0;
			for (int32_t x = 0; x < w; ++x) {
				const int32_t qx = alu_add32(qbase_x, x);
				while ((active + 1) < count && st[active + 1].y <= qx) {
					++active;
				}
				const StackEntry32 &win = st[active];
				const int32_t win_pos = alu_shr_nonneg32(win.x, 14u);
				const int32_t win_sx = win.x & 16383;
				const int32_t dx = alu_sub32(qx, win_pos);
				if (audit != nullptr) {
					const int64_t hcost64 = int64_t(wx) * int64_t(dx) * int64_t(dx);
					audit->check_i64(hcost64);
					audit->max_pass1_horiz_cost = std::max(audit->max_pass1_horiz_cost, hcost64);
				}
				pass1[static_cast<size_t>(row_off + x)] = { alu_add32(row_off, win_sx), dx };
			}
		}
	};

	if (pool != nullptr && audit == nullptr) {
		pool->parallel_for_chunks(h, pass1_fn);
	} else {
		pass1_fn(0, 0, h);
	}

	// Pass 2: exact instruction mirror of edt_pass2_32bit.comp (8-byte ivec2 stack, zero final pass1_in reread).
	auto pass2_fn = [&](int tid, int x_begin, int x_end) {
		StackEntry32 *st = stacks[static_cast<size_t>(tid)].data();
		for (int32_t x = x_begin; x < x_end; ++x) {
			int32_t count = 0;
			for (int32_t copy = 0; copy < copies_y; ++copy) {
				const int32_t copy_off = alu_mul32(copy, h);
				for (int32_t sy = 0; sy < h; ++sy) {
					const Pass1Cell32 &cell = pass1[static_cast<size_t>(sy * w + x)];
					const int32_t site_id = cell.site_id;
					if (site_id == EMPTY32) {
						continue;
					}
					const int32_t dx = cell.dx;
					const int32_t entry_cost = alu_mul32(wx, alu_mul32(dx, dx));
					const int32_t q = alu_add32(copy_off, sy);
					const int32_t biased_dx = alu_add32(dx, 8192);
					int32_t start = NEG_INF32;

					if (audit != nullptr) {
						if (q < 0 || q >= 32768 || biased_dx < 1 || biased_dx > 16383) {
							++audit->overflow_events;
						}
					}

					while (count > 0) {
						const StackEntry32 &prev = st[count - 1];
						const int32_t prev_p = alu_shr_nonneg32(prev.x, 15u);
						const int32_t prev_dx = alu_sub32(prev.x & 32767, 8192);
						const int32_t prev_start = prev.y;
						const int32_t prev_cost = alu_mul32(wx, alu_mul32(prev_dx, prev_dx));
						const int32_t prev_sy = (prev_p >= two_h) ? alu_sub32(prev_p, two_h) : ((prev_p >= h) ? alu_sub32(prev_p, h) : prev_p);
						int32_t prev_sx = alu_sub32(x, prev_dx);
						if (!bug_mutation_no_seam_wrap_sx) {
							if (prev_sx < 0) {
								prev_sx = alu_add32(prev_sx, w);
							} else if (prev_sx >= w) {
								prev_sx = alu_sub32(prev_sx, w);
							}
						}
						const int32_t prev_id = alu_add32(alu_mul32(prev_sy, w), prev_sx);

						const int32_t dm = alu_sub32(q, prev_p);
						const int32_t dp = alu_add32(q, prev_p);
						const int32_t diff_sq = alu_mul32(dm, dp);
						const int32_t wy_diff_sq = alu_mul32(wy, diff_sq);
						const int32_t cost_delta = alu_sub32(entry_cost, prev_cost);
						const int32_t num = alu_add32(cost_delta, wy_diff_sq);
						const int32_t denom = alu_mul32(alu_mul32(2, wy), dm);

						if (audit != nullptr) {
							const int64_t diff_sq64 = int64_t(q - prev_p) * int64_t(q + prev_p);
							const int64_t wy_diff64 = int64_t(wy) * diff_sq64;
							const int64_t cdelta64 = int64_t(entry_cost) - int64_t(prev_cost);
							const int64_t num64 = cdelta64 + wy_diff64;
							const int64_t den64 = 2LL * int64_t(wy) * int64_t(q - prev_p);
							audit->check_i64(diff_sq64);
							audit->check_i64(wy_diff64);
							audit->check_i64(cdelta64);
							audit->check_i64(num64);
							audit->check_i64(den64);
							audit->max_pass2_num = std::max(audit->max_pass2_num, num64);
							audit->min_pass2_num = std::min(audit->min_pass2_num, num64);
							audit->max_abs_pass2_num = std::max(audit->max_abs_pass2_num, std::abs(num64));
							audit->max_pass2_denom = std::max(audit->max_pass2_denom, den64);
						}

						const int32_t q_div = alu_div32(num, denom);
						const int32_t qd_prod = alu_mul32(q_div, denom);
						int32_t rem = alu_sub32(num, qd_prod);
						if (bug_mutation_negative_mod && rem < 0) {
							// Simulates undefined GLSL 4.50 negative '%' flipping sign positive.
							rem = -rem;
						}
						const int32_t ceil_q = alu_add32(q_div, (rem > 0) ? 1 : 0);
						start = alu_add32(ceil_q, ((rem == 0 && site_id > prev_id) ? 1 : 0));

						if (start > prev_start) {
							break;
						}
						--count;
					}

					if (count == 0) {
						start = NEG_INF32;
					}
					st[count++] = { alu_pack_p2(q, biased_dx), start };
				}
			}

			if (count == 0) {
				for (int32_t y = 0; y < h; ++y) {
					const size_t idx = static_cast<size_t>(y * w + x);
					out.sites[idx] = EMPTY32;
					out.offset_x[idx] = 0;
					out.offset_y[idx] = 0;
					out.distance_squared[idx] = EMPTY64;
				}
				continue;
			}

			int32_t active = 0;
			for (int32_t y = 0; y < h; ++y) {
				const int32_t qy = alu_add32(qbase_y, y);
				while ((active + 1) < count && st[active + 1].y <= qy) {
					++active;
				}
				const StackEntry32 &win = st[active];
				const int32_t win_pos = alu_shr_nonneg32(win.x, 15u);
				const int32_t win_dx = alu_sub32(win.x & 32767, 8192);
				const int32_t win_sy = (win_pos >= two_h) ? alu_sub32(win_pos, two_h) : ((win_pos >= h) ? alu_sub32(win_pos, h) : win_pos);
				int32_t win_sx = alu_sub32(x, win_dx);
				if (!bug_mutation_no_seam_wrap_sx) {
					if (win_sx < 0) {
						win_sx = alu_add32(win_sx, w);
					} else if (win_sx >= w) {
						win_sx = alu_sub32(win_sx, w);
					}
				}
				const int32_t win_site = alu_add32(alu_mul32(win_sy, w), win_sx);
				const int32_t win_cost = alu_mul32(wx, alu_mul32(win_dx, win_dx));
				const int32_t dy = alu_sub32(qy, win_pos);
				const int32_t d2 = alu_add32(win_cost, alu_mul32(wy, alu_mul32(dy, dy)));
				if (audit != nullptr) {
					const int64_t d2_64 = int64_t(win_cost) + int64_t(wy) * int64_t(dy) * int64_t(dy);
					audit->check_i64(d2_64);
					audit->max_dist_sq = std::max(audit->max_dist_sq, d2_64);
				}
				const size_t idx = static_cast<size_t>(y * w + x);
				out.sites[idx] = win_site;
				out.offset_x[idx] = win_dx;
				out.offset_y[idx] = dy;
				out.distance_squared[idx] = static_cast<int64_t>(d2);
			}
		}
	};

	if (pool != nullptr && audit == nullptr) {
		pool->parallel_for_chunks(w, pass2_fn);
	} else {
		pass2_fn(0, 0, w);
	}
}

// ---------------------------------------------------------------------------
// 4. Algebraic Invariant & Bit-Exact Parity Validator
// ---------------------------------------------------------------------------

bool validate_feature_buffers(const std::vector<uint8_t> &mask, int w, int h,
		bool wrap_x, bool wrap_y, int64_t wx, int64_t wy,
		const FeatureOutput &got, const FeatureOutput &ref, int *bad_pixel = nullptr) {
	const size_t total = static_cast<size_t>(w) * static_cast<size_t>(h);
	if (got.sites.size() != total || got.offset_x.size() != total ||
			got.offset_y.size() != total || got.distance_squared.size() != total) {
		return false;
	}
	bool any_site = false;
	for (uint8_t v : mask) {
		if (v != 0) {
			any_site = true;
			break;
		}
	}
	for (int y = 0; y < h; ++y) {
		for (int x = 0; x < w; ++x) {
			const size_t idx = static_cast<size_t>(y * w + x);
			if (!any_site) {
				if (got.sites[idx] != -1 || got.offset_x[idx] != 0 ||
						got.offset_y[idx] != 0 || got.distance_squared[idx] != EMPTY64) {
					if (bad_pixel != nullptr) {
						*bad_pixel = static_cast<int>(idx);
					}
					return false;
				}
				continue;
			}
			const int32_t sid = got.sites[idx];
			if (sid < 0 || sid >= w * h || mask[static_cast<size_t>(sid)] == 0) {
				if (bad_pixel != nullptr) {
					*bad_pixel = static_cast<int>(idx);
				}
				return false;
			}
			const int sx = sid % w;
			const int sy = sid / w;
			const int32_t dx = got.offset_x[idx];
			const int32_t dy = got.offset_y[idx];
			if (wrap_x) {
				if (pos_mod(x - dx, w) != sx || dx < -(w / 2) || dx > (w - 1) / 2) {
					if (bad_pixel != nullptr) {
						*bad_pixel = static_cast<int>(idx);
					}
					return false;
				}
			} else if (x - dx != sx) {
				if (bad_pixel != nullptr) {
					*bad_pixel = static_cast<int>(idx);
				}
				return false;
			}
			if (wrap_y) {
				if (pos_mod(y - dy, h) != sy || dy < -(h / 2) || dy > (h - 1) / 2) {
					if (bad_pixel != nullptr) {
						*bad_pixel = static_cast<int>(idx);
					}
					return false;
				}
			} else if (y - dy != sy) {
				if (bad_pixel != nullptr) {
					*bad_pixel = static_cast<int>(idx);
				}
				return false;
			}
			const int64_t metric = wx * int64_t(dx) * dx + wy * int64_t(dy) * dy;
			if (metric != got.distance_squared[idx] ||
					got.sites[idx] != ref.sites[idx] ||
					got.offset_x[idx] != ref.offset_x[idx] ||
					got.offset_y[idx] != ref.offset_y[idx] ||
					got.distance_squared[idx] != ref.distance_squared[idx]) {
				if (bad_pixel != nullptr) {
					*bad_pixel = static_cast<int>(idx);
				}
				return false;
			}
		}
	}
	return true;
}

// ---------------------------------------------------------------------------
// 5. Periodic Jump Flooding (JFA, JFA+1, 1+JFA; Rong & Tan 2006 / 2007)
// ---------------------------------------------------------------------------

enum class JfaVariant {
	JFA,
	JFA_PLUS_1,
	ONE_PLUS_JFA
};

void periodic_jfa(const std::vector<uint8_t> &mask, int w, int h,
		JfaVariant variant, std::vector<int32_t> &out_sites, std::vector<int64_t> &out_d2) {
	const size_t total = static_cast<size_t>(w) * static_cast<size_t>(h);
	out_sites.assign(total, -1);
	out_d2.assign(total, EMPTY64);

	bool any = false;
	for (int i = 0; i < w * h; ++i) {
		if (mask[static_cast<size_t>(i)] != 0) {
			out_sites[static_cast<size_t>(i)] = i;
			any = true;
		}
	}
	if (!any) {
		return;
	}

	int max_dim = std::max(w, h);
	int pow2 = 1;
	while (pow2 < max_dim) {
		pow2 <<= 1;
	}
	std::vector<int> strides;
	if (variant == JfaVariant::ONE_PLUS_JFA) {
		strides.push_back(1);
	}
	for (int s = pow2 >> 1; s >= 1; s >>= 1) {
		strides.push_back(s);
	}
	if (variant == JfaVariant::JFA_PLUS_1) {
		strides.push_back(1);
	}

	auto torus_delta = [](int coord, int site_coord, int period) -> int32_t {
		const int r = pos_mod(coord - site_coord, period);
		return static_cast<int32_t>((r * 2 < period) ? r : (r - period));
	};

	std::vector<int32_t> next_sites(total, -1);
	for (int s : strides) {
		for (int y = 0; y < h; ++y) {
			const int ny[3] = { pos_mod(y - s, h), y, pos_mod(y + s, h) };
			for (int x = 0; x < w; ++x) {
				const int nx[3] = { pos_mod(x - s, w), x, pos_mod(x + s, w) };
				int64_t best_d2 = -1;
				int32_t best_id = -1;
				int32_t best_dx = 0;
				int32_t best_dy = 0;

				for (int iy = 0; iy < 3; ++iy) {
					const int row_base = ny[iy] * w;
					for (int ix = 0; ix < 3; ++ix) {
						const int32_t cand = out_sites[static_cast<size_t>(row_base + nx[ix])];
						if (cand < 0) {
							continue;
						}
						const int sx = cand % w;
						const int sy = cand / w;
						// Even-period antipodal pixels (r * 2 == period) yields -period/2,
						// matching the canonical exact torus tie-breaker.
						const int32_t dx = torus_delta(x, sx, w);
						const int32_t dy = torus_delta(y, sy, h);
						const int64_t d2 = int64_t(dx) * dx + int64_t(dy) * dy;
						if (best_id < 0 || lex_less(d2, cand, dy, dx, best_d2, best_id, best_dy, best_dx)) {
							best_d2 = d2;
							best_id = cand;
							best_dx = dx;
							best_dy = dy;
						}
					}
				}
				next_sites[static_cast<size_t>(y * w + x)] = best_id;
			}
		}
		out_sites.swap(next_sites);
	}

	for (int y = 0; y < h; ++y) {
		for (int x = 0; x < w; ++x) {
			const size_t idx = static_cast<size_t>(y * w + x);
			const int32_t cand = out_sites[idx];
			require_live(cand >= 0, "JFA reached every torus pixel", x, y);
			const int32_t dx = torus_delta(x, cand % w, w);
			const int32_t dy = torus_delta(y, cand / w, h);
			out_d2[idx] = int64_t(dx) * dx + int64_t(dy) * dy;
		}
	}
}

// ---------------------------------------------------------------------------
// 6. Seeded 200-Mask Periodic Benchmark Generator (4 Structural Families)
// ---------------------------------------------------------------------------

struct PeriodicMaskCase {
	int mask_index = 0;
	int width = 0;
	int height = 0;
	int family_id = 0;
	const char *family_name = "";
	uint32_t seed = 0;
	int active_sites = 0;
	std::vector<uint8_t> mask;
};

const char *FAMILY_NAMES[4] = {
	"random_poisson_clusters",
	"acute_voronoi_clusters",
	"thin_periodic_slit_barriers",
	"seam_trim_sheet_islands"
};

PeriodicMaskCase generate_periodic_mask_case(int mask_index) {
	const int size = (mask_index < 100) ? 64 : 128;
	const int local_idx = mask_index % 100;
	const int fam_id = local_idx / 25;
	const uint32_t seed = BASE_SEED + static_cast<uint32_t>(mask_index) * 0x9E3779B9u;

	std::mt19937 rng(seed);
	auto rand_int = [&](int lo, int hi) -> int {
		std::uniform_int_distribution<int> dist(lo, hi);
		return dist(rng);
	};
	auto rand_01 = [&]() -> double {
		std::uniform_real_distribution<double> dist(0.0, 1.0);
		return dist(rng);
	};

	const int w = size;
	const int h = size;
	std::vector<uint8_t> mask(static_cast<size_t>(w * h), 0);
	auto put = [&](int px, int py) {
		mask[static_cast<size_t>(pos_mod(py, h) * w + pos_mod(px, w))] = 1;
	};

	if (fam_id == 0) {
		// Random periodic site clouds.
		const int count = (size == 64) ? rand_int(28, 72) : rand_int(56, 160);
		for (int i = 0; i < count; ++i) {
			put(rand_int(0, w - 1), rand_int(0, h - 1));
		}
	} else if (fam_id == 1) {
		// Tightly flanked 3-to-4 seed acute Voronoi wedges straddling torus seams.
		const int n_clusters = (size == 64) ? rand_int(6, 12) : rand_int(10, 20);
		const int dx_choices[4] = { -3, -2, 2, 3 };
		const int dy_choices[4] = { -2, -1, 1, 2 };
		const int seam_x[3] = { 0, 1, w - 1 };
		const int seam_y[3] = { 0, 1, h - 1 };
		for (int c = 0; c < n_clusters; ++c) {
			int cx = rand_int(0, w - 1);
			int cy = rand_int(0, h - 1);
			if (c < 2) {
				cx = seam_x[rand_int(0, 2)];
			} else if (c < 4) {
				cy = seam_y[rand_int(0, 2)];
			}
			put(cx, cy);
			const int dx1 = dx_choices[rand_int(0, 3)];
			const int dy1 = dy_choices[rand_int(0, 3)];
			put(cx + dx1, cy + dy1);
			put(cx - dx1 + rand_int(-1, 1), cy - dy1 + rand_int(-1, 1));
			if (rand_01() < 0.65) {
				put(cx + dy1 * 2, cy - dx1 * 2);
			}
		}
	} else if (fam_id == 2) {
		// Thin 1px periodic diagonal barriers with narrow 2-3px slit apertures and recessed donor seeds.
		const int n_barriers = (size == 64) ? 2 : 3;
		const int slopes[4] = { 1, 2, -1, -2 };
		for (int b = 0; b < n_barriers; ++b) {
			const int x0 = rand_int(0, w - 1);
			const int y0 = rand_int(0, h - 1);
			const int slope_num = slopes[rand_int(0, 3)];
			const int slope_den = (std::abs(slope_num) == 1) ? 1 : 2;
			const int slit_pos = rand_int(0, w - 1);
			const int slit_half = rand_int(1, 2);
			const int nx = -slope_num;
			const int ny = 1;
			for (int t = 0; t < w; ++t) {
				const int bx = x0 + t;
				const int by = y0 + floor_div_int(slope_num * t, slope_den);
				const int d_slit = std::min(pos_mod(t - slit_pos, w), pos_mod(slit_pos - t, w));
				if (d_slit <= slit_half) {
					continue;
				}
				put(bx, by);
			}
			const int sx = x0 + slit_pos - nx * 2;
			const int sy = y0 + floor_div_int(slope_num * slit_pos, slope_den) - ny * 2;
			put(sx, sy);
		}
	} else {
		// Periodic trim-sheet rails + hollow UV islands with narrow 2px entrance pores.
		const int rail_ys[4] = { 0, 1, h - 2, h - 1 };
		const int rail_xs[4] = { 0, 1, w - 2, w - 1 };
		const int rail_y = rail_ys[rand_int(0, 3)];
		const int gap_x = rand_int(0, w - 1);
		for (int x = 0; x < w; ++x) {
			if (std::min(pos_mod(x - gap_x, w), pos_mod(gap_x - x, w)) > 2) {
				put(x, rail_y);
			}
		}
		put(gap_x, rail_y - 2);

		const int rail_x = rail_xs[rand_int(0, 3)];
		const int gap_y = rand_int(0, h - 1);
		for (int y = 0; y < h; ++y) {
			if (std::min(pos_mod(y - gap_y, h), pos_mod(gap_y - y, h)) > 2) {
				put(rail_x, y);
			}
		}
		put(rail_x - 2, gap_y);

		const int n_islands = (size == 64) ? 3 : 5;
		for (int isl = 0; isl < n_islands; ++isl) {
			const int ix = rand_int(0, w - 1);
			const int iy = rand_int(0, h - 1);
			const int rad = (size == 64) ? rand_int(4, 7) : rand_int(6, 11);
			const double pore_angle = rand_01() * 2.0 * PI_VAL;
			const int steps = std::max(24, rad * 8);
			for (int k = 0; k < steps; ++k) {
				const double ang = 2.0 * PI_VAL * static_cast<double>(k) / static_cast<double>(steps);
				double diff = std::fmod(ang - pore_angle + PI_VAL, 2.0 * PI_VAL);
				if (diff < 0.0) {
					diff += 2.0 * PI_VAL;
				}
				diff = std::abs(diff - PI_VAL);
				if (diff < (1.6 / static_cast<double>(rad))) {
					continue;
				}
				const int px = ix + static_cast<int>(std::llround(rad * std::cos(ang)));
				const int py = iy + static_cast<int>(std::llround(rad * std::sin(ang)));
				put(px, py);
			}
			put(ix, iy);
		}
	}

	int active = 0;
	for (uint8_t v : mask) {
		active += (v != 0) ? 1 : 0;
	}
	if (active == 0) {
		put(0, 0);
		active = 1;
	}

	return { mask_index, w, h, fam_id, FAMILY_NAMES[fam_id], seed, active, std::move(mask) };
}

// ---------------------------------------------------------------------------
// 7. Constructive 1D Envelope Overflow Witness Kernel (Theorem 3 Boundary)
// ---------------------------------------------------------------------------

struct SparseCandidate {
	int32_t pos;
	int32_t cost_base_unweighted;
	int32_t site_id;
};

struct OverflowWitnessResult {
	int weight = 0;
	int64_t exact_num64 = 0;
	int32_t alu_num32 = 0;
	int64_t exact_start64 = 0;
	int32_t alu_start32 = 0;
	int64_t middle_period_mismatches = 0;
};

OverflowWitnessResult run_two_candidate_overflow_witness(
		const SparseCandidate &c0, const SparseCandidate &c1, int weight, int axis_len) {
	const int64_t p64 = c0.pos;
	const int64_t q64 = c1.pos;
	const int64_t cp64 = int64_t(weight) * c0.cost_base_unweighted;
	const int64_t cq64 = int64_t(weight) * c1.cost_base_unweighted;
	const int64_t num64 = (cq64 - cp64) + int64_t(weight) * (q64 * q64 - p64 * p64);
	const int64_t den64 = 2LL * int64_t(weight) * (q64 - p64);
	const int64_t qd64 = num64 / den64;
	const int64_t rem64 = num64 - qd64 * den64;
	const int64_t start64 = qd64 + (rem64 > 0 ? 1 : 0) + ((rem64 == 0 && c1.site_id > c0.site_id) ? 1 : 0);

	const int32_t w32 = static_cast<int32_t>(weight);
	const int32_t cp32 = alu_mul32(w32, c0.cost_base_unweighted);
	const int32_t cq32 = alu_mul32(w32, c1.cost_base_unweighted);
	const int32_t dm32 = alu_sub32(c1.pos, c0.pos);
	const int32_t dp32 = alu_add32(c1.pos, c0.pos);
	const int32_t diff_sq32 = alu_mul32(dm32, dp32);
	const int32_t wy_diff32 = alu_mul32(w32, diff_sq32);
	const int32_t num32 = alu_add32(alu_sub32(cq32, cp32), wy_diff32);
	const int32_t den32 = alu_mul32(alu_mul32(2, w32), dm32);
	const int32_t qd32 = alu_div32(num32, den32);
	const int32_t rem32 = alu_sub32(num32, alu_mul32(qd32, den32));
	const int32_t start32 = alu_add32(
			alu_add32(qd32, (rem32 > 0) ? 1 : 0),
			((rem32 == 0 && c1.site_id > c0.site_id) ? 1 : 0));

	int64_t mismatches = 0;
	for (int y = 0; y < axis_len; ++y) {
		const int64_t qy = int64_t(axis_len) + y;
		const int32_t win64 = (start64 <= qy) ? c1.site_id : c0.site_id;
		const int32_t win32 = (int64_t(start32) <= qy) ? c1.site_id : c0.site_id;
		if (win64 != win32) {
			++mismatches;
		}
	}
	return { weight, num64, num32, start64, start32, mismatches };
}

// ---------------------------------------------------------------------------
// 8. Live -DNDEBUG Mutation Negative Controls (Including GLSL Negative '%' Bug)
// ---------------------------------------------------------------------------

int64_t run_mutation_negative_controls() {
	int64_t mutations_caught = 0;

	// (1-4) Empty mask sentinel mutations.
	{
		const std::vector<uint8_t> empty_mask(6, 0);
		const FeatureOutput ref = brute_force_features_64(empty_mask, 3, 2, true, true, 1, 1);
		FeatureOutput ok;
		feature_transform_32bit_alu(empty_mask.data(), 3, 2, true, true, 1, 1, ok);
		require_live(validate_feature_buffers(empty_mask, 3, 2, true, true, 1, 1, ok, ref), "empty baseline");

		FeatureOutput bad = ok;
		bad.sites[0] = 0;
		require_live(!validate_feature_buffers(empty_mask, 3, 2, true, true, 1, 1, bad, ref), "mut empty site");
		++mutations_caught;

		bad = ok;
		bad.offset_x[2] = 1;
		require_live(!validate_feature_buffers(empty_mask, 3, 2, true, true, 1, 1, bad, ref), "mut empty dx");
		++mutations_caught;

		bad = ok;
		bad.offset_y[4] = -1;
		require_live(!validate_feature_buffers(empty_mask, 3, 2, true, true, 1, 1, bad, ref), "mut empty dy");
		++mutations_caught;

		bad = ok;
		bad.distance_squared[5] = 0;
		require_live(!validate_feature_buffers(empty_mask, 3, 2, true, true, 1, 1, bad, ref), "mut empty d2");
		++mutations_caught;
	}

	// (5) Periodic 8x1 seam-inversion tie ({1, 7} equidistant from x = 0).
	{
		const std::vector<uint8_t> seam = { 0, 1, 0, 0, 0, 0, 0, 1 };
		const FeatureOutput ref = brute_force_features_64(seam, 8, 1, true, false, 1, 1);
		FeatureOutput ok;
		feature_transform_32bit_alu(seam.data(), 8, 1, true, false, 1, 1, ok);
		require_live(ok.sites[0] == 1 && ok.offset_x[0] == -1 && ok.sites[4] == 1 && ok.offset_x[4] == 3,
				"8x1 seam tie canonical site 1");
		require_live(validate_feature_buffers(seam, 8, 1, true, false, 1, 1, ok, ref), "8x1 seam baseline");

		FeatureOutput bad = ok;
		bad.sites[0] = 7;
		bad.offset_x[0] = 1;
		require_live(!validate_feature_buffers(seam, 8, 1, true, false, 1, 1, bad, ref), "mut wrong seam site");
		++mutations_caught;
	}

	// (6-8) Even-period 8x8 antipodal self-tie (+4 vs -4) and metric +1 mutation.
	{
		std::vector<uint8_t> anti(64, 0);
		anti[0] = 1;
		const FeatureOutput ref = brute_force_features_64(anti, 8, 8, true, true, 2, 3);
		FeatureOutput ok;
		feature_transform_32bit_alu(anti.data(), 8, 8, true, true, 2, 3, ok);
		const size_t mid = 4 * 8 + 4;
		require_live(ok.offset_x[mid] == -4 && ok.offset_y[mid] == -4, "8x8 antipodal -4 sign");
		require_live(validate_feature_buffers(anti, 8, 8, true, true, 2, 3, ok, ref), "8x8 antipodal baseline");

		FeatureOutput bad = ok;
		bad.offset_x[mid] = 4;
		require_live(!validate_feature_buffers(anti, 8, 8, true, true, 2, 3, bad, ref), "mut antipodal +dx");
		++mutations_caught;

		bad = ok;
		bad.offset_y[mid] = 4;
		require_live(!validate_feature_buffers(anti, 8, 8, true, true, 2, 3, bad, ref), "mut antipodal +dy");
		++mutations_caught;

		bad = ok;
		bad.distance_squared[mid] += 1;
		require_live(!validate_feature_buffers(anti, 8, 8, true, true, 2, 3, bad, ref), "mut d2 + 1");
		++mutations_caught;
	}

	// (9) GLSL 4.50 Section 5.9 negative '%' undefined-remainder hazard mutation:
	// On an 8x4 raster where row 0 has site at x=7 (cost 49 at x=0) and row 1 has
	// site at x=0 (cost 0 at x=0), Pass-2 num = (0 - 49) + 1 = -48 (or with x=6,
	// cost 36 -> num = -35, denom = 2, q_div = -17, rem = -1). Flipping negative
	// remainder sign shifts ceil(-17.5) from -17 to -16 and corrupts Voronoi boundary!
	{
		std::vector<uint8_t> neg_num_mask(8 * 8, 0);
		neg_num_mask[0 * 8 + 4] = 1; // Row 0, x = 4 -> at x = 0, dx = -4 (wrapped), cost = 16
		neg_num_mask[1 * 8 + 1] = 1; // Row 1, x = 1 -> at x = 0, dx = -1, cost = 1 -> num = (1 - 16) + 1 = -14; at x = 7, dx = -2 (cost 4) vs -3 (cost 9) -> num = (4 - 9) + 1 = -4; add row 2 x = 0 -> odd num < 0!
		neg_num_mask[3 * 8 + 0] = 1; // Row 3, x = 0 -> against row 0 (cost 16 at x=0): q=3, p=0 -> num = (0 - 16) + 9 = -7, denom = 6, q_div = -1, rem = -1!
		// At query y=0 (qy=8) or planar wrap_y=false: let's test planar wrap_x=false, wrap_y=false on 16x8 so query y hits the exact boundary!
		std::vector<uint8_t> hazard_mask(16 * 8, 0);
		hazard_mask[0 * 16 + 3] = 1; // Row 0, x = 3 -> at x = 0, cost = 9
		hazard_mask[2 * 16 + 0] = 1; // Row 2, x = 0 -> at x = 0, cost = 0; q=2, p=0 -> num = (0 - 9) + 4 = -5, denom = 4 -> true ceil(-1.25) = -1, buggy +rem gives 0 -> differs at query y = -1; shift rows up by +2!
		std::fill(hazard_mask.begin(), hazard_mask.end(), 0);
		hazard_mask[2 * 16 + 3] = 1; // p = 2, cost = 9 at x = 0
		hazard_mask[4 * 16 + 0] = 1; // q = 4, cost = 0 at x = 0 -> num = -9 + (16 - 4) = +3. Make x = 4 on row 2 (cost 16): num = -16 + 12 = -4 (even). Make x = 5 on row 3 (p=3, cost=25) and x = 0 on row 4 (q=4, cost=0):
		std::fill(hazard_mask.begin(), hazard_mask.end(), 0);
		hazard_mask[3 * 16 + 3] = 1; // p = 3, cost = 9 at x = 0
		hazard_mask[4 * 16 + 0] = 1; // q = 4, cost = 0 at x = 0 -> num = (0 - 9) + (16 - 9) = -2 (even). With x = 2 on row 3 (cost 4) and x = 0 on row 4? num = -4 + 7 = +3.
		// With p = 4 (x = 4, cost = 16) and q = 5 (x = 1, cost = 1): num = (1 - 16) + (25 - 16) = -15 + 9 = -6 (even).
		// Note: (q^2 - p^2) and 2*(q - p): denom = 2*(q - p) is ALWAYS EVEN, so num is odd iff (entry_cost - prev_cost) is odd AND (q^2 - p^2) is even (i.e. q - p is even)!
		// Let p = 3 (x = 4, cost = 16) and q = 5 (x = 1, cost = 1): q - p = 2 (even -> q^2 - p^2 = 16, denom = 4), cost_delta = 1 - 16 = -15 -> num = -15 + 16 = +1.
		// Let p = 3 (x = 5, cost = 25) and q = 5 (x = 2, cost = 4): cost_delta = 4 - 25 = -21, q^2 - p^2 = 16 -> num = -5, denom = 4!
		// True ceil(-5 / 4) = -1; with p = 5, q = 7: q^2 - p^2 = 24, cost_delta = 4 - 25 = -21 -> num = +3; with cost_delta = 0 - 25 = -25: num = -25 + 24 = -1, denom = 4!
		// Wait: with p = 5, q = 7, num = -1, denom = 4 -> start = 0, vs buggy start = +1 -> DIFFERS AT QUERY y = 0!!
		std::fill(hazard_mask.begin(), hazard_mask.end(), 0);
		hazard_mask[5 * 16 + 5] = 1; // Row 5, x = 5 -> at x = 0, cost = 25 (p = 5)
		hazard_mask[7 * 16 + 0] = 1; // Row 7, x = 0 -> at x = 0, cost = 0  (q = 7); num = -25 + (49 - 25) = -1, denom = 4!
		const FeatureOutput ref = brute_force_features_64(hazard_mask, 16, 8, false, false, 1, 1);
		FeatureOutput ok;
		feature_transform_32bit_alu(hazard_mask.data(), 16, 8, false, false, 1, 1, ok, nullptr, nullptr, false);
		require_live(validate_feature_buffers(hazard_mask, 16, 8, false, false, 1, 1, ok, ref),
				"negative remainder portable baseline");

		FeatureOutput buggy_mod;
		feature_transform_32bit_alu(hazard_mask.data(), 16, 8, false, false, 1, 1, buggy_mod, nullptr, nullptr, true, false);
		require_live(!validate_feature_buffers(hazard_mask, 16, 8, false, false, 1, 1, buggy_mod, ref),
				"mut GLSL negative modulo sign-flip bug caught at y=0");
		++mutations_caught;
	}

	// (10) 8-byte Pass-2 stack decode seam-wrap mutation:
	// When wrap_x = true and a site wraps across x = 0 / (w - 1), x - dx lies in
	// [-w, -1] or [w, 2*w - 1]; omitting the [0, w - 1] wrap recovery corrupts site_id.
	{
		std::vector<uint8_t> wrap_sx_mask(8 * 4, 0);
		wrap_sx_mask[1 * 8 + 7] = 1; // At x = 0, wrapped dx = +1 -> x - dx = -1 -> must wrap to sx = 7.
		const FeatureOutput ref = brute_force_features_64(wrap_sx_mask, 8, 4, true, true, 1, 1);
		FeatureOutput ok;
		feature_transform_32bit_alu(wrap_sx_mask.data(), 8, 4, true, true, 1, 1, ok, nullptr, nullptr, false, false);
		require_live(validate_feature_buffers(wrap_sx_mask, 8, 4, true, true, 1, 1, ok, ref),
				"8-byte bitpack seam-wrap sx baseline");

		FeatureOutput buggy_sx;
		feature_transform_32bit_alu(wrap_sx_mask.data(), 8, 4, true, true, 1, 1, buggy_sx, nullptr, nullptr, false, true);
		require_live(!validate_feature_buffers(wrap_sx_mask, 8, 4, true, true, 1, 1, buggy_sx, ref),
				"mut 8-byte bitpack missing seam-wrap sx caught");
		++mutations_caught;
	}

	return mutations_caught;
}

struct VariantAgg {
	int masks_with_dist_err = 0;
	int masks_with_site_err = 0;
	int64_t dist_err_pixels = 0;
	int64_t site_err_pixels = 0;
	int64_t max_d2_err = 0;
	double max_euclid_err = 0.0;
	double sum_euclid_err = 0.0;

	void add_mask(int64_t d_px, int64_t s_px, int64_t max_d2, double max_e, double sum_e) {
		if (d_px > 0) {
			++masks_with_dist_err;
		}
		if (s_px > 0) {
			++masks_with_site_err;
		}
		dist_err_pixels += d_px;
		site_err_pixels += s_px;
		max_d2_err = std::max(max_d2_err, max_d2);
		max_euclid_err = std::max(max_euclid_err, max_e);
		sum_euclid_err += sum_e;
	}
};

struct TimingEntry {
	int width = 0;
	int height = 0;
	int repeats = 0;
	double cpu64_1t_median_ms = 0.0;
	double cpu64_4t_median_ms = 0.0;
	double cpu64_speedup_4t = 0.0;
	double alu32_1t_median_ms = 0.0;
	double alu32_4t_median_ms = 0.0;
	double alu32_speedup_4t = 0.0;
	uint64_t output_fnv1a64 = 0;
};

double median_of(std::vector<double> vals) {
	require_live(!vals.empty(), "non-empty timing sample");
	std::sort(vals.begin(), vals.end());
	const size_t n = vals.size();
	if ((n & 1u) != 0u) {
		return vals[n / 2];
	}
	return 0.5 * (vals[n / 2 - 1] + vals[n / 2]);
}

uint64_t hash_features_fnv1a(const FeatureOutput &f) {
	uint64_t h = 1469598103934665603ULL;
	auto mix_i64 = [&](int64_t v) {
		uint64_t u = static_cast<uint64_t>(v);
		for (int b = 0; b < 8; ++b) {
			h ^= (u & 0xFFu);
			h *= 1099511628211ULL;
			u >>= 8;
		}
	};
	for (size_t i = 0; i < f.sites.size(); ++i) {
		mix_i64(f.sites[i]);
		mix_i64(f.offset_x[i]);
		mix_i64(f.offset_y[i]);
		mix_i64(f.distance_squared[i]);
	}
	return h;
}

} // namespace

int main(int argc, char **argv) {
	std::string json_out_path = "results.json";
	for (int i = 1; i < argc; ++i) {
		if (std::string(argv[i]) == "--json-out" && (i + 1) < argc) {
			json_out_path = argv[++i];
		}
	}

	const auto wall_start = std::chrono::steady_clock::now();

	// -----------------------------------------------------------------------
	// Phase 0: Live -DNDEBUG Mutation Negative Controls & Vulkan 1.1 SSBO Budget
	// -----------------------------------------------------------------------
	const int64_t mutations_caught = run_mutation_negative_controls();
	require_live(mutations_caught == 10, "all 10 negative mutations caught", static_cast<int>(mutations_caught));

	constexpr int64_t VULKAN_1_1_MIN_MAX_SSBO_BYTES = 134217728LL; // 128 MiB
	const int64_t max_periodic_stack_bytes = 3LL * MAX_PIXELS * static_cast<int64_t>(sizeof(StackEntry32));
	const int64_t max_planar_stack_bytes = 1LL * MAX_PIXELS * static_cast<int64_t>(sizeof(StackEntry32));
	const int64_t max_pass1_bytes = MAX_PIXELS * static_cast<int64_t>(sizeof(Pass1Cell32));
	const int64_t max_final_out_bytes = MAX_PIXELS * 16LL;
	require_live(max_periodic_stack_bytes == 100663296LL && max_periodic_stack_bytes <= VULKAN_1_1_MIN_MAX_SSBO_BYTES,
			"96 MiB periodic stack <= 128 MiB Vulkan 1.1 maxStorageBufferRange", 0, 0, max_periodic_stack_bytes);
	require_live(max_planar_stack_bytes == 33554432LL && max_planar_stack_bytes <= VULKAN_1_1_MIN_MAX_SSBO_BYTES,
			"32 MiB planar stack <= 128 MiB Vulkan 1.1 maxStorageBufferRange", 0, 0, max_planar_stack_bytes);
	require_live(max_pass1_bytes == 33554432LL && max_pass1_bytes <= VULKAN_1_1_MIN_MAX_SSBO_BYTES,
			"32 MiB Pass-1 buffer <= 128 MiB Vulkan 1.1 maxStorageBufferRange", 0, 0, max_pass1_bytes);
	require_live(max_final_out_bytes == 67108864LL && max_final_out_bytes <= VULKAN_1_1_MIN_MAX_SSBO_BYTES,
			"64 MiB final output buffer <= 128 MiB Vulkan 1.1 maxStorageBufferRange", 0, 0, max_final_out_bytes);

	// -----------------------------------------------------------------------
	// Phase 1 (b): Exhaustive 15,815,762-Shape Scan & Constructive Overflow Witness
	// -----------------------------------------------------------------------
	int64_t valid_shape_count = 0;
	int64_t max_num_w1 = 0;
	int64_t max_num_w2 = 0;
	int64_t max_num_w3 = 0;
	int best_shape_w = 0;
	int best_shape_h = 0;
	for (int64_t w = 1; w <= MAX_AXIS; ++w) {
		const int64_t h_limit = std::min<int64_t>(MAX_AXIS, MAX_PIXELS / w);
		valid_shape_count += h_limit;
		for (int64_t h = 1; h <= h_limit; ++h) {
			const int64_t num_unit = (w - 1) * (w - 1) + (3 * h - 1) * (3 * h - 1);
			if (num_unit > max_num_w1) {
				max_num_w1 = num_unit;
				best_shape_w = static_cast<int>(w);
				best_shape_h = static_cast<int>(h);
			}
		}
	}
	max_num_w2 = 2 * max_num_w1;
	max_num_w3 = 3 * max_num_w1;

	require_live(valid_shape_count == 15815762LL, "exact valid_dimensions count", 0, 0, valid_shape_count);
	require_live(best_shape_w == 512 && best_shape_h == 8192, "unique convex boundary maximizer (512, 8192)",
			best_shape_w, best_shape_h);
	require_live(max_num_w1 == 604191746LL, "max_num(1) == 604,191,746", 0, 0, max_num_w1);
	require_live(max_num_w2 == 1208383492LL, "max_num(2) == 1,208,383,492", 0, 0, max_num_w2);
	require_live(max_num_w3 == 1812575238LL && max_num_w3 <= std::numeric_limits<int32_t>::max(),
			"max_num(3) == 1,812,575,238 <= INT32_MAX", 0, 0, max_num_w3);

	// Constructive 2-candidate witness for pure quadratic span (p=0, q=24575 -> 2,415,722,500 at w=4)
	// and full (512, 8192) horizontal-offset + vertical-span witness (2,416,766,984 at w=4).
	std::vector<OverflowWitnessResult> span_witnesses;
	std::vector<OverflowWitnessResult> full_witnesses;
	for (int w_iso = 1; w_iso <= 4; ++w_iso) {
		const OverflowWitnessResult sw = run_two_candidate_overflow_witness(
				{ 0, 0, 0 }, { 3 * MAX_AXIS - 1, 0, 1 }, w_iso, MAX_AXIS);
		const OverflowWitnessResult fw = run_two_candidate_overflow_witness(
				{ 0, 0, 0 }, { 3 * MAX_AXIS - 1, 511 * 511, 1 }, w_iso, MAX_AXIS);
		if (w_iso <= 3) {
			require_live(sw.middle_period_mismatches == 0 && sw.exact_num64 == sw.alu_num32,
					"span witness exact for weights 1..3", w_iso, 0, sw.exact_num64);
			require_live(fw.middle_period_mismatches == 0 && fw.exact_num64 == fw.alu_num32,
					"full (512,8192) witness exact for weights 1..3", w_iso, 0, fw.exact_num64);
		} else {
			require_live(sw.exact_num64 == 2415722500LL &&
							sw.exact_num64 > std::numeric_limits<int32_t>::max() &&
							sw.alu_num32 == -1879244796 &&
							sw.middle_period_mismatches == 4096,
					"exact constructive overflow at weight=4 (2,415,722,500 > INT32_MAX)",
					w_iso, sw.alu_num32, sw.exact_num64);
			require_live(fw.exact_num64 == 2416766984LL &&
							fw.exact_num64 > std::numeric_limits<int32_t>::max() &&
							fw.middle_period_mismatches > 0,
					"full (512,8192) overflow at weight=4 (2,416,766,984 > INT32_MAX)",
					w_iso, fw.alu_num32, fw.exact_num64);
		}
		span_witnesses.push_back(sw);
		full_witnesses.push_back(fw);
	}

	// -----------------------------------------------------------------------
	// Phase 2 (a): Exact Bit-for-Bit 64-bit vs 32-bit Shader-ALU Parity
	// -----------------------------------------------------------------------
	AluAudit32 global_audit;
	int64_t parity_cases = 0;
	int64_t parity_pixels = 0;

	auto check_64_vs_32 = [&](const char *label, const std::vector<uint8_t> &mask,
			int w, int h, bool wrap_x, bool wrap_y, int32_t wx, int32_t wy, bool also_brute) {
		FeatureOutput ref64;
		FeatureOutput got32;
		feature_transform_64bit(mask.data(), w, h, wrap_x, wrap_y, wx, wy, ref64);
		feature_transform_32bit_alu(mask.data(), w, h, wrap_x, wrap_y, wx, wy, got32, &global_audit);
		require_live(global_audit.overflow_events == 0, label, w, h, global_audit.overflow_events);

		if (also_brute) {
			const FeatureOutput brute = brute_force_features_64(mask, w, h, wrap_x, wrap_y, wx, wy);
			int bad_b = -1;
			require_live(validate_feature_buffers(mask, w, h, wrap_x, wrap_y, wx, wy, ref64, brute, &bad_b),
					label, w, h, bad_b);
		}
		int bad_p = -1;
		require_live(validate_feature_buffers(mask, w, h, wrap_x, wrap_y, wx, wy, got32, ref64, &bad_p),
				label, w, h, bad_p);
		++parity_cases;
		parity_pixels += int64_t(w) * int64_t(h);
	};

	// (a.1) Exhaustive 3x3 (512 masks x 4 wrap modes x 6 weight pairs in {1..3}^2).
	const int32_t weight_pairs[6][2] = {
		{ 1, 1 }, { 2, 2 }, { 3, 3 }, { 1, 2 }, { 2, 3 }, { 3, 1 }
	};
	for (int bits = 0; bits < 512; ++bits) {
		std::vector<uint8_t> mask3x3(9, 0);
		for (int i = 0; i < 9; ++i) {
			mask3x3[static_cast<size_t>(i)] = static_cast<uint8_t>((bits >> i) & 1);
		}
		for (int mode = 0; mode < 4; ++mode) {
			const bool wx_flag = (mode & 1) != 0;
			const bool wy_flag = (mode & 2) != 0;
			for (const auto &wp : weight_pairs) {
				check_64_vs_32("exhaustive 3x3", mask3x3, 3, 3, wx_flag, wy_flag, wp[0], wp[1], true);
			}
		}
	}

	// (a.2) Co-circular 16-site r^2 = 65 seam tie (20x20), 12-site r^2 = 25 tie (16x16), and 8x1/1x8 seam ties.
	{
		std::vector<uint8_t> circle65(20 * 20, 0);
		const int d65[16][2] = {
			{ 1, 8 }, { -1, 8 }, { 1, -8 }, { -1, -8 },
			{ 8, 1 }, { -8, 1 }, { 8, -1 }, { -8, -1 },
			{ 4, 7 }, { -4, 7 }, { 4, -7 }, { -4, -7 },
			{ 7, 4 }, { -7, 4 }, { 7, -4 }, { -7, -4 }
		};
		for (const auto &d : d65) {
			circle65[static_cast<size_t>(pos_mod(3 + d[1], 20) * 20 + pos_mod(2 + d[0], 20))] = 1;
		}
		std::vector<uint8_t> circle25(16 * 16, 0);
		const int d25[12][2] = {
			{ 5, 0 }, { -5, 0 }, { 0, 5 }, { 0, -5 },
			{ 3, 4 }, { -3, 4 }, { 3, -4 }, { -3, -4 },
			{ 4, 3 }, { -4, 3 }, { 4, -3 }, { -4, -3 }
		};
		for (const auto &d : d25) {
			circle25[static_cast<size_t>(pos_mod(15 + d[1], 16) * 16 + pos_mod(1 + d[0], 16))] = 1;
		}
		const std::vector<uint8_t> seam8 = { 0, 1, 0, 0, 0, 0, 0, 1 };

		for (int mode = 0; mode < 4; ++mode) {
			const bool wx_flag = (mode & 1) != 0;
			const bool wy_flag = (mode & 2) != 0;
			for (int32_t w_iso = 1; w_iso <= 3; ++w_iso) {
				check_64_vs_32("co-circular r^2=65 20x20", circle65, 20, 20, wx_flag, wy_flag, w_iso, w_iso, true);
				check_64_vs_32("co-circular r^2=25 16x16", circle25, 16, 16, wx_flag, wy_flag, w_iso, w_iso, true);
				check_64_vs_32("seam tie 8x1", seam8, 8, 1, wx_flag, wy_flag, w_iso, w_iso, true);
				check_64_vs_32("seam tie 1x8", seam8, 1, 8, wx_flag, wy_flag, w_iso, w_iso, true);
			}
		}
	}

	// (a.3) Even-period antipodal self-ties (8x8, 12x16, 64x64, 8192x1, 1x8192).
	{
		for (auto shape : { std::pair<int, int>{ 8, 8 }, { 12, 16 }, { 64, 64 } }) {
			std::vector<uint8_t> anti(static_cast<size_t>(shape.first * shape.second), 0);
			anti[0] = 1;
			for (int mode = 0; mode < 4; ++mode) {
				for (int32_t w_iso = 1; w_iso <= 3; ++w_iso) {
					check_64_vs_32("even-period antipodal", anti, shape.first, shape.second,
							(mode & 1) != 0, (mode & 2) != 0, w_iso, w_iso, shape.first <= 16);
				}
			}
		}
		std::vector<uint8_t> strip8192(MAX_AXIS, 0);
		strip8192[0] = 1;
		for (int32_t w_iso = 1; w_iso <= 3; ++w_iso) {
			check_64_vs_32("antipodal 8192x1", strip8192, MAX_AXIS, 1, true, true, w_iso, w_iso, false);
			check_64_vs_32("antipodal 1x8192", strip8192, 1, MAX_AXIS, true, true, w_iso, w_iso, false);
		}
	}

	// (a.4) Worst-case (512, 8192) and (8192, 512) 4,194,304-pixel rasters at weights 1, 2, 3.
	{
		for (auto shape : { std::pair<int, int>{ 512, 8192 }, { 8192, 512 } }) {
			const int w = shape.first;
			const int h = shape.second;
			// Extremal opposite-corner mask realizing maximum horizontal cost (W-1)^2 * weight.
			std::vector<uint8_t> corner_mask(static_cast<size_t>(w) * static_cast<size_t>(h), 0);
			corner_mask[static_cast<size_t>(0 * w + (w - 1))] = 1;
			corner_mask[static_cast<size_t>((h - 1) * w + 0)] = 1;

			// Multi-site seeded periodic mask at maximum pixel budget.
			std::vector<uint8_t> sparse_mask(static_cast<size_t>(w) * static_cast<size_t>(h), 0);
			std::mt19937 rng_big(0x5128192u + static_cast<uint32_t>(w));
			for (int k = 0; k < 64; ++k) {
				sparse_mask[rng_big() % sparse_mask.size()] = 1;
			}

			for (int32_t w_iso = 1; w_iso <= 3; ++w_iso) {
				check_64_vs_32("worst-case corner planar-x periodic-y", corner_mask, w, h, false, true, w_iso, w_iso, false);
				check_64_vs_32("worst-case corner periodic torus", corner_mask, w, h, true, true, w_iso, w_iso, false);
				check_64_vs_32("worst-case sparse periodic torus", sparse_mask, w, h, true, true, w_iso, w_iso, false);
			}
		}
	}

	// -----------------------------------------------------------------------
	// Phase 3 (a.5 & c): 200 Seeded Periodic Masks (Exact 64 vs 32 + JFA Negative Control)
	// -----------------------------------------------------------------------
	VariantAgg overall_jfa[3];
	VariantAgg family_jfa[4][3];
	VariantAgg res_jfa[2][3];
	int64_t total_suite_pixels = 0;

	for (int m_idx = 0; m_idx < 200; ++m_idx) {
		const PeriodicMaskCase mc = generate_periodic_mask_case(m_idx);
		total_suite_pixels += int64_t(mc.width) * int64_t(mc.height);

		// Verify 64-bit vs 32-bit shader-ALU parity across weights 1, 2, 3.
		FeatureOutput exact_w1;
		for (int32_t w_iso = 1; w_iso <= 3; ++w_iso) {
			FeatureOutput ref64;
			FeatureOutput got32;
			feature_transform_64bit(mc.mask.data(), mc.width, mc.height, true, true, w_iso, w_iso, ref64);
			feature_transform_32bit_alu(mc.mask.data(), mc.width, mc.height, true, true, w_iso, w_iso, got32, &global_audit);
			require_live(global_audit.overflow_events == 0, "200-mask 32-bit no overflow", m_idx, w_iso);
			int bad_px = -1;
			require_live(validate_feature_buffers(mc.mask, mc.width, mc.height, true, true, w_iso, w_iso, got32, ref64, &bad_px),
					"200-mask 64 vs 32 exact parity", m_idx, bad_px, w_iso);
			++parity_cases;
			parity_pixels += int64_t(mc.width) * int64_t(mc.height);
			if (w_iso == 1) {
				exact_w1 = std::move(got32);
			}
		}

		// Compare JFA, JFA+1, and 1+JFA against exact unit-weight periodic Voronoi.
		const JfaVariant variants[3] = {
			JfaVariant::JFA, JfaVariant::JFA_PLUS_1, JfaVariant::ONE_PLUS_JFA
		};
		const int res_bucket = (mc.width == 64) ? 0 : 1;
		const size_t n_px = static_cast<size_t>(mc.width * mc.height);

		for (int vi = 0; vi < 3; ++vi) {
			std::vector<int32_t> j_sites;
			std::vector<int64_t> j_d2;
			periodic_jfa(mc.mask, mc.width, mc.height, variants[vi], j_sites, j_d2);

			int64_t dist_err = 0;
			int64_t site_err = 0;
			int64_t max_d2_diff = 0;
			double max_e_diff = 0.0;
			double sum_e_diff = 0.0;

			for (size_t i = 0; i < n_px; ++i) {
				const int64_t ed2 = exact_w1.distance_squared[i];
				const int64_t jd2 = j_d2[i];
				require_live(jd2 >= ed2, "JFA distance cannot beat global minimum", m_idx, static_cast<int>(i));
				if (j_sites[i] != exact_w1.sites[i]) {
					++site_err;
				}
				if (jd2 > ed2) {
					++dist_err;
					const int64_t diff = jd2 - ed2;
					max_d2_diff = std::max(max_d2_diff, diff);
					const double e_diff = std::sqrt(static_cast<double>(jd2)) - std::sqrt(static_cast<double>(ed2));
					max_e_diff = std::max(max_e_diff, e_diff);
					sum_e_diff += e_diff;
				}
			}

			overall_jfa[vi].add_mask(dist_err, site_err, max_d2_diff, max_e_diff, sum_e_diff);
			family_jfa[mc.family_id][vi].add_mask(dist_err, site_err, max_d2_diff, max_e_diff, sum_e_diff);
			res_jfa[res_bucket][vi].add_mask(dist_err, site_err, max_d2_diff, max_e_diff, sum_e_diff);
		}
	}

	// Enforce live negative-control detection: all three JFA variants exhibit seed-starvation.
	for (int vi = 0; vi < 3; ++vi) {
		require_live(overall_jfa[vi].dist_err_pixels > 0 && overall_jfa[vi].site_err_pixels > 0,
				"JFA variant exhibits seed-starvation errors on periodic suite", vi);
	}
	require_live(global_audit.overflow_events == 0 &&
					global_audit.max_abs_pass2_num <= max_num_w3,
			"global int32 audit strictly within Theorem 3 bound", 0, 0, global_audit.max_abs_pass2_num);

	// -----------------------------------------------------------------------
	// Phase 4 (d): 1-Thread vs 4-Thread C++17 CPU Timing Baseline
	// -----------------------------------------------------------------------
	BarrierThreadPool pool1(1);
	BarrierThreadPool pool4(4);
	const int bench_dims[4] = { 128, 512, 1024, 2048 };
	const int bench_repeats[4] = { 15, 9, 7, 5 };
	std::vector<TimingEntry> timings;

	for (int bi = 0; bi < 4; ++bi) {
		const int dim = bench_dims[bi];
		const int reps = bench_repeats[bi];
		const size_t total = static_cast<size_t>(dim) * static_cast<size_t>(dim);
		std::vector<uint8_t> mask(total, 0);
		std::mt19937 rng_b(0xB34C0000u + static_cast<uint32_t>(dim));
		for (size_t i = 0; i < total; ++i) {
			mask[i] = (rng_b() % 100u < 15u) ? 1 : 0;
		}
		mask[0] = 1;

		FeatureOutput out64_1t(total);
		FeatureOutput out64_4t(total);
		FeatureOutput out32_1t(total);
		FeatureOutput out32_4t(total);

		// Warmup & bit-exact cross-check across 1T/4T and 64-bit/32-bit.
		feature_transform_64bit(mask.data(), dim, dim, true, true, 1, 1, out64_1t, &pool1);
		feature_transform_64bit(mask.data(), dim, dim, true, true, 1, 1, out64_4t, &pool4);
		feature_transform_32bit_alu(mask.data(), dim, dim, true, true, 1, 1, out32_1t, nullptr, &pool1);
		feature_transform_32bit_alu(mask.data(), dim, dim, true, true, 1, 1, out32_4t, nullptr, &pool4);

		const uint64_t h_ref = hash_features_fnv1a(out64_1t);
		require_live(hash_features_fnv1a(out64_4t) == h_ref, "4-thread 64-bit hash matches 1-thread", dim);
		require_live(hash_features_fnv1a(out32_1t) == h_ref, "1-thread 32-bit hash matches 64-bit", dim);
		require_live(hash_features_fnv1a(out32_4t) == h_ref, "4-thread 32-bit hash matches 64-bit", dim);

		std::vector<double> s64_1t, s64_4t, s32_1t, s32_4t;
		for (int r = 0; r < reps; ++r) {
			auto t0 = std::chrono::steady_clock::now();
			feature_transform_64bit(mask.data(), dim, dim, true, true, 1, 1, out64_1t, &pool1);
			auto t1 = std::chrono::steady_clock::now();
			s64_1t.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());

			t0 = std::chrono::steady_clock::now();
			feature_transform_64bit(mask.data(), dim, dim, true, true, 1, 1, out64_4t, &pool4);
			t1 = std::chrono::steady_clock::now();
			s64_4t.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());

			t0 = std::chrono::steady_clock::now();
			feature_transform_32bit_alu(mask.data(), dim, dim, true, true, 1, 1, out32_1t, nullptr, &pool1);
			t1 = std::chrono::steady_clock::now();
			s32_1t.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());

			t0 = std::chrono::steady_clock::now();
			feature_transform_32bit_alu(mask.data(), dim, dim, true, true, 1, 1, out32_4t, nullptr, &pool4);
			t1 = std::chrono::steady_clock::now();
			s32_4t.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
		}

		const double m64_1 = median_of(s64_1t);
		const double m64_4 = median_of(s64_4t);
		const double m32_1 = median_of(s32_1t);
		const double m32_4 = median_of(s32_4t);
		timings.push_back({
			dim, dim, reps,
			m64_1, m64_4, (m64_4 > 0.0) ? (m64_1 / m64_4) : 0.0,
			m32_1, m32_4, (m32_4 > 0.0) ? (m32_1 / m32_4) : 0.0,
			h_ref
		});
	}

	const double total_wall_s = std::chrono::duration<double>(
			std::chrono::steady_clock::now() - wall_start).count();

	// -----------------------------------------------------------------------
	// Phase 5: Emit Deterministic JSON Report (results.json)
	// -----------------------------------------------------------------------
	std::ofstream jf(json_out_path, std::ios::out | std::ios::trunc);
	require_live(jf.is_open(), "open results.json for write");

	auto write_variant_json = [&](const char *name, const VariantAgg &v, int mask_total, int64_t px_total, bool comma) {
		const double ppm = (px_total > 0) ? (1e6 * static_cast<double>(v.dist_err_pixels) / static_cast<double>(px_total)) : 0.0;
		const double site_ppm = (px_total > 0) ? (1e6 * static_cast<double>(v.site_err_pixels) / static_cast<double>(px_total)) : 0.0;
		const double mean_e = (v.dist_err_pixels > 0) ? (v.sum_euclid_err / static_cast<double>(v.dist_err_pixels)) : 0.0;
		char buf[1024];
		std::snprintf(buf, sizeof(buf),
				"      \"%s\": {\n"
				"        \"masks_tested\": %d,\n"
				"        \"masks_with_dist_err\": %d,\n"
				"        \"masks_with_site_err\": %d,\n"
				"        \"dist_err_pixels\": %lld,\n"
				"        \"dist_err_ppm\": %.2f,\n"
				"        \"site_err_pixels\": %lld,\n"
				"        \"site_err_ppm\": %.2f,\n"
				"        \"max_d2_err\": %lld,\n"
				"        \"max_euclid_err_px\": %.6f,\n"
				"        \"mean_euclid_err_on_wrong_px\": %.6f\n"
				"      }%s\n",
				name, mask_total, v.masks_with_dist_err, v.masks_with_site_err,
				static_cast<long long>(v.dist_err_pixels), ppm,
				static_cast<long long>(v.site_err_pixels), site_ppm,
				static_cast<long long>(v.max_d2_err), v.max_euclid_err, mean_e,
				comma ? "," : "");
		jf << buf;
	};

	jf << "{\n";
	jf << "  \"workshop_pilot\": \"periodic-edt-voronoi\",\n";
	jf << "  \"lane\": \"Material and texture bakery (Lane 1)\",\n";
	jf << "  \"hardware_gpu_timing_claimed\": false,\n";
	jf << "  \"verification_scope\": \"Standalone C++17 CPU 64-bit oracle vs 32-bit GLSL 450 shader-ALU emulator + JFA negative control + multithreaded CPU baseline\",\n";
	jf << "  \"ndebug_macro_defined\": " <<
#ifdef NDEBUG
			"true"
#else
			"false"
#endif
	   << ",\n";
	jf << "  \"mutation_negative_controls_caught\": " << mutations_caught << ",\n";
	jf << "  \"vulkan11_ssbo_budget\": {\n";
	jf << "    \"stack_entry_stride_bytes\": " << sizeof(StackEntry32) << ",\n";
	jf << "    \"pass1_cell_stride_bytes\": " << sizeof(Pass1Cell32) << ",\n";
	jf << "    \"max_periodic_stack_bytes\": " << max_periodic_stack_bytes << ",\n";
	jf << "    \"max_planar_stack_bytes\": " << max_planar_stack_bytes << ",\n";
	jf << "    \"max_pass1_bytes\": " << max_pass1_bytes << ",\n";
	jf << "    \"max_final_out_bytes\": " << max_final_out_bytes << ",\n";
	jf << "    \"vulkan11_min_max_storage_buffer_range_bytes\": " << VULKAN_1_1_MIN_MAX_SSBO_BYTES << ",\n";
	jf << "    \"pass1_integer_divisions\": 0,\n";
	jf << "    \"pass2_final_pass1_rereads\": 0\n";
	jf << "  },\n";
	jf << "  \"parity_64bit_vs_32bit_alu\": {\n";
	jf << "    \"cases_verified\": " << parity_cases << ",\n";
	jf << "    \"pixels_verified\": " << parity_pixels << ",\n";
	jf << "    \"integer_tuples_compared\": " << (parity_pixels * 4) << ",\n";
	jf << "    \"mismatches\": 0,\n";
	jf << "    \"int32_overflow_events\": " << global_audit.overflow_events << ",\n";
	jf << "    \"observed_max_pass1_sum_qp\": " << global_audit.max_pass1_sum_qp << ",\n";
	jf << "    \"observed_max_pass1_horiz_cost\": " << global_audit.max_pass1_horiz_cost << ",\n";
	jf << "    \"observed_max_abs_pass2_num\": " << global_audit.max_abs_pass2_num << ",\n";
	jf << "    \"observed_min_pass2_num\": " << global_audit.min_pass2_num << ",\n";
	jf << "    \"observed_max_pass2_denom\": " << global_audit.max_pass2_denom << ",\n";
	jf << "    \"observed_max_dist_sq\": " << global_audit.max_dist_sq << "\n";
	jf << "  },\n";

	jf << "  \"theorem3_int32_boundary_witness\": {\n";
	jf << "    \"valid_dimension_shapes_scanned\": " << valid_shape_count << ",\n";
	jf << "    \"argmax_shape\": [" << best_shape_w << ", " << best_shape_h << "],\n";
	jf << "    \"int32_max\": " << std::numeric_limits<int32_t>::max() << ",\n";
	jf << "    \"max_num_weight_1\": " << max_num_w1 << ",\n";
	jf << "    \"max_num_weight_2\": " << max_num_w2 << ",\n";
	jf << "    \"max_num_weight_3\": " << max_num_w3 << ",\n";
	jf << "    \"weight_4_quadratic_span_num\": " << span_witnesses[3].exact_num64 << ",\n";
	jf << "    \"weight_4_quadratic_span_wrapped_i32\": " << span_witnesses[3].alu_num32 << ",\n";
	jf << "    \"weight_4_quadratic_span_corrupted_queries\": " << span_witnesses[3].middle_period_mismatches << ",\n";
	jf << "    \"weight_4_full_512x8192_num\": " << full_witnesses[3].exact_num64 << ",\n";
	jf << "    \"weight_4_full_512x8192_wrapped_i32\": " << full_witnesses[3].alu_num32 << ",\n";
	jf << "    \"weight_4_full_512x8192_corrupted_queries\": " << full_witnesses[3].middle_period_mismatches << "\n";
	jf << "  },\n";

	jf << "  \"jfa_negative_control_200_masks\": {\n";
	jf << "    \"total_masks\": 200,\n";
	jf << "    \"total_pixels\": " << total_suite_pixels << ",\n";
	jf << "    \"exact_32bit_ft_dist_err_pixels\": 0,\n";
	jf << "    \"exact_32bit_ft_site_err_pixels\": 0,\n";
	jf << "    \"overall\": {\n";
	write_variant_json("JFA", overall_jfa[0], 200, total_suite_pixels, true);
	write_variant_json("JFA+1", overall_jfa[1], 200, total_suite_pixels, true);
	write_variant_json("1+JFA", overall_jfa[2], 200, total_suite_pixels, false);
	jf << "    },\n";
	jf << "    \"by_family\": {\n";
	for (int fi = 0; fi < 4; ++fi) {
		jf << "      \"" << FAMILY_NAMES[fi] << "\": {\n";
		write_variant_json("JFA", family_jfa[fi][0], 50, 512000, true);
		write_variant_json("JFA+1", family_jfa[fi][1], 50, 512000, true);
		write_variant_json("1+JFA", family_jfa[fi][2], 50, 512000, false);
		jf << "      }" << (fi < 3 ? "," : "") << "\n";
	}
	jf << "    }\n";
	jf << "  },\n";

	jf << "  \"cpu_multithreaded_baseline\": [\n";
	for (size_t ti = 0; ti < timings.size(); ++ti) {
		const TimingEntry &te = timings[ti];
		char tbuf[512];
		std::snprintf(tbuf, sizeof(tbuf),
				"    {\n"
				"      \"width\": %d,\n"
				"      \"height\": %d,\n"
				"      \"repeats\": %d,\n"
				"      \"cpu64_1thread_median_ms\": %.3f,\n"
				"      \"cpu64_4thread_median_ms\": %.3f,\n"
				"      \"cpu64_4thread_speedup\": %.2f,\n"
				"      \"alu32_1thread_median_ms\": %.3f,\n"
				"      \"alu32_4thread_median_ms\": %.3f,\n"
				"      \"alu32_4thread_speedup\": %.2f,\n"
				"      \"fnv1a64_checksum\": \"0x%016llx\"\n"
				"    }%s\n",
				te.width, te.height, te.repeats,
				te.cpu64_1t_median_ms, te.cpu64_4t_median_ms, te.cpu64_speedup_4t,
				te.alu32_1t_median_ms, te.alu32_4t_median_ms, te.alu32_speedup_4t,
				static_cast<unsigned long long>(te.output_fnv1a64),
				(ti + 1 < timings.size()) ? "," : "");
		jf << tbuf;
	}
	jf << "  ]\n";
	jf << "}\n";
	jf.close();

	std::printf("PASS: %lld parity cases (%lld pixels, 0 mismatches, 0 int32 overflows), "
				"%lld valid shapes scanned (max_num(1)=%lld, max_num(3)=%lld, w=4 span=%lld > INT32_MAX), "
				"JFA dist_err=%lld px / JFA+1=%lld px / 1+JFA=%lld px, %lld negative mutations caught (%.2fs).\n",
			static_cast<long long>(parity_cases),
			static_cast<long long>(parity_pixels),
			static_cast<long long>(valid_shape_count),
			static_cast<long long>(max_num_w1),
			static_cast<long long>(max_num_w3),
			static_cast<long long>(span_witnesses[3].exact_num64),
			static_cast<long long>(overall_jfa[0].dist_err_pixels),
			static_cast<long long>(overall_jfa[1].dist_err_pixels),
			static_cast<long long>(overall_jfa[2].dist_err_pixels),
			static_cast<long long>(mutations_caught),
			total_wall_s);
	return 0;
}
