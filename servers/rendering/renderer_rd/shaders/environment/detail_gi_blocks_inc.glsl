// Where the light that arrives at blocks of 2x2x2 of SDFGI's voxels is kept. Written by detail_gi.glsl, read by sdfgi_direct_light.glsl.
// A block keeps its place in the texture when the cascade moves along with the camera. The place wraps around, and
// a tag in the alpha channel tells apart the blocks that take turns there.

const int BLOCKS = 64; // Along each side of a cascade.
const float BLOCK_MAX_FRAMES = 64.0;

ivec3 block_of_voxel(ivec3 voxel, ivec3 probe_world_offset, int probe_axis_size) {
	return (probe_world_offset * (BLOCKS * 2 / (probe_axis_size - 1)) + voxel) >> 1;
}

ivec3 block_texel(ivec3 block, uint face, uint cascade) {
	return (block & (BLOCKS - 1)) + ivec3(int(face), 0, int(cascade)) * BLOCKS;
}

float block_tag(ivec3 block) {
	ivec3 tile = block >> 6;
	return float((tile.x + tile.y * 3 + tile.z * 9) & 15) * BLOCK_MAX_FRAMES;
}

// How many rays are in the average. 0 when it belongs to another block.
float block_frames(float alpha, float tag) {
	float frames = alpha - tag;
	return frames >= 1.0 && frames < BLOCK_MAX_FRAMES ? frames : 0.0;
}

// Where the surface in a voxel faces, going by the distances around it. Zero for thin sheets, which are open on both sides.
vec3 voxel_normal(uint cascade, ivec3 voxel, vec3 grid_size) {
	vec3 center = (vec3(voxel) + 0.5) / grid_size;
	vec2 e = vec2(1.5 / grid_size.x, 0.0);
	vec3 n = vec3(
			textureLod(sampler3D(sdf_cascades[cascade], linear_sampler), center + e.xyy, 0.0).r - textureLod(sampler3D(sdf_cascades[cascade], linear_sampler), center - e.xyy, 0.0).r,
			textureLod(sampler3D(sdf_cascades[cascade], linear_sampler), center + e.yxy, 0.0).r - textureLod(sampler3D(sdf_cascades[cascade], linear_sampler), center - e.yxy, 0.0).r,
			textureLod(sampler3D(sdf_cascades[cascade], linear_sampler), center + e.yyx, 0.0).r - textureLod(sampler3D(sdf_cascades[cascade], linear_sampler), center - e.yyx, 0.0).r) * 255.0;
	float slope = dot(n, n);
	return slope > 0.25 ? n * inversesqrt(slope) : vec3(0.0);
}
