#[compute]
#version 450
// Keeps the finished picture as it is before the interface is drawn on it.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2D picture;
layout(rgba8, set = 0, binding = 1) uniform restrict writeonly image2D kept;

layout(push_constant, std430) uniform Params {
	ivec2 size;
	int linear_light; // 1: the picture is stored as light (HDR 2D), the screen's is not
	int pad;
}
params;

void main() {
	ivec2 at = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(at, params.size))) { // the spare pixels of a full-screen window
		imageStore(kept, at, vec4(0.0, 0.0, 0.0, 1.0));
		return;
	}
	vec3 color = texelFetch(picture, at, 0).rgb;
	if (params.linear_light == 1) {
		color = clamp(color, vec3(0.0), vec3(1.0));
		color = mix(1.055 * pow(color, vec3(1.0 / 2.4)) - 0.055, 12.92 * color, lessThan(color, vec3(0.0031308)));
	}
	imageStore(kept, at, vec4(color, 1.0));
}
