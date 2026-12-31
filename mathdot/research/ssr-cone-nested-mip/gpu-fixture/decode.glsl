#version 450
layout(local_size_x=64) in;
struct Input { vec4 a,b; };
layout(set=0,binding=0,std430) readonly buffer Inputs { Input rows[]; };
layout(set=0,binding=1,std430) writeonly buffer Out { vec4 outvalues[]; };
layout(set=0,binding=2) uniform sampler2D lod_bytes;
struct Consumer { vec4 full_meta,half_meta,stale_meta; };
layout(set=0,binding=3,std430) readonly buffer ConsumerTickets { Consumer consumer[]; };
layout(push_constant,std430) uniform PC { uint count; } pc;
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 Input x=rows[i];Consumer c=consumer[i];float scale=x.a.w;
 bool same_full=c.full_meta.x==scale&&c.full_meta.y==x.b.z&&c.full_meta.z==x.a.y&&c.full_meta.w==x.b.x;
 bool same_half=c.half_meta.x==scale&&c.half_meta.y==x.b.z&&c.half_meta.z==x.a.y&&c.half_meta.w==x.b.x;
 // Half-size SSR resolve fetches the texel directly.
 float half_code=texelFetch(lod_bytes,ivec2(int(i),2),0).r;
 // Full Forward+ surface uses nearest textureLod at the screen pixel center.
 vec2 uv=(vec2(float(i),2.0)+.5)/vec2(float(pc.count),3.0);
 float full_code=textureLod(lod_bytes,uv,0.0).r;
 float fixed_level=texelFetch(lod_bytes,ivec2(int(i),1),0).r*14.0;
 float legacy=texelFetch(lod_bytes,ivec2(int(i),0),0).r*14.0;
 float full=same_full?full_code*c.full_meta.x:-1.0,half_level=same_half?half_code*c.half_meta.x:-1.0;
 // Fixture metadata revision ticket, stale result intentionally not accepted.
 // This merely models the contract; does not implement actual renderer coordination.
 bool revisions_match=c.stale_meta.x==scale&&c.stale_meta.y==x.b.z&&c.stale_meta.z==x.a.y&&c.stale_meta.w==x.b.x;
 float stale_scale=c.stale_meta.x;
 outvalues[2*i]=vec4(full,half_level,fixed_level,legacy);
 outvalues[2*i+1]=vec4(half_code*stale_scale,half_code*14.0,revisions_match?1.0:0.0,
                          float(same_full&&same_half&&floatBitsToUint(full_code)==floatBitsToUint(half_code)));
}
