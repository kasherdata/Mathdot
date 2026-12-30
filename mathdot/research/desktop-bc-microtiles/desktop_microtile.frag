#version 450
layout(set=0,binding=0) uniform sampler2D base_color_ao; // native sRGB RGB, linear A
layout(set=0,binding=1) uniform sampler2D base_normal_rm; // linear
layout(set=0,binding=2) uniform sampler2D detail0; // linear ASTC tile, repeat sampler
layout(set=0,binding=3) uniform sampler2D detail1; // only direct8
#ifdef BASE_PLANES
layout(set=0,binding=6) uniform sampler2D base_orm;
#endif
layout(set=0,binding=4,std140) uniform Decoding {
 vec4 scale0;vec4 center0;vec4 scale1;vec4 center1;
 // rank1 columns for [RGB,rough,AO] from [h,p,q,z]
 vec4 coefficient[5];
} decode;
layout(push_constant,std430) uniform Params {float fine_resolution;float cell_size;float blend_width;uint tile_size;uint seed;} pc;
layout(location=0) in vec2 uv;
layout(location=0) out vec4 color_ao;
layout(location=1) out vec4 normal_rm;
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
 vec4 C=texture(base_color_ao,uv),N=texture(base_normal_rm,uv);
#ifdef BASE_PLANES
 vec3 orm=texture(base_orm,uv).rgb;C.a=orm.r;N.z=orm.g;N.w=orm.b;
#endif
 vec2 p=uv*pc.fine_resolution-.5,ddx=dFdx(p),ddy=dFdy(p);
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
 color_ao=vec4(clamp(C.rgb+rgb,0,1),clamp(C.a+ao,0,1));normal_rm=vec4(nxy*.5+.5,clamp(N.z+rough,0,1),N.w);
}
