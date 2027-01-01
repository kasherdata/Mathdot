#include "../outfit_stage2_core.h"
#include <fstream>
#include <iostream>
#include <chrono>
int main(int argc,char **argv){
 using namespace mathdot_outfit_stage2;
 if(argc!=2)return 2;std::ifstream file(argv[1]);
 size_t n,nf;if(!(file>>n>>nf)||n>MAX_VERTICES||nf>MAX_FACES)return 2;
 Mesh m;m.vertices.resize(n);m.faces.resize(nf);
 for(auto &v:m.vertices)if(!(file>>v.x>>v.y>>v.z))return 2;
 for(auto &f:m.faces)if(!(file>>f[0]>>f[1]>>f[2]))return 2;
 Prepared p;bool ready=p.prepare(m);if(!ready){std::cout<<"PREPARE_FAIL\n";return 1;}
 bool topo=shell_topology(p);Report r;Options o;auto start=std::chrono::steady_clock::now();bool clear=topo&&scan(p,p,true,0,r,o,-1,-1);double dt=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
 std::cout<<"BODY_QA topo="<<topo<<" self_clear="<<clear<<" pairs="<<r.pair_tests<<" leaf="<<r.leaf_pair_visits<<" nodes="<<r.node_visits<<" adjacent="<<r.adjacent_pairs<<" separated="<<r.clear_pairs<<" contacts="<<r.contact_pairs<<" unknown="<<r.unknown_pairs<<" budget="<<r.budget_exhausted<<" seconds="<<dt<<"\n";
 for(auto i:r.issues)std::cout<<"issue "<<i.face_a<<" "<<i.face_b<<" "<<int(i.outcome)<<"\n";
 return clear?0:1;
}
