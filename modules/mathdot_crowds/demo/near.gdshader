shader_type spatial;
render_mode cull_disabled,depth_draw_opaque;
instance uniform vec4 person_tint=vec4(1.0);
instance uniform float near_fraction=1.0;
void fragment(){
 float d=fract(sin(dot(floor(FRAGCOORD.xy),vec2(12.9898,78.233)))*43758.5453);
 if(d<1.0-near_fraction){discard;}
 ALBEDO=COLOR.rgb*person_tint.rgb;ROUGHNESS=.82;
}
