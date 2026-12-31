#include "../../../modules/mathdot/mathdot_deadline_walk_math.h"
#include <cassert>
#include <chrono>
#include <cstdio>
#include <random>

using namespace MathdotDeadlineWalkMath;

double enumerate(const std::vector<int32_t> &off, const std::vector<int32_t> &dest, const std::vector<double> &p, const std::vector<int32_t> &goals, int s, int remain) {
	if (!remain) return std::find(goals.begin(), goals.end(), s) != goals.end();
	double sum = 0;
	for (int e = off[s]; e < off[s+1]; ++e) sum += p[e] * enumerate(off,dest,p,goals,dest[e],remain-1);
	return sum;
}

int main() {
	std::mt19937 rng(93);
	std::vector<double> logp,h;
	int checks = 0;
	double worst = 0;
	for (int trial = 0; trial < 1000; ++trial) {
		int n = 2 + rng()%5, steps = rng()%7;
		std::vector<int32_t> off{0}, dest, goals{int(rng()%n)};
		if (trial%2) goals.push_back(rng()%n);
		std::vector<double> p;
		for (int s=0;s<n;++s) {
			int count=rng()%5;
			double sum=0;
			for(int e=0;e<count;++e){dest.push_back(rng()%n);p.push_back(rng()%100);sum+=p.back();}
			for(int e=off.back();e<int(dest.size());++e)p[e]/=sum+1;
			off.push_back(dest.size());
		}
		assert(build(off.data(),n,dest.data(),p.data(),dest.size(),goals.data(),goals.size(),steps,logp,h));
		for(int t=0;t<=steps;++t) for(int s=0;s<n;++s) {
			double brute=enumerate(off,dest,p,goals,s,steps-t), got=std::exp(h[t*n+s]);
			worst=std::max(worst,std::abs(got-brute)); assert(std::abs(got-brute)<1e-12); checks++;
			assert((brute>0)==std::isfinite(h[t*n+s]));
			if(t==steps || brute==0)continue;
			std::vector<double>w(off[s+1]-off[s]);
			double den=conditional_weights(dest.data(),logp.data(),h.data()+(t+1)*n,off[s],off[s+1],w.data());
			for(int e=off[s];e<off[s+1];++e){
				double expected=p[e]*enumerate(off,dest,p,goals,dest[e],steps-t-1)/brute;
				double err=std::abs(w[e-off[s]]/den-expected); worst=std::max(worst,err); assert(err<1e-12); checks++;
			}
		}
	}
	int32_t off[]={0,1}, dest[]={0}, goals[]={0};double p[]={1e-200};
	assert(build(off,1,dest,p,1,goals,1,400,logp,h));
	assert(std::isfinite(h[0]) && std::abs(h[0]-400*std::log(p[0]))<1e-7);
	double w=0;assert(conditional_weights(dest,logp.data(),h.data()+1,0,1,&w)==1 && w==1);
	const double rare_log = h[0];
	// Malformed CSR, illegal probabilities and unreachable states must be rejected or represented.
	int32_t bad_offset[]={1,1};
	assert(!build(bad_offset,1,dest,p,1,goals,1,5,logp,h));
	int32_t bad_target[]={1};
	assert(!build(off,1,bad_target,p,1,goals,1,5,logp,h));
	double invalid[]={std::numeric_limits<double>::quiet_NaN()};
	assert(!build(off,1,dest,invalid,1,goals,1,5,logp,h));
	double zero[]={0};
	assert(build(off,1,dest,zero,1,goals,1,5,logp,h));
	assert(h[0]==impossible && h[5]==0);
	assert(!build(off,1,dest,p,1,goals,1,16000000,logp,h));
	// Wall-constrained fixture identical in geometry to the ClassDB script.
	const int size=20,n=size*size,steps=150,goal=398;
	std::vector<int32_t> go{goal}, o{0}, d;
	std::vector<double> probs;
	auto wall=[&](int i){return i%size==10 && i/size>=1 && i/size<19 && i/size!=6 && i/size!=15;};
	for(int i=0;i<n;++i) {
		if(!wall(i)){
			d.push_back(i);
			for(int j : {i-1,i+1,i-size,i+size}) if(j>=0 && j<n && !wall(j) && (std::abs(j/size-i/size)+std::abs(j%size-i%size)==1)) d.push_back(j);
		}
		for(int k=o.back();k<int(d.size());++k)probs.push_back(1.0/(d.size()-o.back()));
		o.push_back(d.size());
	}
	auto t0=std::chrono::steady_clock::now();
	assert(build(o.data(),n,d.data(),probs.data(),d.size(),go.data(),go.size(),steps,logp,h));
	auto setup=std::chrono::steady_clock::now();
	std::vector<int> replay;
	for(int run=0;run<2001;++run){
		std::mt19937 r(run==2000?42:42+run);
		int state=0;
		for(int t=0;t<steps;++t){
			double uniform=double(r())/4294967296.0;
			int j=sample(d.data(),logp.data(),h.data()+(t+1)*n,o[state],o[state+1],uniform);
			assert(j>=0 && !wall(j) && std::find(d.begin()+o[state],d.begin()+o[state+1],j)!=d.begin()+o[state+1]);
			if(run==0)replay.push_back(j);
			if(run==2000)assert(j==replay[t]);
			state=j;
		}
		assert(state==goal);
	}
	auto t1=std::chrono::steady_clock::now();
	printf("2000 walks + repeat: 300150 valid transitions, setup %.3f ms, sampling %.3f us per step\n",
		std::chrono::duration<double,std::milli>(setup-t0).count(),std::chrono::duration<double,std::micro>(t1-setup).count()/300150);
	printf("1000 random graphs, %d exact-path/conditional checks, worst absolute error %.3g; 400 rare transitions log probability %.9g\n",checks,worst,rare_log);
}
