#[compute]
#version 450
// Reads one spot of each of the three pictures. That makes the engine put them into the state "readable by the card's
// programs" as its last step with them, which is how AMD's code expects them.

layout(local_size_x = 1, local_size_y = 1, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2D depth_picture;
layout(set = 0, binding = 1) uniform sampler2D motion_picture;
layout(set = 0, binding = 2) uniform sampler2D kept_picture;
layout(rgba8, set = 0, binding = 3) uniform restrict writeonly image2D nothing;

void main() {
	imageStore(nothing, ivec2(0), texelFetch(depth_picture, ivec2(0), 0) + texelFetch(motion_picture, ivec2(0), 0) + texelFetch(kept_picture, ivec2(0), 0));
}
