import json,glob,re
for f in sorted(glob.glob('o/*.jsonl')):
 R=[json.loads(l) for l in open(f)]
 for r in R: r['k']=re.match(r'[a-z]+',r['mesh'].split('.')[1])[0]
 s=[]
 for k in('dot','godot','lock','free','geo'):
  rr=sorted([r for r in R if r['k']==k],key=lambda r:r['tris'])
  g=[r for r in rr if r['max_mm']<=.5 and (r['normal_p95']<=3 or k=='geo')]
  g2=[r for r in rr if r['rms_mm']<=.5 and (r['normal_p95']<=5 or k=='geo')]
  s.append('%s: strict %s  looser(avg) %s'%(k,g[0]['tris'] if g else '-',g2[0]['tris'] if g2 else '-'))
 print(f[2:-6],'|',' | '.join(s))
 for k,b in(('dot',512),('free',512),('lock',512),('dot',2048),('free',2048),('lock',2048)):
  for r in R:
   if r['mesh'].endswith('.%s%d.bin'%(k,b)): print('    %-5s %5d tris: max %7.3f avg %7.3f mm, normal p95 %6.2f'%(k,r['tris'],r['max_mm'],r['rms_mm'],r['normal_p95']))
