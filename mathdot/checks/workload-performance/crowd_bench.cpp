// Standalone benchmark against the actual Godot-vendored RVO2D source.
// Snapshot inputs, no engine change, no obstacles. The candidate uses the
// original insertAgentNeighbor (mask, height, priority, cap and distance).
#include "Agent2d.h"
#include "KdTree2d.h"
#include "RVOSimulator2d.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <random>
#include <string>
#include <vector>
using namespace RVO2D;
using Clock=std::chrono::steady_clock;
using std::vector;
static double usec(Clock::time_point a,Clock::time_point b){return std::chrono::duration<double,std::micro>(b-a).count();}
static double quantile(vector<double> a,double p){std::sort(a.begin(),a.end());return a[(size_t)((a.size()-1)*p)];}
struct NeighborLists {
    vector<Vector2> old;
    vector<int> starts, ids;
    int rebuilds=0;
    size_t peak_bytes=0;
    float margin=.5f, radius=5.f;
    bool valid=false;
    void maybe_rebuild(const vector<Agent2D*>& agents) {
        const int n=(int)agents.size();
        if(valid){
            bool needs=false;
            for(int i=0;i<n;i++) if(absSq(agents[i]->position_-old[i])>margin*margin*.25f){needs=true;break;}
            if(!needs)return;
        }
        valid=true; ++rebuilds;
        old.resize(n); starts.resize(n+1); ids.clear();
        const float cell=radius+margin;
        float min_x=std::numeric_limits<float>::max(), min_y=min_x, max_x=-min_x,max_y=-min_y;
        for(int i=0;i<n;i++){
            old[i]=agents[i]->position_;
            min_x=std::min(min_x,old[i].x()); min_y=std::min(min_y,old[i].y());
            max_x=std::max(max_x,old[i].x()); max_y=std::max(max_y,old[i].y());
        }
        int w=int((max_x-min_x)/cell)+1,h=int((max_y-min_y)/cell)+1;
        vector<int> cell_id(n),off(w*h+1),order(n);
        for(int i=0;i<n;i++){cell_id[i]=int((old[i].y()-min_y)/cell)*w+int((old[i].x()-min_x)/cell);++off[cell_id[i]+1];}
        for(int i=1;i<(int)off.size();i++)off[i]+=off[i-1];
        auto cursor=off;
        for(int i=0;i<n;i++)order[cursor[cell_id[i]]++]=i;
        for(int i=0;i<n;i++){
            starts[i]=ids.size();
            const int x=cell_id[i]%w,y=cell_id[i]/w;
            for(int j=std::max(0,y-1);j<=std::min(h-1,y+1);j++){
                for(int k=off[j*w+std::max(0,x-1)];k<off[j*w+std::min(w-1,x+1)+1];k++){
                    int b=order[k];
                    if(i!=b && absSq(old[i]-old[b]) < cell*cell)ids.push_back(b);
                }
            }
        }
        starts[n]=ids.size();
        peak_bytes=std::max(peak_bytes,old.capacity()*sizeof(Vector2)+(starts.capacity()+ids.capacity()+cell_id.capacity()+off.capacity()+order.capacity()+cursor.capacity())*sizeof(int));
    }
    void query(const vector<Agent2D*>& a,RVOSimulator2D& sim){
        for(int i=0;i<(int)a.size();i++){
            auto *p=a[i];
            p->obstacleNeighbors_.clear();
            const float o=p->timeHorizonObst_*p->maxSpeed_+p->radius_;
            sim.kdTree_->computeObstacleNeighbors(p,o*o);
            p->agentNeighbors_.clear();
            if(p->maxNeighbors_==0)continue;
            float r=p->neighborDist_*p->neighborDist_;
            for(int k=starts[i];k<starts[i+1];k++)p->insertAgentNeighbor(a[ids[k]],r);
        }
    }
};
struct Saved { vector<size_t> ids; Vector2 v; };
int main(int argc,char **argv){
    int n=argc>1?std::stoi(argv[1]):1000;
    std::string scenario=argc>2?argv[2]:"moving";
    float margin=argc>3?std::stof(argv[3]):.5f;
    int frames=argc>4?std::stoi(argv[4]):180;
    int seed=argc>5?std::stoi(argv[5]):1;
    std::mt19937 rng(seed);std::uniform_real_distribution<float> u(0.f,1.f);
    RVOSimulator2D sim;sim.setTimeStep(1.f/60.f);
    vector<Agent2D> storage(n);vector<Agent2D*> a(n);
    vector<float> angle(n);
    float width=std::sqrt(n*(scenario=="dense"?.5f:4.f));
    int side=int(std::ceil(std::sqrt(n)));
    for(int i=0;i<n;i++){
        Agent2D& p=storage[i];a[i]=&p;
        p.id_=i;
        p.position_=scenario=="ties"?Vector2(float(i%side),float(i/side)):Vector2(u(rng)*width,u(rng)*width);
        angle[i]=u(rng)*6.2831853f;
        p.radius_=.4f;p.height_=1.5f;p.elevation_=0.f;p.maxSpeed_=1.5f;p.maxNeighbors_=10;p.neighborDist_=5.f;
        p.timeHorizon_=1.f;p.timeHorizonObst_=1.f;
        if(scenario=="filtered"){
            p.avoidance_layers_=1u<<(i%3);p.avoidance_mask_=i%4?7u:1u;
            p.elevation_=i%5?0.f:4.f;p.avoidance_priority_=float(i%3)*.5f;
        }
    }
    NeighborLists lists;lists.margin=margin;
    vector<Saved> saved(n), other(n);
    vector<double> old_search,new_search,old_full,new_full;
    uint64_t set_mismatch=0,order_mismatch=0,velocity_mismatch=0,nonfinite=0,checks=0;
    float max_velocity_error=0;
    const bool static_case=scenario=="static"||scenario=="ties";
    for(int f=0;f<frames;f++){
        for(int i=0;i<n;i++){
            if(!static_case){
                angle[i]+=(u(rng)-.5f)*.3f;
                float speed=scenario=="fast"&&i%100==0?15.f:1.4f;
                a[i]->position_+=Vector2(std::cos(angle[i]),std::sin(angle[i]))*(speed/60.f);
            }
            a[i]->velocity_=Vector2(std::cos(angle[i]),std::sin(angle[i]))*(scenario=="static"?0.f:1.4f);
            a[i]->prefVelocity_=a[i]->velocity_;
        }
        auto baseline=[&]{
            auto t=Clock::now();
            if(f==0||!static_case)sim.kdTree_->buildAgentTree(a);
            for(auto*p:a)p->computeNeighbors(&sim);
            auto t1=Clock::now();
            for(auto*p:a)p->computeNewVelocity(&sim);
            auto t2=Clock::now();
            old_search.push_back(usec(t,t1));old_full.push_back(usec(t,t2));
            for(int i=0;i<n;i++){saved[i].ids.clear();for(auto&near:a[i]->agentNeighbors_)saved[i].ids.push_back(near.second->id_);saved[i].v=a[i]->newVelocity_;}
        };
        auto candidate=[&]{
            auto t=Clock::now();lists.maybe_rebuild(a);lists.query(a,sim);auto t1=Clock::now();
            for(auto*p:a)p->computeNewVelocity(&sim);
            auto t2=Clock::now();
            new_search.push_back(usec(t,t1));new_full.push_back(usec(t,t2));
            for(int i=0;i<n;i++){other[i].ids.clear();for(auto&near:a[i]->agentNeighbors_)other[i].ids.push_back(near.second->id_);other[i].v=a[i]->newVelocity_;}
        };
        // Baseline first on frame zero initializes the original tree. Later
        // alternate order to reduce warm-cache and thermal effects.
        if(f%2==0){baseline();candidate();}else{candidate();baseline();}
        for(int i=0;i<n;i++){
            checks++;
            if(saved[i].ids!=other[i].ids){
                order_mismatch++;
                auto x=saved[i].ids,y=other[i].ids;std::sort(x.begin(),x.end());std::sort(y.begin(),y.end());
                if(x!=y)set_mismatch++;
            }
            float error=abs(saved[i].v-other[i].v);
            if(!std::isfinite(error)){nonfinite++;continue;}
            max_velocity_error=std::max(max_velocity_error,error);
            if(error>1e-6f)velocity_mismatch++;
        }
    }
    std::cout<<"n="<<n<<" scenario="<<scenario<<" skin="<<margin<<" seed="<<seed<<" frames="<<frames
        <<" old_search_p50_us="<<quantile(old_search,.5)<<" new_search_p50_us="<<quantile(new_search,.5)
        <<" old_full_p50_us="<<quantile(old_full,.5)<<" new_full_p50_us="<<quantile(new_full,.5)
        <<" old_full_p95_us="<<quantile(old_full,.95)<<" new_full_p95_us="<<quantile(new_full,.95)
        <<" rebuilds="<<lists.rebuilds<<" candidate_peak_bytes="<<lists.peak_bytes
        <<" checks="<<checks<<" set_mismatches="<<set_mismatch<<" order_mismatches="<<order_mismatch
        <<" velocity_mismatches="<<velocity_mismatch<<" max_velocity_error="<<max_velocity_error<<" nonfinite="<<nonfinite<<"\n";
}
