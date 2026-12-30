import struct, base64, json, pathlib
p=pathlib.Path(".")
for name,mode,idx,alpha in [('tri',4,[0,1,2,3,4,5],'OPAQUE'),('lines',1,[0,1,2,3,4,5],'OPAQUE'),('points',0,[0,1,2,3,4,5],'OPAQUE'),('strip',3,[0,1,2,3,4,5],'OPAQUE'),('tri_mask',4,[0,1,2,3,4,5],'MASK'),('tri_blend',4,[0,1,2,3,4,5],'BLEND')]:
 v=[(-2,-2,0),(2,-2,0),(0,2,0),(-2,2,0),(2,2,0),(0,-2,0)]
 b=struct.pack('<18f',*(x for q in v for x in q))+struct.pack('<6H',*idx)
 j={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'Root','children':[1]},{'name':'wall-occ','mesh':0}],'meshes':[{'name':'mesh','primitives':[{'attributes':{'POSITION':0},'indices':1,'mode':mode,'material':0}]}],'materials':[{'alphaMode':alpha,'pbrMetallicRoughness':{'baseColorFactor':[1,1,1,0 if alpha!='OPAQUE' else 1]}}],'buffers':[{'uri':'data:application/octet-stream;base64,'+base64.b64encode(b).decode(),'byteLength':len(b)}],'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':72,'target':34962},{'buffer':0,'byteOffset':72,'byteLength':12,'target':34963}],'accessors':[{'bufferView':0,'componentType':5126,'count':6,'type':'VEC3','min':[-2,-2,0],'max':[2,2,0]},{'bufferView':1,'componentType':5123,'count':6,'type':'SCALAR','min':[0],'max':[5]}]}
 (p/(name+'.gltf')).write_text(json.dumps(j))
