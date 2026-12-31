# Original CPU-only Blender actual production modifier mesh extraction.
import bpy, json, sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index("--")+1])
shapes=[([.53,.48,.31],.045),([.45,.29,.40],.035),([.28,.075,.27],.018)]
result={"version":bpy.app.version_string,"modes":{}}
for segments in [2,4,8,16,32]:
    arr=[]
    for b,r in shapes:
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        bpy.ops.mesh.primitive_cube_add(size=2)
        obj=bpy.context.object
        obj.scale=b
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        for p in obj.data.polygons:p.use_smooth=True
        mod=obj.modifiers.new("Round authored convex edges","BEVEL")
        mod.width=r; mod.segments=segments; mod.profile=.5; mod.limit_method='NONE'
        mod.offset_type='OFFSET'; mod.use_clamp_overlap=True; mod.harden_normals=True
        mod.face_strength_mode='FSTR_AFFECTED'
        # Harden normals already matches flat faces, keep the actual Blender loop normals.
        dep=bpy.context.evaluated_depsgraph_get()
        ev=obj.evaluated_get(dep);mesh=ev.to_mesh();mesh.calc_loop_triangles()
        vs=[list(v.co) for v in mesh.vertices]
        normals=[list(x.vector) for x in mesh.corner_normals]
        ts=[{"vid":list(t.vertices),"n":[normals[i] for i in t.loops]} for t in mesh.loop_triangles]
        edge={}
        for t in ts:
            v=t["vid"]
            for a,b1 in [(v[0],v[1]),(v[1],v[2]),(v[2],v[0])]:
                k=tuple(sorted([a,b1]));edge[k]=edge.get(k,0)+1
        arr.append({"v":vs,"tri":ts,"bad_edges":sum(x!=2 for x in edge.values())})
        ev.to_mesh_clear()
    result["modes"][str(segments)]=arr
out.write_text(json.dumps(result,separators=(",",":")))
print("BVEVEL",result["version"],{k:[(len(d["v"]),len(d["tri"]),d["bad_edges"]) for d in a] for k,a in result["modes"].items()})
