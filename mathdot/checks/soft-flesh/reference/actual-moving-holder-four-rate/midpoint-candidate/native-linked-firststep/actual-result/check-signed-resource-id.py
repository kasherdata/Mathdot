"""Regression of strict native Godot signed identities, using original host receipt."""
import importlib.util, json, copy, sys
from pathlib import Path
spec=importlib.util.spec_from_file_location("audit",Path(__file__).with_name("audit-signed-resource-id.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
j=json.loads(Path(sys.argv[1]).read_text())
h=j["primary_holder"]
assert m.check_holder(h)==m.check_holder(j["sibling_holder"])
bad=0
for k,values in {
  "shape_resource_id":[0,1,True,-(1<<63),-(1<<63)+1,-(1<<63)-1,float(h["shape_resource_id"])],
  "shape_node_id":[0,-1,True,1<<63,1],
  "body_node_id":[0,-1,True,1<<63,1],
  "body_rid":[0,-1,True,1<<63,1,0x7fffffff<<32],
  "shape_rid":[0,-1,True,1<<63,1,0x7fffffff<<32]
}.items():
 for v in values:
  t=copy.deepcopy(h);t[k]=v
  try:m.check_holder(t)
  except ValueError:bad+=1
  else:raise Exception((k,v))
for k in ("primary","sibling","rollback"):
 assert m.signed_ref_id(j[k]["scratch_mesh_resource_id"]) and m.live_rid(j[k]["scratch_mesh_rid"])
assert bad==29
print("Strict signed ObjectID negative controls refused:",bad)
