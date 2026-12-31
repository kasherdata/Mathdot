#version 450
// COMMON inserted before body by runner.
@COMMON@
layout(local_size_x=64) in;
layout(std430,set=0,binding=0) readonly buffer Inputs { vec4 x[]; } src;
layout(std430,set=0,binding=1) writeonly buffer Outputs { vec4 x[]; } dst;
layout(push_constant,std430) uniform Params { uint count;uint unused0;uint unused1;uint unused2; } p;
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=p.count)return;
 uint k=i*12u;vec3 C[9];for(int j=0;j<9;j++)C[j]=src.x[k+uint(j)].xyz;
 vec3 H=src.x[k+9u].xyz;vec4 params=src.x[k+10u];vec3 v=clip_history(C,H,params.x);
 float blend=0.0;vec3 outc=finite3(v)?resolve_hdr(v,C[4],params.y,blend):v;
 uint o=i*3u;dst.x[o]=vec4(v,finite3(v)?1.0:0.0);dst.x[o+1u]=vec4(outc,finite3(outc)?1.0:0.0);dst.x[o+2u]=vec4(blend,length(v-H),params.z,params.w);
}
