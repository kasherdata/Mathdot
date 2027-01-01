// Order-independent transparency. The see-through layers of a pixel are treated as absorbance spread over depth.
// Its sum and the sums of the first four powers of depth can be added up in any order,
// and from them, the light that gets through to any depth can be estimated.

#define MOMENT_MAX_ALPHA 0.9999

// Maps the distance from the camera to -1 to 1, evenly on a logarithmic scale between the nearest and farthest surface.
float moment_transparency_depth(float distance, uint depth_range) {
	vec2 range = unpackHalf2x16(depth_range);
	return clamp((log2(max(distance, 1e-6)) - range.x) / max(range.y - range.x, 1e-4) * 2.0 - 1.0, -1.0, 1.0);
}

float moment_transparency_absorbance(float alpha) {
	return -log(1.0 - clamp(alpha, 0.0, MOMENT_MAX_ALPHA));
}

// The part of the light from depth z that gets through all layers in front of it.
// The surface at z knows its own absorbance, which must not count against itself.
float moment_transparency_transmittance(vec4 moments, float absorbance, float z, float own_absorbance) {
	if (absorbance < 1e-6) {
		return 1.0;
	}

	// The blend keeps the matrix below invertible in spite of rounding.
	vec4 b = mix(moments / absorbance, vec4(0.0, 0.375, 0.0, 0.375), 5e-5);

	// Solve the 3x3 system of moments with a Cholesky decomposition: B * c = (1, z, z^2).
	float l21 = b.x;
	float l31 = b.y;
	float d22 = max(b.y - b.x * b.x, 1e-9);
	float l32_d22 = b.z - b.y * b.x;
	float l32 = l32_d22 / d22;
	float d33 = max(b.w - b.y * b.y - l32 * l32_d22, 1e-9);

	vec3 c = vec3(1.0, z, z * z);
	c.y -= l21;
	c.z -= l31 + l32 * c.y;
	c.y /= d22;
	c.z /= d33;
	c.y -= l32 * c.z;
	c.x -= l21 * c.y + l31 * c.z;

	// The roots of the polynomial are the other two depths of the only distribution on three points
	// that has these moments and includes z.
	float inv = 1.0 / (abs(c.z) < 1e-12 ? 1e-12 : c.z);
	float p = c.y * inv;
	float q = c.x * inv;
	float root = sqrt(max(p * p * 0.25 - q, 0.0));
	float z1 = -p * 0.5 - root;
	float z2 = -p * 0.5 + root;

	// The quadratic polynomial that is 1 at the depths in front of z and 0 at those behind it.
	// The layer at z itself counts half, halfway between the lowest and highest possible result.
	const float own_part = 0.5;
	float f1 = z1 < z ? 1.0 : 0.0;
	float f2 = z2 < z ? 1.0 : 0.0;
	float f01 = (f1 - own_part) / (z1 - z == 0.0 ? 1e-9 : z1 - z);
	float f12 = (f2 - f1) / max(z2 - z1, 1e-9);
	float f012 = (f12 - f01) / (z2 - z == 0.0 ? 1e-9 : z2 - z);

	// Its mean: own_part + f01 * (x - z) + f012 * (x - z) * (x - z1).
	float in_front = own_part + f01 * (b.x - z) + f012 * (b.y - (z + z1) * b.x + z * z1);
	return exp(-max(absorbance * clamp(in_front, 0.0, 1.0) - own_part * own_absorbance, 0.0));
}
