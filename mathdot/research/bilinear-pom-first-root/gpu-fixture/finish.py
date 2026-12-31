import json,collections
f=json.load(open('pre-fixture.json'))
for r in f['rows']:r['expected']=[]
stats=[dict(count=collections.Counter(),maxroot=0,manual=0,hw8=0,hw4=0,fail4=0,fail8=0) for _ in range(2)]
for line in open('frozen-results.txt'):
 fmt,i,t,s,v,c,m,mr,h8,h4=line.split();fmt=int(fmt);s=int(s)
 f['rows'][int(i)]['expected'].append(dict(t=float(t),status=s,v=float(v),cells=int(c),meta=int(m)))
 z=stats[fmt];z['count'][s]+=1
 if s==1:
  z['maxroot']=max(z['maxroot'],abs(float(t)-float(v)));z['manual']=max(z['manual'],abs(float(mr)));z['hw8']=max(z['hw8'],abs(float(h8)));z['hw4']=max(z['hw4'],abs(float(h4)));z['fail4']+=abs(float(h4))>=.006;z['fail8']+=abs(float(h8))>=.006
print(stats)
json.dump(f,open('fixture.json','w'),separators=(',',':'))
