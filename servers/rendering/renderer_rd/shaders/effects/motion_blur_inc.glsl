layout(push_constant, std430) uniform Params {
	mat4 reprojection;

	ivec2 size; // Of the picture that is blurred.
	ivec2 source_size; // Of the depth and the motion.

	int tile_size;
	int samples;
	float exposure; // From the way of a frame to half of the way while the shutter is open.
	float camera_motion;

	float longest;
	float depth_scale;
	float depth_offset;
	uint frame; // The highest bit says that the camera is orthogonal.
}
params;
