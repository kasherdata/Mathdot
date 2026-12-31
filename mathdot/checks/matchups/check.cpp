// Standalone check of the exact same C++ solver used by MathdotStatistics.
// Build from the repository root with:
// c++ -std=c++17 -O2 mathdot/checks/matchups/check.cpp -o /tmp/matchups && /tmp/matchups
#include "../../../modules/mathdot/mathdot_matchups.h"

#include <algorithm>
#include <cassert>
#include <chrono>
#include <iostream>
#include <limits>
#include <random>
#include <vector>

using Counts = std::vector<int64_t>;
using Values = std::vector<double>;

int main() {
	std::mt19937_64 rng(93);
	const double l3 = std::log(3.0);
	double worst_reconstruction = 0.0, worst_row = 0.0, worst_orthogonal = 0.0;
	for (int n : { 2, 3, 8, 32, 128 }) {
		for (int trial = 0; trial < 40; ++trial) {
			Counts wins(n * n);
			for (int i = 0; i < n; ++i) {
				for (int j = i + 1; j < n; ++j) {
					wins[i * n + j] = rng() % 1001;
					wins[j * n + i] = 1000 - wins[i * n + j];
				}
			}
			Values strengths(n), counters(n * n), reorder_strength(n), reorder_counter(n * n);
			assert(MathdotMatchups::is_valid(wins.data(), n));
			const double share = MathdotMatchups::split(wins.data(), n, strengths.data(), counters.data());
			assert(share >= 0.0 && share <= 1.0);
			double total = 0.0, rank = 0.0, cycle = 0.0, dot = 0.0;
			for (int i = 0; i < n; ++i) {
				double row = 0.0;
				for (int j = 0; j < n; ++j) {
					const double original = std::log((wins[i * n + j] + 0.5) / (wins[j * n + i] + 0.5));
					const double gradient = strengths[i] - strengths[j];
					const double residual = counters[i * n + j];
					const double error = std::abs(original - gradient - residual);
					worst_reconstruction = std::max(worst_reconstruction, error);
					assert(error < 1e-12);
					assert(residual == -counters[j * n + i]);
					row += residual;
					total += original * original;
					rank += gradient * gradient;
					cycle += residual * residual;
					dot += gradient * residual;
				}
				worst_row = std::max(worst_row, std::abs(row));
				assert(std::abs(row) < 1e-11);
			}
			assert(std::abs(rank + cycle - total) < 1e-11 * std::max(total, 1.0));
			worst_orthogonal = std::max(worst_orthogonal, std::abs(dot) / std::max(total, 1.0));
			assert(std::abs(dot) < 1e-12 * std::max(total, 1.0));
			assert(std::abs(share - (total == 0.0 ? 0.0 : cycle / total)) < 1e-12);
			std::vector<int> permutation(n);
			for (int i = 0; i < n; ++i) {
				permutation[i] = i;
			}
			std::shuffle(permutation.begin(), permutation.end(), rng);
			Counts reordered(n * n);
			for (int i = 0; i < n; ++i) {
				for (int j = 0; j < n; ++j) {
					reordered[i * n + j] = wins[permutation[i] * n + permutation[j]];
				}
			}
			const double reordered_share = MathdotMatchups::split(reordered.data(), n, reorder_strength.data(), reorder_counter.data());
			assert(std::abs(share - reordered_share) < 1e-12);
			for (int i = 0; i < n; ++i) {
				assert(std::abs(strengths[permutation[i]] - reorder_strength[i]) < 1e-12);
				for (int j = 0; j < n; ++j) {
					assert(std::abs(counters[permutation[i] * n + permutation[j]] - reorder_counter[i * n + j]) < 1e-12);
				}
			}
		}
	}
	const Counts mixed{ 0, 13, 4, 1, 0, 13, 1, 1, 0 };
	Values strengths(3), counters(9);
	assert(std::abs(MathdotMatchups::split(mixed.data(), 3, strengths.data(), counters.data()) - 1.0 / 3.0) < 1e-12);
	assert(std::abs(strengths[0] - l3) < 1e-12);
	assert(std::abs(strengths[1]) < 1e-12);
	assert(std::abs(strengths[2] + l3) < 1e-12);

	const int64_t max = std::numeric_limits<int64_t>::max();
	Counts extreme{ 0, max, 0, 0 };
	strengths.assign(2, 0.0);
	counters.assign(4, 0.0);
	assert(MathdotMatchups::split(extreme.data(), 2, strengths.data(), counters.data()) == 0.0);
	assert(std::isfinite(strengths[0]) && strengths[0] > 0.0);
	extreme[2] = max - 1;
	strengths.assign(2, 0.0);
	counters.assign(4, 0.0);
	assert(MathdotMatchups::split(extreme.data(), 2, strengths.data(), counters.data()) == 0.0);
	assert(strengths[0] > 0.0);
	assert(!MathdotMatchups::is_valid(Counts{ 0, 0, 0, 0 }.data(), 2));
	assert(!MathdotMatchups::is_valid(Counts{ 0, -1, 1, 0 }.data(), 2));
	assert(!MathdotMatchups::is_valid(Counts{ 1, 1, 1, 0 }.data(), 2));
	std::cout << "200 generated matrices: worst reconstruction " << worst_reconstruction << ", worst residual row sum " << worst_row << ", normalized orthogonality error " << worst_orthogonal << "\n";
	for (int n : { 32, 128, 512, 1024 }) {
		Counts wins(n * n);
		for (int i = 0; i < n; ++i) {
			for (int j = i + 1; j < n; ++j) {
				wins[i * n + j] = rng() % 1001;
				wins[j * n + i] = 1000 - wins[i * n + j];
			}
		}
		strengths.resize(n);
		counters.resize(n * n);
		std::vector<double> timings;
		for (int run = 0; run < 9; ++run) {
			std::fill(strengths.begin(), strengths.end(), 0.0);
			std::fill(counters.begin(), counters.end(), 0.0);
			auto start = std::chrono::steady_clock::now();
			assert(MathdotMatchups::is_valid(wins.data(), n));
			const double share = MathdotMatchups::split(wins.data(), n, strengths.data(), counters.data());
			assert(share >= 0.0 && share <= 1.0);
			timings.push_back(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count());
		}
		std::sort(timings.begin(), timings.end());
		std::cout << n << " characters: median " << timings[4] << " ms\n";
	}
}
