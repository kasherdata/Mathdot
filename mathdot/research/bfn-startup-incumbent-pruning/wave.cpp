#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
using namespace std;
float err(float n,float t){float v=n*t;float q=roundf(clamp(v*.5f+.5f,0.f,1.f)*255.f)*(1.f/255.f)*2.f-1.f;return fabsf((q-v)/t);}
void run(int interval){uint64_t waves=0,base=0,activeSteps=0,xOps=0,yOps=0,zOps=0,lowerOps=0,lanes=0;for(int sy=0;sy<1024;sy+=16)for(int sx=0;sx<1024;sx+=32){waves++;base+=126*3;float a[32],b[32],best[32];bool live[32];for(int i=0;i<32;i++){int x=sx+i%8,y=sy+i/8;a[i]=(x+.5f)/1024.f;b[i]=((y+.5f)/1024.f)*a[i];best[i]=100000.f;live[i]=true;}
for(int k=125;k>=0;k--){bool anyLive=false,anyX=false,anyY=false,anyZ=false,anyBound=false;float t=(1.5f+k)/127.5f;
for(int i=0;i<32;i++){if(!live[i])continue;anyLive=true;if(interval>0&&(125-k)%interval==0){anyBound=true;float vp=b[i]*t,lo=max(0.f,1.f/256.f-vp)/t;if(lo>best[i]){live[i]=false;continue;}}
anyX=true;lanes++;float x=err(a[i],t);if(x>best[i])continue;anyY=true;float y=err(b[i],t);if(y>best[i])continue;anyZ=true;float z=err(1.f,t);float e=max(x,max(y,z));if(e<=best[i])best[i]=e;}
if(!anyLive)break;activeSteps++;xOps+=anyX;yOps+=anyY;zOps+=anyZ;lowerOps+=anyBound;}}
printf("wave32proxy interval=%d blocks=%llu base_component_issue=%llu candidate_component_issue=%llu activeSteps=%llu x=%llu y=%llu z=%llu lower=%llu x_active_lanes=%llu\n",interval,(unsigned long long)waves,(unsigned long long)base,(unsigned long long)(xOps+yOps+zOps),(unsigned long long)activeSteps,(unsigned long long)xOps,(unsigned long long)yOps,(unsigned long long)zOps,(unsigned long long)lowerOps,(unsigned long long)lanes);}
int main(){run(0);run(1);run(8);run(16);}
