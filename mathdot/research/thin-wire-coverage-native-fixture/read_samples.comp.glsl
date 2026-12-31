#version 450
layout(local_size_x=8,local_size_y=8) in;
layout(set=0,binding=0) uniform sampler2DMS color_ms;
layout(set=0,binding=1) uniform sampler2DMS depth_ms;
struct Record {vec4 color;vec4 meta;};
layout(set=0,binding=2,std430) buffer Records {Record values[];};
layout(push_constant,std430) uniform Params {uint width,height,samples,unused;} pc;
void main(){
 uvec2 p=gl_GlobalInvocationID.xy;
 if(p.x>=pc.width||p.y>=pc.height)return;
 for(uint s=0u;s<pc.samples;s++){
  uint i=(p.y*pc.width+p.x)*pc.samples+s;
  values[i].color=texelFetch(color_ms,ivec2(p),int(s));
  values[i].meta=vec4(texelFetch(depth_ms,ivec2(p),int(s)).r,float(s),float(pc.samples),1.0);
 }
}