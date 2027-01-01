shader_type spatial;
render_mode unshaded, blend_mix, cull_back, depth_draw_never;
uniform vec4 tint : source_color=vec4(.2,.5,1.0,1.0);
uniform vec3 impact_direction=vec3(0.0,0.0,1.0);
uniform float opacity=0.0;
uniform float impact=0.0;
varying vec3 direction;
void vertex(){ direction=VERTEX; }
void fragment(){
	vec3 local=normalize(direction);
	float pulse=pow(max(dot(local,normalize(impact_direction)),0.0),14.0)*impact;
	float rim=pow(1.0-abs(dot(normalize(NORMAL),normalize(VIEW))),2.0);
	vec2 uv=UV*vec2(20.0,12.0);
	float grid=max(smoothstep(.44,.49,abs(fract(uv.x)-.5)),smoothstep(.44,.49,abs(fract(uv.y)-.5)));
	ALBEDO=tint.rgb*(.7+2.0*pulse+rim);
	ALPHA=clamp(opacity*(rim*.56+pulse*.70+grid*.20),0.0,.9);
}

