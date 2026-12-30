shader_type spatial;
// The same eye, painted on a sphere: as large and as bright as the iris looks from the front.
uniform sampler2D iris_texture : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
varying vec3 place;

void vertex() {
	place = normalize(VERTEX);
}

void fragment() {
	float r = place.z > 0.0 ? length(place.xy) / 0.5 : 2.0;
	vec3 iris = texture(iris_texture, 0.5 + vec2(place.x, -place.y) / 0.5 * 0.5).rgb;
	iris *= smoothstep(0.32, 0.36, r) * (1.0 - 0.6 * smoothstep(0.76, 1.0, r));
	vec3 white = vec3(0.638, 0.571, 0.509) * (1.0 - 0.3 * (1.0 - smoothstep(1.0, 1.12, r)));
	ALBEDO = mix(white, iris, 1.0 - smoothstep(0.98, 1.02, r));
	ROUGHNESS = 0.05;
	SPECULAR = 0.36;
}
