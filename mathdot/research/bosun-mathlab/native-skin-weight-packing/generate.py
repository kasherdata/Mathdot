from pathlib import Path
import struct,json,sys
out=Path(sys.argv[1])
u16=[2159,10113,9438,6123,11375,13519,10910,1898]
u8=[0,64,0,33,0,67,0,91]
cases=[('u16',u16,list(range(8)),5123),('u16_permuted',[u16[i] for i in [4,3,7,1,0,5,6,2]],[4,3,7,1,0,5,6,2],5123),('u8',u8,list(range(8)),5121)]
for name,weights,joints,typ in cases:
 buf=bytearray();views=[];access=[]
 def add(data,comp,kind,count,normalized=False,minmax=None):
  while len(buf)%4: buf.append(0)
  off=len(buf);buf.extend(data);v=len(views);views.append({'buffer':0,'byteOffset':off,'byteLength':len(data)})
  a={'bufferView':v,'componentType':comp,'count':count,'type':kind}
  if normalized:a['normalized']=True
  if minmax:a['min'],a['max']=minmax
  access.append(a);return len(access)-1
 pos=add(struct.pack('<9f',0,0,0,1,0,0,0,1,0),5126,'VEC3',3,minmax=([0,0,0],[1,1,0]))
 nrm=add(struct.pack('<9f',0,0,1,0,0,1,0,0,1),5126,'VEC3',3)
 idx=add(struct.pack('<3H',0,1,2),5123,'SCALAR',3)
 attrs={'POSITION':pos,'NORMAL':nrm}
 for j in range(2):
  jj=joints[4*j:4*j+4]*3;ww=weights[4*j:4*j+4]*3
  attrs[f'JOINTS_{j}']=add(bytes(jj),5121,'VEC4',3)
  attrs[f'WEIGHTS_{j}']=add(struct.pack('<'+('H' if typ==5123 else 'B')*12,*ww),typ,'VEC4',3,True)
 nodes=[{'name':'Rig','children':list(range(1,10))}]+[{'name':f'Bone{i}'} for i in range(8)]+[{'name':'Mesh','mesh':0,'skin':0}]
 obj={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':nodes,'skins':[{'joints':list(range(1,9)),'skeleton':0}],'meshes':[{'primitives':[{'attributes':attrs,'indices':idx,'mode':4}]}],'buffers':[{'byteLength':len(buf)}],'bufferViews':views,'accessors':access}
 while len(buf)%4:buf.append(0)
 j=json.dumps(obj,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
 data=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(buf),0x004e4942)+buf
 (out/f'{name}.glb').write_bytes(data)
