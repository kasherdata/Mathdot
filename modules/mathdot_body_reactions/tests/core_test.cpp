// SPDX-License-Identifier: MIT
#include "../reaction_core.h"
#include <array>
#include <cassert>
#include <chrono>
#include <iostream>
#include <random>
using namespace mathdot_reactions;
int main() {
	int checks = 0;
	auto check = [&](bool ok) { ++checks; assert(ok); };
	const double cap = .36, omega = 14;
	double max_partition = 0, worst = 0;
	for (int seed = 0; seed < 100; ++seed) {
		std::mt19937 rng(seed);
		std::uniform_real_distribution<double> dist(-1,1);
		V axis{dist(rng),dist(rng),dist(rng)};
		axis = limited(axis, 1);
		State a,b;
		a.hit(axis,.45,cap,omega); b.hit(axis,.45,cap,omega);
		for (int tick = 0; tick < 30; ++tick) {
			V va = a.step(1./30,omega,{},cap,cap);
			V vb;
			for (int j = 0; j < 4; ++j) vb = b.step(1./120,omega,{},cap,cap);
			double e = (va-vb).length();
			max_partition = std::max(max_partition,e);
			// Tiny state snap can trigger one substep earlier.
			check(e < 1e-5);
			V v = a.step(0,omega,{},cap,cap);
			check((v-va).length()<1e-12);
		}
		State burst;
		for (int tick = 0; tick < 240; ++tick) {
			if (tick % 12 == 0 && tick < 120) {
				V impulse = limited({dist(rng),dist(rng),dist(rng)},1);
				burst.hit(impulse,1,cap,omega);
			}
			V lean = tick < 120 ? V{.2,.1,0} : V{};
			double room = tick%3==0 ? 0 : (tick%3==1 ? .1 : cap);
			V out = burst.step(1./120,omega,lean,cap,room);
			worst=std::max(worst,out.length());
			check(std::isfinite(out.length()) && out.length()<=room+1e-12 && burst.rotation.length()<=cap+1e-12);
		}
		check(burst.rotation.length()<.001 && burst.lean.length()<.001);
	}
	std::array<State,50*12> crowd;
	double time_sum = 0, peak = 0, sink = 0;
	for (int run=0;run<120;++run) {
		auto start=std::chrono::steady_clock::now();
		for (auto &s:crowd) {
			// Worst processed batch: 4 pulses per bone, 50 actors x12 bones.
			for(int k=0;k<4;++k) s.hit({.4,.7,-.2},.8,cap,omega);
			sink += s.step(1./60,omega,{.15,0,0},cap,cap).length();
		}
		double t=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
		time_sum += t; peak = std::max(peak,t);
	}
	std::cout<<"CORE checks="<<checks<<" max_partition_rad="<<max_partition<<" burst_max_rad="<<worst<<"\n";
	std::cout<<"CORE crowd 50x12x4 mean_ms="<<time_sum/120<<" peak_ms="<<peak<<" sink="<<sink<<" (math only, not skeleton work)\n";
}
