extends RefCounted
# Opt-in trusted owner; this is not a generic Godot scene auditor/security boundary.
const SIZE:=Vector2i(256,192)
const LIMIT:=Vector2i(256,192)
var full:SubViewport
var crop:SubViewport
var composition:SubViewport
var compositor:ShaderMaterial
var structure_revision:=1
var placement_revision:=1
var structure_sealed:=-1
var placement_sealed:=-1
var structure_validations:=0
var placement_validations:=0
var fast_calls:=0
var rect:=Rect2i()
var changed_reason:=""
var enabled_now:=false
var configured:=false

func create_views(root:Node,owned_contract:bool)->bool:
	if not owned_contract or configured:
		return false
	composition=SubViewport.new()
	composition.size=SIZE
	composition.disable_3d=true
	composition.use_hdr_2d=false
	composition.transparent_bg=false
	composition.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	root.add_child(composition)
	RenderingServer.viewport_set_measure_render_time(composition.get_viewport_rid(),true)
	full=child_view(SIZE,true)
	crop=child_view(Vector2i(128,96),false)
	crop.world_3d=full.find_world_3d()
	var panel:=ColorRect.new()
	panel.size=Vector2(SIZE)
	panel.color=Color.WHITE
	panel.mouse_filter=Control.MOUSE_FILTER_IGNORE
	compositor=ShaderMaterial.new()
	var shader:=Shader.new()
	shader.code="shader_type canvas_item; render_mode unshaded, blend_disabled; uniform sampler2D baseline_tex:filter_nearest,repeat_disable; uniform sampler2D crop_tex:filter_nearest,repeat_disable; uniform ivec2 origin; uniform ivec2 extent; uniform bool enable_crop=false; float decode(float x){return x<=0.04045?x/12.92:pow((x+0.055)/1.055,2.4);} float encode(float x){return x<=0.0031308?12.92*x:1.055*pow(x,1.0/2.4)-0.055;} void fragment(){ivec2 p=ivec2(floor(UV*vec2(256.0,192.0))); vec4 b=texelFetch(baseline_tex,p,0); ivec2 q=p-origin; if(enable_crop && all(greaterThanEqual(q,ivec2(0))) && all(lessThan(q,extent))){vec3 v=vec3(0.0); for(int j=0;j<4;j++){for(int i=0;i<4;i++){vec3 a=texelFetch(crop_tex,q*4+ivec2(i,j),0).rgb; v+=vec3(decode(a.r),decode(a.g),decode(a.b));}} v/=16.0; COLOR=vec4(encode(v.r),encode(v.g),encode(v.b),b.a);}else{COLOR=b;}}"
	compositor.shader=shader
	compositor.set_shader_parameter("baseline_tex",full.get_texture())
	compositor.set_shader_parameter("crop_tex",crop.get_texture())
	panel.material=compositor
	composition.add_child(panel)
	configured=true
	bypass()
	return true

func child_view(dim:Vector2i,own:bool)->SubViewport:
	var v:=SubViewport.new()
	v.size=dim
	v.own_world_3d=own
	v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	v.scaling_3d_mode=Viewport.SCALING_3D_MODE_BILINEAR
	v.scaling_3d_scale=1.0
	v.msaa_3d=Viewport.MSAA_DISABLED
	v.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	v.use_taa=false
	v.use_hdr_2d=false
	composition.add_child(v)
	RenderingServer.viewport_set_measure_render_time(v.get_viewport_rid(),true)
	return v

func bypass()->void:
	if configured:
		compositor.set_shader_parameter("enable_crop",false)
		crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
	enabled_now=false

func begin_structure(reason:String)->void:
	structure_revision+=1
	placement_revision+=1
	changed_reason=reason
	bypass()

func begin_placement(reason:String)->void:
	placement_revision+=1
	changed_reason=reason
	bypass()

func structure_dirty()->bool:
	return not configured or structure_sealed!=structure_revision

func seal_structure(validate:Callable)->bool:
	bypass()
	if not configured:
		return false
	var ticket:=structure_revision
	var pticket:=placement_revision
	structure_validations+=1
	var ok:bool=validate.call()
	if not ok or ticket!=structure_revision or pticket!=placement_revision:
		structure_sealed=-1
		return false
	structure_sealed=ticket
	return true

func seal_placement(candidate:Rect2i,validate:Callable)->bool:
	bypass()
	if structure_dirty() or candidate.size.x<=0 or candidate.size.y<=0 or not Rect2i(Vector2i.ZERO,SIZE).encloses(candidate) or candidate.size.x*4>LIMIT.x or candidate.size.y*4>LIMIT.y:
		return false
	var ticket:=placement_revision
	var sticket:=structure_revision
	placement_validations+=1
	var ok:bool=validate.call()
	if not ok or ticket!=placement_revision or sticket!=structure_revision:
		placement_sealed=-1
		return false
	rect=candidate
	placement_sealed=ticket
	compositor.set_shader_parameter("origin",rect.position)
	compositor.set_shader_parameter("extent",rect.size)
	return true

func ready()->bool:
	# Constant work; no node/resource iteration or texture readback.
	return configured and structure_sealed==structure_revision and placement_sealed==placement_revision and full.size==SIZE and composition.size==SIZE and crop.size==rect.size*4

func fast_apply(requested:bool)->bool:
	fast_calls+=1
	var valid:=ready()
	if requested and valid:
		if not enabled_now:
			compositor.set_shader_parameter("enable_crop",true)
			crop.render_target_update_mode=SubViewport.UPDATE_ALWAYS
			enabled_now=true
	elif enabled_now:
		bypass()
	return valid

func watch_structure(node:Node)->void:
	node.child_entered_tree.connect(func(_child:Node):begin_structure("owned direct child entered"))
	node.child_exiting_tree.connect(func(_child:Node):begin_structure("owned direct child exiting"))

func watch_visibility(node:Node3D)->void:
	node.visibility_changed.connect(begin_structure.bind("owned visibility changed"))

func watch_resource(resource:Resource)->void:
	resource.changed.connect(begin_structure.bind("owned resource changed"))

func summary()->Dictionary:
	return {"structure_revision":structure_revision,"placement_revision":placement_revision,"structure_sealed":structure_sealed,"placement_sealed":placement_sealed,"structure_validations":structure_validations,"placement_validations":placement_validations,"fast_calls":fast_calls,"changed_reason":changed_reason,"enabled":enabled_now}
