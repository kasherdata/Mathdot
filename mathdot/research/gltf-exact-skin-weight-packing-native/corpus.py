from pathlib import Path
import json,struct,random,sys
d=Path(sys.argv[1]); rng=random.Random(48291);manifest=[]
for n in (4,8):
 for D,typ in ((255,5121),(65535,5123)):
  name=f'corpus_{n}_{D}';N=1200
  pos=[];normals=[];allcodes=[];alljoints=[]
  # Unique positions identify each original vertex even if importer changes order.
  for i in range(N):
   tri=i//3;v=i%3
   pos+= [2*tri+int(v==1),int(v==2),0];normals += [0,0,1]
   cuts=sorted([0,D]+[rng.randrange(D+1) for _ in range(n-1)])
   weights=[b-a for a,b in zip(cuts,cuts[1:])]
   joints=list(range(n));rng.shuffle(joints)
   allcodes.append(weights);alljoints.append(joints)
  buf=bytearray();views=[];access=[]
  def add(data,comp,kind,count,normalized=False,minmax=None):
   while len(buf)%4:buf.append(0)
   off=len(buf);buf.extend(data);v=len(views);views.append({'buffer':0,'byteOffset':off,'byteLength':len(data)})
   a={'bufferView':v,'componentType':comp,'count':count,'type':kind}
   if normalized:a['normalized']=True
   if minmax:a['min'],a['max']=minmax
   access.append(a);return len(access)-1
  attrs={'POSITION':add(struct.pack('<'+'f'*len(pos),*pos),5126,'VEC3',N,minmax=([0,0,0],[2*(N//3-1)+1,1,0])),'NORMAL':add(struct.pack('<'+'f'*len(normals),*normals),5126,'VEC3',N)}
  idx=add(struct.pack('<'+'H'*N,*range(N)),5123,'SCALAR',N)
  for j in range(n//4):
   jj=[s for a in alljoints for s in a[4*j:4*j+4]];ww=[s for a in allcodes for s in a[4*j:4*j+4]]
   attrs[f'JOINTS_{j}']=add(bytes(jj),5121,'VEC4',N)
   attrs[f'WEIGHTS_{j}']=add(struct.pack('<'+('H' if typ==5123 else 'B')*(4*N),*ww),typ,'VEC4',N,True)
  nodes=[{'name':'Rig','children':list(range(1,n+2))}]+[{'name':f'Bone{i}'} for i in range(n)]+[{'name':'Mesh','mesh':0,'skin':0}]
  obj={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':nodes,'skins':[{'joints':list(range(1,n+1)),'skeleton':0}],'meshes':[{'primitives':[{'attributes':attrs,'indices':idx,'mode':4}]}],'buffers':[{'byteLength':len(buf)}],'bufferViews':views,'accessors':access}
  while len(buf)%4:buf.append(0)
  j=json.dumps(obj,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
  (d/f'{name}.glb').write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(buf),0x004e4942)+buf)
  rows=[{str(j):w*(65535//D) for j,w in zip(ji,we)} for ji,we in zip(alljoints,allcodes)]
  manifest.append({'name':name,'n':n,'D':D,'N':N,'codes':rows})
(d/'corpus_expected.json').write_text(json.dumps(manifest,separators=(',',':')))
