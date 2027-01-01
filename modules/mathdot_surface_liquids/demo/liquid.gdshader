shader_type spatial;
render_mode cull_disabled, blend_mix, depth_draw_opaque;
uniform sampler2D wet_atlas : filter_nearest, repeat_disable;
varying vec4 wet;
varying vec3 pworld;
void vertex(){
 wet=textureLod(wet_atlas,UV,0.0);
 pworld=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
}
void fragment(){
 // Actual volume magnitude controls opacity; slight world-fixed variation softens the drying perimeter.
 float grain=.5+.5*sin(pworld.x*37.0+sin(pworld.z*29.0))*sin(pworld.z*23.0+pworld.y*11.0);
 float mask=smoothstep(.045,.23,wet.a + (grain-.5)*.035);
 if(mask<.01){discard;}
 ALBEDO=wet.rgb*mix(.52,.93,wet.a);
 ROUGHNESS=mix(.37,.11,wet.a);
 SPECULAR=.65;
 ALPHA=mask*mix(.18,.68,wet.a);
}
