#version 450
// Actual serialized integer point decoder, explicit bilinear/trilinear; not hardware-filtered.
layout(set=0,binding=0,std430) readonly buffer Anchors {uint w[];} anchors;
layout(set=0,binding=1,std430) readonly buffer Headers {uint w[];} headers;
layout(set=0,binding=2,std430) readonly buffer Payload {uint w[];} payload;
layout(set=0,binding=3,std430) readonly buffer Level {uvec4 base[8];} lv;
layout(push_constant) uniform Params {float lod;int block_size;int use_anchor;} pc;
layout(location=0) in vec2 uv;
layout(location=0) out vec4 frag;
uint a16(int l,int g,ivec2 p){p=ivec2(uint(p.x)&uint(g-1),uint(p.y)&uint(g-1));uint i=uint(p.y*g+p.x);return (anchors.w[lv.base[l].x+(i>>1u)]>>((i&1u)*16u))&65535u;}
uint predictor(int l,int B,int g,ivec2 tile,ivec2 u){
 uint x=uint(u.x),y=uint(u.y),b=uint(B);
 uint q=a16(l,g,tile)*(b-x)*(b-y)+a16(l,g,tile+ivec2(1,0))*x*(b-y)+a16(l,g,tile+ivec2(0,1))*(b-x)*y+a16(l,g,tile+ivec2(1,1))*x*y;
 return (q+b*b/2u)>>uint(2*findMSB(b));
}
float point_at(int l,ivec2 p){
 int n=128>>l;int B=min(pc.block_size,n);int g=n/B;p=ivec2(uint(p.x)&uint(n-1),uint(p.y)&uint(n-1));ivec2 t=p/B,u=p-t*B;
 uint j=lv.base[l].y+uint(2*(t.y*g+t.x)),h=headers.w[j],v=headers.w[j+1u],mi=(h>>24u)&7u;
 uint off=lv.base[l].z+((h&0xffffffu)>>2u),pix=uint(u.y*B+u.x);
 if(mi==4u)return float((payload.w[off+(pix>>1u)]>>((pix&1u)*16u))&65535u)/65535.0;
 uint pred=pc.use_anchor!=0?predictor(l,B,g,t,u):(v&65535u);
 if(mi==0u)return float(pred)/65535.0;
 uint bits=mi==1u?2u:mi==2u?4u:8u,pos=pix*bits,code=(payload.w[off+(pos>>5u)]>>(pos&31u))&((1u<<bits)-1u);
 int res=int(code)-(pc.use_anchor!=0?int((1u<<(bits-1u))-1u):0);
 return float(clamp(int(pred)+res*int(v>>16u),0,65535))/65535.0;
}
float bilinear_at(int l,vec2 v){vec2 q=v*float(128>>l)-vec2(.5);ivec2 i=ivec2(floor(q));vec2 f=fract(q);return mix(mix(point_at(l,i),point_at(l,i+ivec2(1,0)),f.x),mix(point_at(l,i+ivec2(0,1)),point_at(l,i+ivec2(1,1)),f.x),f.y);}
void main(){float z=clamp(pc.lod,0.0,7.0);int l=int(floor(z));float h=mix(bilinear_at(l,uv),bilinear_at(min(7,l+1),uv),fract(z));frag=vec4(h,h,h,1);}
