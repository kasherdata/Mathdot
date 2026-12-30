#version 450
// Writes the maps that the surface shader reads: where each point moves, how steep the
// surface is, how much steepness squared a wider pixel would hide, and foam that lingers.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0, rgba32f) uniform restrict readonly image2DArray spectrum;
layout(set = 0, binding = 1, r32f) uniform restrict image2DArray foam;
layout(set = 0, binding = 2, rgba16f) uniform restrict writeonly image2DArray displacement;
layout(set = 0, binding = 3, rgba16f) uniform restrict writeonly image2DArray slopes;

layout(push_constant, std430) uniform Params {
	vec4 steepness; // Usual steepness of each tile.
	float choppiness;
	float foam_level; // How many times the usual fold it takes until a wave breaks.
	float foam_keep; // Share of the foam that is left after this step.
	float pad;
}
params;

void main() {
	ivec3 cell = ivec3(gl_GlobalInvocationID);
	vec4 a = imageLoad(spectrum, ivec3(cell.xy, cell.z * 2));
	vec4 b = imageLoad(spectrum, ivec3(cell.xy, cell.z * 2 + 1));

	float c = params.choppiness;
	vec3 move = vec3(a.x * c, a.y, a.z * c);
	float dxz = a.w * c;
	vec2 stretch = vec2(1.0) + b.zw * c;
	vec2 slope = b.xy / max(stretch, vec2(0.35));

	// The surface folds where this determinant gets small. That is where waves break.
	float fold = stretch.x * stretch.y - dxz * dxz;
	// Its spread is about the steepness times the choppiness, so a share of the sea can be asked for.
	float usual = max(params.steepness[cell.z] * c, 1e-4);
	float fresh = clamp(((1.0 - fold) / usual - params.foam_level) * 1.6, 0.0, 1.0);
	float old = imageLoad(foam, cell).r * params.foam_keep;
	float now = max(old, fresh);
	imageStore(foam, cell, vec4(now));

	imageStore(displacement, cell, vec4(move, 1.0));
	imageStore(slopes, cell, vec4(slope, dot(slope, slope), now));
}
