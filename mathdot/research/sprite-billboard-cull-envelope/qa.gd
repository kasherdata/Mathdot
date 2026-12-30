extends SceneTree
func _initialize():
 call_deferred("run")
func v(vv:Vector3): return [vv.x,vv.y,vv.z]
func b(bb:AABB): return [v(bb.position),v(bb.size)]
func m(t:Transform3D): return [v(t.basis.x),v(t.basis.y),v(t.basis.z),v(t.origin)]
func p(pl:Plane): return [v(pl.normal),pl.d]
func run():
 var world=Node3D.new()
 root.add_child(world)
 root.size=Vector2i(512,512)
 var cam=Camera3D.new()
 cam.fov=75
 cam.near=.1
 cam.far=100
 world.add_child(cam)
 cam.make_current()
 var image=Image.create(200,200,false,Image.FORMAT_RGBA8)
 image.fill(Color.WHITE)
 var tex=ImageTexture.create_from_image(image)
 var out=[]
 var specs=[
 ["rot_aniso_top",1,Vector3(0,6,-5),Vector3(.1,4,.1),Vector3(0,0,90),Vector2.ZERO],
 ["rot_aniso_right",1,Vector3(6,0,-5),Vector3(4,.1,.1),Vector3(0,0,90),Vector2.ZERO],
 ["rot_aniso_disabled",0,Vector3(0,6,-5),Vector3(.1,4,.1),Vector3(0,0,90),Vector2.ZERO],
 ["identity_aniso_top",1,Vector3(0,6,-5),Vector3(.1,4,.1),Vector3.ZERO,Vector2.ZERO],
 ["rot_uniform",1,Vector3(0,6,-5),Vector3(1,1,1),Vector3(0,0,90),Vector2.ZERO],
 ["rot_aniso_inside",1,Vector3(0,0,-5),Vector3(.1,4,.1),Vector3(0,0,90),Vector2.ZERO],
 ["fixed_y_top",2,Vector3(0,6,-5),Vector3(.1,4,.1),Vector3(0,0,90),Vector2.ZERO],
 ["offset_top",1,Vector3(0,6,-5),Vector3(.1,4,.1),Vector3(0,0,90),Vector2(20,30)],
 ]
 for spec in specs:
  var s=Sprite3D.new()
  s.name=spec[0]
  s.texture=tex
  s.pixel_size=.01
  s.billboard=spec[1]
  s.position=spec[2]
  s.scale=spec[3]
  s.rotation_degrees=spec[4]
  s.offset=spec[5]
  world.add_child(s)
  await process_frame
  await process_frame
  var a=s.get_aabb()
  var r=s.get_item_rect()
  var corners=[]
  for i in range(8): corners.append(v(a.get_endpoint(i)))
  out.append({"name":spec[0],"mode":spec[1],"model":m(s.global_transform),"local_aabb":b(a),"world_aabb":b(s.global_transform*a),"rect":[r.position.x,r.position.y,r.size.x,r.size.y],"pixel_size":s.pixel_size,"local_aabb_corners":corners})
  s.queue_free()
  await process_frame
 var planes=[]
 for f in cam.get_frustum(): planes.append(p(f))
 print(JSON.stringify({"camera":m(cam.global_transform),"planes":planes,"viewport":[root.size.x,root.size.y],"cases":out}))
 quit()
