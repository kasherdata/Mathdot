extends Node3D
## Polished floors under a soft light panel. Arguments after "--":
##   case=strips   strips of metal with roughness 0.1 to 0.7, seen flat
##   case=hall     stone tiles and brass in front of a tall window light
##   mode=godot    lit by Godot's area light
##   mode=truth    lit by adding up many mirror directions instead (exact GGX, no table; strips only)
##   out=picture.png

var args := {"case": "strips", "mode": "godot", "out": "", "height": "1.6", "frames": "6", "energy": "1"}

const TRUTH := "shader_type spatial;
render_mode unshaded, shadows_disabled;
uniform float roughness;
uniform vec3 light_at;
uniform vec2 light_half;
uniform float brightness;
varying vec3 world;
void vertex() { world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float radical(uint i) { i = (i << 16u) | (i >> 16u); i = ((i & 0x55555555u) << 1u) | ((i & 0xAAAAAAAAu) >> 1u); i = ((i & 0x33333333u) << 2u) | ((i & 0xCCCCCCCCu) >> 2u); i = ((i & 0x0F0F0F0Fu) << 4u) | ((i & 0xF0F0F0F0u) >> 4u); i = ((i & 0x00FF00FFu) << 8u) | ((i & 0xFF00FF00u) >> 8u); return float(i) * 2.3283064365386963e-10; }
void fragment() {
	vec3 v = normalize(CAMERA_POSITION_WORLD - world);
	float a = roughness * roughness;
	vec3 vh = normalize(vec3(a * v.x, a * v.z, v.y));
	vec3 t1 = normalize(vec3(-vh.y, vh.x, 0.0));
	vec3 t2 = cross(vh, t1);
	float sum = 0.0;
	for (uint i = 0u; i < 2048u; i++) {
		float r = sqrt((float(i) + 0.5) / 2048.0);
		float phi = 6.2831853 * radical(i);
		float x = r * cos(phi);
		float y = r * sin(phi);
		float s = 0.5 * (1.0 + vh.z);
		y = (1.0 - s) * sqrt(1.0 - x * x) + s * y;
		vec3 n = x * t1 + y * t2 + sqrt(max(0.0, 1.0 - x * x - y * y)) * vh;
		vec3 hs = normalize(vec3(a * n.x, a * n.y, max(0.0, n.z)));
		vec3 h = vec3(hs.x, hs.z, hs.y);
		vec3 l = reflect(-v, h);
		if (l.y <= 0.0 || l.z >= 0.0) continue;
		vec3 hit = world + l * ((light_at.z - world.z) / l.z);
		if (any(greaterThan(abs(hit.xy - light_at.xy), light_half))) continue;
		float lambda_l = 0.5 * (sqrt(1.0 + a * a * (1.0 - l.y * l.y) / (l.y * l.y)) - 1.0);
		float lambda_v = 0.5 * (sqrt(1.0 + a * a * (1.0 - v.y * v.y) / (v.y * v.y)) - 1.0);
		sum += (0.04 + 0.96 * pow(1.0 - max(dot(v, h), 0.0), 5.0)) * (1.0 + lambda_v) / (1.0 + lambda_v + lambda_l);
	}
	ALBEDO = vec3(3.0 * sum / 2048.0 * brightness);
}"

func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		args[parts[0]] = parts[1]
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color.BLACK
	environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	call("_" + args.case, environment)
	for i in int(args.frames):
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(args.out)
	get_tree().quit()

func _mesh(mesh: Mesh, material: Material, at: Vector3) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position = at
	add_child(node)
	return node

func _panel(at: Vector3, size: Vector2, energy: float, glow: float, color := Color.WHITE) -> void:
	var light := AreaLight3D.new()
	light.area_size = size
	light.area_normalize_energy = false
	light.light_energy = energy
	light.light_color = color
	light.area_range = 1000.0
	light.area_attenuation = 2.0
	light.rotation.y = PI
	light.position = at
	add_child(light)
	var quad := QuadMesh.new()
	quad.size = size
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = color * glow
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mesh(quad, material, at)

func _strips(_environment: Environment) -> void:
	var camera := Camera3D.new()
	add_child(camera)
	camera.look_at_from_position(Vector3(0, float(args.height), 6), Vector3(0, 0.6, -2))
	camera.fov = 50
	_panel(Vector3(0, 1.6, -5), Vector2(8, 1.6), float(args.energy), 1.0)
	for i in 7:
		var plane := PlaneMesh.new()
		plane.size = Vector2(1.35, 12)
		var rough := 0.1 + 0.1 * i
		var material: Material
		if args.mode == "truth":
			material = ShaderMaterial.new()
			material.shader = Shader.new()
			material.shader.code = TRUTH
			material.set_shader_parameter("roughness", rough)
			material.set_shader_parameter("light_at", Vector3(0, 1.6, -5))
			material.set_shader_parameter("light_half", Vector2(4, 0.8))
			material.set_shader_parameter("brightness", 1.0)
		else:
			material = StandardMaterial3D.new()
			material.albedo_color = Color(0.04, 0.04, 0.04).linear_to_srgb()
			material.metallic = 1.0
			material.roughness = rough
		_mesh(plane, material, Vector3((i - 3) * 1.4, 0, 1))

func _hall(environment: Environment) -> void:
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.5, 0.55, 0.65)
	environment.ambient_light_energy = 0.15
	environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	var camera := Camera3D.new()
	add_child(camera)
	camera.fov = 55
	camera.look_at_from_position(Vector3(0, 1.7, 7), Vector3(0, 1.0, -2))
	var colors := [Color(1.0, 0.35, 0.2), Color(1.0, 0.8, 0.35), Color(0.3, 0.6, 1.0)]
	for i in 3:
		_panel(Vector3(-3.2 + 3.2 * i, 2.2, -5), Vector2(1.5, 2.6), float(args.energy), 1.0, colors[i])
	# Polished tiles, some smoother than others, and a rough wall.
	for x in 12:
		for z in 14:
			var tile := BoxMesh.new()
			tile.size = Vector3(0.98, 0.1, 0.98)
			var material := StandardMaterial3D.new()
			material.albedo_color = Color(0.16, 0.14, 0.13) if (x + z) % 2 else Color(0.32, 0.3, 0.28)
			material.roughness = 0.3 if (x + z) % 2 else 0.42
			_mesh(tile, material, Vector3(x - 5.5, -0.05, 6.5 - z))
	var wall := BoxMesh.new()
	wall.size = Vector3(14, 5, 0.2)
	var plaster := StandardMaterial3D.new()
	plaster.albedo_color = Color(0.4, 0.37, 0.33)
	_mesh(wall, plaster, Vector3(0, 2.5, -5.15))
	for i in 4:
		var ball := SphereMesh.new()
		ball.radius = 0.4
		ball.height = 0.8
		var metal := StandardMaterial3D.new()
		metal.albedo_color = Color(0.9, 0.7, 0.4)
		metal.metallic = 1.0
		metal.roughness = 0.15 + 0.12 * i
		_mesh(ball, metal, Vector3(-2.4 + 1.6 * i, 0.4, 1.5))
