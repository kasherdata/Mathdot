#version 450
layout(set=0,binding=0) uniform sampler2D mask_tex;
layout(push_constant,std430) uniform Params {
 vec4 geom; vec4 cfg; vec4 tint; uvec4 flags; vec4 view;
} pc;
layout(location=0) in vec2 uv;
layout(location=0) out vec4 color;
uint hash32(uint h){h=(h^(h>>16u))*0x7feb352du;h=(h^(h>>15u))*0x846ca68bu;return h^(h>>16u);}
float bayer(ivec2 p){
 uvec2 q=uvec2(p)&uvec2(7u);uint x=q.x,y=q.y;
 uint a=((x^y)&1u)*2u+(y&1u);x>>=1u;y>>=1u;
 uint b=((x^y)&1u)*2u+(y&1u);x>>=1u;y>>=1u;
 uint c=((x^y)&1u)*2u+(y&1u);return (float(a*16u+b*4u+c)+.5)/64.0;
}
#ifdef EXPLICIT_MASK
uint make_mask(uint k,uint n,ivec2 p,uint seed){
 uint h=hash32(uint(p.x)*0x9e3779b1u^uint(p.y)*0x85ebca77u^seed);
 uint offset=h&(n-1u);uint step=(h&8u)==0u?1u:3u;
 uint mask=0u;for(uint i=0u;i<k;i++)mask|=1u<<((offset+i*step)&(n-1u));
 return mask;
}
#endif
void main(){
 vec4 tex=textureLod(mask_tex,uv,pc.cfg.x);float a=clamp(pc.cfg.z>=0.0?pc.cfg.z:(pc.flags.w!=0u?tex.a:tex.r),0,1);
 uint mode=pc.flags.x,n=pc.flags.y;if(n!=4u&&n!=8u)discard;
#ifdef EXPLICIT_MASK
 gl_SampleMask[0]=int((1u<<n)-1u);
#endif
 if(mode==0u){if(a<pc.view.z)discard;color=vec4(pc.tint.rgb,1.0);return;}
 if(mode==6u){color=vec4(pc.tint.rgb,1.0);return;}
#ifdef EXPLICIT_MASK
 // No hardware A2C, no blending, output alpha1. Per-fragment sample mask AND raster coverage.
 // Mode1 nearest count; mode2 dither count + distinct hashed layer seed; mode7 same-phase negative.
 float z=a*float(n);ivec2 p=ivec2(gl_FragCoord.xy);
 uint k=uint(mode==1u?floor(z+.5):floor(z)+float(bayer(p)<fract(z)));
 uint seed=mode==7u?0u:pc.flags.z;
 gl_SampleMask[0]=int(make_mask(min(k,n),n,p,seed));
 color=vec4(pc.tint.rgb,1.0);
#else
 // Hardware A2C mode; blend/no blend/alpha-to-one set by caller, never explicit SampleMask.
 color=vec4(pc.tint.rgb,a);
#endif
}