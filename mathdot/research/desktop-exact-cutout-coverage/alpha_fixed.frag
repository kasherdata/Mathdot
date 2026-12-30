#version 450
// Exact discrete 8-bit weight alpha scissor at 0.5 for 128² binary source, not continuous sampler parity.
layout(set=0,binding=0,std430) readonly buffer Bits {uint words[];} b;
layout(set=0,binding=1,std430) readonly buffer Offsets {uint word_base[];} offsets;
layout(push_constant) uniform Params {float lod;} pc;
layout(location=0) in vec2 uv;
layout(location=0) out vec4 frag;
uint count_at(int l,ivec2 p){
 int n=128>>l;p=ivec2(uint(p.x)&uint(n-1),uint(p.y)&uint(n-1));
 uint nb=uint(2*l+1),pos=uint(p.y*n+p.x)*nb;
 uint sh=pos&31u,idx=offsets.word_base[l]+(pos>>5u);
 uint q=b.words[idx]>>sh;
 if(sh+nb>32u)q|=b.words[idx+1u]<<(32u-sh);
 return q&((1u<<nb)-1u);
}
uint bilinear_numerator(int l,vec2 v){
 precise vec2 p=v*float(128>>l)-vec2(.5);ivec2 i=ivec2(floor(p));
 uvec2 f=uvec2(floor(fract(p)*256.0+.5));uint x=f.x,y=f.y;
 uint a=count_at(l,i)*(256u-x)*(256u-y)+count_at(l,i+ivec2(1,0))*x*(256u-y)+count_at(l,i+ivec2(0,1))*(256u-x)*y+count_at(l,i+ivec2(1,1))*x*y;
 return a<<uint(14-2*l);
}
uvec2 wide_add(uvec2 a,uvec2 b0){uint lo=a.x+b0.x;return uvec2(lo,a.y+b0.y+uint(lo<a.x));}
uvec2 wide_mul(uint a,uint b0){uint hi,lo;umulExtended(a,b0,hi,lo);return uvec2(lo,hi);}
uvec2 tri_count(vec2 v,float lod){
 float z=clamp(lod,0.0,7.0);int l=int(floor(z));uint w=uint(floor(fract(z)*256.0+.5));
 return wide_add(wide_mul(bilinear_numerator(l,v),256u-w),wide_mul(bilinear_numerator(min(7,l+1),v),w));
}
void main(){uvec2 x=tri_count(uv,pc.lod);float value=float(x.y)/64.0+float(x.x)*exp2(-38.0);frag=vec4(value,float(x.y>=32u),0,1);}
