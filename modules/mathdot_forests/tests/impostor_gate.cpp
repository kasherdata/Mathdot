// SPDX-License-Identifier: MIT
#include "../forest_core.h"
#include <cstdio>
using namespace md_forest;
int main(){double h[]={7,8,7,5,8,6,2};double worst=1,mean=0;int count=0;
 for(int k=0;k<7;k++){auto t=generate(k,1234,h[k]);auto a=atlas(t,64);auto b=atlas(t,64,PI/8,PI*17.5/180);int sample=0;double total=0,lo=1;
  for(int row=0;row<3;row++)for(int col=0;col<8;col++){int overlap=0,union_mask=0;for(int y=0;y<64;y++)for(int x=0;x<64;x++){int p=((row*64+y)*a.width+col*64+x)*4;bool A=a.rgba[p+3]>0,B=b.rgba[p+3]>0;overlap+=A&&B;union_mask+=A||B;}if(union_mask){double iou=double(overlap)/union_mask;lo=std::min(lo,iou);total+=iou;sample++;}}
  worst=std::min(worst,lo);mean+=total;count+=sample;printf("species=%d views=%d half-bin silhouette IoU mean=%.4f worst=%.4f\n",k,sample,total/sample,lo);
 }printf("all=%d mean=%.4f worst=%.4f; authorization for invisible switch: NO (angle and real hardware gate remain)\n",count,mean/count,worst);}
