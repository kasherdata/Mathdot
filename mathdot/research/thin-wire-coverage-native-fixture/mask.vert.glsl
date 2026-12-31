#version 450
layout(push_constant,std430) uniform Params {
 vec4 geom; // center x/y, square width, rotation radians
 vec4 cfg; // explicit lod, UV repeats, constant alpha(-1 texture), depth 0..1
 vec4 tint;
 uvec4 flags; // mode, sample count, layer seed, source-alpha channel
 vec4 view; // width,height,cutoff,unused
} pc;
layout(location=0) out vec2 uv;
const vec2 corners[6]=vec2[6](vec2(-.5,-.5),vec2(.5,-.5),vec2(-.5,.5),vec2(-.5,.5),vec2(.5,-.5),vec2(.5,.5));
void main(){
 vec2 p=corners[gl_VertexIndex];uv=(p+.5)*pc.cfg.y;
 float c=cos(pc.geom.w),s=sin(pc.geom.w);vec2 q=pc.geom.xy+mat2(c,s,-s,c)*p*pc.geom.z;
 gl_Position=vec4(q/pc.view.xy*2.0-1.0,pc.cfg.w,1.0);
}