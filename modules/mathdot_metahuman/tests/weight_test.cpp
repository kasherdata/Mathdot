#include "../weight_projection.h"
#include <cassert>
#include <random>
#include <iostream>
using namespace mathdot_metahuman;
int main(){
	std::mt19937 rng(1699);int checks=0;
	for(int q=0;q<3000;++q){
		std::vector<Influence> input;
		double sum=0;
		int n=9+(rng()%4),k=1+rng()%8;
		for(int i=0;i<n;++i){double w=1+(rng()%10000);input.push_back({i,w});sum+=w;}
		for(auto &i:input)i.weight/=sum;
		auto r=reduce(input,k);assert(r.ok&&int(r.weights.size())==k);++checks;
		// Independently enumerate every k-subset.
		double best=1e9;
		for(unsigned mask=0;mask<(1u<<n);++mask) {
			int kept=0;for(int i=0;i<n;++i)kept+=bool(mask&(1u<<i));
			if(kept!=k)continue;
			double discarded=0,cost=0;
			for(int i=0;i<n;++i)if(!(mask&(1u<<i))) {discarded+=input[i].weight;cost+=input[i].weight*input[i].weight;}
			best=std::min(best,cost+discarded*discarded/k);
		}
		assert(std::abs(r.l2_squared-best)<1e-12);++checks;
		double s=0;for(auto i:r.weights)s+=i.weight;assert(std::abs(s-1)<1e-12);++checks;
	}
	assert(!reduce({{1,-1}}).ok); assert(!reduce({{1,0}}).ok);
	auto d=reduce({{2,1},{2,2},{3,1}},1);assert(d.ok&&d.weights[0].bone==2&&d.weights[0].weight==1);
	std::cout << "WEIGHT_PROJECTION checks="<<checks+3<<"\n";
}

