#version 450
// Research-only exact point count decoding; F32 interpolation diagnostic, not GPU-tested.
layout(set=0,binding=0,std430) readonly buffer Bits {uint words[];} b;
layout(set=0,binding=1,std430) readonly buffer Offsets {uint word_base[];} offsets;
layout(push_constant) uniform Params {float lod;float threshold;int mode;} pc;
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
float alpha_at(int l,ivec2 p){return float(count_at(l,p))*exp2(float(-2*l));}
float bilinear_alpha(int l,vec2 v){
 float n=float(128>>l);precise vec2 p=v*n-vec2(.5);ivec2 i=ivec2(floor(p));vec2 f=fract(p);
 float a=alpha_at(l,i),b0=alpha_at(l,i+ivec2(1,0)),c=alpha_at(l,i+ivec2(0,1)),d=alpha_at(l,i+ivec2(1,1));
 precise float u=a+(b0-a)*f.x;precise float w=c+(d-c)*f.x;precise float q=u+(w-u)*f.y;return q;
}
float tri_alpha(vec2 v,float lod){
 float z=clamp(lod,0.0,7.0);int l=int(floor(z));
 float u=bilinear_alpha(l,v),w=bilinear_alpha(min(7,l+1),v);
 precise float q=u+(w-u)*fract(z);return q;
}
void main(){
 float a=tri_alpha(uv,pc.lod);
 // Diagnostic only; uncertain classification cannot be declared exact.
 float uncertain=float(abs(a-pc.threshold)<=0.000002);
 frag=vec4(a,float(a>=pc.threshold),uncertain,1);
}
