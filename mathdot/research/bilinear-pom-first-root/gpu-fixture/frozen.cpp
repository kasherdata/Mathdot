#define main research_main
#include "../test.cpp"
#undef main
#include "rows.h"
unsigned byte_value(int x,int y,int l){
 if(l==0)return 160+(x+2*y)%32-16+((3*x-y)%64+64)%64-32;
 if(l==1)return ((x/2+y/3)&1)?235:20;
 if(l==2)return x%17==0||y%23==0?15:240;
 if(l==3)return (x*73+y*151+x*y*19)&255;
 if(l==4){if(x==0&&y==0)return 80;if((x==1&&y==0)||(x==0&&y==1))return 112;if(x==1&&y==1)return 207;return 255;}
 return 26;
}
float half_value(int x,int y,int l){
 if(l==4){if(x==0&&y==0)return .3125f;if((x==1&&y==0)||(x==0&&y==1))return .4375f;if(x==1&&y==1)return .8125f;return 1.f;}
 return (float)(_Float16)(float(byte_value(x,y,l))/255.f);
}
int main(){
 for(int fmt=0;fmt<2;fmt++){
  Texture t[6];for(int l=0;l<6;l++){t[l]=Texture{128,128};for(int y=0;y<128;y++)for(int x=0;x<128;x++)t[l].h.push_back(fmt?half_value(x,y,l):float(byte_value(x,y,l))/255.f);t[l].build();for(float &v:t[l].block)v=std::max(0.f,v-1e-7f);if(l==5)std::fill(t[l].block.begin(),t[l].block.end(),.9f);}
  int idx=0;
  for(auto q:rows){
   auto ref=reference(t[q.layer],q.r);auto f=dda<float>(t[q.layer],q.r,q.use,true,256);
   int status=q.legal?(f.refuse?0:1):2;double vv=q.legal?f.t:-1;
   float mr=-1,hw8=-1,hw4=-1;
 if(status==1){float t_hit=float(f.t),x=std::fma(q.r.dx,t_hit,q.r.x),y=std::fma(q.r.dy,t_hit,q.r.y);mr=height(t[q.layer],x,y)-t_hit;
 auto qsample=[&](int bits){float scale=float(1<<bits),p=floorf(x)+roundf((x-floorf(x))*scale)/scale,qy=floorf(y)+roundf((y-floorf(y))*scale)/scale;return height(t[q.layer],p,qy)-t_hit;};hw8=qsample(8);hw4=qsample(4);}
 printf("%d %d %.17Lg %d %.9g %d %d %.9g %.9g %.9g\n",fmt,idx++,ref,status,vv,f.cells,f.meta,mr,hw8,hw4);
  }
 }
}
