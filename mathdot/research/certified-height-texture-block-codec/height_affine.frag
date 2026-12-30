#version 450
// Research-only finite periodic height lookup, R8 code texture with shared per-block affine metadata.
layout(set=0,binding=0) uniform sampler2D code_tex;
layout(set=0,binding=1,std430) readonly buffer Meta {uint words[];} m;
layout(set=0,binding=2,std430) readonly buffer Level {uint meta_base[8];} lv;
layout(push_constant) uniform Params {float lod;int block_size;} pc;
layout(location=0) in vec2 uv;
layout(location=0) out vec4 frag;
ivec2 wrap(ivec2 p,int n){return ivec2(uint(p.x)&uint(n-1),uint(p.y)&uint(n-1));}
uint md(int l,ivec2 p,int n,int B){ivec2 g=p/B;return m.words[lv.meta_base[l]+uint(g.y*(n/B)+g.x)];}
float decode(uint hdr,float c){float base=float(hdr&65535u),step=float((hdr>>16u)&511u);return clamp(base+c*step,0.0,65535.0);}
float point_at(int l,ivec2 p,int n,int B){p=wrap(p,n);uint h=md(l,p,n,B);float c=round(texelFetch(code_tex,p,l).r*255.0);return decode(h,c);}
float height_at(int l,vec2 v){
 int n=128>>l;int B=min(pc.block_size,n);vec2 q=v*float(n)-vec2(.5);ivec2 i=ivec2(floor(q));vec2 f=fract(q);
 ivec2 a=wrap(i,n),b=wrap(i+ivec2(1,1),n);uint h=md(l,a,n,B);
 if(all(equal(a/B,b/B))&&((h>>25u)&1u)==0u){
  // Valid only if all four corners share same affine block and no decoded point clamps.
  return decode(h,textureLod(code_tex,v,float(l)).r*255.0)/65535.0;
 }
 float u=mix(point_at(l,i,n,B),point_at(l,i+ivec2(1,0),n,B),f.x);
 float w=mix(point_at(l,i+ivec2(0,1),n,B),point_at(l,i+ivec2(1,1),n,B),f.x);
 return mix(u,w,f.y)/65535.0;
}
void main(){float z=clamp(pc.lod,0.0,7.0);int l=int(floor(z));float h=mix(height_at(l,uv),height_at(min(7,l+1),uv),fract(z));frag=vec4(h,h,h,1);}
