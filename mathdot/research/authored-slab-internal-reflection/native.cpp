#include <cmath>
#include <cstdio>
#include <random>
#include <chrono>
#include <algorithm>
#include "plans.h"
static float tex[64][64];
static float lookup(float x,float y){
 int i=(int)floorf(x),j=(int)floorf(y);float u=x-i,v=y-j;
 return (tex[j&63][i&63]*(1-u)+tex[j&63][(i+1)&63]*u)*(1-v)+(tex[(j+1)&63][i&63]*(1-u)+tex[(j+1)&63][(i+1)&63]*u)*v;
}
static double lookup64(double x,double y){
 int i=(int)floor(x),j=(int)floor(y);double u=x-i,v=y-j;
 return (tex[j&63][i&63]*(1-u)+tex[j&63][(i+1)&63]*u)*(1-v)+(tex[(j+1)&63][i&63]*(1-u)+tex[(j+1)&63][(i+1)&63]*u)*v;
}
static float run(const Tap* t,int n,int x,int y){
 float s=0;for(int k=0;k<n;k++)s+=t[k].w*lookup(t[k].x+x,t[k].y+y);return s;
}
int main(){
 std::mt19937 g(1513);std::uniform_real_distribution<float> u(0,1);for(auto& r:tex)for(auto &x:r)x=u(g);
 for(const auto& p:plans){
  double err=0,errd=0,errg=0,tm[2]={};volatile float sink=0;
  for(int j=0;j<4096;j++){
   int x=j&63,y=j>>6;float a=run(p.d,p.dn,x,y),b=run(p.g,p.gn,x,y);double ref=0;
   for(int k=0;k<p.dn;k++)ref+=(double)p.d[k].w*lookup64((double)p.d[k].x+x,(double)p.d[k].y+y);
   err=std::max(err,(double)fabsf(a-b));errd=std::max(errd,fabs(a-ref));errg=std::max(errg,fabs(b-ref));
  }
  // paired/native CPU timings, plans already prepared (not runtime shader).
  for(int k=0;k<4;k++)for(int m=0;m<2;m++){
   int t=m^(k&1);auto a=std::chrono::steady_clock::now();
   for(int j=0;j<4096;j++)sink=sink+run(t?p.g:p.d,t?p.gn:p.dn,j&63,j>>6);
   tm[t]+=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-a).count();
  }
  printf("%s taps %d/%d max_diff %.8g direct_ref %.8g group_ref %.8g native ms %.4f/%.4f\n",p.name,p.dn,p.gn,err,errd,errg,tm[0]/4,tm[1]/4);
 }
}
