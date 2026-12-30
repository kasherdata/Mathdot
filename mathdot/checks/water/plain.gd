extends RefCounted


static func make(meters: float) -> StandardMaterial3D:
	var noise := FastNoiseLite.new()
	noise.frequency = 0.012
	noise.fractal_octaves = 4
	var bumps := NoiseTexture2D.new()
	bumps.width = 512
	bumps.height = 512
	bumps.seamless = true
	bumps.as_normal_map = true
	bumps.bump_strength = 6.0
	bumps.noise = noise
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.05, 0.24, 0.3, 0.78)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.roughness = 0.08
	m.normal_enabled = true
	m.normal_scale = 0.6
	m.normal_texture = bumps
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE / meters
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m
