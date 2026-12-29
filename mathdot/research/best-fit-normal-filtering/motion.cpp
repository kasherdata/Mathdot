#define INTERP_LIBRARY
#include "interp.cpp"
int main(){
 LUT lut;lut.bake();std::mt19937_64 g(13779);
 for(int m=0;m<4;m++){
  std::vector<V> orig,enc;
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){V n=field(x,y,m);orig.push_back(n);enc.push_back(lut.encode(n,0));}
  std::array<std::array<double,2>,512> p;for(auto &q:p)q={rnd(g,0,W-1),rnd(g,0,H-1)};
  V prev[512][3]{};double sse[3]={},tem[3]={};int count[3]={},tc[3]={},last[512][3]={};
  for(int frame=0;frame<48;frame++)for(int i=0;i<512;i++){
   double x=p[i][0]+frame*.031,y=p[i][1]-frame*.022;V ref=interp(orig,x,y),a=interp(enc,x,y),b=interp(enc,x,y,true);V query=unit(get(orig,int(floor(x+.5)),int(floor(y+.5))));
   auto sh=shared(enc,x,y,query,m);V vals[3]={a,b,sh.local[0]?b:a};
   for(int k=0;k<3;k++){
    bool valid=norm(ref)>.05&&norm(vals[k])>.05;
    if(valid){V err=unit(vals[k])-unit(ref);sse[k]+=dot(err,err);count[k]++;if(last[i][k]){V d=err-prev[i][k];tem[k]+=dot(d,d);tc[k]++;}prev[i][k]=err;}
    last[i][k]=valid;
   }
  }
  printf("motion field%d spatial/motion RMS",m);for(int k=0;k<3;k++)printf(" %.9g/%.9g (%d,%d)",sqrt(sse[k]/count[k]),sqrt(tem[k]/tc[k]),count[k],tc[k]);printf("\n");
 }
 std::vector<V>a;for(int y=0;y<H;y++)for(int x=0;x<W;x++)a.push_back(lut.encode(field(x,y,1),0));
 std::vector<std::array<double,2>> q;for(int i=0;i<100000;i++)q.push_back({rnd(g,0,W-1),rnd(g,0,H-1)});
 double times[3]={};volatile double sink=0;
 for(int j=0;j<6;j++)for(int p=0;p<3;p++){int k=(p+j)%3;auto t=std::chrono::steady_clock::now();for(auto v:q){V sum{};if(k==2){auto r=shared(a,v[0],v[1],unit(V{.1,.2,1}),1);for(auto z:r.v)sum=sum+unit(z);}else for(auto o:off)sum=sum+unit(interp(a,v[0]+o[0],v[1]+o[1],k==1));sink=sink+sum.z;}times[k]+=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();}
 printf("100k five-way paired CPU ms raw %.5f independent_decode %.5f shared_with_local_coherence %.5f\n",times[0]/6,times[1]/6,times[2]/6);
}
