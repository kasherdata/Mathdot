extends SceneTree
func _initialize():
    var a=OS.get_cmdline_user_args()
    var x=JSON.parse_string(FileAccess.get_file_as_string(a[0]))
    var out={"version":Engine.get_version_info(),"modes":{"lod300":[],"lod972":[]},"all_counts":[]}
    for src in x.modes["32"]:
        var v=PackedVector3Array()
        var n=PackedVector3Array()
        var idx=PackedInt32Array()
        var known={}
        for t in src.tri:
            for j in range(3):
                var p=src.v[int(t.vid[j])]
                var z=t.n[j]
                var key=str(p)+str(z)
                if not known.has(key):
                    known[key]=v.size()
                    v.append(Vector3(p[0],p[1],p[2]))
                    n.append(Vector3(z[0],z[1],z[2]))
                idx.append(known[key])
        var arr=[]
        arr.resize(Mesh.ARRAY_MAX)
        arr[Mesh.ARRAY_VERTEX]=v
        arr[Mesh.ARRAY_NORMAL]=n
        arr[Mesh.ARRAY_INDEX]=idx
        var im=ImporterMesh.new()
        im.add_surface(Mesh.PRIMITIVE_TRIANGLES,arr)
        im.generate_lods(60.0,25.0,[])
        var arrays=im.get_surface_arrays(0)
        var options=[arrays[Mesh.ARRAY_INDEX]]
        for j in range(im.get_surface_lod_count(0)):
            options.append(im.get_surface_lod_indices(0,j))
        var sizes=[]
        for opt in options:sizes.append(opt.size()/3)
        out.all_counts.append(sizes)
        var vv=[]
        for p in arrays[Mesh.ARRAY_VERTEX]:vv.append([p.x,p.y,p.z])
        for budget in [300,972]:
            var best=options[0]
            var chosen=-1
            for opt in options:
                if opt.size()/3<=budget and opt.size()>chosen:
                    chosen=opt.size()
                    best=opt
            if chosen<0:
                for opt in options:
                    if opt.size()<best.size():best=opt
            var tt=[]
            var edges={}
            for j in range(0,best.size(),3):
                var ids=[best[j],best[j+1],best[j+2]]
                var nn=[]
                for k in ids:
                    var q=arrays[Mesh.ARRAY_NORMAL][k]
                    nn.append([q.x,q.y,q.z])
                tt.append({"vid":ids,"n":nn})
                for ids2 in [[ids[0],ids[1]],[ids[1],ids[2]],[ids[2],ids[0]]]:
                    var p1=str(vv[ids2[0]])
                    var p2=str(vv[ids2[1]])
                    var key=p1+"|"+p2 if p1<p2 else p2+"|"+p1
                    edges[key]=edges.get(key,0)+1
            var bad=0
            for count in edges.values():
                if count!=2:bad+=1
            out.modes["lod"+str(budget)].append({"v":vv,"tri":tt,"bad_edges":bad})
    var f=FileAccess.open(a[1],FileAccess.WRITE)
    f.store_string(JSON.stringify(out))
    print("NATIVE LOD ",out.all_counts)
    quit()
