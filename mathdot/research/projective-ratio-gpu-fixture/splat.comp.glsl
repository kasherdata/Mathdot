#version 450
// Isolated deterministic normalized RGB fixture; not a production renderer.
layout(local_size_x=8,local_size_y=8) in;
layout(set=0,binding=0,rgba16f) uniform readonly image2DArray colors;
layout(set=0,binding=1,rg16f) uniform readonly image2DArray flow;
layout(set=0,binding=2,r16f) uniform readonly image2DArray ratios;
layout(set=0,binding=3,r32f) uniform readonly image2DArray depth;
layout(set=0,binding=4,r32ui) uniform readonly uimage2DArray provenance; // bit31 certified; low12 ID
layout(set=0,binding=5,r32ui) uniform uimage2D winner;
layout(set=0,binding=6,std430) buffer Sum {uint words[];} sums;
layout(set=0,binding=7,rgba16f) uniform writeonly image2D output_color;
layout(set=0,binding=8,r32ui) uniform writeonly uimage2D output_id;
layout(push_constant) uniform PC {uint width,height,phase,use_ratio;float time;} pc;
const uint K=4096u;
void main(){
 ivec2 p=ivec2(gl_GlobalInvocationID.xy);
 if(p.x>=int(pc.width)||p.y>=int(pc.height))return;
 // This uint32 accumulator is safe in worst case only <=524287 pixels (two sources, each contributes at most K to one target).
 if(pc.width==0u||pc.height==0u||pc.width>524287u/pc.height)return;
 uint base=4u*(uint(p.y)*pc.width+uint(p.x));
 if(pc.phase==0u){imageStore(winner,p,uvec4(0xffffffffu));for(uint c=0u;c<4u;c++)sums.words[base+c]=0u;return;}
 if(pc.phase==3u){uint w=sums.words[base];vec4 color; uint id;
 if(w<K/4u){ivec3 src=ivec3(p,pc.time<.5?0:1);color=imageLoad(colors,src);id=imageLoad(provenance,src).r&4095u;}
 else {color=vec4(vec3(sums.words[base+1u],sums.words[base+2u],sums.words[base+3u])/float(w),1.0);id=imageLoad(winner,p).r&4095u;}
 imageStore(output_color,p,color);imageStore(output_id,p,uvec4(id));return;}
 if(gl_GlobalInvocationID.z>=2u)return;
 ivec3 src=ivec3(p,int(gl_GlobalInvocationID.z));
 float f=src.z==0?pc.time:1.0-pc.time;
 uint prov=imageLoad(provenance,src).r;
 float ratio=imageLoad(ratios,src).r,z=imageLoad(depth,src).r;
 vec2 d=imageLoad(flow,src).rg*vec2(pc.width,pc.height);
 if(isnan(ratio)||isinf(ratio)||ratio<=0.0||isnan(z)||isinf(z)||z<=0.0||any(isnan(d))||any(isinf(d)))return;
 bool good=(prov&0x80000000u)!=0u&&ratio>=exp2(-14.0)&&ratio<=65504.0&&length(d)*.000123<.125;
 float alpha=pc.use_ratio!=0u&&good?f*ratio/(1.0-f+f*ratio):f;
 float zt=z*(1.0-f+f*ratio);
 uint key=(uint(clamp(round(zt*32768.0),0.0,1048574.0))<<12)|(prov&4095u);
 vec2 q=vec2(p)+alpha*d;ivec2 cell=ivec2(floor(q));
 vec3 color=clamp(imageLoad(colors,src).rgb,0.0,1.0);
 for(int y=0;y<2;y++)for(int x=0;x<2;x++){ivec2 dest=cell+ivec2(x,y);if(any(lessThan(dest,ivec2(0)))||dest.x>=int(pc.width)||dest.y>=int(pc.height))continue;
 vec2 w= max(vec2(0),1.0-abs(q-vec2(dest)));uint weight=uint(floor(float(K)*w.x*w.y+.5));if(weight==0u)continue;
 if(pc.phase==1u){imageAtomicMin(winner,dest,key);continue;}
 if((imageLoad(winner,dest).r&4095u)!=(prov&4095u))continue;
 uint b=4u*(uint(dest.y)*pc.width+uint(dest.x));atomicAdd(sums.words[b],weight);
 for(uint c=0u;c<3u;c++)atomicAdd(sums.words[b+c+1u],uint(floor(float(weight)*color[c]+.5)));
 }
}
