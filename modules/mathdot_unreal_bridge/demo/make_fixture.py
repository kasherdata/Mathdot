"""Original asymmetric glTF fixture, not an Unreal export."""
import hashlib,json,math,struct
from pathlib import Path
P=Path(__file__).parent/"fixture";P.mkdir(exist_ok=True);(P/"assets").mkdir(exist_ok=True)
def ident(s):return hashlib.sha256(s.encode()).hexdigest()
def tr(p,s=(1,1,1),q=(0,0,0,1)):return {"translation_cm":list(p),"quaternion_xyzw":list(q),"scale":list(s)}
# 4 asymmetric points in already-meter glTF local space.
verts=[(0,0,0),(.65,0,0),(0,.42,0),(0,0,-.31)]
inds=[0,2,1,0,1,3,1,2,3,2,0,3]
b=b"".join(struct.pack("<fff",*p) for p in verts)+struct.pack("<"+"H"*len(inds),*inds)
doc={"asset":{"version":"2.0"},"buffers":[{"byteLength":len(b)}],
"bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":48,"target":34962},{"buffer":0,"byteOffset":48,"byteLength":24,"target":34963}],
"accessors":[{"bufferView":0,"componentType":5126,"count":4,"type":"VEC3","min":[0,0,-.31],"max":[.65,.42,0]},{"bufferView":1,"componentType":5123,"count":12,"type":"SCALAR"}],
"materials":[{"pbrMetallicRoughness":{"baseColorFactor":[.6,.42,.24,1],"roughnessFactor":.8}}],
"meshes":[{"primitives":[{"attributes":{"POSITION":0},"indices":1,"material":0}]}],
"nodes":[{"mesh":0,"translation":[.25,.3,-.1]}],"scenes":[{"nodes":[0]}],"scene":0}
j=json.dumps(doc,separators=(",",":")).encode();j+=b" "*((-len(j))%4);b+=b"\0"*((-len(b))%4)
glb=struct.pack("<4sII",b"glTF",2,28+len(j)+len(b))+struct.pack("<II",len(j),0x4e4f534a)+j+struct.pack("<II",len(b),0x004e4942)+b
key=ident("/Game/Original/Asym.Asym")
payload="assets/"+key+"-lod0.glb";(P/payload).write_bytes(glb)
prov={"package":"/Game/Original/Asym","origin":"original","license":"CC0","approved_by_owner":True,"epic_or_engine":False}
asset={"id":key,"kind":"static_mesh","provenance":prov,"dependencies":[prov],"lods":[{"requested_lod":0,"path":payload,"bytes":len(glb),"sha256":hashlib.sha256(glb).hexdigest(),"verified_lod_geometry":False}]}
actors=[];groups=[]
def add(n,comp):
    actors.append({"id":ident("actor"+str(n)),"components":[comp]})
def pl(i):return tr((i//50*120,i%50*120,0),(-1,2,1) if i==1 else (1,1,1))
for i in range(1800):
    c={"id":ident("c"+str(i)),"kind":"mesh","asset":key,"world":pl(i)}
    add(i,c);groups.append(c["id"])
for j in range(2):
    cid=ident("group"+str(j));add(1800+j,{"id":cid,"kind":"instances","asset":key,"instance_count":100,"world":tr((5000,8000,0)),"instances":[{"index":i,"world":pl(1800+j*100+i)} for i in range(100)]});groups.append(cid)
d={"schema":"mathdot-level-bridge/1","assets":[asset],"actors":actors,"omissions":[]}
(P/"manifest.json").write_text(json.dumps(d,separators=(",",":")))
(P/"groups.json").write_text(json.dumps(groups))
