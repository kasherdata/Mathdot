// The depth prepass keeps two surfaces per pixel where a material has a film or a leaf on top: the upper 8 of 16 bits are the
// surface itself, the lower 8 the layer that reflects. Anywhere else both are the same, also when the buffer has only 8 bits.
// So this needs no switch. Not for filtered reads.
vec4 layer_that_reflects(vec4 normal_roughness) {
	return vec4(uvec4(round(normal_roughness * 65535.0)) & uvec4(255u)) / 255.0;
}
