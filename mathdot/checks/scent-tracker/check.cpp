// Standalone check of the solver shared by the engine class.
// Build: c++ -std=c++17 -O2 -Wall -Wextra -Werror mathdot/checks/scent-tracker/check.cpp -o /tmp/clue-check
#include "../../../modules/mathdot/mathdot_search_math.h"
#include <cassert>
#include <chrono>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>

using Vec = std::vector<double>;
namespace Search = MathdotSearchMath;

// Independently materialize each outcome posterior and then evaluate it.
static double reference_score(const Vec &prior, const Vec &dist, const Vec &likelihoods, int outcomes, int inspected, bool aware) {
	const int n = prior.size();
	double total = 0.0;
	for (int k = 0; k < outcomes; ++k) {
		Vec w(n);
		for (int i = 0; i < n; ++i) {
			w[i] = i == inspected ? 0.0 : prior[i] * likelihoods[k * n + i];
		}
		double mass = std::accumulate(w.begin(), w.end(), 0.0);
		if (mass <= 0.0) {
			continue;
		}
		for (double &x : w) {
			x /= mass;
		}
		double h = 0.0, d = 0.0;
		for (int i = 0; i < n; ++i) {
			if (w[i] > 0.0) {
				h -= w[i] * std::log(w[i]) / std::log(2.0);
				d += w[i] * dist[i];
			}
		}
		total += mass * (aware ? std::log(d + (std::pow(2.0, h) - 1.0) / 2.0) / std::log(2.0) : h);
	}
	return total;
}

// A reproduction of the game-study structure, using an intentionally
// artificial toy clue field and stationary hidden collectible. Not a
// model of physical odor propagation.
static constexpr int SIDE = 21;
static constexpr int N = SIDE * SIDE;

static int steps(int a, int b) {
	return std::abs(a / SIDE - b / SIDE) + std::abs(a % SIDE - b % SIDE);
}

static double mean_clues(int a, int b) {
	return 1.2 * std::exp(-double(steps(a, b)) / 4.0);
}

struct Board {
	std::vector<Vec> distances, clues;
	Board() : distances(N, Vec(N)), clues(N, Vec(3 * N)) {
		for (int a = 0; a < N; ++a) {
			for (int i = 0; i < N; ++i) {
				distances[a][i] = steps(a, i);
				Search::poisson_buckets(mean_clues(a, i), clues[a][i], clues[a][N + i], clues[a][2 * N + i]);
			}
		}
	}
};

struct Episode {
	int hidden;
	uint64_t noise_seed;
};

static int visit(const Board &board, const Episode &episode, int mode, double &score_ms) {
	const int initial = (SIDE / 2) * SIDE + SIDE / 2;
	int cell = initial;
	Vec prior(N), next(N), weights(N);
	for (int i = 0; i < N; ++i) {
		// Starting with a nonzero clue conditions the prior; center inspected.
		weights[i] = i == initial ? 0.0 : -std::expm1(-mean_clues(initial, i));
	}
	assert(Search::normalize(weights.data(), N, prior.data()));
	std::mt19937_64 noise(episode.noise_seed);
	std::uniform_real_distribution<double> uniform(0.0, 1.0);
	for (int t = 1; t <= 600; ++t) {
		int options[4] = {cell % SIDE + 1 < SIDE ? cell + 1 : -1, cell / SIDE + 1 < SIDE ? cell + SIDE : -1, cell % SIDE ? cell - 1 : -1, cell / SIDE ? cell - SIDE : -1};
		double least = std::numeric_limits<double>::infinity();
		int best = -1;
		const int likely = int(std::max_element(prior.begin(), prior.end()) - prior.begin());
		for (int q : options) {
			if (q < 0) {
				continue;
			}
			auto start = std::chrono::steady_clock::now();
			double score = mode == 0 ? steps(q, likely) : Search::score(prior.data(), board.distances[q].data(), board.clues[q].data(), N, 3, q, mode == 2);
			score_ms += std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
			if (best < 0 || score < least || (score == least && prior[q] > prior[best])) {
				least = score;
				best = q;
			}
		}
		cell = best;
		if (cell == episode.hidden) {
			return t;
		}
		const double r = uniform(noise);
		const Vec &clues = board.clues[cell];
		const int bucket = r < clues[episode.hidden] ? 0 : r < clues[episode.hidden] + clues[N + episode.hidden] ? 1 : 2;
		assert(Search::observe(prior.data(), &clues[bucket * N], N, cell, next.data()));
		prior.swap(next);
	}
	return 600;
}

int main() {
	std::mt19937_64 rng(113);
	std::uniform_real_distribution<double> uniform(0.0, 1.0);
	double max_error = 0.0;
	for (int n : {2, 3, 10, 64, 256}) {
		for (int trial = 0; trial < 120; ++trial) {
			Vec weights(n), prior(n), dist(n), outcome(3 * n), update(n), expected(n);
			for (int i = 0; i < n; ++i) {
				weights[i] = uniform(rng);
				dist[i] = 1 + rng() % 20;
				double a = uniform(rng), b = uniform(rng), c = uniform(rng);
				outcome[i] = a / (a + b + c);
				outcome[n + i] = b / (a + b + c);
				outcome[2 * n + i] = c / (a + b + c);
			}
			const int inspected = int(rng() % n);
			dist[inspected] = 0;
			assert(Search::normalize(weights.data(), n, prior.data()));
			assert(Search::valid_action(dist.data(), outcome.data(), n, 3, inspected));
			for (bool aware : {false, true}) {
				double expected_score = reference_score(prior, dist, outcome, 3, inspected, aware);
				double actual = Search::score(prior.data(), dist.data(), outcome.data(), n, 3, inspected, aware);
				max_error = std::max(max_error, std::abs(actual - expected_score));
				assert(std::abs(actual - expected_score) < 1e-11);
			}
			assert(Search::observe(prior.data(), outcome.data(), n, inspected, update.data()));
			for (int i = 0; i < n; ++i) {
				expected[i] = i == inspected ? 0.0 : prior[i] * outcome[i];
			}
			double total = std::accumulate(expected.begin(), expected.end(), 0.0);
			for (int i = 0; i < n; ++i) {
				assert(std::abs(update[i] - expected[i] / total) < 1e-12);
			}
		}
	}
	std::cout << "600 randomized action tables, independent posterior reference; largest score error " << max_error << "\n";
	Board board;
	std::vector<Episode> episodes;
	const int initial = (SIDE / 2) * SIDE + SIDE / 2;
	while (episodes.size() < 200) {
		int h = rng() % N;
		if (h != initial && uniform(rng) < -std::expm1(-mean_clues(initial, h))) {
			episodes.push_back({h, rng()});
		}
	}
	for (int mode = 0; mode < 3; ++mode) {
		std::vector<int> runs;
		double score_ms = 0.0;
		for (const Episode &e : episodes) {
			runs.push_back(visit(board, e, mode, score_ms));
		}
		std::sort(runs.begin(), runs.end());
		double average = std::accumulate(runs.begin(), runs.end(), 0.0) / runs.size();
		std::cout << (mode == 0 ? "Most-likely" : mode == 1 ? "Entropy only" : "Distance aware") << ": mean " << average << ", median " << runs[runs.size() / 2] << ", p90 " << runs[runs.size() * 9 / 10] << ", capped " << std::count(runs.begin(), runs.end(), 600) << ", time per decision " << score_ms / (average * runs.size()) << " ms (solver only)\n";
	}
}
