extends SceneTree
const DATA := preload("character_mark_data.gd")
const FIX := preload("fixture.gd")
const REF := preload("geometry_reference.gd")
const RECEIVER := preload("character_marks.gd")
var failures := 0
var checks := 0

func _initialize()->void:
	call_deferred("_run")

func check(cond:bool, message:String)->void:
	checks+=1
	if not cond:
		failures+=1
		push_error(message)

func _run()->void:
	var reference := "--reference" in OS.get_cmdline_user_args()
	var helper: Object
	if ClassDB.class_exists("MathdotCharacterMarkGeometry"):
		helper=ClassDB.instantiate("MathdotCharacterMarkGeometry")
	elif reference:
		helper=REF.new()
	else:
		push_error("Native class required; pass --reference only for stock-engine fixture.")
		quit(1)
		return
	print("Geometry backend: ", "compiled native" if ClassDB.class_exists("MathdotCharacterMarkGeometry") else "script reference")
	var source:=ArrayMesh.new()
	for side in [-1.0,1.0]:
		# Two flat triangles with identical UVs, opposite sides in rest position.
		var a:=[]
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(side-0.3,0,0),Vector3(side,0.6,0),Vector3(side+0.3,0,0)])
		a[Mesh.ARRAY_NORMAL]=PackedVector3Array([Vector3.BACK,Vector3.BACK,Vector3.BACK])
		a[Mesh.ARRAY_TEX_UV]=PackedVector2Array([Vector2(0,0),Vector2(0.5,1),Vector2(1,0)])
		a[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2,0,1,2])
		a[Mesh.ARRAY_BONES]=PackedInt32Array([0,0,0,0,0,0,0,0,0,0,0,0])
		a[Mesh.ARRAY_WEIGHTS]=PackedFloat32Array([1,0,0,0,1,0,0,0,1,0,0,0])
		source.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{0.5:PackedInt32Array([0,1,2])})
		source.surface_set_name(source.get_surface_count()-1,"Surface")
		source.surface_set_material(source.get_surface_count()-1,StandardMaterial3D.new())
	# A posed world location is sampled on the triangle and returned barycentrically in rest coordinates.
	var data:=DATA.new()
	check(data.prepare(source,reference),"Prepare two surfaces with LODs: "+data.last_error)
	if data.mesh==null:
		quit(1)
		return
	check(data.mesh.get_surface_count()==2,"Surface count")
	check((source.surface_get_format(0)&Mesh.ARRAY_FORMAT_CUSTOM3)==0,"Original mesh unchanged")
	check((data.mesh.surface_get_format(0)&Mesh.ARRAY_FORMAT_CUSTOM3)!=0,"Prepared custom channel")
	check(data.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]==source.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV],"Preserved UV")
	check(data.mesh.get("_surfaces")[0]["lods"]==source.get("_surfaces")[0]["lods"],"Preserved LOD indices")
	var c0:PackedFloat32Array=data.mesh.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM3]
	var c1:PackedFloat32Array=data.mesh.surface_get_arrays(1)[Mesh.ARRAY_CUSTOM3]
	check(c0[3]==0.0 and c1[3]==3.0,"Unique IDs across same-UV surfaces")
	var pose:=[Transform3D(Basis(Vector3.UP,0.6),Vector3(0.3,0.45,-0.2))]
	var world:=Transform3D(Basis().scaled(Vector3(1.6,0.8,1.2)),Vector3(2.5,0,1.5))
	var posed:PackedVector3Array=helper.pose_vertices(data.rest,data.bones,data.weights,pose,world)
	var w:=Vector3(0.2,0.5,0.3)
	var p:=posed[0]*w.x+posed[1]*w.y+posed[2]*w.z
	var normal:=(posed[2]-posed[0]).cross(posed[1]-posed[0]).normalized()
	var hit:Dictionary=helper.splash(data.rest,posed,data.triangles,p,-normal,0.25)
	check(hit.get("ok",false),"Splash accepted")
	if not hit.get("ok",false):
		quit(1)
		return
	var expected:=data.rest[0]*w.x+data.rest[1]*w.y+data.rest[2]*w.z
	check((hit.center as Vector3).distance_to(expected)<0.0001,"Rest hit reconstructed")
	var opposite:=data.rest[3]*w.x+data.rest[4]*w.y+data.rest[5]*w.z
	var d:Vector3=opposite-hit.center
	var metric:=Vector3(d.dot(hit.row_x),d.dot(hit.row_y),d.dot(hit.row_z))
	check(metric.length()>1.0,"Mirrored/overlapping UV does not mark opposite limb")
	for i in 121:
		var angle:=float(i)/120.0*TAU
		var animated:=[Transform3D(Basis(Vector3.UP,angle),Vector3(sin(angle),0.5*cos(angle),0.2))]
		var q:PackedVector3Array=helper.pose_vertices(data.rest,data.bones,data.weights,animated,world)
		var on_surface:=q[0]*w.x+q[1]*w.y+q[2]*w.z
		var reconstructed:Vector3=world*(animated[0]*hit.center)
		check(on_surface.distance_to(reconstructed)<0.0002,"Stamp follows animation at frame "+str(i))
	var wet:PackedByteArray=helper.soak(posed,0.56,PackedByteArray(),0)
	for i in posed.size():
		check(wet[i]==roundi(clampf((0.56-posed[i].y)*50.0,0,1)*255),"World water line")
	var second:PackedByteArray=helper.soak(posed,-99.0,wet,0.5)
	for i in wet.size():
		check(abs(int(second[i])-roundi(wet[i]*0.5))<=1,"Retained wetness")
	var sample:=PackedVector3Array([Vector3(1,2,3)])
	var bs8:=PackedInt32Array([0,1,2,3,4,5,6,7])
	var ws8:=PackedFloat32Array([0.125,0.125,0.125,0.125,0.125,0.125,0.125,0.125])
	var poses8:=[]
	for i in 8:
		poses8.append(Transform3D(Basis.IDENTITY,Vector3(i,0,0)))
	var sum8:PackedVector3Array=helper.pose_vertices(sample,bs8,ws8,poses8,Transform3D.IDENTITY)
	check(sum8.size()==1 and sum8[0].distance_to(Vector3(4.5,2,3))<0.0001,"Eight skin influences")
	check(helper.pose_vertices(sample,bs8,ws8,[],Transform3D.IDENTITY).is_empty(),"Missing pose rejected")
	check(not helper.splash(data.rest,posed,data.triangles,p,normal,0.25).get("ok",false),"Back-facing splash refused")
	var fixture:=FIX.new()
	var prep:=DATA.new()
	check(prep.prepare(fixture.make_source(),reference),"Prepare crowded humanoid mesh")
	# Real engine worker pool / immutable pose data: 30 independent mark/wet
	# calculations with varied poses; repeat for a 50-character crowded case.
	var boxes: Array[Dictionary]=[]
	var ids:=PackedInt64Array()
	var start:=Time.get_ticks_usec()
	for i in 50:
		var box:={}
		boxes.append(box)
		var off:=Transform3D(Basis(Vector3.UP,i*0.05),Vector3(i*2.0,0,0))
		var rest:PackedVector3Array=prep.rest
		var bs:PackedInt32Array=prep.bones
		var ws:PackedFloat32Array=prep.weights
		var ts:PackedInt32Array=prep.triangles
		var transforms:=[]
		transforms.resize(8)
		transforms.fill(Transform3D.IDENTITY)
		var task:=WorkerThreadPool.add_task(func():
			var q:PackedVector3Array=helper.pose_vertices(rest,bs,ws,transforms,off)
			var location:=off*Vector3(-0.28,1.22,0.11)
			var direction:=off.basis*Vector3(0,0,-1)
			box.hit=helper.splash(rest,q,ts,location,direction,0.26)
			box.wet=helper.soak(q,0.4,PackedByteArray(),0)
			, false, "Crowd marks fixture")
		ids.append(task)
	var submitted_ms:=float(Time.get_ticks_usec()-start)/1000
	for id in ids:
		while not WorkerThreadPool.is_task_completed(id):
			await process_frame
		WorkerThreadPool.wait_for_task_completion(id)
	var total_ms:=float(Time.get_ticks_usec()-start)/1000
	for b in boxes:
		check(b.hit.get("ok",false),"Crowd mark result")
		check(b.wet.size()==prep.rest.size(),"Crowd wet result")
	print("Crowd 50, vertices/character=",prep.rest.size()," enqueue ms=",submitted_ms," worker latency ms=",total_ms," (not frame/GPU timing)")
	# Test actual receiver isolation if shaders are available in this backend.
	var combined:=fixture.add_character(root,prep,Vector3.ZERO,reference)
	var other:=fixture.add_character(root,prep,Vector3(2,0,0),reference)
	check(combined.ok and other.ok,"Receiver attach to ordinary two-surface character: "+combined.receiver.last_error)
	if combined.ok and other.ok:
		check(combined.mesh.get_active_material(0)!=other.mesh.get_active_material(0),"Material duplicated per character")
		check(combined.mesh.get_active_material(0)!=prep.mesh.surface_get_material(0),"Shared original not mutated")
		await process_frame
		var request:int=combined.receiver.add_splash(Vector3(-0.28,1.22,0.2),0.25,Vector3(0,0,-1),RECEIVER.Kind.MUD)
		check(request>0,"Receiver queues splash: "+combined.receiver.last_error)
		if request>0:
			var expires:=Time.get_ticks_msec()+10000
			while combined.receiver.get_stamp_count()==0 and Time.get_ticks_msec()<expires:
				await process_frame
			check(combined.receiver.get_stamp_count()==1,"Runtime worker commits mark")
			check(other.receiver.get_stamp_count()==0,"No cross-character mark")
			check(combined.receiver.add_splash(Vector3.ZERO,-1,Vector3.BACK,RECEIVER.Kind.MUD)<0,"Invalid radius refused")
			check(combined.receiver.last_error!="","Refusal reason reported")
			combined.receiver.wash()
			check(combined.receiver.get_stamp_count()==0,"Wash clears marks")
	await _any_material(helper,reference)
	var crowd: Array[Dictionary]=[]
	for i in 30:
		var c:=fixture.add_character(root,prep,Vector3(i*2.0,0,4),reference)
		crowd.append(c)
		check(c.ok,"Crowd receiver attaches")
	await process_frame
	start=Time.get_ticks_usec()
	for c in crowd:
		var req:int=c.receiver.add_splash(c.root.position+Vector3(-0.28,1.22,0.2),0.25,Vector3(0,0,-1),RECEIVER.Kind.MUD)
		check(req>0,"Crowd receiver queues splash: "+c.receiver.last_error)
	print("30 receiver submission ms=",float(Time.get_ticks_usec()-start)/1000.0)
	var expires:=Time.get_ticks_msec()+15000
	while Time.get_ticks_msec()<expires:
		var done:=true
		for c in crowd:
			done=done and c.receiver.get_stamp_count()==1
		if done:
			break
		await process_frame
	for c in crowd:
		check(c.receiver.get_stamp_count()==1,"30 independent active marks")
		check(c.receiver.soak_below(0.40)>0,"Queue independent soak")
	while Time.get_ticks_msec()<expires:
		var done:=true
		for c in crowd:
			done=done and c.receiver.get_wet_strength()>0
		if done:
			break
		await process_frame
	for c in crowd:
		check(c.receiver.get_wet_strength()>0,"30 independent wet maps")
		check(c.receiver.get_wet_bytes().size()==prep.rest.size(),"Wet map has unique vertex values")
		c.receiver.dry(1.0)
		check(c.receiver.get_wet_strength()==0,"Explicit dry")
		c.receiver.wash(1.0)
		check(c.receiver.get_stamp_count()==0,"Explicit wash")
		c.receiver.detach()
		check(c.mesh.get_surface_override_material(0)==null,"Detach restores prior surface override")
		c.mesh.mesh=null
		c.root.queue_free()
	combined.receiver.detach()
	combined.mesh.mesh=null
	combined.root.queue_free()
	other.receiver.detach()
	other.mesh.mesh=null
	other.root.queue_free()
	await process_frame
	await process_frame
	print("Character marks checks=",checks," failures=",failures)
	quit(1 if failures else 0)

# Ordinary game assets: faces with blend shapes, materials without the include,
# cut-out hair, an overlay that is already there.
func _any_material(helper:Object,reference:bool)->void:
	var source:=ArrayMesh.new()
	source.add_blend_shape("smile")
	var box:=BoxMesh.new().get_mesh_arrays()
	var moved:=[]
	moved.resize(Mesh.ARRAY_MAX)
	moved[Mesh.ARRAY_VERTEX]=box[Mesh.ARRAY_VERTEX].duplicate()
	for i in moved[Mesh.ARRAY_VERTEX].size():
		moved[Mesh.ARRAY_VERTEX][i]+=Vector3(0,0.1,0)
	moved[Mesh.ARRAY_NORMAL]=box[Mesh.ARRAY_NORMAL]
	moved[Mesh.ARRAY_TANGENT]=box[Mesh.ARRAY_TANGENT]
	moved.resize(3)
	for s in 2:
		source.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,box,[moved])
	var skin:=StandardMaterial3D.new()
	skin.subsurf_scatter_enabled=true
	skin.subsurf_scatter_skin_mode=true
	var hair:=StandardMaterial3D.new()
	hair.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	source.surface_set_material(0,skin)
	source.surface_set_material(1,hair)
	var data:=DATA.new()
	check(data.prepare(source,reference),"Blend shapes accepted: "+data.last_error)
	if data.mesh==null:
		return
	check(data.mesh.get_blend_shape_count()==1 and data.mesh.get_blend_shape_name(0)==&"smile","Blend shape kept")
	check(data.mesh.surface_get_blend_shape_arrays(0)[0][Mesh.ARRAY_VERTEX]==source.surface_get_blend_shape_arrays(0)[0][Mesh.ARRAY_VERTEX],"Blend shape data kept")
	var mesh:=MeshInstance3D.new()
	mesh.mesh=data.mesh
	var previous:=StandardMaterial3D.new()
	mesh.material_overlay=previous
	root.add_child(mesh)
	var receiver:=RECEIVER.new()
	root.add_child(receiver)
	check(receiver.attach(mesh,data,reference),"Unchanged materials accepted: "+receiver.last_error)
	check(receiver.uses_overlay(),"Overlay is used")
	check(mesh.get_active_material(0)==skin and mesh.get_surface_override_material(0)==null,"Materials untouched")
	check(mesh.material_overlay==previous,"No extra draw without marks")
	var bytes:PackedByteArray=receiver._surface_bytes(mesh,false,true)
	check(bytes[0]==1 and bytes[bytes.size()-1]==0,"Skin beads water, cut-out hair is left out")
	receiver.fresh_half_life=0.05
	check(receiver.add_splash(Vector3(0,0,0.6),0.3,Vector3(0,0,-1),RECEIVER.Kind.BLOOD)>0,"Splash queued")
	var expires:=Time.get_ticks_msec()+10000
	while receiver.get_stamp_count()==0 and Time.get_ticks_msec()<expires:
		await process_frame
	check(mesh.material_overlay!=previous and mesh.material_overlay.next_pass==previous,"Overlay shown, earlier one kept")
	check(absf(wrapf(receiver.get_stamp(0).get("down",9.0),-PI,PI))<=PI and receiver.get_stamp(0).down<8.0,"Wall has a way down")
	receiver.advance(1.0)
	check(receiver.get_stamp(0).fresh==0.0 and receiver.get_stamp(0).strength==1.0,"Blood dries but stays")
	receiver.wash()
	check(mesh.material_overlay==previous,"Overlay goes with the last mark")
	receiver.detach()
	check(mesh.material_overlay==previous,"Detach keeps the earlier overlay")
	var level:Dictionary=helper.splash(data.rest,data.rest,data.triangles,Vector3(0,0.5,0),Vector3.DOWN,0.3)
	check(level.get("down",0.0)>8.0,"Nothing runs on level ground")
	mesh.mesh=null
	mesh.queue_free()
	receiver.queue_free()
