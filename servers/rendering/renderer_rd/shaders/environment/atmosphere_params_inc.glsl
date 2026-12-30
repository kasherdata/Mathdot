// Shared by the atmosphere's compute passes, the sky and the scene shader.
// Distances are kilometers unless a comment says otherwise. Must match AtmosphereRD::ParamsUBO.

struct AtmosphereParams {
	// Camera basis and the four projection numbers that sky.glsl uses too.
	vec4 cam_basis[3];
	vec4 projection;
	vec4 prev_cam_basis[3];
	vec4 prev_projection;
	vec4 camera; // xz: world position, y: height over the ground, w: kilometers per world unit.
	vec4 prev_camera;

	vec4 sun_direction; // To the sun. w: cosine of the drawn disk's radius.
	vec4 sun_illuminance; // On top of the atmosphere, in the scene's units. w: brightness of the sun's disk.

	vec4 rayleigh; // rgb: scattering, w: scale height.
	vec4 aerosol_scatter; // rgb: scattering, w: scale height.
	vec4 aerosol_extinction; // rgb: extinction, w: forward scattering.
	vec4 haze_scatter; // rgb: scattering, w: scale height.
	vec4 haze_extinction; // rgb: extinction, w: forward scattering.
	vec4 ozone; // rgb: absorption, w: world height of the ground, in world units.
	vec4 ground; // rgb: albedo, w: radius of the planet.

	vec4 cloud_layer; // x: base, y: top, z: coverage, w: extinction.
	vec4 cloud_shape; // x: size of the shape noise, y: size of the weather map, z: erosion, w: size of the detail noise.
	vec4 cloud_motion; // xz: offset by the wind, y: farthest distance, w: anvil or flat (0) to tall (1).

	vec4 cloud_shadow; // xz: center, y: half size, w: strength.
	vec4 aerial; // x: farthest distance, y: brightness for the scene shader, z: clouds have a buffer, w: haze on objects is on.
	vec4 night; // rgb: faint light of the night sky.
	vec4 frame; // x: frame number, y: share of the new frame, z: steps through the clouds, w: steps to the sun.
};
