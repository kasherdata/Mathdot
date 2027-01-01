extends RefCounted
## The three small jobs around AMD's step. They are compiled when they are first needed, so a game can't be
## exported without them.

const FILL_MOTION := """#version 450
// Copies Godot's movement picture and fills in the places it leaves empty (the sky), using
// only the camera's own movement.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2D depth_picture;
layout(set = 0, binding = 1) uniform sampler2D velocity_picture;
layout(rgba16f, set = 0, binding = 2) uniform restrict writeonly image2D motion_picture;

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
	imageStore(motion_picture, at, vec4(velocity, 0.0, 0.0));
}
"""

const MARKER := """#version 450
// The marker job the FSR 4 plugin looks for and replaces with AMD's work. Naming the four
// pictures here makes Godot get them ready. If the plugin lets it through, it does a plain,
// soft enlargement instead, so there is always a picture.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2D colour_picture;
layout(set = 0, binding = 1) uniform sampler2D depth_picture;
layout(set = 0, binding = 2) uniform sampler2D motion_picture;
layout(rgba16f, set = 0, binding = 3) uniform restrict writeonly image2D output_picture;

void main() {
	ivec2 at = ivec2(gl_GlobalInvocationID.xy);
	ivec2 size = imageSize(output_picture);
	if (gl_WorkGroupID.z > 0u || any(greaterThanEqual(at, size))) {
		return;
	}
	vec2 uv = (vec2(at) + 0.5) / vec2(size);
	vec4 colour = textureLod(colour_picture, uv, 0.0);
	// Read the other two as well, or the shader compiler would drop them.
	colour.a += 0.0000001 * (textureLod(depth_picture, uv, 0.0).r + textureLod(motion_picture, uv, 0.0).r);
	imageStore(output_picture, at, colour);
}
"""

const FINISH := """#version 450
// A last touch after FSR 4: very fine noise, about one step of the screen's own colours, so
// dark smooth areas (fog, night sky, vault shadows) don't break up into visible stripes.
// Godot has this built in as "debanding", but it is lost when FSR 4 takes over the screen.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(rgba16f, set = 0, binding = 0) uniform restrict image2D picture;

layout(push_constant, std430) uniform Params {
	ivec2 size;
	uint turn; // changes every picture, so the noise never sits still
	float strength; // 1 = one colour step
}
params;

// Interleaved gradient noise (Jimenez 2014): spreads evenly, no clumps.
float noise(vec2 at) {
	return fract(52.9829189 * fract(dot(at, vec2(0.06711056, 0.00583715))));
}

void main() {
	ivec2 at = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(at, params.size))) {
		return;
	}
	vec4 colour = max(imageLoad(picture, at), vec4(0.0));
	float offset = float(params.turn % 64u) * 5.588238;
	vec3 grain = vec3(noise(vec2(at) + offset), noise(vec2(at) + offset + 17.0),
			noise(vec2(at) + offset + 41.0)) - 0.5;
	// One screen step (1/255) worth of light: screens show roughly light to the power 1/2.2.
	vec3 step_size = 2.2 / 255.0 * pow(colour.rgb, vec3(1.0 - 1.0 / 2.2)) + 0.000002;
	colour.rgb = max(colour.rgb + grain * step_size * params.strength, vec3(0.0));
	imageStore(picture, at, colour);
}
"""
