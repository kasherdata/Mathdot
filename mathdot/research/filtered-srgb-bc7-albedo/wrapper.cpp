// Independent wrapper; pinned external MIT bc7enc_rdo is fetched, not vendored.
#include <cstdint>
#include <cstring>
#include <algorithm>
#include <cmath>
#include "bc7enc.h"
#include "bc7decomp.h"
static double derivative(double x){return x<=.04045?1./12.92:2.4/1.055*pow((x+.055)/1.055,1.4);}
static void params(bc7enc_compress_block_params &p,int mode,const uint8_t* pix){
 bc7enc_compress_block_params_init(&p);p.m_uber_level=4;p.m_mode17_partition_estimation_filterbank=false;
 if(mode==1||mode==2||mode==3||mode>=6)bc7enc_compress_block_params_init_linear_weights(&p);
 if(mode==2||mode==4||mode==7)p.m_mode_mask=1u<<1;
 if(mode==3||mode==5||mode==8)p.m_mode_mask=1u<<6;
 if(mode>=6){double w[3]={};for(int i=0;i<16;i++)for(int c=0;c<3;c++){double d=derivative(pix[4*i+c]/255.0);w[c]+=d*d;}
  double mx=std::max(w[0],std::max(w[1],w[2]));for(int c=0;c<3;c++)p.m_weights[c]=std::max(1u,(unsigned)std::lround(w[c]/mx*64.0));
 }
}
extern "C" int encode(const uint8_t* src,int n,uint8_t* bits,int mode){
 static bool init=false;if(!init){bc7enc_compress_block_init();init=true;}
 int w=(n+3)/4;for(int by=0;by<w;by++)for(int bx=0;bx<w;bx++){uint8_t pix[64];for(int k=0;k<16;k++){int x=std::min(n-1,bx*4+k%4),y=std::min(n-1,by*4+k/4);std::memcpy(pix+4*k,src+4*(y*n+x),4);if(pix[4*k+3]!=255)return -1;}
 bc7enc_compress_block_params p;params(p,mode,pix);bc7enc_compress_block(bits+16*(by*w+bx),pix,&p);}
 return w*w*16;
}
extern "C" int decode(const uint8_t* bits,int n,uint8_t* out){
 int w=(n+3)/4;for(int by=0;by<w;by++)for(int bx=0;bx<w;bx++){bc7decomp::color_rgba p[16];if(!bc7decomp::unpack_bc7(bits+16*(by*w+bx),p))return -1;
 for(int k=0;k<16;k++){int x=bx*4+k%4,y=by*4+k/4;if(x<n&&y<n)memcpy(out+4*(y*n+x),p[k].m_comps,4);}}
 return 0;
}
