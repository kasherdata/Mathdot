extends SceneTree
const Meadow=preload("res://meadow.gd")
const Reference=preload("res://meadow_reference.gd")
var checks:=0
var failed:=0
func ck(p:bool,msg:String)->void:
 checks+=1
 if not p:failed+=1;printerr(msg)
func _initialize()->void:call_deferred("run")
func run()->void:
 var ref:=Reference.new();var use_ref:bool="--reference" in OS.get_cmdline_user_args();var baker:RefCounted=ref if use_ref else (ClassDB.instantiate("MathdotMeadowBaker") if ClassDB.class_exists("MathdotMeadowBaker") else null)
 if baker==null:printerr("native not loaded");quit(2);return
 var s:Dictionary={"cells":64,"spacing":.2,"seed":121,"density":1.}
 var a:Dictionary=baker.bake_tile(s,PackedFloat32Array(),PackedFloat32Array(),0);var b:Dictionary=baker.bake_tile(s,PackedFloat32Array(),PackedFloat32Array(),0)
 ck(a.buffer==b.buffer,"deterministic");ck(a.count>1000 and a.count<=4096,"population")
 ck(a.lod_count<a.count,"lod subset")
 var rows:PackedFloat32Array=a.buffer;var ranks:=Dictionary()
 for i in range(0,rows.size(),16):
  ck(rows[i+3]>0. and rows[i+3]<12.8 and rows[i+11]>0. and rows[i+11]<12.8,"inside tile");ck(rows[i+5]>.1 and rows[i+5]<.8,"height limits");if rows[i+15]<.25:ranks[Vector2(rows[i+3],rows[i+11])]=true
 var low:PackedFloat32Array=a.lod
 for i in range(0,low.size(),16):ck(ranks.has(Vector2(low[i+3],low[i+11])),"lod exact subset")
 var zero:=PackedFloat32Array([0.,0.,0.,0.]);ck(baker.bake_tile(s,zero,PackedFloat32Array(),2).count==0,"zero density")
 var h:=PackedFloat32Array([2.,2.,2.,2.]);var raised:Dictionary=baker.bake_tile(s,PackedFloat32Array(),h,2)
 for i in range(0,raised.buffer.size(),16):ck(absf(raised.buffer[i+7]-2.)<.00001,"height sample")
 ck(baker.bake_tile({"cells":999},PackedFloat32Array(),PackedFloat32Array(),0).has("error"),"bounded grid rejection")
 var m:=Meadow.new();m.cells_per_tile=12;m.tiles_x=2;m.tiles_z=2;m.scale=Vector3(1.2,.7,1.5);get_root().add_child(m);ck(m.bake(use_ref),"actual multimesh bake")
 ck(m.get_node("BakedMeadow").get_child(0).multimesh.mesh!=null,"mesh exists");ck(m.blade_count>0 and m.get_node("BakedMeadow").get_child_count()==8,"tiled resources");ck(not m.is_processing(),"idle no callbacks");ck(m.compress(Vector3(2,0,1),.5),"compression stamp");ck(m.is_processing(),"wake")
 m._process(8.);ck(not m.is_processing(),"decay sleeps")
 var active:=0
 for i in 50:
  var copy:=Meadow.new();copy.cells_per_tile=4;copy.tiles_x=1;copy.tiles_z=1;get_root().add_child(copy);ck(copy.bake(use_ref),"crowded bake");active+=int(copy.is_processing());copy.queue_free()
 ck(active==0,"50 no process callbacks");print("checks=",checks," failed=",failed," actual instances=",a.count," low=",a.lod_count);quit(1 if failed else 0)
