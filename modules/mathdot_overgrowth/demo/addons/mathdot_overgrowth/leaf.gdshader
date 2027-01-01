shader_type spatial;
render_mode cull_disabled;
uniform float wind_amount : hint_range(0.0, 0.14) = 0.055;
void vertex() {
	float phase = dot(MODEL_MATRIX[3].xyz, vec3(0.31,0.59,0.47));
	VERTEX.z += sin(TIME*1.8+phase)*wind_amount*UV.y*UV.y;
	VERTEX.x += sin(TIME*1.2+phase*1.4)*wind_amount*0.6*UV.y;
}
void fragment() {
	float vein = exp(-abs(UV.x-0.5)*21.0);
	float margin = clamp(1.0-abs(UV.x-0.5)*1.7,0.0,1.0);
	ALBEDO = mix(vec3(0.07,0.19,0.035),vec3(0.25,0.38,0.075),0.30+0.37*vein+0.15*margin);
	ROUGHNESS=0.73;
	BACKLIGHT=vec3(0.11,0.20,0.035);
}
