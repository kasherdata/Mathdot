#define RUIN_NO_MAIN
#include "ruin.cpp"
int main(int argc,char**argv){
 string out=argv[1];make_blocks();
 for(int ci=0;ci<3;ci++){
  V eyes[]={{.57,-.72,.28},{.32,-.38,.19},{.59,-.28,.23}},targets[]={{0,0,.01},{.07,-.075,.17},{.14,-.07,.14}};double f[]={290,360,350};Cam c=camera(eyes[ci],targets[ci],W,f[ci]);
  auto r=truth(c);ofstream g(out+"/micro"+to_string(ci)+".pgm",ios::binary);g<<"P5\n"<<W<<" "<<W<<"\n255\n";long long n=0;
  for(auto p:r.a){unsigned char v=0;if(p.on()&&p.v>=0&&!blocks[int(p.u)].cuts[int(p.v)].macro){v=255;n++;}g.write((char*)&v,1);}
  printf("view %d micro_visible_pixels %lld\n",ci,n);
 }
}
