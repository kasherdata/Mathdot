#include <cstdint>
#include <cmath>
#include <algorithm>
#include <limits>
extern "C" int encode_bc4_opt(const double* source,int n,uint8_t* bytes,double* decoded,int objective){
 int w=(n+3)/4;
 for(int by=0;by<w;by++)for(int bx=0;bx<w;bx++){
  double v[16];int mn=255,mx=0;bool candidates[256]={false};
  for(int k=0;k<16;k++){
   int x=std::min(n-1,bx*4+k%4),y=std::min(n-1,by*4+k/4);
   v[k]=source[y*n+x];int a=std::clamp((int)std::lround(v[k]/257.0),0,255);
   mn=std::min(mn,a);mx=std::max(mx,a);
   for(int z=-1;z<=1;z++)candidates[std::clamp(a+z,0,255)]=true;
  }
  for(int z=-5;z<=5;z++){candidates[std::clamp(mn+z,0,255)]=true;candidates[std::clamp(mx+z,0,255)]=true;}
  if(mx-mn<=24)for(int a=std::max(0,mn-3);a<=std::min(255,mx+3);a++)candidates[a]=true;
  candidates[0]=candidates[255]=true;
  int ep[256],ne=0;for(int a=0;a<256;a++)if(candidates[a])ep[ne++]=a;
  double best=std::numeric_limits<double>::infinity(),tie=best,chosen[8]={};int ea=0,eb=0;uint64_t ei=0;
  for(int ia=0;ia<ne;ia++)for(int ib=0;ib<ne;ib++){
   int a=ep[ia],b=ep[ib];double pal[8];pal[0]=a*257.;pal[1]=b*257.;
   if(a>b){for(int k=1;k<=6;k++)pal[k+1]=((7-k)*a+k*b)*257./7.;}else{for(int k=1;k<=4;k++)pal[k+1]=((5-k)*a+k*b)*257./5.;pal[6]=0.;pal[7]=65535.;}
   double sq=0.,ma=0.;uint64_t id=0;
   for(int k=0;k<16;k++){double err=std::numeric_limits<double>::infinity();int code=0;
    for(int j=0;j<8;j++){double d=std::abs(pal[j]-v[k]);if(d<err){err=d;code=j;}}
    sq+=err*err;ma=std::max(ma,err);id|=uint64_t(code)<<(3*k);
   }
   double op=objective?ma:sq,t=objective?sq:ma;
   if(op<best||(op==best&&t<tie)){best=op;tie=t;ea=a;eb=b;ei=id;std::copy(pal,pal+8,chosen);}
  }
  uint8_t *out=bytes+(by*w+bx)*8;out[0]=ea;out[1]=eb;for(int k=0;k<6;k++)out[2+k]=uint8_t(ei>>(8*k));
  for(int k=0;k<16;k++){int x=bx*4+k%4,y=by*4+k/4;if(x<n&&y<n)decoded[y*n+x]=chosen[(ei>>(3*k))&7];}
 }
 return w*w*8;
}
