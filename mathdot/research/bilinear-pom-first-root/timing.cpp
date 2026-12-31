#define main research_main
#include "test.cpp"
#undef main
int main(){std::mt19937_64 g(45417);for(int n:{128,512})for(int mode:{0,1,2,3,4}){
 auto t=texture(n,mode,g);float mean=0;for(float z:t.block)mean+=z;mean/=t.block.size();
 std::vector<Ray>rs;for(int i=0;i<30000;i++){float z=rnd(g,0,1),a=rnd(g,0,2*M_PI),p=n*rnd(g,.005,.16)*sqrtf(1-z*z);rs.push_back({rnd(g,-.5,n-.5),rnd(g,-.5,n-.5),p*cosf(a),p*sinf(a),64.f-56*z});}
 double times[4]={};volatile double sink=0;for(int j=0;j<4;j++)for(int m=0;m<4;m++){int k=(m+j)%4;auto a=std::chrono::steady_clock::now();for(auto r:rs){int reads;bool use=std::abs(r.dx)+std::abs(r.dy)>16&&mean>.25f;double x=k==0?march(t,r,64,reads,true):k==1?march(t,r,64,reads,false):k==2?dda<double>(t,r,use,false).t:dda<float>(t,r,use,true).t;sink=sink+x;}times[k]+=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-a).count();}
 printf("n%d mode%d 30k paired ms source %.4f 64 %.4f exact %.4f guarded %.4f\n",n,mode,times[0]/4,times[1]/4,times[2]/4,times[3]/4);
}}
