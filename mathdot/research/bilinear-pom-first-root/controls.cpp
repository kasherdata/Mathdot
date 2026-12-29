#define main research_main
#include "test.cpp"
#undef main
double bracket64(const Texture&h,const Ray&r,int &cost){
 double t=0,f=fvalue(h,r,0.0);cost=1;if(f<=0)return 0;
 for(int i=1;i<=64;i++){
  double next=i/64.,x=fvalue(h,r,next);cost++;
  if(x<=0){double lo=t,hi=next;for(int k=0;k<12;k++){double s=(lo+hi)*.5;if(fvalue(h,r,s)>0)lo=s;else hi=s;cost++;}return (lo+hi)*.5;}
  t=next;f=x;
 }return NAN;
}
double lipschitz(const Texture&h,const Ray&r,float lx,float ly,int &cost){
 double M=1+std::abs(r.dx)*lx+std::abs(r.dy)*ly,t=0;
 for(cost=1;cost<=256;cost++){
  double f=fvalue(h,r,t);if(f<=1e-6)return t;
  t+=.9*f/M;if(t>1)return 1;
 }return NAN;
}
Texture tangent(float perturb=0){
 Texture h{8,8};h.h.assign(64,1);
 h.h[0]=.3125f+perturb;h.h[1]=.4375f+perturb;h.h[8]=.4375f+perturb;h.h[9]=.8125f+perturb;h.build();return h;
}
int main(){
 for(float e:{0.f,-0x1p-24f,0x1p-24f,-0x1p-14f,0x1p-14f}){
  Texture h=tangent(e);Ray r{-.5f,-.5f,2,2,17.3f};int reads;double aa=march(h,r,64,reads,true);
  auto ref=reference(h,r);auto d=dda<double>(h,r,false,false),f=dda<float>(h,r,false,true);
  printf("tangent perturb %.9g ref %.15Lg march %.9g double %.15g refused%d fp %.9g refused%d\n",e,ref,aa,d.t,d.refuse,f.t,f.refuse);
 }
 // exact first root at initial depth0, integer-cell boundary, repeated odd-size texture without hierarchy.
 Texture odd{7,5};odd.h.assign(35,.6f);odd.h[0]=0;odd.h[1]=.5;odd.h[7]=.5;
 for(auto r:std::vector<Ray>{{0,0,1,1,13.5},{1,0,-2,0,17.5},{6.5f,4.5f,4,-3,28},{-5,-4,0,0,16},{0,1,0,-1,32}}){
  auto ref=reference(odd,r);auto d=dda<double>(odd,r,true,false),f=dda<float>(odd,r,false,true);
  printf("odd/boundary ref %.15Lg double %.15g refused%d fp %.9g refused%d\n",ref,d.t,d.refuse,f.t,f.refuse);
 }
 std::mt19937_64 g(77867);long long costs[4]={};int failures[4]={},refusals[3]={};double maxerr[4]={};
 for(int n:{64,256})for(int mode=0;mode<5;mode++){
  Texture t=texture(n,mode,g);float lx=0,ly=0,bmean=0;
  for(int y=0;y<n;y++)for(int x=0;x<n;x++){lx=std::max(lx,std::abs(t.get(x+1,y)-t.get(x,y)));ly=std::max(ly,std::abs(t.get(x,y+1)-t.get(x,y)));}
  for(float v:t.block)bmean+=v;bmean/=t.block.size();
  long long cost[4]={};int bad[4]={};double mx[4]={};int refus[3]={};
  for(int j=0;j<1800;j++){
   float z=rnd(g,0,1),a=rnd(g,0,2*M_PI),p=n*rnd(g,.005,.16)*sqrtf(1-z*z);
   Ray r{rnd(g,-.5,n-.5),rnd(g,-.5,n-.5),p*cosf(a),p*sinf(a),64.f-56*z};
   auto ref=reference(t,r);int c0,c1;double x=bracket64(t,r,c0),y=lipschitz(t,r,lx,ly,c1);
   bool use=std::abs(r.dx)+std::abs(r.dy)>16&&bmean>.25f;
   auto d=dda<double>(t,r,use,false),f=dda<float>(t,r,use,true);
   double out[]={x,y,d.t,f.t};int c[]={c0,c1,d.cells+d.meta,f.cells+f.meta};
   for(int k=0;k<4;k++){cost[k]+=c[k];if(!std::isfinite(out[k])||out[k]<0)continue;double e=std::abs(out[k]-ref);mx[k]=std::max(mx[k],e);bad[k]+=e>.001;}
   refus[0]+=!std::isfinite(y);refus[1]+=d.refuse;refus[2]+=f.refuse;
  }
  printf("held n%d mode%d cost",n,mode);for(auto a:cost)printf(" %lld",a);printf(" bad");for(auto a:bad)printf(" %d",a);printf(" max");for(auto a:mx)printf(" %.8g",a);printf(" refusals %d %d %d\n",refus[0],refus[1],refus[2]);
 }
}
