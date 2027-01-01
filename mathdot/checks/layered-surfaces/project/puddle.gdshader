// Water of any depth on a ground, in a shader of one's own. `level` is how high the water stands (0 to 1).
shader_type spatial;

uniform sampler2D color_texture : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_texture : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D puddle_texture : filter_linear_mipmap_anisotropic;
uniform float level = 0.5;
uniform vec3 absorbs = vec3(6.0, 3.0, 4.0); // Per meter. Murky and green.
uniform float deepest = 0.3; // In meters.

void fragment() {
	ALBEDO = texture(color_texture, UV).rgb;
	NORMAL_MAP = texture(normal_texture, UV).xyz;
	ROUGHNESS = 0.75;
	float depth = texture(puddle_texture, UV).r - 1.0 + level;
	FILM_COVER = clamp(depth / max(fwidth(depth), 0.001) + 0.5, 0.0, 1.0);
	FILM_IOR = 1.333;
	FILM_ROUGHNESS = 0.02;
	FILM_COLOR = exp(-absorbs * deepest * max(depth, 0.0));
}
