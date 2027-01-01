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
