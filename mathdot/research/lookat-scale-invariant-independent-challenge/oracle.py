import json,math
from fractions import Fraction
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def unit(a):
 a=list(map(float,a));n=math.hypot(*a);return [x/n for x in a]
def angle(a,b):return math.atan2(math.hypot(*cross(a,b)),dot(a,b))
cases=json.load(open('cases.json'))
rows=json.load(open('candidate_receipt.json'))['rows']
for c,r in zip(cases,rows):
 t=list(map(Fraction,c['target']));u=list(map(Fraction,c['up']))
 cr=cross(u,t);sin=math.hypot(*cr)/(math.hypot(*t)*math.hypot(*u));sign=1 if c['front'] else -1
 z=[sign*x for x in unit(t)];x=[sign*v for v in unit(cr)];y=unit(cross(z,x))
 old=r['basis']['columns'];errors=[angle(a,b) for a,b in zip(old,[x,y,z])]
 print(json.dumps({'id':c['id'],'sin':sin,'axis_errors_rad':errors,'max':max(errors),'changed':r['changed'],'held':r['held'],'det':r['basis']['det'],'orthogonal_errors':[dot(old[i],old[j]) for i,j in [(0,1),(0,2),(1,2)]]}))
