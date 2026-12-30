#version 450
layout(local_size_x=8,local_size_y=8,local_size_z=1) in;
layout(rgba16f,set=0,binding=0) uniform readonly restrict image3D src;
layout(rgba16f,set=0,binding=1) uniform writeonly restrict image3D dst;
layout(push_constant) uniform Params {int axis;} p;
const float weight[7]=float[](0.071303,0.131514,0.189879,0.214607,0.189879,0.131514,0.071303);
#if defined(BASELINE)
#elif defined(FUSED)
shared vec4 tile[196];
shared vec4 mid[112];
#else
shared vec4 tile[112];
#endif
void main(){
 ivec3 dims=imageSize(src);
 ivec3 base=ivec3(gl_WorkGroupID.xy*8u,gl_WorkGroupID.z);
 ivec3 dest=ivec3(gl_GlobalInvocationID);
 int lane=int(gl_LocalInvocationIndex);
 ivec2 local=ivec2(gl_LocalInvocationID.xy);
 #if defined(BASELINE)
 if(any(greaterThanEqual(dest,dims)))return;
 ivec3 axis=p.axis==0?ivec3(1,0,0):ivec3(0,1,0);
 vec4 accum=vec4(0);
 for(int i=0;i<7;i++)accum+=imageLoad(src,clamp(dest+axis*(i-3),ivec3(0),dims-1))*weight[i];
 #elif defined(FUSED)
 for(int t=lane;t<196;t+=64){
  ivec3 q=base+ivec3(t%14-3,t/14-3,0);
  tile[t]=imageLoad(src,clamp(q,ivec3(0),dims-1));
 }
 barrier();
 for(int t=lane;t<112;t+=64){
  int ix=t%8,iy=t/8;
  vec4 s=vec4(0);
  for(int i=0;i<7;i++)s+=tile[iy*14+ix+i]*weight[i];
  // The baseline writes R16G16B16A16_SFLOAT between passes.
  mid[t]=vec4(unpackHalf2x16(packHalf2x16(s.xy)),unpackHalf2x16(packHalf2x16(s.zw)));
 }
 barrier();
 if(any(greaterThanEqual(dest,dims)))return;
 vec4 accum=vec4(0);
 for(int i=0;i<7;i++)accum+=mid[(local.y+i)*8+local.x]*weight[i];
 #else
 int w=p.axis==0?14:8;
 ivec2 shift=p.axis==0?ivec2(3,0):ivec2(0,3);
 for(int t=lane;t<112;t+=64){
  ivec3 q=base+ivec3(ivec2(t%w,t/w)-shift,0);
  tile[t]=imageLoad(src,clamp(q,ivec3(0),dims-1));
 }
 barrier();
 if(any(greaterThanEqual(dest,dims)))return;
 vec4 accum=vec4(0);
 for(int i=0;i<7;i++)accum+=tile[(local.y+(p.axis==1?i:0))*w+local.x+(p.axis==0?i:0)]*weight[i];
 #endif
 imageStore(dst,dest,accum);
}
