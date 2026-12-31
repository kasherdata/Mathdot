#version 450
layout(local_size_x=64) in;
layout(set=0,binding=0,std430) readonly buffer Taps { vec4 taps[]; };
layout(set=0,binding=1,std430) readonly buffer Plans { uvec4 plans[]; };
layout(set=0,binding=2,std430) readonly buffer Queries { ivec4 queries[]; };
layout(set=0,binding=3) uniform sampler2D background_tex;
struct Result { vec4 d_hw; vec4 g_hw; vec4 d_manual; vec4 g_manual; };
layout(set=0,binding=4,std430) writeonly buffer Results { Result results[]; };
layout(push_constant,std430) uniform Params { uint count; uint size; uint pad0; uint pad1; } pc;
ivec2 wrap(ivec2 k){ivec2 n=ivec2(pc.size);return ((k%n)+n)%n;}
vec4 ideal_bilinear(vec2 p){
 ivec2 i=ivec2(floor(p));vec2 f=fract(p);
 vec4 a=texelFetch(background_tex,wrap(i),0),b=texelFetch(background_tex,wrap(i+ivec2(1,0)),0);
 vec4 c=texelFetch(background_tex,wrap(i+ivec2(0,1)),0),d=texelFetch(background_tex,wrap(i+ivec2(1,1)),0);
 return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);
}
void eval_plan(uint start,uint n,vec2 pos,out vec4 hardware,out vec4 manual){
 hardware=vec4(0);manual=vec4(0);
 for(uint i=0;i<n;i++){
  vec4 tap=taps[start+i];precise vec2 xy=pos+tap.xy;
  hardware+=tap.z*textureLod(background_tex,(xy+0.5)/float(pc.size),0.0);
  manual+=tap.z*ideal_bilinear(xy);
 }
}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 ivec4 q=queries[i];uvec4 p=plans[q.x];vec2 pos=vec2(q.yz);
 vec4 d,g,dm,gm;eval_plan(p.x,p.y,pos,d,dm);eval_plan(p.z,p.w,pos,g,gm);
 results[i].d_hw=d;results[i].g_hw=g;results[i].d_manual=dm;results[i].g_manual=gm;
}
