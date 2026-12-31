#include <cmath>
#include <cstdio>
#include <random>
#include <algorithm>
struct Axis{float u,step;int n;};
int main(){
 std::mt19937_64 g(1297);
 for(int n:{64,320,1279,1920,3840,4096}){
  int mismatch=0,refused=0,badAccepted=0,centers=0,centerRef=0;double maxerr=0,guarderr=0;
  float step=1.f/n,tol=4.f*1.1920929e-7f*n;
  for(int j=0;j<120000;j++){
   float u=j<10000?(float(j%n)+.5f)/n:std::uniform_real_distribution<float>(0,1)(g);
   float pixel=u*float(n)-.5f;int base=floorf(pixel);float frac=pixel-base;
   bool ok=frac>tol&&frac<1-tol;if(!ok)refused++;
   if(j<10000){centers++;centerRef+=!ok;}
   for(int k=-1;k<=1;k++){
    float q=u+step*k;double actual=double(q)*n-.5;int ix=floor(actual);
    bool mis=ix!=base+k;mismatch+=mis;badAccepted+=ok&&mis;
    double e=fabs(actual-(double(pixel)+k));maxerr=std::max(maxerr,e);if(ok)guarderr=std::max(guarderr,e);
   }
  }
  printf("n%d texel step %.9g total coord mismatch%d guardRefused%d centerRef%d/%d accepted mismatch%d max %.9g accepted delta %.9g\n",n,step,mismatch,refused,centerRef,centers,badAccepted,maxerr,guarderr);
 }
 // Explicit wrong-sized normal buffer vs scene pixel size must refuse.
 float sceneStep=1.f/1920;printf("wrong size guard match %d\n",sceneStep==1.f/960);
}
