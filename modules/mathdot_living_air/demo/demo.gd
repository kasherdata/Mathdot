extends Node3D
const Air=preload("res://living_air.gd")
const Motes=preload("res://air_motes.gd")
const HEAT=preload("res://heat.gdshader")
var air:MathdotLivingAir
var actor:MeshInstance3D
var step:int=0
var _breath:MathdotAirMotes
func box(pos:Vector3,size:Vector3,col:Color)->MeshInstance3D:
 var node:=MeshInstance3D.new();var mesh:=BoxMesh.new();mesh.size=size;node.mesh=mesh;node.position=pos;var m:=StandardMaterial3D.new();m.albedo_color=col;m.roughness=.88;node.material_override=m;add_child(node);return node
func h(x:float,z:float)->float:
 return .1+.5*(1.-exp(-z*z/18.))+.05*sin(x*.45)
func terrain()->void:
 var surf:=SurfaceTool.new();surf.begin(Mesh.PRIMITIVE_TRIANGLES)
 for j in 48:
  for i in 48:
   var x:float=i*.5-12.;var z:float=j*.5-12.;var a:=Vector3(x,h(x,z),z);var b:=Vector3(x+.5,h(x+.5,z),z);var c:=Vector3(x,h(x,z+.5),z+.5);var d:=Vector3(x+.5,h(x+.5,z+.5),z+.5)
   for p in [a,b,c,b,d,c]:surf.add_vertex(p)
 surf.generate_normals();var ground:=MeshInstance3D.new();ground.mesh=surf.commit();var mat:=StandardMaterial3D.new();mat.albedo_color=Color(.17,.25,.16);mat.roughness=.95;ground.material_override=mat;add_child(ground)
func _ready()->void:
 var args:=OS.get_cmdline_user_args();var ref:bool="--reference" in args;air=Air.new();air.grid_side=48;air.span=24.;air.layer_height=2.2;air.optical_scale=1.0;air.depth_scale=.60;air.ambient_density=1.35;air.wind=Vector2(.11,.02);air.diffusion=.28;air.replenish_rate=.42;air.automatic=false
 air.closed_areas=[Rect2(Vector2(3.,-5.),Vector2(4.,4.)),Rect2(Vector2(-5.,-3.),Vector2(.35,6.))]
 var im:=Image.create(48,48,false,Image.FORMAT_RF);var floor_img:=Image.create(48,48,false,Image.FORMAT_RF)
 for j in 48:
  for i in 48:
   var x:float=(i+.5)/48.*24.-12.;var z:float=(j+.5)/48.*24.-12.;var q:=.44+.5*exp(-(z*z)/21.)+.06*sin(x*.7);im.set_pixel(i,j,Color(q,0.,0.));floor_img.set_pixel(i,j,Color(h(x,z),0.,0.))
 air.density_map=ImageTexture.create_from_image(im);air.floor_map=ImageTexture.create_from_image(floor_img);add_child(air)
 if not air.initialize(ref):get_tree().quit(2);return
 terrain();box(Vector3(-4.825,.65,0.),Vector3(.35,1.3,6.),Color(.36,.34,.29));box(Vector3(5.,.75,-5.),Vector3(4.,1.5,.25),Color(.48,.42,.32));box(Vector3(5.,.75,-1.),Vector3(4.,1.5,.25),Color(.48,.42,.32));box(Vector3(3.,.75,-3.),Vector3(.25,1.5,4.),Color(.48,.42,.32));box(Vector3(7.,.75,-3.),Vector3(.25,1.5,4.),Color(.48,.42,.32));box(Vector3(5.,1.65,-3.),Vector3(4.4,.3,4.4),Color(.3,.2,.15))
 for z in [-7.,4.,8.]:
  for x in [-9.,-3.,2.,9.]:box(Vector3(x,1.8,z),Vector3(.35,3.6,.35),Color(.22,.19,.12))
 actor=MeshInstance3D.new();var capsule:=CapsuleMesh.new();capsule.height=1.7;capsule.radius=.23;actor.mesh=capsule;actor.position=Vector3(-2,h(-2.,1.)+.85,1.);var ac:=StandardMaterial3D.new();ac.albedo_color=Color(.38,.21,.14);actor.material_override=ac;add_child(actor)
 var lamp:=OmniLight3D.new();lamp.position=Vector3(-1.,1.5,-2.);lamp.light_color=Color(1.,.63,.34);lamp.light_energy=1.5;lamp.omni_range=4.;lamp.shadow_enabled=true;add_child(lamp)
 var sunlight:=DirectionalLight3D.new();sunlight.rotation_degrees=Vector3(-26.,-28.,0.);sunlight.light_color=Color(.92,.92,.83);sunlight.shadow_enabled=true;add_child(sunlight)
 var env:=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color(.39,.47,.49);env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.environment.ambient_light_color=Color(.78,.83,.83);env.environment.ambient_light_energy=.45;env.environment.volumetric_fog_enabled=true;env.environment.volumetric_fog_density=0.;add_child(env)
 var camera:=Camera3D.new();camera.fov=40.;add_child(camera);var focus:=Vector3(0,1.,0);camera.position=focus+(Vector3(0,2.8,4.5) if "--close" in args else Vector3(0,8.4,11.2));camera.look_at(focus);camera.current=true
 for k in 4:
  var m:=Motes.new();m.kind=k as MathdotAirMotes.Kind;m.extents=Vector3(.7,.6,.7);m.position=Vector3(-2.+k*1.5,1.4,-2.);add_child(m)
 _breath=Motes.new();_breath.kind=Motes.Kind.BREATH;_breath.amount=22;_breath.position=Vector3(0,.6,0);actor.add_child(_breath)
 if "--heat" in args:
  var panel:=MeshInstance3D.new();panel.mesh=QuadMesh.new();panel.mesh.size=Vector2(1.6,1.8);panel.position=Vector3(-1,1.8,-2.);var hm:=ShaderMaterial.new();hm.shader=HEAT;panel.material_override=hm;add_child(panel);panel.look_at(camera.position)
 for arg in args:
  if arg.begins_with("--record="):
   await record(arg.trim_prefix("--record="));get_tree().quit();return
 if "--once" in args:
  for t in 8:
   air.disturb(actor.position,Vector3(2.,0.,0.),1.9,1.);air.request_step()
   while not air.poll_step():await get_tree().process_frame
   actor.position.x+=.2;actor.position.y=h(actor.position.x,1.)+.85
  print("demo 8 updates; mass ",air.last_result.after," max speed ",air.last_result.max_speed);get_tree().quit();return
 air.automatic=true;air.set_process(true)
func _process(delta:float)->void:
 if air==null or actor==null or not air.automatic:return
 var old:=actor.position;actor.position.x=sin(Time.get_ticks_msec()*.0007)*2.;actor.position.y=h(actor.position.x,1.)+.85;var v:Vector3=(actor.position-old)/maxf(delta,.001)
 if Engine.get_process_frames()%6==0:air.disturb(actor.position,v,1.4,1.)
 if _breath and Engine.get_process_frames()%180==0:_breath.puff()
func record(path:String)->void:
 var file:=FileAccess.open(path,FileAccess.WRITE);file.store_line(JSON.stringify({"n":air.grid_side,"span":air.span,"mask":Array(air.solid),"floor":Array(air.floor_values),"target":Array(air.target),"optical_scale":air.optical_scale,"depth_scale":air.depth_scale}))
 for k in 65:
  var x:float=-2.+minf(k,20)*.20;actor.position=Vector3(x,h(x,1.)+.85,1.)
  file.store_line(JSON.stringify({"step":k,"actor":[x,actor.position.y,1.],"density":Array(air.q)}))
  if k<20:air.disturb(actor.position,Vector3(2.,0.,0.),1.9,1.)
  air.request_step()
  while not air.poll_step():await get_tree().process_frame
 file.close();print("captured 65 actual worker density frames; last mass ",air.last_result.after)
