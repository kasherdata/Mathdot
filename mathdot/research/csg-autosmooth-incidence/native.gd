extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	for typ in ["sphere","torus","box","union"]:
		for deg in [0.2,30.0,60.0,179.9]:
			var c: CSGShape3D
			if typ=="sphere":
				var s=CSGSphere3D.new()
				s.radial_segments=20
				s.rings=12
				c=s
			elif typ=="torus":
				var s=CSGTorus3D.new()
				s.sides=16
				s.ring_sides=12
				c=s
			else:
				c=CSGBox3D.new()
			if typ=="union":
				var b=CSGBox3D.new()
				b.position=Vector3(.3,.3,.3)
				c.add_child(b)
			c.autosmooth=true
			c.smoothing_angle=deg
			c.calculate_tangents=false
			root.add_child(c)
			await process_frame
			await process_frame
			var meshes=c.get_meshes()
			if meshes.size()!=2:
				print("FAIL mesh ",typ," ",deg," ",meshes.size())
				quit(1)
				return
			var mesh=meshes[1]
			var ar=mesh.surface_get_arrays(0)
			var p:PackedVector3Array=ar[Mesh.ARRAY_VERTEX]
			var n:PackedVector3Array=ar[Mesh.ARRAY_NORMAL]
			var fn=[]
			var inc={}
			for i in range(0,p.size(),3):
				fn.append(Plane(p[i],p[i+1],p[i+2]).normal)
				for k in range(3):
					if not inc.has(p[i+k]): inc[p[i+k]]=[]
					inc[p[i+k]].append(i+k)
			var maxerr=0.0
			var bad=0
			var zeros=0
			for i in range(p.size()):
				var a:Vector3=fn[i/3]
				for j in inc[p[i]]:
					if j/3==i/3: continue
					if fn[i/3].dot(fn[j/3])>cos(deg_to_rad(deg)): a+=fn[j/3]
				if a.length_squared()==0:
					zeros+=1
					continue
				a=a.normalized()
				var e=rad_to_deg(atan2(a.cross(n[i]).length(),a.dot(n[i])))
				maxerr=max(maxerr,e)
				if e>0.01: bad+=1
			print("NATIVE ",typ," ",deg," ",p.size()/3," ",maxerr," ",bad," ",zeros)
			c.free()
	quit()
