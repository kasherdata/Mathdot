#define main research_main
#include "test.cpp"
#undef main
using C=std::array<double,3>;
C color(double x,double y,int n){
 return {.5+.45*sin(17*2*M_PI*x/n+3*2*M_PI*y/n),.5+.45*cos(11*2*M_PI*y/n-5*2*M_PI*x/n),.5+.45*sin(37*2*M_PI*(x+y)/n)};
}
int main(){
 std::mt19937_64 g(6421);for(int mode:{0,1,2,3}){
  int n=256;Texture t=texture(n,mode,g);float mean=0;for(float z:t.block)mean+=z;mean/=t.block.size();
  std::vector<Ray> start;for(int i=0;i<256;i++)start.push_back({rnd(g,0,n),rnd(g,0,n),0,0,0});
  double sse[3]={},temporal[3]={};C prev[256][3]{};int refus=0;
  for(int frame=0;frame<48;frame++){
   float z=.1f+.5f*frame/47.f,a=.67f+.12f*frame/47.f,p=n*.12f*sqrtf(1-z*z);
   for(int i=0;i<256;i++){
    Ray r=start[i];r.x+=frame*.13f;r.y-=frame*.07f;r.dx=p*cosf(a);r.dy=p*sinf(a);r.layers=64-56*z;
    auto ref=reference(t,r);int c0,c1;double t0=march(t,r,64,c0,true),t1=march(t,r,64,c1,false);
    auto f=dda<float>(t,r,std::abs(r.dx)+std::abs(r.dy)>16&&mean>.25f,true);refus+=f.refuse;
    double out[3]={t0,t1,f.refuse?t0:f.t};
    C truth=color(r.x+r.dx*ref,r.y+r.dy*ref,n);
    for(int k=0;k<3;k++){C c=color(r.x+r.dx*out[k],r.y+r.dy*out[k],n);for(int j=0;j<3;j++){double er=c[j]-truth[j];sse[k]+=er*er;if(frame>0)temporal[k]+=(er-prev[i][k][j])*(er-prev[i][k][j]);prev[i][k][j]=er;}}
   }
  }
  printf("mode%d 48x256 refused%d spatial",mode,refus);for(auto s:sse)printf(" %.9g",sqrt(s/(48*256*3)));printf(" motion residual");for(auto s:temporal)printf(" %.9g",sqrt(s/(47*256*3)));printf("\n");
 }
}
