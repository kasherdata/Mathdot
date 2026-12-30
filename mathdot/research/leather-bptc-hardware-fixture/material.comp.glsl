#version 450
// Adaptation of Mathdot review/desktop-bc-microtiles desktop_microtile.frag (b491c9af), original fixture only.
layout(local_size_x=8,local_size_y=8) in;
layout(set=0,binding=0) uniform sampler2D base_color_ao; // native sRGB RGB, linear A
layout(set=0,binding=1) uniform sampler2D base_normal_rm; // linear
#if !defined(BASE_ONLY) || defined(NATIVE_DETAIL)
layout(set=0,binding=2) uniform sampler2D detail0; // linear BC7/BC5 tile, repeat sampler
#if !defined(RANK1) && !defined(BASE_ONLY)
layout(set=0,binding=3) uniform sampler2D detail1; // only direct8
#endif
#endif
#ifdef BASE_PLANES
layout(set=0,binding=6) uniform sampler2D base_orm;
#endif
#ifndef BASE_ONLY
layout(set=0,binding=4,std140) uniform Decoding {
 vec4 scale0;vec4 center0;vec4 scale1;vec4 center1;
 // rank1 columns for [RGB,rough,AO] from [h,p,q,z]
 vec4 coefficient[5];
} decode;
#endif
layout(push_constant,std430) uniform Params {float fine_resolution;float cell_size;float blend_width;uint tile_size;uint seed;uint width;uint height;float extent;float foreshorten;float angle;float pan;float light_angle;float light_z;float derivative_scale;} pc;
layout(set=0,binding=5,rgba16f) uniform writeonly image2D material_color;
layout(set=0,binding=7,rgba16f) uniform writeonly image2D material_normal;
layout(set=0,binding=8,rgba16f) uniform writeonly image2D shaded;
vec2 uv_at(vec2 pixel){
 vec2 q=(pixel/vec2(pc.width,pc.height)-.5)*pc.extent;
 q.y/=pc.foreshorten;
 float c=cos(pc.angle),s=sin(pc.angle);
 return vec2(.5+pc.pan,.5)+mat2(c,s,-s,c)*q/(1.0+.35*(pixel.y/float(pc.height)-.5));
}
void write_outputs(ivec2 id,vec4 C,vec4 N){
 vec2 xy=N.xy*2.0-1.0;vec3 n=normalize(vec3(xy,sqrt(max(0.0,1.0-dot(xy,xy)))));
 float vz=clamp(1.0/pc.foreshorten,.1,1.0);
 vec3 V=vec3(sqrt(max(0.0,1.0-vz*vz)),0,vz),L=vec3(cos(pc.light_angle)*sqrt(1.0-pc.light_z*pc.light_z),sin(pc.light_angle)*sqrt(1.0-pc.light_z*pc.light_z),pc.light_z),H=normalize(V+L);
 float nl=max(dot(n,L),0),nv=max(dot(n,V),0),nh=max(dot(n,H),0),vh=max(dot(V,H),0),a=max(.002,N.z*N.z),a2=a*a,d=nh*nh*(a2-1.0)+1.0;
 float D=a2/(3.14159265*d*d),G=.5/max(nl*sqrt(nv*nv*(1-a2)+a2)+nv*sqrt(nl*nl*(1-a2)+a2),1e-5);
 vec3 F0=mix(vec3(.04),C.rgb,N.w),F=F0+(1-F0)*pow(1-vh,5),lit=(C.rgb*(1-N.w)/3.14159265+D*G*F)*nl+C.rgb*C.a*.12;
 imageStore(material_color,id,C);imageStore(material_normal,id,N);imageStore(shaded,id,vec4(lit,1));
}
struct Axis {ivec2 cell;vec2 w;vec2 d;};
Axis axis(float x){
 float i=floor(x/pc.cell_size),l=x-i*pc.cell_size,t=0.0;ivec2 cells=ivec2(int(i));bool transition=false;
 if(l<.5*pc.blend_width){cells=ivec2(int(i)-1,int(i));t=(l+.5*pc.blend_width)/pc.blend_width;transition=true;}
 else if(l>pc.cell_size-.5*pc.blend_width){cells=ivec2(int(i),int(i)+1);t=(l-(pc.cell_size-.5*pc.blend_width))/pc.blend_width;transition=true;}
 float h=transition?t*t*t*(10.0+t*(-15.0+6.0*t)):0.0;
 float dh=transition?30.0*t*t*(t-1.0)*(t-1.0)/pc.blend_width:0.0;
 return Axis(cells,vec2(1.0-h,h),vec2(-dh,dh));
}
uint hash_cell(ivec2 c){
 uint h=(uint(c.x)*0x9e3779b1u)^(uint(c.y)*0x85ebca77u)^pc.seed;
 h=(h^(h>>16u))*0x7feb352du;h=(h^(h>>15u))*0x846ca68bu;return h^(h>>16u);
}
void main(){
 ivec2 id=ivec2(gl_GlobalInvocationID.xy);if(id.x>=int(pc.width)||id.y>=int(pc.height))return;
 vec2 px=vec2(id)+.5,uv=uv_at(px),du=(uv_at(px+vec2(1,0))-uv)*pc.derivative_scale,dv=(uv_at(px+vec2(0,1))-uv)*pc.derivative_scale;
 vec4 C=textureGrad(base_color_ao,uv,du,dv),N=textureGrad(base_normal_rm,uv,du,dv);
#ifdef BASE_PLANES
 vec3 orm=textureGrad(base_orm,uv,du,dv).rgb;C.a=orm.r;N.z=orm.g;N.w=orm.b;
#endif
#ifdef BASE_ONLY
 #ifdef NATIVE_DETAIL
 // Native BaseMaterial3D encoded normal mix with neutral detail color and white mask.
 vec2 detail=textureGrad(detail0,uv*4.0,du*4.0,dv*4.0).rg;
 N.xy=mix(N.xy,detail,NATIVE_DETAIL);
 #endif
 write_outputs(id,C,N);return;
#else
 vec2 p=uv*pc.fine_resolution-.5,ddx=du*pc.fine_resolution,ddy=dv*pc.fine_resolution;
 Axis a=axis(p.x),b=axis(p.y);
 vec4 w=vec4(a.w.x*b.w.x,a.w.y*b.w.x,a.w.x*b.w.y,a.w.y*b.w.y);
 vec4 wx=vec4(a.d.x*b.w.x,a.d.y*b.w.x,a.d.x*b.w.y,a.d.y*b.w.y),wy=vec4(a.w.x*b.d.x,a.w.y*b.d.x,a.w.x*b.d.y,a.w.y*b.d.y);
 float S=sqrt(dot(w,w)),sx=dot(w,wx)/S,sy=dot(w,wy)/S;
 vec4 q=w/S,qx=wx/S-w*sx/(S*S),qy=wy/S-w*sy/(S*S);
 vec4 avg0=vec4(0),avg1=vec4(0);vec2 extra=vec2(0);
 for(int j=0;j<4;++j){
  if(q[j]==0.0&&qx[j]==0.0&&qy[j]==0.0)continue;
  ivec2 c=ivec2(a.cell[j&1],b.cell[j>>1]);uint h=hash_cell(c);
  vec2 off=vec2(h&(pc.tile_size-1u),(h>>16u)&(pc.tile_size-1u));
  vec2 tex=(p+off+.5)/float(pc.tile_size),gx=ddx/float(pc.tile_size),gy=ddy/float(pc.tile_size);
  // Explicit derivatives of coherent coordinates, never random offset derivatives.
  vec4 raw=textureGrad(detail0,tex,gx,gy);
#ifdef BC5PAIR
 vec2 rb=textureGrad(detail1,tex,gx,gy).rg;
 raw=vec4(raw.r,rb.r,rb.g,raw.g);
#elif defined(NORMALBC5)
 raw=vec4(.5,raw.rg,.5);
#elif defined(ALPHA_P)
 raw=raw.ragb;
#elif defined(ALPHA_Q)
 raw=raw.rgab;
#elif defined(ALPHA_H)
 raw=raw.argb;
#endif
 vec4 v0=(raw*2.0-1.0)*decode.scale0-decode.center0;avg0+=q[j]*v0;
#ifdef RANK1
  float height=v0.x;
#else
  vec4 v1=(textureGrad(detail1,tex,gx,gy)*2.0-1.0)*decode.scale1-decode.center1;avg1+=q[j]*v1;
  float height=v1.w;
#endif
  extra+=vec2(qx[j],qy[j])*height;
 }
 vec3 rgb;float rough,ao;vec2 slope;
#ifdef RANK1
 rgb=vec3(dot(avg0,decode.coefficient[0]),dot(avg0,decode.coefficient[1]),dot(avg0,decode.coefficient[2]));
 rough=dot(avg0,decode.coefficient[3]);ao=dot(avg0,decode.coefficient[4]);slope=avg0.yz+extra;
#else
 rgb=avg0.xyz;rough=avg0.w;ao=avg1.x;slope=avg1.yz+extra;
#endif
#ifdef FADE_WIDE
 // Conservative footprint size proxy; this fade is only a separate experiment.
 float rho=length(ddx)+length(ddy),f=clamp((pc.blend_width-rho)/(.75*pc.blend_width),0,1);
 rgb*=f;rough*=f;ao*=f;slope*=f;
#endif
 vec2 xy=N.xy*2.0-1.0;vec2 baseSlope=xy/max(sqrt(max(0.0,1.0-dot(xy,xy))),.2);baseSlope.y=-baseSlope.y;
 slope+=baseSlope;slope.y=-slope.y;vec2 nxy=slope*inversesqrt(1.0+dot(slope,slope));
 write_outputs(id,vec4(clamp(C.rgb+rgb,0,1),clamp(C.a+ao,0,1)),vec4(nxy*.5+.5,clamp(N.z+rough,0,1),N.w));
#endif
}
