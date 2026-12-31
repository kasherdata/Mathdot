#[compute]
#version 450
// Copies depth and movement into pictures of our own, which stay as they are until the frame is shown, and fills in the
// movement of the sky, which the engine leaves empty, from the camera's own movement.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2D depth_picture;
layout(set = 0, binding = 1) uniform sampler2D velocity_picture;
layout(r32f, set = 0, binding = 2) uniform restrict writeonly image2D depth_out;
layout(rgba16f, set = 0, binding = 3) uniform restrict writeonly image2D motion_out;

layout(push_constant, std430) uniform Params {
	mat4 back; // from this picture's screen position to the last one's
	ivec2 size;
	ivec2 pad;
}
params;

void main() {
	ivec2 at = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(at, params.size))) {
		return;
	}
	float depth = texelFetch(depth_picture, at, 0).r;
	vec2 velocity = texelFetch(velocity_picture, at, 0).rg;
	if (depth <= 0.0 || all(lessThanEqual(velocity, vec2(-0.99)))) {
		vec2 uv = (vec2(at) + 0.5) / vec2(params.size);
		vec4 before = params.back * vec4(uv * 2.0 - 1.0, depth, 1.0);
		velocity = before.xy / before.w * 0.5 + 0.5 - uv;
	}
	imageStore(depth_out, at, vec4(depth));
	imageStore(motion_out, at, vec4(velocity, 0.0, 0.0));
}
