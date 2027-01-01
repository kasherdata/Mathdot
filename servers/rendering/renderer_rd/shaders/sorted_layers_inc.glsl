// Sorted layers: every see-through fragment of a pixel is kept in a list, and the lists are sorted before
// they are laid over the picture. See mathdot/research/sorted-layers/README.md.

// Layers are counted from one.
#define LAYER_NONE 0u
#define LAYER_NEXT_MASK 0x0FFFFFFFu
// Surfaces that read the picture behind them. What one sees there moves on its own.
#define LAYER_BENT 0x80000000u
#define LAYER_SIZE 6

// Three numbers with a shared exponent, like E5B9G9R9. Large values lose no more than small ones.
uint layer_pack(vec3 c) {
	c = clamp(mix(c, vec3(0.0), isnan(c)), vec3(0.0), vec3(65408.0));
	float top = max(max(c.r, c.g), c.b);
	if (top < 1e-7) {
		return 0u;
	}
	int e = max(-16, int(floor(log2(top)))) + 16;
	float scale = exp2(float(24 - e));
	if (floor(top * scale + 0.5) >= 512.0) {
		e++;
		scale *= 0.5;
	}
	uvec3 m = uvec3(floor(c * scale + 0.5));
	return m.r | (m.g << 9) | (m.b << 18) | (uint(e) << 27);
}

vec3 layer_unpack(uint p) {
	return vec3(p & 511u, (p >> 9) & 511u, (p >> 18) & 511u) * exp2(float(p >> 27) - 24.0);
}
