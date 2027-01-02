extends Node3D
## Stock fixture-only acceptance; no FEM, no fake positions, no screenshots.
const FIXTURE_SHA:="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
const FIXTURE:="res://fixture-4.json"
const STEPS:=252
var volume_nodes:=PackedVector3Array()
var tetrahedra:=PackedInt32Array()
var boundary:=PackedInt32Array()
var cap_nodes:=PackedInt32Array()
var skin_to_volume:=PackedInt32Array()
var skin_faces:=PackedInt32Array()
var owner_per_node:=PackedInt32Array()
var owner_tag:int
var pad_mesh:MeshInstance3D
var holder:StaticBody3D
var upper_plate:StaticBody3D
var holder_shape:CollisionShape3D
var upper_shape:CollisionShape3D
var camera:Camera3D
var rows:Array=[]
var max_repr_error:=0.0
var max_corner_error:=0.0
func need(ok:bool,message:String)->bool:
	if not ok:
		push_error("FRONT_FIXTURE_REFUSED "+message)
		get_tree().quit(2)
	return ok
func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	if not need(args==PackedStringArray(["check"]),"fixture-only; expected -- check"):return
	if not need(load_source(),"pinned geometry"):return
	build_scene()
	if not need(validate_shapes(),"actual holder/plate identity"):return
	for i in STEPS:
		var t:=float(i+1)/60.0
		var nominal:=nominal_plane(t)
		var state:=set_plate_and_measure(nominal)
		if not need(not state.is_empty(),"actual represented plate"):return
		state["step"]=i+1;state["time_s"]=t
		rows.append(state)
	if not need(max_repr_error<1e-8 and max_corner_error<1e-8,"f32 plane rounding bound"):return
	if not need(absf(rows[119].nominal_bottom_m-.04)<1e-15 and absf(rows[179].nominal_bottom_m-.04)<1e-15 and absf(rows[251].nominal_bottom_m-.067)<1e-15,"nominal schedule identity"):return
	var output:=OS.get_environment("DOTS_ARTIFACT_DIR")
	if not output.is_empty():
		if not need(output.is_absolute_path() and DirAccess.make_dir_recursive_absolute(output)==OK,"absolute output"):return
		var path:=output.path_join("fixture-plane-schedule.json")
		if not need(not FileAccess.file_exists(path),"fresh receipt"):return
		var result:={"scope":"actual stock Godot scene geometry/owner/represented plane schedule only; no simulation or rendering","engine":Engine.get_version_info(),"fixture_sha256":FIXTURE_SHA,"owner_tag":owner_tag,"volume_nodes":volume_nodes.size(),"tets":tetrahedra.size()/4,"boundary_faces":boundary.size()/3,"skin_vertices":skin_to_volume.size(),"cap_nodes":cap_nodes.size(),"holder":body_info(holder,holder_shape),"plate":body_info(upper_plate,upper_shape),"max_exact_represented_plane_vs_nominal_m":max_repr_error,"max_float_corner_vs_nominal_m":max_corner_error,"rows":rows}
		var f:=FileAccess.open(path,FileAccess.WRITE)
		if not need(f!=null,"receipt file"):return
		f.store_string(JSON.stringify(result,"\t",true,true));f.close()
	print("FRONT_NATIVE_FIXTURE_CHECK owner=",owner_tag," volume=",volume_nodes.size()," tetrahedra=",tetrahedra.size()/4," skin=",skin_to_volume.size()," boundary=",boundary.size()/3," frames=",rows.size()," represented_error=",max_repr_error," corner_error=",max_corner_error)
	get_tree().quit(0)

func load_source()->bool:
	if FileAccess.get_sha256(FIXTURE)!=FIXTURE_SHA:return false
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(FIXTURE))
	owner_tag=int(d["owner"])
	if owner_tag!=104:return false
	for p in d["v"]:
		var v:=Vector3(p[0],p[1],p[2])
		if not v.is_finite() or v.z<0 or absf(v.x-float(p[0]))>1e-15 or absf(v.y-float(p[1]))>1e-15 or absf(v.z-float(p[2]))>1e-15:
			print("vertex parse",p,v); return false
		volume_nodes.append(v);owner_per_node.append(owner_tag)
	for f in d["tets"]:
		if f.size()!=4:return false
		for j in f:tetrahedra.append(int(j))
	for f in d["boundary"]:
		if f.size()!=3:return false
		for j in f:boundary.append(int(j))
	for j in d["cap"]:cap_nodes.append(int(j))
	for j in d["skin"]:skin_to_volume.append(int(j))
	if volume_nodes.size()!=405 or tetrahedra.size()!=1536*4 or boundary.size()!=512*3 or cap_nodes.size()!=81 or skin_to_volume.size()!=258:return false
	var inverse:Dictionary={}
	for i in skin_to_volume.size():
		var j:=skin_to_volume[i]
		if j<0 or j>=volume_nodes.size() or inverse.has(j):return false
		inverse[j]=i
	for i in range(0,boundary.size(),3):
		for k in [0,2,1]: # Godot clockwise; original volume boundary outward RH.
			var j:=boundary[i+k]
			if not inverse.has(j):return false
			skin_faces.append(inverse[j])
	for j in cap_nodes:
		if not inverse.has(j) or volume_nodes[j].z!=0.0:return false
	for i in range(0,tetrahedra.size(),4):
		var a:=volume_nodes[tetrahedra[i]]
		var b:=volume_nodes[tetrahedra[i+1]]
		var c:=volume_nodes[tetrahedra[i+2]]
		var e:=volume_nodes[tetrahedra[i+3]]
		if (b-a).dot((c-a).cross(e-a))<=0:return false
	return true

# Exact original nonlinear time schedule; no prerecorded position data.
func smooth(a:float,b:float,t:float)->float:
	var u:=clampf((t-a)/(b-a),0.0,1.0)
	return u*u*(3.0-2.0*u)
func nominal_plane(t:float)->float:
	return .065+.002-.027*(smooth(.3,2.0,t)-smooth(3.0,4.2,t))

func matte(c:Color)->StandardMaterial3D:
	var m:=StandardMaterial3D.new();m.albedo_color=c;m.roughness=.78;return m

func actual_box(name_str:String,dim:Vector3,center:Vector3,material:StandardMaterial3D)->StaticBody3D:
	var body:=StaticBody3D.new()
	body.name=name_str
	body.collision_layer=1;body.collision_mask=1
	add_child(body)
	body.position=center
	var shape_node:=CollisionShape3D.new()
	var shape:=BoxShape3D.new();shape.size=dim
	shape_node.shape=shape;body.add_child(shape_node)
	var visible_mesh:=MeshInstance3D.new()
	var mesh:=BoxMesh.new();mesh.size=shape.size
	visible_mesh.mesh=mesh;visible_mesh.material_override=material;body.add_child(visible_mesh)
	body.force_update_transform();shape_node.force_update_transform()
	return body

func make_skin_mesh()->ArrayMesh:
	var positions:=PackedVector3Array()
	for j in skin_to_volume:positions.append(volume_nodes[j])
	var normals:=PackedVector3Array();normals.resize(positions.size())
	for i in range(0,skin_faces.size(),3):
		var a:=skin_faces[i];var b:=skin_faces[i+1];var c:=skin_faces[i+2]
		var n:=(positions[c]-positions[a]).cross(positions[b]-positions[a])
		normals[a]+=n;normals[b]+=n;normals[c]+=n
	for i in normals.size():normals[i]=normals[i].normalized()
	var a:Array=[];a.resize(Mesh.ARRAY_MAX);a[Mesh.ARRAY_VERTEX]=positions;a[Mesh.ARRAY_NORMAL]=normals;a[Mesh.ARRAY_INDEX]=skin_faces
	var m:=ArrayMesh.new();m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	return m

func build_scene()->void:
	# Source coordinate system is unchanged: local +z is outward normal.
	# Display camera uses local +z as up, avoiding rotating physical objects.
	pad_mesh=MeshInstance3D.new();pad_mesh.name="NeutralN4IdentitySkin"
	pad_mesh.mesh=make_skin_mesh();pad_mesh.material_override=matte(Color(.60,.60,.60));add_child(pad_mesh)
	pad_mesh.set_meta("material_owner_tag",owner_tag)
	# Distinct body and shape RIDs; no collision geometry from pad is invented.
	holder=actual_box("RigidHolder",Vector3(.17,.17,.02),Vector3(0,0,-.01),matte(Color(.29,.29,.29)))
	holder_shape=holder.get_child(0)
	upper_plate=actual_box("FiniteUpperPlate",Vector3(.25,.25,.02),Vector3(0,0,.077),matte(Color(.42,.42,.42)))
	upper_shape=upper_plate.get_child(0)
	var env:=Environment.new();env.background_mode=Environment.BG_COLOR;env.background_color=Color(.075,.082,.09)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.ambient_light_color=Color(.85,.85,.85);env.ambient_light_energy=.42
	var world:=WorldEnvironment.new();world.environment=env;add_child(world)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-35,-40,0);sun.light_energy=.9;sun.shadow_enabled=true;add_child(sun)
	camera=Camera3D.new();camera.projection=Camera3D.PROJECTION_ORTHOGONAL;camera.size=.23;camera.near=.01;camera.far=3;add_child(camera)
	camera.position=Vector3(.34,-.32,.072);camera.look_at(Vector3(0,0,.035),Vector3(0,0,1));camera.current=true

func body_info(body:StaticBody3D,s:CollisionShape3D)->Dictionary:
	var bt:Transform3D=PhysicsServer3D.body_get_state(body.get_rid(),PhysicsServer3D.BODY_STATE_TRANSFORM)
	var st:=PhysicsServer3D.body_get_shape_transform(body.get_rid(),0)
	var raw:Variant=PhysicsServer3D.shape_get_data(s.shape.get_rid())
	var half:Vector3=s.shape.size*.5
	return {"node_name":str(body.name),"node_instance_id":body.get_instance_id(),"body_rid":body.get_rid().get_id(),"shape_rid":s.shape.get_rid().get_id(),"shape_instance_id":s.get_instance_id(),"shape_owner_id":body.shape_find_owner(0),"body_origin_m":[bt.origin.x,bt.origin.y,bt.origin.z],"body_basis_identity":bt.basis==Basis.IDENTITY,"shape_transform_identity":st==Transform3D.IDENTITY,"box_size_m":[s.shape.size.x,s.shape.size.y,s.shape.size.z],"server_shape_data":[raw.x,raw.y,raw.z] if raw is Vector3 else null,"half_extent_m":[half.x,half.y,half.z]}

func validate_shapes()->bool:
	if holder==upper_plate or holder.get_rid()==upper_plate.get_rid() or holder_shape.shape.get_rid()==upper_shape.shape.get_rid():return false
	for pair in [[holder,holder_shape],[upper_plate,upper_shape]]:
		var b:StaticBody3D=pair[0];var s:CollisionShape3D=pair[1]
		if PhysicsServer3D.body_get_shape_count(b.get_rid())!=1 or PhysicsServer3D.body_get_shape(b.get_rid(),0)!=s.shape.get_rid():return false
		if b.shape_owner_get_owner(b.shape_find_owner(0))!=s:return false
		if not s.shape is BoxShape3D or s.disabled or b.global_basis!=Basis.IDENTITY or s.transform!=Transform3D.IDENTITY:return false
		var info:=body_info(b,s)
		if not info.body_basis_identity or not info.shape_transform_identity or info.server_shape_data!=info.half_extent_m:return false
	var h:=body_info(holder,holder_shape)
	if h.body_origin_m[2]+h.half_extent_m[2]!=0.0:return false
	var arrays:=pad_mesh.mesh.surface_get_arrays(0)
	var vertices:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
	if pad_mesh.transform!=Transform3D.IDENTITY or vertices.size()!=skin_to_volume.size() or arrays[Mesh.ARRAY_INDEX]!=skin_faces:return false
	for i in skin_to_volume.size():
		if vertices[i]!=volume_nodes[skin_to_volume[i]]:return false
	return true

func set_plate_and_measure(nominal_bottom:float)->Dictionary:
	# Setter uses nominal double center, quantized to Godot Vector3.
	upper_plate.set_global_position(Vector3(0,0,nominal_bottom+.01))
	upper_plate.force_update_transform()
	var p:=body_info(upper_plate,upper_shape)
	var bt:Transform3D=PhysicsServer3D.body_get_state(upper_plate.get_rid(),PhysicsServer3D.BODY_STATE_TRANSFORM)
	if bt!=upper_plate.global_transform or not p.body_basis_identity or not p.shape_transform_identity:return {}
	# Exact binary64 subtraction of binary32 representations, not subtracting
	# before conversion to engine center and half thickness. Both raw encodings
	# are logged for native binding selection, never silently interchanged.
	var center_z:float=p.body_origin_m[2]
	var half_z:float=p.half_extent_m[2]
	var represented:float=center_z-half_z
	var corner_z:float=(bt*Vector3(0,0,-half_z)).z
	max_repr_error=maxf(max_repr_error,absf(represented-nominal_bottom))
	max_corner_error=maxf(max_corner_error,absf(corner_z-nominal_bottom))
	return {"nominal_bottom_m":nominal_bottom,"actual_body_center_z_m":center_z,"actual_server_half_extent_z_m":half_z,"exact_difference_of_represented_components_m":represented,"float32_transformed_corner_z_m":corner_z,"represented_minus_nominal_m":represented-nominal_bottom,"corner_minus_nominal_m":corner_z-nominal_bottom}

# Future private host call inputs. No actual invocation is made until binding
# lands and linked engine independently verifies it. Paths target actual
# CollisionShape3D nodes with distinct StaticBody3D parents.
func native_start_inputs(host:Node)->Array:
	return [host.get_path_to(pad_mesh),host.get_path_to(holder_shape),host.get_path_to(upper_shape),FileAccess.get_file_as_string(FIXTURE)]
