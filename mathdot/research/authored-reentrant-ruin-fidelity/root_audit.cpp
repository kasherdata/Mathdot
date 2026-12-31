#define RUIN_NO_MAIN
#include "ruin.cpp"
int main(int argc,char**argv){
 string out=argv[1];make_blocks();
 // Static exact analytic intervals in directed front rays, not a physical material model.
 int multi=0,hit=0,more=0,hidden=0;double maxdelta=0,delta=0;
 for(int i=0;i<160;i++)for(int j=0;j<160;j++){
  double x=-.22+.46*i/159.,z=-.28+.56*j/159.;V a={x,-.4,z},d={0,1,0};
  auto A=intervals(a,d,.8),B=intervals(a,d,.8,true);hit+=!A.empty();multi+=A.size()>1;more+=A.size()>B.size();
  if(A.size()>1&&!B.empty())hidden+=A[0].first==B[0].first;
  if(!A.empty()&&!B.empty()){maxdelta=max(maxdelta,abs(A[0].first-B[0].first));delta+=A[0].first-B[0].first;}
 }
 printf("front_rays,%d,%d,%d,%d,%d,%.10g,%.10g\n",25600,hit,multi,more,hidden,maxdelta,delta/max(1,hit));fflush(stdout);
 // Sample equal-sign edges around original solid to expose features no sampled topology can recover.
 mt19937 rr(7171);
 for(double h:{.009,.0045,.00225}){
  int same=0,hidden_cross=0,opp=0,ambig=0,nonempty=0;
  for(int j=0;j<100000;j++){
   auto R01=[&](){return double(rr())/4294967296.;};
   V a={-.22+.46*R01(),-.135+.18*R01(),-.27+.54*R01()};V d={h*(int(rr()%3)-1),h*(int(rr()%3)-1),h*(int(rr()%3)-1)};if(d.len()==0)continue;
   V b=a+d;bool A=field3(a).s<0,B=field3(b).s<0;auto r=internal_roots(a,b);nonempty+=!r.empty();if(A==B){same++;hidden_cross+=!r.empty();}else{opp++;ambig+=r.size()!=1;}
  }
  printf("sampled_edges,%.8g,%d,%d,%d,%d,%d\n",h,same,hidden_cross,opp,ambig,nonempty);fflush(stdout);
 }
 Cam lc=camera({.36,-.48,.49},{0,0,.02},768,510);auto sr=truth(lc);
 // Compare actual same-count grids, linear vs analytic grid-edge positions. Same shape, no extra triangles.
 for(double h:{.009,.0045}){
  auto M0=extract(h,false,false),M1=extract(h,false,true);printf("root_mesh,%.8g,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld\n",h,M0.second.tris,M1.second.tris,M0.second.edges_bad,M1.second.edges_bad,M1.second.root_accept,M1.second.root_refuse,M0.second.zero_faces,M1.second.zero_faces,M1.second.rollback);fflush(stdout);
  auto s0=raster(M0.first,lc,true),s1=raster(M1.first,lc,true);
  for(int ci=0;ci<3;ci++){
   V eyes[]={{.57,-.72,.28},{.32,-.38,.19},{.59,-.28,.23}},targets[]={{0,0,.01},{.07,-.075,.17},{.14,-.07,.14}};double f[]={290,360,350};Cam c=camera(eyes[ci],targets[ci],W,f[ci]);
   auto r=truth(c);auto Rc=shadeR(r,c,lc,sr);
   for(int j=0;j<2;j++){auto&m=j?M1:M0;auto&Sh=j?s1:s0;auto a=raster(m.first,c);auto C=shadeR(a,c,lc,Sh,true);for(auto&p:a.a)if(p.on())p.n=field3(p.p).n;
    string tag=string(j?"root_":"linear_")+to_string(m.second.tris);metric(tag,m.second.tris,r,a,Rc,C,ci,1);save(out+"/root"+to_string(ci)+"."+tag+".ppm",C,W);}
  }
 }
}
