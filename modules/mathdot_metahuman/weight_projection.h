// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <cmath>
#include <vector>
#include <map>
namespace mathdot_metahuman {
struct Influence { int bone; double weight; };
struct Projection { bool ok=false; std::vector<Influence> weights; double discarded_mass=0, l2_squared=0; };
// For normalized weights and cardinality k, an exchange argument picks the k largest
// weights; projection on that simplex adds discarded_mass/k to each retained weight.
// This minimizes Euclidean weight error, not any particular posed displacement.
inline Projection reduce(const std::vector<Influence>& input,int cap=8) {
	Projection r;
	if(cap<1 || cap>8 || input.empty() || input.size()>65536) return r;
	std::map<int,double> by_bone;
	double sum=0;
	for(auto i:input) {
		if(i.bone<0 || !std::isfinite(i.weight) || i.weight<0) return r;
		by_bone[i.bone]+=i.weight;
		sum+=i.weight;
	}
	if(!std::isfinite(sum) || sum<=0) return r;
	std::vector<Influence> all;
	for(auto i:by_bone) if(i.second>0) all.push_back({i.first,i.second/sum});
	std::sort(all.begin(),all.end(),[](Influence a,Influence b){return a.weight>b.weight || (a.weight==b.weight && a.bone<b.bone);});
	const size_t n=std::min(all.size(),size_t(cap));
	for(size_t i=n;i<all.size();++i) {r.discarded_mass+=all[i].weight; r.l2_squared+=all[i].weight*all[i].weight;}
	double adjust=r.discarded_mass/n;
	for(size_t i=0;i<n;++i) r.weights.push_back({all[i].bone,all[i].weight+adjust});
	r.l2_squared+=n*adjust*adjust;
	r.ok=true;
	return r;
}
}

