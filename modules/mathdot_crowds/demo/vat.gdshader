shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;
uniform sampler2D position_atlas : filter_nearest, repeat_disable;
uniform sampler2D normal_atlas : filter_nearest, repeat_disable;
uniform float frames = 48.0;
uniform sampler2D base_albedo : source_color, filter_linear_mipmap, repeat_enable;
uniform bool use_base_albedo=false;
uniform bool fixture_variants=false;
uniform vec4 base_color : source_color=vec4(1.0);
varying float dissolve;
varying vec4 tint;
void vertex(){
 float phase=INSTANCE_CUSTOM.x;
 float action=floor(INSTANCE_CUSTOM.y);
 float style=fract(INSTANCE_CUSTOM.y);
 float speed=INSTANCE_CUSTOM.z;
 float cat=0.0;
 if(action>2.5 && action<3.5){cat=3.0;}
 else if(action>3.5 && action<4.5){cat=4.0;}
 else if(action>1.5 && action<2.5){cat=2.0;}
 else if(speed<0.01){cat=1.0;}
 float time_scaled=phase*frames;
 if(cat>0.5 && cat<3.5){time_scaled=fract(phase+TIME*.25)*frames;}
 float frame0=floor(time_scaled), blend=fract(time_scaled);
 float y0=(cat*frames+frame0+.5)/(frames*5.0);
 float y1=(cat*frames+mod(frame0+1.0,frames)+.5)/(frames*5.0);
 vec3 p=mix(textureLod(position_atlas,vec2(CUSTOM3.x,y0),0.0).xyz,textureLod(position_atlas,vec2(CUSTOM3.x,y1),0.0).xyz,blend);
 vec3 n=mix(textureLod(normal_atlas,vec2(CUSTOM3.x,y0),0.0).xyz,textureLod(normal_atlas,vec2(CUSTOM3.x,y1),0.0).xyz,blend);
 if(cat<0.5){
  vec3 idle=textureLod(position_atlas,vec2(CUSTOM3.x,(frames+.5)/(frames*5.0)),0.0).xyz;
  p=mix(idle,p,speed);
 }
 if(fixture_variants && ((CUSTOM2.x>0.5 && CUSTOM2.x<1.5 && style<=.45)||(CUSTOM2.x>1.5 && style>=.33))){p=vec3(0.0,1.1,0.0);}
 VERTEX=p;
 NORMAL=normalize(n);
 dissolve=INSTANCE_CUSTOM.w;
 tint=COLOR;
}
void fragment(){
 float d=fract(sin(dot(floor(FRAGCOORD.xy),vec2(12.9898,78.233)))*43758.5453);
 if(d>dissolve){discard;}
 ALBEDO=tint.rgb*base_color.rgb;
 if(use_base_albedo){ALBEDO*=texture(base_albedo,UV).rgb;}
 ROUGHNESS=.82;
}
