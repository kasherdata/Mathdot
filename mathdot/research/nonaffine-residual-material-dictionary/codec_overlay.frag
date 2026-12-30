#version 450
layout(set=0,binding=0) uniform sampler2D base_color;
layout(set=0,binding=1) uniform sampler2D base_normal;
layout(set=0,binding=2) uniform sampler2D base_orm;
layout(set=0,binding=3,std430) readonly buffer Blob {uint w[];} buf;
layout(set=0,binding=4,std430) readonly buffer Groups {
  // v0 packed channel mask bits0..8, kind bit9 (0 VQ,1 spatial), blocksize bit10
  // (0=2,1=4), Kbits 11..13, amplitude bits 14..16, group channels bits17..20
  // v1 codebook base word, v2 amplitude half-table base word, v3 unused
  uvec4 g[];
} groups;
layout(set=0,binding=5,std430) readonly buffer LevelGroups {
  // x packed stream base word, y,z,w reserved (16 B per level/group).
  uvec4 l[];
} level_groups;
layout(set=0,binding=6) uniform sampler2D patch4_color;
layout(set=0,binding=7) uniform sampler2D patch4_normal;
layout(set=0,binding=8) uniform sampler2D patch4_orm;
layout(set=0,binding=9) uniform sampler2D patch8_color;
layout(set=0,binding=10) uniform sampler2D patch8_normal;
layout(set=0,binding=11) uniform sampler2D patch8_orm;
layout(push_constant,std430) uniform Params {
 uint dim;uint level;uint native_shift;uint encoded;
 uint group_count;uint group_base;uint level_group_base;uint opaque_base;
 uint constant_mask;uint alpha_mode;uint alpha_stream;uint alpha_bits;
 uvec3 constant_u8;
 uint patch_enabled;uint patch_mask;uint patch_prefix;uint patch_records;uint patch_raw_base;
} pc;
layout(location=0) in vec2 uv;
layout(location=0) out vec4 rgba;
layout(location=1) out vec4 nrm;
layout(location=2) out vec4 other;
struct Material {float x[9];};
uint byte_at(uint base,uint i){return (buf.w[base+i/4u]>>(8u*(i%4u)))&255u;}
uint bits_at(uint base,uint offset,uint bits){
 if(bits==0u)return 0u;
 uint i=base+offset/32u,s=offset%32u;uint v=buf.w[i]>>s;
 if(s+bits>32u)v|=buf.w[i+1u]<<(32u-s);
 return v&((1u<<bits)-1u);
}
float signed_byte(uint base,uint i){int q=int(byte_at(base,i));if(q>=128)q-=256;return float(q)*(1.0/127.0);}
float amplitude(uint base,int q){
 uint i=uint(abs(q));vec2 z=unpackHalf2x16(buf.w[base+i/2u]);
 return (q<0?-1.0:(q>0?1.0:0.0))*z[i%2u];
}
Material sample_base(vec2 q){
 uint L=pc.encoded!=0u?uint(max(0,int(pc.level)+1-int(pc.native_shift))):pc.level-pc.native_shift;
 vec4 c=textureLod(base_color,q,float(L)),n=textureLod(base_normal,q,float(L)),o=vec4(0);
 if(pc.opaque_base==0u)o=textureLod(base_orm,q,float(L));
 Material m;m.x[0]=c.r;m.x[1]=c.g;m.x[2]=c.b;m.x[3]=n.r;m.x[4]=n.g;
 if(pc.opaque_base!=0u){m.x[5]=n.b;m.x[6]=n.a;m.x[7]=c.a;m.x[8]=1.0;}
 else{m.x[5]=o.g;m.x[6]=o.b;m.x[7]=o.r;m.x[8]=c.a;}
 return m;
}
void residual(inout Material m,uvec2 q){
 for(uint j=0u;j<pc.group_count;++j){
  uvec4 g=groups.g[pc.group_base+j];uint z=g.x,mask=z&511u,kind=(z>>9u)&1u,s=2u<<((z>>10u)&1u),kbits=(z>>11u)&7u,abits=(z>>14u)&7u,D=(z>>17u)&15u;
  uint block=(q.y/s)*(pc.dim/s)+q.x/s,pix=(q.y%s)*s+q.x%s;
  uint bits=kbits+abits*(kind==0u?1u:D),o=block*bits,stream=level_groups.l[pc.level_group_base+j].x;
  uint code=bits_at(stream,o,kbits),K=(1u<<(abits-1u))-1u;float shared_amp=0.0;
  if(kind==0u)shared_amp=amplitude(g.z,int(bits_at(stream,o+kbits,abits))-int(K));
  uint cidx=0u;
  for(uint c=0u;c<9u;++c)if((mask&(1u<<c))!=0u){
   float a=kind==0u?shared_amp:amplitude(g.z,int(bits_at(stream,o+kbits+cidx*abits,abits))-int(K));
   uint i=kind==0u?(code*s*s+pix)*D+cidx:code*s*s+pix;
   m.x[c]+=a*signed_byte(g.y,i);++cidx;
  }
 }
}
bool patch_at(uvec2 q,out Material m){
 if(pc.patch_enabled==0u)return false;
 uint s=min(16u,pc.dim),tile=(q.y/s)*(pc.dim/s)+q.x/s,i=tile/32u,b=tile%32u,mask=buf.w[pc.patch_mask+i],bit=1u<<b;
 if((mask&bit)==0u)return false;
 uint rank=byte_at(pc.patch_prefix,i)+uint(bitCount(mask&(bit-1u))),d=buf.w[pc.patch_records+rank],mode=d>>28u,off=d&0xfffffffu;
 uvec2 local=q%s;
 if(mode==3u){
  uint active_channels=(~pc.constant_mask)&511u,D=uint(bitCount(active_channels)),pix=local.y*s+local.x,j=0u;
  for(uint c=0u;c<9u;++c){if((active_channels&(1u<<c))!=0u){m.x[c]=float(byte_at(pc.patch_raw_base+off,pix*D+j))*(1.0/255.0);++j;}else m.x[c]=float((pc.constant_u8[c/4u]>>(8u*(c%4u)))&255u)*(1.0/255.0);}
 }else{
  uint side=max(s,mode==1u?8u:4u);ivec2 x=ivec2(off*side+local.x,local.y);vec4 c,n,o=vec4(0);
  if(mode==1u){c=texelFetch(patch8_color,x,0);n=texelFetch(patch8_normal,x,0);if(pc.opaque_base==0u)o=texelFetch(patch8_orm,x,0);}
  else{c=texelFetch(patch4_color,x,0);n=texelFetch(patch4_normal,x,0);if(pc.opaque_base==0u)o=texelFetch(patch4_orm,x,0);}
  m.x[0]=c.r;m.x[1]=c.g;m.x[2]=c.b;m.x[3]=n.r;m.x[4]=n.g;
  if(pc.opaque_base!=0u){m.x[5]=n.b;m.x[6]=n.a;m.x[7]=c.a;m.x[8]=1.0;}
  else{m.x[5]=o.g;m.x[6]=o.b;m.x[7]=o.r;m.x[8]=c.a;}
 }
 return true;
}
Material point(ivec2 i){
 int n=int(pc.dim);uvec2 q=uvec2((i%n+n)%n);vec2 p=(vec2(q)+0.5)/float(pc.dim);
 Material m;bool patched=patch_at(q,m);if(!patched){m=sample_base(p);if(pc.encoded!=0u){
  residual(m,q);
  for(uint c=0u;c<9u;++c){if((pc.constant_mask&(1u<<c))!=0u)m.x[c]=float((pc.constant_u8[c/4u]>>(8u*(c%4u)))&255u)*(1.0/255.0);m.x[c]=clamp(m.x[c],0.0,1.0);}
 }
 }
 if(pc.alpha_mode!=0u){
  uint count=bits_at(pc.alpha_stream,(q.y*pc.dim+q.x)*pc.alpha_bits,pc.alpha_bits);
  m.x[8]=float(count)/float(1u<<(2u*pc.level));
 }
 return m;
}
Material blend(Material a,Material b,float f){
 Material m;for(uint c=0u;c<9u;++c)m.x[c]=mix(a.x[c],b.x[c],f);return m;
}
void main(){
 vec2 p=uv*float(pc.dim)-.5;ivec2 i=ivec2(floor(p));vec2 f=fract(p);Material m;
#ifdef POINT_ONLY
 m=point(i);
#else
 m=blend(blend(point(i),point(i+ivec2(1,0)),f.x),blend(point(i+ivec2(0,1)),point(i+ivec2(1,1)),f.x),f.y);
#endif
 rgba=vec4(m.x[0],m.x[1],m.x[2],m.x[8]);nrm=vec4(m.x[3],m.x[4],m.x[5],m.x[6]);other=vec4(m.x[7],0,0,0);
}
