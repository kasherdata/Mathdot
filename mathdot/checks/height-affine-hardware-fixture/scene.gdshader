shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
#define HEIGHT_MODE 0
#define OPERATION 1
uniform sampler2D code_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D meta_tex : filter_nearest, repeat_disable;
uniform sampler2D source_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D decoded_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bc4_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D opt_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bc5_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform int meta_base[8];
uniform int route[8];
uniform float amplitude=.1;
varying vec3 wp;
void vertex(){wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;}
ivec2 wrapped(ivec2 p,int n){return ivec2(uint(p.x)&uint(n-1),uint(p.y)&uint(n-1));}
uint header_at(int l,ivec2 p,int n,int B){ivec2 g=p/B;int idx=meta_base[l]+g.y*(n/B)+g.x;uvec4 v=uvec4(round(texelFetch(meta_tex,ivec2(idx,0),0)*255.0));return v.x|(v.y<<8u)|(v.z<<16u)|(v.w<<24u);}
float expand(uint h,float c){return clamp(float(h&65535u)+c*float((h>>16u)&511u),0.0,65535.0);}
float point_at(int l,ivec2 p,int n,int B){p=wrapped(p,n);return expand(header_at(l,p,n,B),round(texelFetch(code_tex,p,l).r*255.0));}
float affine_level(int l,vec2 v){
 int n=128>>l;int B=min(16,n);vec2 q=v*float(n)-vec2(.5);ivec2 i=ivec2(floor(q));vec2 f=fract(q);ivec2 a=wrapped(i,n),b=wrapped(i+ivec2(1,1),n);uint h=header_at(l,a,n,B);
 if(all(equal(a/B,b/B))&&((h>>25u)&1u)==0u)return expand(h,textureLod(code_tex,v,float(l)).r*255.0)/65535.0;
 return mix(mix(point_at(l,i,n,B),point_at(l,i+ivec2(1,0),n,B),f.x),mix(point_at(l,i+ivec2(0,1),n,B),point_at(l,i+ivec2(1,1),n,B),f.x),f.y)/65535.0;
}
float affine(vec2 q,float lod){float z=clamp(lod,0.0,7.0);int l=int(floor(z));return mix(affine_level(l,q),affine_level(min(7,l+1),q),fract(z));}
float hilo(vec2 q,float l){return dot(textureLod(bc5_tex,q,l).rg,vec2(256.0/257.0,1.0/257.0));}
float route_level(int l,vec2 q){int k=route[l];if(k==1)return textureLod(bc4_tex,q,float(l)).r;if(k==2)return textureLod(opt_tex,q,float(l)).r;if(k==3)return hilo(q,float(l));return textureLod(source_tex,q,float(l)).r;}
float height_read(vec2 q,float l){
#if HEIGHT_MODE==1
 return affine(q,l);
#elif HEIGHT_MODE==2
 return textureLod(decoded_tex,q,l).r;
#elif HEIGHT_MODE==3
 return textureLod(bc4_tex,q,l).r;
#elif HEIGHT_MODE==4
 return textureLod(opt_tex,q,l).r;
#elif HEIGHT_MODE==5
 return hilo(q,l);
#elif HEIGHT_MODE==6
 float z=clamp(l,0.0,7.0);int k=int(floor(z));return mix(route_level(k,q),route_level(min(7,k+1),q),fract(z));
#else
 return textureLod(source_tex,q,l).r;
#endif
}
vec2 slope_at(vec2 q,float l){float e=1.0/float(128>>int(floor(clamp(l,0.0,7.0))));return vec2(height_read(q+vec2(e,0),l)-height_read(q-vec2(e,0),l),height_read(q+vec2(0,e),l)-height_read(q-vec2(0,e),l))*amplitude/(2.0*e);}
vec2 parallax_uv(vec2 q,float lod,vec2 d){float a=0.0,b=1.0;for(int j=0;j<=24;j++){float t=float(j)/24.0;if(1.0-t<=height_read(q+d*amplitude*t,lod)){a=max(0.0,float(j-1)/24.0);b=t;break;}}for(int j=0;j<6;j++){float t=(a+b)*.5;if(1.0-t<=height_read(q+d*amplitude*t,lod))b=t;else a=t;}return q+d*amplitude*(a+b)*.5;}
float aniso_read(vec2 q,vec2 dx,vec2 dy,float lod){
#if HEIGHT_MODE==1 || HEIGHT_MODE==6
 vec2 major=length(dx)>length(dy)?dx:dy;float z=0.0;float ratio=clamp(length(major)/max(1e-6,min(length(dx),length(dy))),1.0,8.0);vec2 span=major/max(length(major),1e-6)*exp2(lod)*ratio/128.0;for(int j=0;j<8;j++)z+=height_read(q+span*((float(j)+.5)/8.0-.5),lod)*.125;return z;
#elif HEIGHT_MODE==2
 return textureGrad(decoded_tex,q,dx,dy).r;
#elif HEIGHT_MODE==3
 return textureGrad(bc4_tex,q,dx,dy).r;
#elif HEIGHT_MODE==4
 return textureGrad(opt_tex,q,dx,dy).r;
#elif HEIGHT_MODE==5
 return dot(textureGrad(bc5_tex,q,dx,dy).rg,vec2(256.0/257.0,1.0/257.0));
#else
 return textureGrad(source_tex,q,dx,dy).r;
#endif
}
void fragment(){
 vec2 q=UV,dx=dFdx(UV),dy=dFdy(UV);float lod=clamp(log2(max(1e-6,max(length(dx),length(dy))*128.0)),0.0,7.0);
#if OPERATION==2
 vec3 v=normalize(CAMERA_POSITION_WORLD-wp);q=parallax_uv(q,lod,vec2(-v.x,v.z)/max(.05,v.y));
#endif
 float h=height_read(q,lod);
#if OPERATION==3
 float l=clamp(log2(max(1e-6,min(length(dx),length(dy))*128.0)),0.0,7.0);h=aniso_read(q,dx,dy,l);
#endif
#if OPERATION==1 || OPERATION==2
 vec2 g=slope_at(q,lod);NORMAL=normalize(mat3(VIEW_MATRIX)*vec3(-g.x,1.0,g.y));
#endif
 ALBEDO=mix(vec3(.12,.075,.04),vec3(.72,.45,.24),h);ROUGHNESS=.68;
}
