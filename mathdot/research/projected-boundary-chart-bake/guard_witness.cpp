#define main fixture_main
#include "raster_ao.cpp"
#undef main
int main(){M m;m.p={{-.5,-.5,0},{.5,-.5,0},{.5,.5,0},{-.5,.5,0},{0,0,.22},{-.3,-.3,.10},{.3,-.3,.10},{.3,.3,.10},{-.3,.3,.10}};m.n.resize(m.p.size(),{0,0,1});m.ao.resize(m.p.size(),1);C c;c.s={{0,1,4},{1,2,4},{2,3,4},{3,0,4}};c.t={{0,1,2},{0,2,3}};c.b={0,1,2,3};vector<array<int,3>>oc={{5,6,7},{5,7,8}};Cam cam{{0,0,1.5},{1,0,0},{0,1,0},{0,0,-1}};vector<V>P;for(auto p:m.p)P.push_back(cam.proj(p));assert(guard(c,P));Img a,b;draw(m,c.s,P,nullptr,cam,a,0,0);draw(m,oc,P,nullptr,cam,a,0,1);draw(m,c.t,P,nullptr,cam,b,0,0);draw(m,oc,P,nullptr,cam,b,0,1);cmp(a,b,nullptr,nullptr,0,"occlusion_negative");long diff=0,cover=0;for(int i=0;i<W*H;i++){diff+=(a.p[i].id!=b.p[i].id);cover+=(a.p[i].id>=0)!=(b.p[i].id>=0);}assert(cover==0&&diff>100);printf("PASS identical coverage but %ld winning-chart changes\n",diff);}

