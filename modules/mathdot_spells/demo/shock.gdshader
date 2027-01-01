shader_type spatial;
render_mode unshaded, blend_mix, cull_back, depth_draw_never;
uniform sampler2D scene_color : hint_screen_texture, repeat_disable, filter_linear;
uniform vec4 tint : source_color=vec4(.6,.9,1.0,1.0);
uniform float opacity=0.0;
void fragment(){
	float rim=pow(1.0-abs(dot(normalize(NORMAL),normalize(VIEW))),2.8);
	vec2 offset=NORMAL.xy*rim*.018*opacity;
	vec2 pos=clamp(SCREEN_UV+offset,vec2(.001),vec2(.999));
	vec3 background=textureLod(scene_color,pos,0.0).rgb;
	ALBEDO=mix(background,tint.rgb,rim*.22);
	ALPHA=clamp(rim*opacity*.7,0.0,.85);
}

