import random,struct,json
def f(v):return struct.unpack('<f',struct.pack('<f',v))[0]
rows=[]
for seed in (75190,97877):
 r=random.Random(seed)
 for fam in ('fade','smooth','narrow','uneven','overshoot','many','near-duplicate'):
  for j in range(50):
   if fam=='fade':xs=[0,r.uniform(.05,.3),r.uniform(.7,.95),1];ys=[0,1,1,0];ts=[0]*4
   elif fam=='narrow':
    c=r.uniform(.08,.92);w=r.uniform(.0002,.004);xs=[0,c-w,c,c+w,1];ys=[0,0,1,0,0];ts=[0]*5
   elif fam=='uneven':
    c=r.uniform(.1,.8);xs=[0,c,c+.0001,c+.001,c+.01,1];ys=[r.random()for _ in xs];ts=[r.uniform(-10,10)for _ in xs]
   elif fam=='near-duplicate':
    c=r.uniform(.1,.8);xs=[0,c,c+2**-20,1];ys=[0,1,.3,0];ts=[0]*4
   else:
    n=r.randint(16,64)if fam=='many' else r.randint(3,9);xs=[0]+[(k+r.uniform(-.25,.25))/(n-1)for k in range(1,n-1)]+[1]
    ys=[r.random()for _ in xs];ts=[r.uniform(-30,30)if fam=='overshoot' else r.uniform(-4,4)for _ in xs]
   p=[[f(x),f(y),f(t),f(t)]for x,y,t in zip(xs,ys,ts)];q=[]
   for k in range(128):
    if k%8==0:q.append(p[k%len(p)][0])
    elif k%8==1:
     i=k%(len(p)-1);q.append(f((p[i][0]+p[i+1][0])/2))
    elif fam=='narrow' and k%4==0:q.append(f(r.uniform(p[1][0],p[3][0])))
    else:q.append(f(r.uniform(-.03,1.03)))
   rows.append(dict(fam=fam,p=p,q=q))
json.dump(rows,open('cases.json','w'))
with open('cases.txt','w') as o:
 for c in rows:
  print(c['fam'],len(c['p']),len(c['q']),file=o)
  for p in c['p']:print(*p,file=o)
  print(*c['q'],file=o)
