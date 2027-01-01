shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_opaque;
uniform vec4 tint : source_color=vec4(1.0);
uniform int effect_kind=0;
uniform int stage=0;
uniform float progress=0.0;
uniform float opacity=0.0;
uniform float elapsed=0.0;
uniform float energy=0.0;
varying vec4 local_color;
void vertex(){
	local_color=COLOR;
	vec3 pivot=CUSTOM0.xyz;
	if ((effect_kind==8||effect_kind==9)){
		float rise=stage==0?mix(0.02,0.55,progress):stage==1?mix(0.55,1.0,progress):1.0;
		VERTEX.y*=rise;
		if(effect_kind==8 && stage>=2){
			float shatter=stage==2?progress*0.15:0.15+progress;
			vec3 direction=normalize(pivot+vec3(0.0,0.5,0.0));
			VERTEX+=direction*shatter*0.55;
			VERTEX.y-=0.40*shatter*shatter;
		}
	}
	if(effect_kind==6||effect_kind==7||effect_kind==11){
		float id=dot(pivot,vec3(51.7,17.3,43.1));
		float pulse=sin(elapsed*3.0+id);
		VERTEX.y+=pulse*0.12;
		if(stage>=2){
			float move=stage==2?progress*0.2:0.2+progress*0.5;
			VERTEX+=normalize(pivot+vec3(0.001,0.001,0.001))*move;
			if(effect_kind==7)VERTEX.y-=move*move*.4;
		}
	}
}
void fragment(){
	vec3 c=tint.rgb*local_color.rgb;
	float edge=pow(1.0-abs(dot(normalize(NORMAL),normalize(VIEW))),2.0);
	ALBEDO=c*(0.65+energy*.45+edge*.22);
	EMISSION=c*energy*0.6;
	ALPHA=clamp(opacity*local_color.a,0.0,1.0);
}

