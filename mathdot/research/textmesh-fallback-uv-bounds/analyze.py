import sys,json,math
def area(A,B,C):
 a=[B[i]-A[i] for i in range(3)];b=[C[i]-A[i] for i in range(3)]
 return .5*math.hypot(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def classify(d,n):
 if n[2]>.999:return 'front'
 if n[2]<-.999:return 'back'
 return 'side'
def report(d,m):
 V=m['V'];N=m['N'];U=m['UV'];I=m['I'];z={k:{'vertices':0,'nonfinite':0,'outside':0,'min_u':None,'max_u':None,'min_v':None,'max_v':None} for k in ['front','back','side']}
 for n,uv in zip(N,U):
  k=classify(d,n);p=z[k];p['vertices']+=1
  if not all(isinstance(x,(int,float)) and math.isfinite(x) for x in uv):p['nonfinite']+=1;continue
  u,v=uv
  lo,hi=(.8,1) if k=='side' else ((.4,.8) if k=='back' else (0,.4 if d['depth']>0 else 1))
  p['outside']+=u < -1e-5 or u > 1+1e-5 or v<lo-1e-5 or v>hi+1e-5
  for key,x,fn in [('min_u',u,min),('max_u',u,max),('min_v',v,min),('max_v',v,max)]:p[key]=x if p[key] is None else fn(p[key],x)
 total=sum(area(*[V[j] for j in I[i:i+3]]) for i in range(0,len(I),3))
 fb=0
 if d['depth']>0:fb=sum(abs(v[2])<1e-7 and n[2]>.999 for v,n in zip(V,N))
 return {'vertices':len(V),'triangles':len(I)//3,'area':total,'fallback_plane_vertices':fb,'strips':z}
def preserve(a,b):
 r={'same_indices':a['I']==b['I']}
 for k in ['V','N','T']:
  r[k]=max((max(abs(i-j) for i,j in zip(x,y)) if isinstance(x,list) else abs(x-y) for x,y in zip(a[k],b[k])),default=0)
 # UV only compare finite values; all missing values intentionally changed
 r['max_finite_uv_shift']=max((max(abs(i-j) for i,j in zip(x,y)) for x,y in zip(a['UV'],b['UV']) if all(isinstance(v,(float,int)) for v in x+y)),default=0)
 return r
def run(d):
 out={}
 for k,x in d.items():
  y={q:x[q] for q in ['case','depth','size','glyphs']};y['missing_glyphs']=sum(g['repeat'] for g in x['glyphs'] if not g['font_valid'] and g['index']!=0)
  y['native']=report(x,x['native'])
  if 'candidate' in x:
   y['candidate']=report(x,x['candidate']);y['preserve']=preserve(x['native'],x['candidate'])
  out[k]=y
 return out
if __name__=='__main__':
 d=json.loads(next(x for x in open(sys.argv[1]) if x.startswith('{')))
 print(json.dumps(run(d),separators=(',',':')))
