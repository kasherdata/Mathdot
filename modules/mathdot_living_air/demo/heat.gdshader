shader_type spatial;
render_mode unshaded,cull_disabled,depth_draw_never,shadows_disabled;
uniform sampler2D source_screen : hint_screen_texture,filter_linear_mipmap;
uniform float intensity=.006;
void fragment(){
 vec2 p=UV-.5;float envelope=1.0-smoothstep(.12,.49,length(p));
 vec2 wave=vec2(sin(UV.y*37.-TIME*3.1),cos(UV.y*28.+UV.x*5.-TIME*2.8));
 vec2 offset=wave*intensity*envelope;
 ALBEDO=textureLod(source_screen,clamp(SCREEN_UV+offset,vec2(.001),vec2(.999)),0.).rgb;
 ALPHA=envelope*.85;
}
