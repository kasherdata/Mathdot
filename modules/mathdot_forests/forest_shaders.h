// SPDX-License-Identifier: MIT
#pragma once
static const char* forest_mesh_shader=R"SHADER(shader_type spatial;
render_mode cull_disabled;
uniform bool foliage=false;
uniform vec3 center;
uniform float tree_height=6.0;
uniform bool use_picture=false;
uniform float lod_start=90.0;
uniform float lod_end=110.0;
instance uniform float wind_strength: hint_range(0.0,2.0)=0.4;
instance uniform float shake_strength=0.0;
instance uniform float leaf_loss: hint_range(0.0,1.0)=0.0;
varying vec3 local_p;
varying float leaf_id;
varying float fade;
float pattern(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
void vertex(){
 local_p=VERTEX;leaf_id=UV.x;
 vec3 origin=MODEL_MATRIX[3].xyz;
 fade=smoothstep(lod_start,lod_end,length(MAIN_CAM_INV_VIEW_MATRIX[3].xyz-(MODEL_MATRIX*vec4(center,1.0)).xyz));
 float clock=TIME;float y=max(VERTEX.y,0.0);
 vec3 world=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
 float gust=sin(clock*1.4+origin.x*.23+origin.z*.17)*.65+sin(clock*.63+origin.z*.31)*.35;
 float limb=sin(clock*2.7+VERTEX.x*2.1+VERTEX.z*2.1);
 float fine=sin(clock*7.3+leaf_id*6.2831);
 float w=COLOR.a;
 VERTEX.x+=wind_strength*(.045*y*y/max(tree_height,1.0)*gust+.052*y*w*limb+(foliage?.025*w*fine:0.0))+shake_strength*.10*y*w*sin(clock*13.0+VERTEX.y);
 VERTEX.z+=wind_strength*(.025*y*y/max(tree_height,1.0)*sin(clock*1.1+origin.z*.17)+.028*y*w*limb);
}
void fragment(){
 if (use_picture && pattern(FRAGCOORD.xy)<fade) discard;
 if (foliage && leaf_id<leaf_loss) discard;
 vec3 color=COLOR.rgb;
 if(!foliage){float grain=.89+.11*sin(local_p.x*48.0+sin(local_p.y*4.0)*1.8)*sin(local_p.z*45.0);color*=grain;}
 ALBEDO=color; ROUGHNESS=foliage?.83:.91; SPECULAR=.25;
 if(foliage){BACKLIGHT=color*.19; if(!FRONT_FACING) NORMAL=-NORMAL;}
}
)SHADER";
static const char* forest_bark_detail_shader=R"SHADER(shader_type spatial;
render_mode cull_disabled;
uniform bool foliage=false;
uniform int bark_detail_mode=2; // 1 colour control, 2 same colour + normal detail
uniform vec3 center;
uniform float tree_height=6.0;
uniform bool use_picture=false;
uniform float lod_start=90.0;
uniform float lod_end=110.0;
instance uniform float wind_strength: hint_range(0.0,2.0)=0.4;
instance uniform float shake_strength=0.0;
instance uniform float leaf_loss: hint_range(0.0,1.0)=0.0;
varying vec3 local_p;
varying float leaf_id;
varying float fade;
float pattern(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
void vertex(){
 local_p=VERTEX;leaf_id=UV.x;
 vec3 origin=MODEL_MATRIX[3].xyz;
 fade=smoothstep(lod_start,lod_end,length(MAIN_CAM_INV_VIEW_MATRIX[3].xyz-(MODEL_MATRIX*vec4(center,1.0)).xyz));
 float clock=TIME;float y=max(VERTEX.y,0.0);
 vec3 world=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
 float gust=sin(clock*1.4+origin.x*.23+origin.z*.17)*.65+sin(clock*.63+origin.z*.31)*.35;
 float limb=sin(clock*2.7+VERTEX.x*2.1+VERTEX.z*2.1);
 float fine=sin(clock*7.3+leaf_id*6.2831);
 float w=COLOR.a;
 VERTEX.x+=wind_strength*(.045*y*y/max(tree_height,1.0)*gust+.052*y*w*limb+(foliage?.025*w*fine:0.0))+shake_strength*.10*y*w*sin(clock*13.0+VERTEX.y);
 VERTEX.z+=wind_strength*(.025*y*y/max(tree_height,1.0)*sin(clock*1.1+origin.z*.17)+.028*y*w*limb);
}
// Ordinary procedural wood relief. No asset or renderer dependency.
float bark_hash(vec3 p){
 p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yzx+33.33);
 return fract((p.x+p.y)*p.z);
}
float bark_noise(vec3 p){
 vec3 i=floor(p),f=fract(p);vec3 w=f*f*(3.0-2.0*f);
 float a=mix(bark_hash(i),bark_hash(i+vec3(1,0,0)),w.x);
 float b=mix(bark_hash(i+vec3(0,1,0)),bark_hash(i+vec3(1,1,0)),w.x);
 float c=mix(bark_hash(i+vec3(0,0,1)),bark_hash(i+vec3(1,0,1)),w.x);
 float d=mix(bark_hash(i+vec3(0,1,1)),bark_hash(i+vec3(1,1,1)),w.x);
 return mix(mix(a,b,w.y),mix(c,d,w.y),w.z);
}
float bark_filter(vec3 domain){
 float footprint=max(length(dFdx(domain)),length(dFdy(domain)));
 return 1.0-smoothstep(.20,.80,footprint);
}
void fragment(){
 if (use_picture && pattern(FRAGCOORD.xy)<fade) discard;
 if (foliage && leaf_id<leaf_loss) discard;
 vec3 color=COLOR.rgb;
 // Geometry, vertex sway, seed and existing bark grain unchanged.
 float grain=.89+.11*sin(local_p.x*48.0+sin(local_p.y*4.0)*1.8)*sin(local_p.z*45.0);
 color*=grain;
 // Stretched object-local domains: strongest on upright trunk/base, not
 // a claim of branch-aligned UVs. Irregular broad fissures + fine ridges.
 vec3 warp_domain=local_p*vec3(7.0,1.25,7.0);
 vec2 warp=vec2(bark_noise(warp_domain),bark_noise(warp_domain+vec3(17,29,43)))-vec2(.5);
 vec3 coarse_domain=local_p*vec3(24.0,2.5,24.0)+vec3(warp.x*1.7,0.0,warp.y*1.7);
 vec3 fine_domain=local_p*vec3(73.0,9.0,73.0)+vec3(warp.x*2.2,0.0,warp.y*2.2);
 float coarse=smoothstep(.18,.53,bark_noise(coarse_domain));
 float fine=smoothstep(.24,.76,bark_noise(fine_domain));
 float wc=bark_filter(coarse_domain),wf=bark_filter(fine_domain);
 // Both controls share EXACT colour and roughness. Linear-space modulation.
 color*=1.0+wc*(coarse-.65)*.48+wf*(fine-.5)*.14;
 ALBEDO=color;ROUGHNESS=.91;SPECULAR=.25;
 // Compute screen derivatives of the unclipped height signals first.
 // Weight by footprint separately, avoiding derivatives of the filter.
 float hx=.008*wc*dFdx(coarse)+.0018*wf*dFdx(fine);
 float hy=.008*wc*dFdy(coarse)+.0018*wf*dFdy(fine);
 vec3 dpdx=dFdx(VERTEX),dpdy=dFdy(VERTEX);
 vec3 n=normalize(NORMAL);
 vec3 r1=cross(dpdy,n),r2=cross(n,dpdx);
 float det=dot(dpdx,r1);
 float scale=max(length(dpdx)*length(dpdy),1e-20);
 if(bark_detail_mode==2 && abs(det)>scale*.0001 && abs(det)>1e-20){
  // Surface gradient in view-space, projected tangent; bounded normal tilt.
  vec3 g=(r1*hx+r2*hy)/det;
  g-=n*dot(n,g);
  float slope=length(g);
  if(slope>1e-8 && slope<1e6){
   g*=min(1.0,0.85/slope);
   NORMAL=normalize(n-g);
  }
 }
}
)SHADER";
static const char* forest_card_shader=R"SHADER(shader_type spatial;
render_mode cull_disabled;
uniform sampler2D color_atlas : source_color,filter_nearest,repeat_disable;
uniform sampler2D normal_atlas : filter_nearest,repeat_disable;
uniform vec3 center;
uniform float tree_height=6.0;
uniform float radius=1.0;
uniform float tile=96.0;
uniform float lod_start=90.0;
uniform float lod_end=110.0;
instance uniform float wind_strength=0.4;
varying vec2 cell_uv;
varying float fade;
float pattern(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
void vertex(){
 vec3 origin=MODEL_MATRIX[3].xyz;
 vec3 camera=(inverse(MODEL_MATRIX)*vec4(MAIN_CAM_INV_VIEW_MATRIX[3].xyz,1.0)).xyz;
 vec3 d=normalize(camera-center);float az=atan(d.x,d.z);float el=asin(clamp(d.y,-1.0,1.0));
 float col=mod(floor(az/0.7853981634+0.5),8.0);float row=clamp(floor(el/0.6108652382+0.5),0.0,2.0);
 vec3 right=normalize(cross(vec3(0,1,0),d+vec3(0.000001,0,0)));vec3 up=cross(d,right);
 VERTEX=center+right*VERTEX.x+up*VERTEX.y;
 VERTEX.x+=wind_strength*.022*max(VERTEX.y,0.0)*max(VERTEX.y,0.0)/max(tree_height,1.0)*sin(TIME*1.4+origin.x*.23+origin.z*.17);
 cell_uv=(vec2(col,row)*tile+clamp(UV*tile,vec2(.5),vec2(tile-.5)))/(vec2(8,3)*tile);
 fade=smoothstep(lod_start,lod_end,length(MAIN_CAM_INV_VIEW_MATRIX[3].xyz-(MODEL_MATRIX*vec4(center,1.0)).xyz));
}
void fragment(){
 if(pattern(FRAGCOORD.xy)>=fade) discard;
 vec4 c=texture(color_atlas,cell_uv);
 if(c.a<.5) discard;
 vec3 n=normalize(texture(normal_atlas,cell_uv).xyz*2.0-1.0);
 NORMAL=normalize(mat3(VIEW_MATRIX)*MODEL_NORMAL_MATRIX*n);ALBEDO=c.rgb;ROUGHNESS=.86;SPECULAR=.25;
}
)SHADER";
