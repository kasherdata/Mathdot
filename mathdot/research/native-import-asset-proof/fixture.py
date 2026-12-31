"""Create and gate only original fixture bytes. No caller path or URI resolution."""
import copy, json, struct, zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
def png():
 def chunk(t,d): return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xffffffff)
 return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",2,2,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"\0\xff\0\0\xff\0\xff\0\xff\0\0\0\xff\xff\xff\xff\xff\xff"))+chunk(b"IEND",b"")
def construct():
 buf=bytearray(); views=[]; access=[]
 def view(data):
  while len(buf)%4: buf.append(0)
  i=len(views); views.append({"buffer":0,"byteOffset":len(buf),"byteLength":len(data)})
  buf.extend(data); return i
 def ac(fmt,values,ct,ty,count,**kw):
  i=len(access); access.append(dict(bufferView=view(struct.pack("<"+fmt,*values)),componentType=ct,type=ty,count=count,**kw)); return i
 pos=ac("9f",[0,0,0,1,0,0,0,1,0],5126,"VEC3",3,min=[0,0,0],max=[1,1,0])
 uv=ac("6f",[0,0,1,0,0,1],5126,"VEC2",3)
 joints=ac("12H",[0]*12,5123,"VEC4",3)
 weights=ac("12f",[1,0,0,0]*3,5126,"VEC4",3)
 indices=ac("3H",[0,1,2],5123,"SCALAR",3)
 ibm=ac("16f",[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],5126,"MAT4",1)
 ts=ac("2f",[0,1],5126,"SCALAR",2,min=[0],max=[1])
 tr=ac("6f",[0,0,0,0,1,0],5126,"VEC3",2)
 image=view(png())
 doc={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0,1]}],"nodes":[{"name":"FixtureMesh","mesh":0,"skin":0},{"name":"RootJoint"}],
 "meshes":[{"primitives":[{"attributes":{"POSITION":pos,"TEXCOORD_0":uv,"JOINTS_0":joints,"WEIGHTS_0":weights},"indices":indices,"material":0}]}],
 "skins":[{"joints":[1],"inverseBindMatrices":ibm,"skeleton":1}],
 "animations":[{"name":"Rise","samplers":[{"input":ts,"output":tr,"interpolation":"LINEAR"}],"channels":[{"sampler":0,"target":{"node":1,"path":"translation"}}]}],
 "textures":[{"source":0}],"images":[{"bufferView":image,"mimeType":"image/png"}],"materials":[{"pbrMetallicRoughness":{"baseColorTexture":{"index":0},"metallicFactor":0,"roughnessFactor":0.5}}],
 "buffers":[{"byteLength":len(buf)}],"bufferViews":views,"accessors":access}
 return doc,buf
def encode(doc,buf):
 j=json.dumps(doc,separators=(",",":"),sort_keys=True).encode()
 j+=b" "*(-len(j)%4); b=bytes(buf)+b"\0"*(-len(buf)%4)
 return struct.pack("<4sII",b"glTF",2,12+8+len(j)+8+len(b))+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(b),b"BIN\0")+b
def gate(raw):
 # Restricted exact fixture schema; NOT a general glTF validator. Only known synthetic inputs.
 if len(raw)<28 or len(raw)>16384: return "SIZE"
 try:
  magic,ver,size=struct.unpack_from("<4sII",raw)
  if magic!=b"glTF" or ver!=2 or size!=len(raw): return "HEADER"
  jl,jtype=struct.unpack_from("<I4s",raw,12)
  if jtype!=b"JSON" or jl%4 or jl+28>len(raw): return "CHUNK"
  bl,btype=struct.unpack_from("<I4s",raw,20+jl)
  if btype!=b"BIN\0" or bl%4 or 28+jl+bl!=len(raw): return "CHUNK"
  d=json.loads(raw[20:20+jl]); b=raw[28+jl:]
  def recursive(v):
   if isinstance(v,dict):
    if "uri" in v: return "URI"
    if "extensions" in v or "extensionsUsed" in v or "extensionsRequired" in v: return "EXTENSION"
    for x in v.values():
     r=recursive(x)
     if r:return r
   if isinstance(v,list):
    for x in v:
     r=recursive(x)
     if r:return r
   return None
  blocked=recursive(d)
  if blocked: return blocked
  expected, original=construct()
  if d!=expected: return "FIXTURE_SCHEMA"
  # Gate exact original bin data. This deliberately accepts just one author-created fixture.
  if b!=bytes(original)+b"\0"*(-len(original)%4): return "FIXTURE_PAYLOAD"
  return "OK"
 except (ValueError,TypeError,struct.error,RecursionError): return "PARSE"
if __name__=="__main__":
 d,b=construct(); valid=encode(d,b)
 cases={"valid":(valid,"OK"),"truncated":(valid[:-3],"HEADER"),"invalid_json":(valid[:20]+b"!"+valid[21:],"PARSE")}
 for name,key in [("external_uri","uri"),("required_extension","extensionsRequired")]:
  q=copy.deepcopy(d)
  if key=="uri": q["images"][0]={"uri":"outside.png"}
  else: q[key]=["SYNTHETIC_unsupported"]
  cases[name]=(encode(q,b),"URI" if key=="uri" else "EXTENSION")
 for name,i,change in [("index_range",4,999),("weight_sum",3,0.5)]:
  bb=bytearray(b); offset=d["bufferViews"][d["accessors"][i]["bufferView"]]["byteOffset"]
  struct.pack_into("<H" if i==4 else "<f",bb,offset,change)
  cases[name]=(encode(d,bb),"FIXTURE_PAYLOAD")
 q=copy.deepcopy(d); q["skins"][0]["joints"]=[99]; cases["missing_bone"]=(encode(q,b),"FIXTURE_SCHEMA")
 for name,(raw,expect) in cases.items():
  got=gate(raw); print(name,got); assert got==expect,(name,got,expect)
 (HERE/"fixture.glb").write_bytes(valid)
 print("PREFLIGHT_CASES",len(cases))
