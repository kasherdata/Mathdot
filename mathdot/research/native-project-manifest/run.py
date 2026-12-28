import hashlib,json,os,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parent
engine=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)==2 else None
assert engine and engine.is_file() and engine.is_absolute()
sha=lambda b:hashlib.sha256(b).hexdigest()
WORKER=r'''extends SceneTree
func _initialize():
    call_deferred("_run")
func finish(data: Dictionary, code: int):
    print("INVENTORY="+JSON.stringify(data))
    quit(code)
func _run():
    var mp="res://inventory_manifest.json"
    var rev=FileAccess.get_sha256(mp)
    if rev!=OS.get_environment("MATHDOT_INVENTORY_REVISION"):
        finish({"ok":false,"reason":"stale_revision"},2);return
    var m=JSON.parse_string(FileAccess.get_file_as_string(mp))
    if not m is Dictionary or m.get("schema")!=1 or not m.get("resources") is Array or m.resources.size()>32:
        finish({"ok":false,"reason":"manifest_schema"},2);return
    var by_path={};var ids={};var status={};var deps={}
    var grammar=RegEx.new();grammar.compile("^res://[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*\\.[A-Za-z0-9]+$")
    var idgrammar=RegEx.new();idgrammar.compile("^[A-Za-z0-9_-]{1,40}$")
    var allowed=["PackedScene","Curve","BoxMesh","SphereMesh"]
    for r in m.resources:
        if not r is Dictionary or not r.get("id") is String or not r.get("path") is String or not r.get("kind") is String or not idgrammar.search(r.id) or not grammar.search(r.path) or ids.has(r.id) or by_path.has(r.path):
            finish({"ok":false,"reason":"manifest_entry"},2);return
        ids[r.id]=r;by_path[r.path]=r.id;deps[r.id]=[]
        if not FileAccess.file_exists(r.path):
            if r.get("sha")!=null: finish({"ok":false,"reason":"source_revision_changed","id":r.id},2);return
            status[r.id]="missing";continue
        if r.get("sha")!=FileAccess.get_sha256(r.path):
            finish({"ok":false,"reason":"source_revision_changed","id":r.id},2);return
        status[r.id]="candidate" if r.kind in allowed else "unsupported"
    for id in ids:
        if status[id]!="candidate":continue
        var dd=ResourceLoader.get_dependencies(ids[id].path)
        if dd.size()>32:
            status[id]="dependency_limit";continue
        for entry in dd:
            var p=""
            for piece in String(entry).split("::"):
                if piece.begins_with("res://"):p=piece
            if not by_path.has(p):
                status[id]="dependency_out_of_scope";continue
            var dep=by_path[p]
            if dep not in deps[id]:deps[id].append(dep)
        deps[id].sort()
    for pass_i in range(ids.size()):
        for id in ids:
            if status[id]!="candidate":continue
            for dep in deps[id]:
                if status[dep]!="candidate":status[id]="dependency_blocked";break
    var keys=ids.keys();keys.sort();var rows=[]
    for id in keys:
        var r=ids[id];var row={"id":id,"status":status[id],"declared_type":r.kind,"dependencies":deps[id]}
        if status[id]=="candidate":
            var v=ResourceLoader.load(r.path,"",ResourceLoader.CACHE_MODE_IGNORE)
            if v==null or v.get_class()!=r.kind:
                row.status="native_type_mismatch"
            else:
                row.status="ok";row.native_type=v.get_class()
                if v is PackedScene:
                    var st=v.get_state();var nodes=[]
                    if st.get_node_count()>64:row.status="node_limit"
                    else:
                        for i in range(st.get_node_count()):
                            var p=String(st.get_node_path(i))
                            if p.length()>256 or String(st.get_node_name(i)).length()>128:
                                row.status="node_label_limit";nodes=[];break
                            nodes.append({"id":id+":"+p,"name":String(st.get_node_name(i)),"type":String(st.get_node_type(i)),"property_count":st.get_node_property_count(i)})
                        row.nodes=nodes
        rows.append(row)
    for id in ids:
        var r=ids[id]
        if status[id]=="missing":
            if FileAccess.file_exists(r.path):finish({"ok":false,"reason":"snapshot_changed"},2);return
        elif not FileAccess.file_exists(r.path) or r.sha!=FileAccess.get_sha256(r.path):
            finish({"ok":false,"reason":"snapshot_changed"},2);return
    if rev!=FileAccess.get_sha256(mp):finish({"ok":false,"reason":"snapshot_changed"},2);return
    var out={"ok":true,"revision":rev,"profile":m.profile,"read_only":true,"resources":rows}
    if JSON.stringify(out).length()>65536:finish({"ok":false,"reason":"output_limit"},2);return
    finish(out,0)
'''
CURVE='[gd_resource type="Curve" format=3]\n[resource]\n'
MESH='[gd_resource type="SphereMesh" format=3]\n[resource]\nradius = 0.4\nheight = 0.8\n'
def scene(path,typ,body):
 return f'[gd_scene load_steps=2 format=3]\n[ext_resource type="{typ}" path="res://{path}" id="1"]\n'+body
PROFILES={
 'orchard':({'garden/slope.tres':CURVE,'garden/main.tscn':scene('garden/slope.tres','Curve','[node name="Garden" type="Node3D"]\nmetadata/curve = ExtResource("1")\n[node name="Tree" type="Node3D" parent="."]\n'), 'notice.txt':'metadata only'}, [('garden','garden/main.tscn','PackedScene'),('slope','garden/slope.tres','Curve'),('missing','garden/missing.tres','Curve'),('notice','notice.txt','Text')]),
 'workshop':({'catalog/orb.tres':MESH,'levels/workshop.tscn':scene('catalog/orb.tres','SphereMesh','[node name="Workshop" type="Node3D"]\n[node name="Orb" type="MeshInstance3D" parent="."]\nmesh = ExtResource("1")\n'), 'levels/blocked.tscn':scene('catalog/secret.tres','Curve','[node name="Blocked" type="Node3D"]\nmetadata/curve = ExtResource("1")\n'), 'catalog/secret.tres':CURVE}, [('workshop','levels/workshop.tscn','PackedScene'),('orb','catalog/orb.tres','SphereMesh'),('blocked','levels/blocked.tscn','PackedScene')])}
checks=0
def ck(x):
 global checks
 assert x
 checks+=1
for profile,(contents,entries) in PROFILES.items():
 with tempfile.TemporaryDirectory(prefix='mathdot-inventory-') as td:
  p=pathlib.Path(td)/'project';p.mkdir()
  for path,s in contents.items():
   f=p/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s)
  (p/'project.godot').write_text('config_version=5\n[application]\nconfig/name="Inventory"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
  (p/'worker.gd').write_text(WORKER)
  manifest={'schema':1,'profile':profile,'resources':[{'id':i,'path':'res://'+s,'kind':k,'sha':sha((p/s).read_bytes()) if (p/s).exists() else None} for i,s,k in entries]}
  raw=json.dumps(manifest,sort_keys=True,separators=(',',':')).encode();(p/'inventory_manifest.json').write_bytes(raw)
  rev=sha(raw);env=os.environ.copy()
  for k in ['XDG_DATA_HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME']:
   f=pathlib.Path(td)/k;f.mkdir();env[k]=str(f)
  def run(token):
   c=subprocess.run([str(engine),'--headless','--path',str(p),'--script','res://worker.gd'],capture_output=True,text=True,env={**env,'MATHDOT_INVENTORY_REVISION':token},timeout=90)
   lines=[x[10:] for x in c.stdout.splitlines() if x.startswith('INVENTORY=')]
   assert len(lines)==1,(c.returncode,c.stdout,c.stderr)
   return c.returncode,json.loads(lines[0]),c.stderr
  before={s:sha((p/s).read_bytes()) for s in contents}
  rc,a,err=run(rev);ck(rc==0 and a['ok'] and not 'SCRIPT ERROR' in err);ck(a['revision']==rev and a['profile']==profile and a['read_only'])
  rc,b,err=run(rev);ck(rc==0 and a==b)
  rows={r['id']:r for r in a['resources']};ck(set(rows)=={i for i,_,_ in entries})
  if profile=='orchard':ck(rows['garden']['status']=='ok' and rows['garden']['dependencies']==['slope'] and len(rows['garden']['nodes'])==2);ck(rows['slope']['native_type']=='Curve' and rows['missing']['status']=='missing' and rows['notice']['status']=='unsupported')
  else:ck(rows['workshop']['status']=='ok' and rows['workshop']['dependencies']==['orb'] and len(rows['workshop']['nodes'])==2);ck(rows['orb']['native_type']=='SphereMesh' and rows['blocked']['status']=='dependency_out_of_scope')
  ck(run('0'*64)[1]['reason']=='stale_revision');ck(before=={s:sha((p/s).read_bytes()) for s in contents})
  path=entries[0][1];f=p/path;original=f.read_bytes();f.write_bytes(original+b'\n')
  ck(run(rev)[1]['reason']=='source_revision_changed');f.write_bytes(original)
  f.unlink();ck(run(rev)[1]['reason']=='source_revision_changed');f.write_bytes(original)
  print(json.dumps(a,sort_keys=True))
print('NATIVE_MANIFEST_INVENTORY_CHECKS='+str(checks)+' PASS')
