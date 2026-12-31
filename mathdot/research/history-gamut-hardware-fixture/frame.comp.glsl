#version 450
@COMMON@
layout(local_size_x=8,local_size_y=8) in;
layout(rgba16f,set=0,binding=0) uniform readonly image2D current_buffer;
layout(set=0,binding=1) uniform sampler2D history_texture;
layout(rg16f,set=0,binding=2) uniform readonly image2D current_velocity;
layout(rg16f,set=0,binding=3) uniform readonly image2D previous_velocity;
layout(rgba16f,set=0,binding=4) uniform writeonly image2D out_buffer;
layout(push_constant,std430) uniform Params { ivec2 size;float variance_base;float velocity_norm; } p;
shared vec3 tile[100];
vec3 history9(vec2 uv){
 // Independent 9-bilinear implementation of separable Catmull-Rom 4x4 grid.
 vec2 pos=uv*vec2(p.size)-.5;vec2 cell=floor(pos),f=pos-cell;
 vec2 w0=f*(-.5+f*(1.0-.5*f));
 vec2 w1=1.0+f*f*(-2.5+1.5*f);
 vec2 w2=f*(.5+f*(2.0-1.5*f));
 vec2 w3=f*f*(-.5+.5*f);
 vec2 w12=w1+w2,off=w2/w12;
 vec2 c0=cell-.5,c1=cell+.5+off,c2=cell+2.5;
 vec2 x[3]=vec2[3](vec2(c0.x,w0.x),vec2(c1.x,w12.x),vec2(c2.x,w3.x));
 vec2 y[3]=vec2[3](vec2(c0.y,w0.y),vec2(c1.y,w12.y),vec2(c2.y,w3.y));
 vec3 z=vec3(0);
 for(int j=0;j<3;j++)for(int i=0;i<3;i++)z+=textureLod(history_texture,vec2(x[i].x,y[j].x)/vec2(p.size),0).rgb*(x[i].y*y[j].y);
 return max(z,vec3(0));
}
void main(){
 ivec2 base=ivec2(gl_WorkGroupID.xy)*8-1;
 for(uint i=gl_LocalInvocationIndex;i<100u;i+=64u){
  ivec2 px=clamp(base+ivec2(int(i%10u),int(i/10u)),ivec2(0),p.size-1);
  tile[i]=imageLoad(current_buffer,px).rgb;
 }
 barrier();
 ivec2 px=ivec2(gl_GlobalInvocationID.xy);if(any(greaterThanEqual(px,p.size)))return;
 ivec2 l=ivec2(gl_LocalInvocationID.xy);vec3 C[9];
 for(int y=0;y<3;y++)for(int x=0;x<3;x++)C[y*3+x]=tile[(l.y+y)*10+l.x+x];
 // Source-shaped current/previous velocity using actual texture representation; no nearest-depth selection.
 vec2 v=imageLoad(current_velocity,px).xy;vec2 old=vec2(px)+.5+v;
 if(any(lessThan(old,vec2(0)))||any(greaterThanEqual(old,vec2(p.size)))){
  imageStore(out_buffer,px,vec4(C[4],1));return;
 }
 vec2 pv=imageLoad(previous_velocity,clamp(ivec2(floor(old)),ivec2(0),p.size-1)).xy;
 float gamma=p.variance_base*(1-smoothstep(0.0,.02,length(v)/p.velocity_norm));
 float alpha=clamp(.0625+max(0.0,length(pv-v)-2.5)*.01,0,1);
 vec3 H=history9(old/vec2(p.size));vec3 G=clip_history(C,H,gamma);
 float actual_blend=0;
 vec3 outc=finite3(G)?resolve_hdr(G,C[4],alpha,actual_blend):vec3(uintBitsToFloat(0x7fc00000u));
 imageStore(out_buffer,px,vec4(outc,finite3(outc)?1.0:0.0));
}
