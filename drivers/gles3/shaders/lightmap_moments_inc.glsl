// Decodes directional lightmaps that store the moments of the incoming light: l0 is its sum divided by 4 * PI,
// and rx, ry and rz are the mean direction it comes from, for each color channel.

// How much light a surface gets from the smoothest distribution of light with that mean direction.
// mu is the cosine between the mean direction and the normal.
highp vec3 lightmap_moment_response(highp vec3 k, highp vec3 mu) {
	highp vec3 k2 = k * k;
	highp vec3 mu2 = mu * mu;
	highp vec3 d = max(1.0 - k2 + k2 * mu2, vec3(1e-6));
	highp vec3 d3 = d * sqrt(d);
	highp vec3 sum = 3.0 + 6.0 * k2 * (2.0 * mu2 - 1.0) + k2 * k2 * (3.0 - 12.0 * mu2 + 8.0 * mu2 * mu2);
	return (sum + 8.0 * k * mu * d3) / (4.0 * (3.0 + k2) * d3);
}

// A texel only receives light from its own side. So for the normal of the surface itself, the cosine of the mean direction
// gives the exact result. Normals close to it are corrected by the same factor.
highp vec3 lightmap_moment_light(highp vec3 l0, highp vec3 rx, highp vec3 ry, highp vec3 rz, highp vec3 normal, highp vec3 surface_normal) {
	highp vec3 len = sqrt(rx * rx + ry * ry + rz * rz);
	highp vec3 inv_len = 1.0 / max(len, vec3(1e-5));
	highp vec3 rho = min(len, vec3(0.99));
	highp vec3 k = 3.0 * rho / (2.0 + sqrt(4.0 - 3.0 * rho * rho));
	highp vec3 flat_cosine = rx * surface_normal.x + ry * surface_normal.y + rz * surface_normal.z;
	highp vec3 bumpy = lightmap_moment_response(k, clamp((rx * normal.x + ry * normal.y + rz * normal.z) * inv_len, vec3(-1.0), vec3(1.0)));
	highp vec3 flat_response = lightmap_moment_response(k, clamp(flat_cosine * inv_len, vec3(-1.0), vec3(1.0)));
	highp float fade = max(dot(normal, surface_normal), 0.0);
	fade *= fade;
	fade *= fade;
	return 4.0 * l0 * bumpy * mix(vec3(1.0), max(flat_cosine, vec3(0.0)) / max(flat_response, vec3(1e-4)), fade);
}
