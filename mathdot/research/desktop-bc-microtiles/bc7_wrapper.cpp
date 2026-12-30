// Independent small wrapper around pinned MIT bc7enc_rdo encoder and decoder.
// No third-party source is vendored here; fetch script verifies original Git blob IDs.
#include <cstdint>
#include <cstring>
#include <algorithm>
#include "bc7enc.h"
#include "bc7decomp.h"
extern "C" int encode_bc7_rgba(const uint8_t *src,int n,uint8_t *blocks,uint8_t *decoded,int perceptual,int uber){
 if(n<1||n>4096||!src||!blocks||!decoded)return -1;
 static bool init=false;if(!init){bc7enc_compress_block_init();init=true;}
 bc7enc_compress_block_params p;bc7enc_compress_block_params_init(&p);
 if(!perceptual)bc7enc_compress_block_params_init_linear_weights(&p);
 p.m_uber_level=std::min(uber,4);p.m_mode17_partition_estimation_filterbank=false;
 int nb=(n+3)/4;
 for(int by=0;by<nb;by++)for(int bx=0;bx<nb;bx++){
  uint8_t pix[64];for(int i=0;i<16;i++){int x=std::min(n-1,bx*4+(i&3)),y=std::min(n-1,by*4+(i>>2));std::memcpy(pix+4*i,src+4*(y*n+x),4);}
  uint8_t *out=blocks+16*(by*nb+bx);bc7enc_compress_block(out,pix,&p);
  bc7decomp::color_rgba z[16];if(!bc7decomp::unpack_bc7(out,z))return -2;
  for(int i=0;i<16;i++){int x=bx*4+(i&3),y=by*4+(i>>2);if(x<n&&y<n)std::memcpy(decoded+4*(y*n+x),z[i].m_comps,4);}
 }
 return nb*nb*16;
}
