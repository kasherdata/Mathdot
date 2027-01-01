// Rest position + unique packed vertex ID in CUSTOM3. UVs are not used.
// In vertex(): md_cm_rest=CUSTOM3.xyz; md_cm_vertex_wet=md_cm_wet_at_vertex(CUSTOM3);
// Then call md_cm_apply() in fragment().
uniform int md_cm_count = 0;
uniform vec4 md_cm_center[12];
uniform vec4 md_cm_x[12];
uniform vec4 md_cm_y[12];
uniform vec4 md_cm_z[12];
uniform sampler2D md_cm_wet_map : filter_nearest, repeat_disable;
uniform int md_cm_wet_width = 1;
uniform float md_cm_wet_strength = 0.0;
varying vec3 md_cm_rest;
varying float md_cm_vertex_wet;

float md_cm_wet_at_vertex(vec4 rest_vertex) {
	if (md_cm_wet_strength > 0.0) {
		int id = int(rest_vertex.w + 0.5);
		int width = max(md_cm_wet_width, 1);
		return texelFetch(md_cm_wet_map, ivec2(id % width, id / width), 0).r * md_cm_wet_strength;
	}
	return 0.0;
}

float md_cm_noise(vec3 p) {
	// Smooth deterministic spatial edge grain; does not use screen/world time.
	return 0.5 + 0.23 * sin(dot(p,vec3(147.3,76.9,126.7))) + 0.21 * sin(dot(p,vec3(-65.7,119.9,87.2)));
}

void md_cm_apply(inout vec3 albedo, inout float roughness, inout vec3 tangent_normal, out float wetness) {
	float grain = md_cm_noise(md_cm_rest);
	wetness = clamp(md_cm_vertex_wet,0.0,1.0);
	float dirt = 0.0;
	for (int i=0; i<12; i++) {
		if (i>=md_cm_count) { break; }
		vec3 d=md_cm_rest-md_cm_center[i].xyz;
		vec3 v=vec3(dot(d,md_cm_x[i].xyz),dot(d,md_cm_y[i].xyz),dot(d,md_cm_z[i].xyz));
		float strength=(1.0-smoothstep(0.62,1.0,length(v)+0.12*(grain-0.5)))*md_cm_center[i].w;
		int kind=int(md_cm_x[i].w+0.5);
		if (kind==2) {
			wetness=max(wetness,strength);
		} else {
			vec3 tint=vec3(0.19,0.115,0.059); // mud
			float r=0.82;
			if (kind==1) { tint=vec3(0.67,0.53,0.34); r=0.91; }
			if (kind==3) { tint=vec3(0.055,0.05,0.047); r=0.94; }
			if (kind==4) { tint=vec3(0.24,0.035,0.033); r=0.53; }
			albedo=mix(albedo,tint,strength*0.92);
			roughness=mix(roughness,r,strength);
			dirt=max(dirt,strength);
		}
	}
	albedo *= mix(1.0,0.68,wetness);
	roughness=mix(roughness,min(roughness,0.19),wetness);
	// Neutral-normal centered perturbation to existing tangent-space normal map.
	vec2 bump=vec2(sin(dot(md_cm_rest,vec3(211.0,167.0,79.0))),
		cos(dot(md_cm_rest,vec3(83.0,151.0,197.0))));
	tangent_normal.xy=clamp(tangent_normal.xy+bump*dirt*0.035,vec2(0.0),vec2(1.0));
}
