import random,struct,json,math
def f(x):return struct.unpack('<f',struct.pack('<f',x))[0]
r=random.Random(78391);rows=[]
for fam in ('ordinary','HDR','duplicate','unsorted','empty','single','edge','many'):
 for j in range(20):
  n=0 if fam=='empty' else 1 if fam=='single' else r.randint(16,64) if fam=='many' else r.randint(3,9)
  xs=sorted([f(r.random())for _ in range(n)])
  if fam=='duplicate' and n>=3:xs[1]=xs[0]
  if fam=='unsorted':r.shuffle(xs)
  colors=[]
  for i in range(n):
   a=[r.random()for _ in range(4)]
   if fam=='HDR':a=[r.uniform(-.4,5)for _ in range(3)]+[r.uniform(-.2,1.5)]
   if fam=='edge':a=[r.choice([0,.04045,.0031308,1,-.001,.5,2])for _ in range(3)]+[r.choice([0,1,.5])]
   colors.append(list(map(f,a)))
  qs=[f(r.uniform(-.1,1.1))for _ in range(192)]+xs
  if n:qs += [f(x+2**-22)for x in xs]+[f(x-2**-22)for x in xs]
  rows.append(dict(fam=fam,xs=xs,colors=colors,q=qs))
json.dump(rows,open('cases.json','w'))
