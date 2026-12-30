#version 450
layout(set=0,binding=0) uniform sampler2D base_color_ao; // native sRGB RGB, linear A
layout(set=0,binding=1) uniform sampler2D base_normal_rm; // linear
layout(set=0,binding=2) uniform sampler2D detail0; // linear ASTC tile, repeat sampler
layout(set=0,binding=3) uniform sampler2D detail1; // only direct8
layout(set=0,binding=5) uniform sampler2D physical_height_mip; // one selected mip view, base LOD only
layout(set=0,binding=4,std140) uniform Decoding {
 vec4 scale0;vec4 center0;vec4 scale1;vec4 center1;
 // rank1 columns for [RGB,rough,AO] from [h,p,q,z]
 vec4 coefficient[5];
} decode;
layout(push_constant,std430) uniform Params {float fine_resolution;float cell_size;float blend_width;uint tile_size;uint seed;uint height_level;float height_scale;float height_mean;} pc;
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
vec4 cubic_w(float t){return vec4(-.5*t+t*t-.5*t*t*t,1-2.5*t*t+1.5*t*t*t,.5*t+2*t*t-1.5*t*t*t,-.5*t*t+.5*t*t*t);}
vec4 cubic_dw(float t){return vec4(-.5+2*t-1.5*t*t,-5*t+4.5*t*t,.5+4*t-4.5*t*t,-t+1.5*t*t);}
vec4 gather_patch(ivec2 p){
 vec2 uv=(vec2(p)+vec2(1.0))/vec2(textureSize(physical_height_mip,0));
 // Vulkan/GLSL component order i0j1, i1j1, i1j0, i0j0.
 return textureGather(physical_height_mip,uv,0);
}
vec3 physical_height(vec2 p){
 float m=exp2(float(pc.height_level));vec2 x=(p+.5)/m-.5;ivec2 i=ivec2(floor(x))-ivec2(1);vec2 f=fract(x);
 vec4 g00=gather_patch(i),g10=gather_patch(i+ivec2(2,0)),g01=gather_patch(i+ivec2(0,2)),g11=gather_patch(i+ivec2(2,2));
 vec4 rows[4]=vec4[4](vec4(g00.w,g00.z,g10.w,g10.z),vec4(g00.x,g00.y,g10.x,g10.y),vec4(g01.w,g01.z,g11.w,g11.z),vec4(g01.x,g01.y,g11.x,g11.y));
 vec4 wx=cubic_w(f.x),wy=cubic_w(f.y),dx=cubic_dw(f.x),dy=cubic_dw(f.y);vec4 h,px;
 for(int k=0;k<4;++k){h[k]=dot(rows[k],wx);px[k]=dot(rows[k],dx);}
 // Height scale/mean: R16F direct scale=1, mean as decoded; R8 encoded signed range use scale=2*S and mean=S+decodedMean.
 return vec3(dot(h,wy)*pc.height_scale-pc.height_mean,dot(px,wy)*pc.height_scale/m,dot(h,dy)*pc.height_scale/m);
}
void main(){
 vec4 C=texture(base_color_ao,uv),N=texture(base_normal_rm,uv);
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
  vec4 v0=(textureGrad(detail0,tex,gx,gy)*2.0-1.0)*decode.scale0-decode.center0;avg0+=q[j]*v0;
#ifdef RANK1
  vec3 H=physical_height(p+off);float height=H.x;extra+=q[j]*H.yz;
#else
  vec4 v1=(textureGrad(detail1,tex,gx,gy)*2.0-1.0)*decode.scale1-decode.center1;avg1+=q[j]*v1;
  float height=v1.w;
#endif
  extra+=vec2(qx[j],qy[j])*height;
 }
 vec3 rgb;float rough,ao;vec2 slope;
#ifdef RANK1
 rgb=vec3(dot(avg0,decode.coefficient[0]),dot(avg0,decode.coefficient[1]),dot(avg0,decode.coefficient[2]));
 rough=dot(avg0,decode.coefficient[3]);ao=dot(avg0,decode.coefficient[4]);slope=extra;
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
