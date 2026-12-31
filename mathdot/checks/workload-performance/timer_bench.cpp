// Native data-structure comparison, not a reimplementation of SceneTreeTimer.
// Current baseline uses the same repeated double countdown and creation order.
// Candidate uses an absolute deadline timing wheel for one clock.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <deque>
#include <iostream>
#include <list>
#include <random>
#include <string>
#include <vector>
using Clock=std::chrono::steady_clock;
static double usec(Clock::time_point a,Clock::time_point b){return std::chrono::duration<double,std::micro>(b-a).count();}
static double q(std::vector<double> a,double fraction){std::sort(a.begin(),a.end());return a[(size_t)((a.size()-1)*fraction)];}
struct Timer {double left,due;uint64_t id;};
struct Wheel {
    static constexpr int slots=1024;
    static constexpr double tick=1.0/60.0;
    std::vector<Timer*> bucket[slots];
    int64_t current=0;
    void add(Timer* t){
        int64_t index=std::max(current,int64_t(std::floor(t->due/tick)));
        bucket[index%slots].push_back(t);
    }
    void step(double now,std::vector<uint64_t>& fired){
        int64_t end=int64_t(std::floor(now/tick));
        // If a huge time jump crosses a complete turn all buckets are scanned once.
        if(end-current>=slots)current=end-slots+1;
        for(int64_t i=current;i<=end;i++){
            auto& b=bucket[i%slots];
            size_t write=0;
            for(auto*t:b){if(t->due<=now)fired.push_back(t->id);else b[write++]=t;}
            b.resize(write);
        }
        current=end;
        std::sort(fired.begin(),fired.end());
    }
};
int main(int argc,char**argv){
    int n=argc>1?std::stoi(argv[1]):10000;
    std::string scenario=argc>2?argv[2]:"churn";
    int frames=argc>3?std::stoi(argv[3]):1200;
    int seed=argc>4?std::stoi(argv[4]):1;
    std::mt19937 rng(seed);std::uniform_real_distribution<double> u(0.,1.);
    std::deque<Timer> storage;std::list<Timer*> baseline;Wheel wheel;
    std::vector<uint64_t> a,b;
    std::vector<double> old_us,new_us;
    double now=0., insertion_us=0.;uint64_t next_id=0,events=0,bad_frames=0,missing=0,extra=0;
    auto create=[&]{
        double seconds=scenario=="idle"?600.0:scenario=="edge"?double(1+rng()%60)/60.0:scenario=="long"?1.0+u(rng)*59.0:.2+u(rng)*7.8;
        storage.push_back({seconds,now+seconds,next_id++});
        auto *t=&storage.back();
        baseline.push_back(t);
        auto t0=Clock::now();wheel.add(t);insertion_us+=usec(t0,Clock::now());
    };
    for(int i=0;i<n;i++)create();
    for(int frame=0;frame<frames;frame++){
        double dt=scenario=="edge"?1./60:(.7+.6*u(rng))/60.;
        now+=dt;a.clear();b.clear();
        auto walk=[&]{auto t0=Clock::now();for(auto it=baseline.begin();it!=baseline.end();){
            Timer *t=*it;t->left-=dt;if(t->left<=0){a.push_back(t->id);it=baseline.erase(it);}else ++it;
        }old_us.push_back(usec(t0,Clock::now()));};
        auto run=[&]{auto t0=Clock::now();wheel.step(now,b);new_us.push_back(usec(t0,Clock::now()));};
        if(frame%2){run();walk();}else{walk();run();}
        events+=a.size();
        if(a!=b){
            bad_frames++;
            size_t i=0,j=0;
            while(i<a.size()||j<b.size()){
                if(j==b.size()||(i<a.size()&&a[i]<b[j])){missing++;i++;}
                else if(i==a.size()||b[j]<a[i]){extra++;j++;}
                else {i++;j++;}
            }
        }
        // Both sides receive exactly the same new timers from the reference
        // sequence, even when a boundary mismatch occurs.
        for(size_t i=0;i<a.size();i++)create();
    }
    std::cout<<"n="<<n<<" scenario="<<scenario<<" seed="<<seed<<" frames="<<frames
        <<" scan_p50_us="<<q(old_us,.5)<<" scan_p95_us="<<q(old_us,.95)
        <<" wheel_p50_us="<<q(new_us,.5)<<" wheel_p95_us="<<q(new_us,.95)
        <<" add_mean_us="<<insertion_us/next_id<<" fired="<<events
        <<" mismatched_frames="<<bad_frames<<" missing_on_reference_frame="<<missing<<" extra_on_reference_frame="<<extra<<"\n";
}
