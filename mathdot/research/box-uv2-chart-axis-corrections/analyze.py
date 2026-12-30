import json,math,sys
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def norm(a):return math.hypot(*a)
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def unit(a):
 n=norm(a)
 return [x/n for x in a]
def face(p,kind,sz):
 eps=1e-5*max(sz);n=cross(sub(p[2],p[0]),sub(p[1],p[0]))
 if all(abs(v[2]-sz[2]/2)<eps for v in p):return 'front'
 if all(abs(v[2]+sz[2]/2)<eps for v in p):return 'back'
 if all(abs(v[1]+sz[1]/2)<eps for v in p):return 'bottom'
 if kind=='box' and all(abs(v[1]-sz[1]/2)<eps for v in p):return 'top'
 return 'right' if n[0]>0 else 'left'
def metric(p,uv,hint):
 a=sub(p[1],p[0]);b=sub(p[2],p[0]);l=norm(a)
 if l<1e-12:return None
 x=dot(b,unit(a));area=norm(cross(a,b))/2;y=2*area/l
 if y<1e-12:return None
 P=[[q[0]*hint[0],q[1]*hint[1]] for q in uv];u=sub(P[1],P[0]);v=sub(P[2],P[0])
 A=u[0]/l;C=u[1]/l;B=(v[0]-A*x)/y;D=(v[1]-C*x)/y
 tr=A*A+B*B+C*C+D*D;det=A*D-B*C;smax=math.sqrt(max(0,(tr+math.sqrt(max(0,tr*tr-4*det*det)))/2));smin=abs(det)/smax if smax else 0
 return area,smin,smax,det,P
def stats(d,m):
 z={};corners={};deg=0
 V=m['V'];U=m['U2'];I=m['I'];hint=m['hint'];total_area=0
 for i in range(0,len(I),3):
  ids=I[i:i+3];p=[V[j] for j in ids];u=[U[j] for j in ids];g=metric(p,u,hint)
  if g is None:deg+=1;continue
  area,smin,smax,det,px=g;f=face(p,d['kind'],d['size']);total_area+=area
  q=z.setdefault(f,{'tris':0,'area':0,'min_density':1e99,'max_density':0,'max_anisotropy':0,'weighted_min':0,'weighted_max':0,'uv_area_px':0,'negative_sign':0,'degenerate_uv':0})
  q['tris']+=1;q['area']+=area;q['min_density']=min(q['min_density'],smin);q['max_density']=max(q['max_density'],smax);q['max_anisotropy']=max(q['max_anisotropy'],smax/smin if smin>0 else 1e99);q['weighted_min']+=area*smin;q['weighted_max']+=area*smax;q['uv_area_px']+=area*abs(det);q['negative_sign']+=det<0;q['degenerate_uv']+=abs(det)<1e-12
  corners.setdefault(f,[]).extend(px)
 for q in z.values():
  q['weighted_min']/=q['area'];q['weighted_max']/=q['area']
 bounds={f:[min(p[0] for p in L),min(p[1] for p in L),max(p[0] for p in L),max(p[1] for p in L)] for f,L in corners.items()}
 pos_overlap=[];clearance=[]
 for i,(a,A) in enumerate(bounds.items()):
  for b,B in list(bounds.items())[i+1:]:
   dx=min(A[2],B[2])-max(A[0],B[0]);dy=min(A[3],B[3])-max(A[1],B[1]);
   if dx>1e-4 and dy>1e-4:pos_overlap.append([a,b,dx*dy])
   else: clearance.append(max(-dx,-dy))
 lo=min((q['min_density'] for q in z.values()),default=0);hi=max((q['max_density'] for q in z.values()),default=0);mxa=max((q['max_anisotropy'] for q in z.values()),default=0)
 return {'hint':hint,'hint_area':hint[0]*hint[1],'geom_area':total_area,'min_density':lo,'max_density':hi,'max_anisotropy':mxa,'area_weighted_min':sum(q['weighted_min']*q['area'] for q in z.values())/total_area if total_area else 0,'area_weighted_max':sum(q['weighted_max']*q['area'] for q in z.values())/total_area if total_area else 0,'faces':z,'uv_bounds':bounds,'rectangle_overlaps':pos_overlap,'min_rect_clearance':min(clearance,default=None),'geom_degenerate':deg,'uv_out_of_range':sum(any(x<-1e-6 or x>1+1e-6 for x in p) for p in U),'triangles':sum(q['tris'] for q in z.values())}
def attrs(a,b):
 r={'same_indices':a['I']==b['I']}
 for k in ['V','UV','N','T']:
  r[k]=max((max(abs(i-j) for i,j in zip(x,y)) if isinstance(x,list) else abs(x-y) for x,y in zip(a[k],b[k])),default=0)
 return r
def report(d):
 o={k:d[k] for k in ['kind','size']};o['models']={}
 for k in ['l','subdiv','k_exact','k_budget','xatlas_err']:
  if k in d:o[k]=d[k]
 for key in ['native','front','bottom','both']:
  if key in d:
   z=stats(d,d[key]);o['models'][key]=z
   if key in ['front','bottom','both']:z['preservation']=attrs(d['native'],d[key])
 if d['kind']=='prism':
  w,h,z=d['size'];l=d['l'];sr=math.hypot(h,w*(1-l));sl=math.hypot(h,w*l);o['analytic_area']=w*h+z*(w+sr+sl);o['slope_lengths']=[sr,sl];o['old_projected_area_proxy']=w*h+z*(w+2*h)
 return o
def parse(p):return json.loads(next(x for x in open(p) if x.startswith('{')))
if __name__=='__main__':print(json.dumps({k:report(d) for k,d in parse(sys.argv[1]).items()},separators=(',',':')))
