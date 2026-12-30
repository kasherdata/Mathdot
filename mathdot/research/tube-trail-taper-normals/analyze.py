import json,math,sys
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def sub(a,b): return [x-y for x,y in zip(a,b)]
def unit(a):
 n=math.hypot(*a)
 return [x/n for x in a] if n>1e-15 else [0,0,0]
def angle(a,b):
 aa,bb=unit(a),unit(b)
 return math.degrees(math.atan2(math.hypot(*cross(aa,bb)),dot(aa,bb))) if math.hypot(*aa)>0 and math.hypot(*bb)>0 else 180
def maxdiff(A,B): return max((abs(a-b) for a,b in zip(A,B)),default=0)
def predict(d,v):
 a,b=d['a'],d['b'];delta=b-a
 if d['kind']=='linear' or d['kind']=='constant' or d['kind']=='singular': return a+delta*v,delta
 if d['kind']=='quadratic': return a+delta*v*v,2*delta*v
 return a+delta*(3*v*v-2*v*v*v),delta*(6*v-6*v*v)
def preserve(a,b):
 same=len(a['I'])==len(b['I']) and a['I']==b['I']
 D={n:0 for n in ['V','UV','T','weights','bones']};counts={}
 for n in D:
  counts[n]=[len(a[n]),len(b[n])]
  if n in ['V','UV']: D[n]=max((maxdiff(x,y) for x,y in zip(a[n],b[n])),default=0)
  else: D[n]=maxdiff(a[n],b[n])
 return {'same_indices':same,'max_attribute_diff':D,'counts':counts}
def report(d):
 n=d['native'];m=d['rings'];r=d['radial'];w=r+1;count=(m+1)*w;dep=d['depth'];slopes=[];rad=[]
 for j in range(m+1): rad.append(n['V'][j*w][2])
 for j in range(m): slopes.append((rad[j+1]-rad[j])/(n['V'][j*w][1]-n['V'][(j+1)*w][1]))
 radius_err=max(abs(rad[j]-predict(d,j/m)[0]) for j in range(m+1));baked_err=max(abs(d['sampled'][j]-predict(d,j/m)[0]) for j in range(m+1))
 singular=min(rad)<=1e-6
 out={k:d[k] for k in ['kind','depth','a','b','radial','rings']};out.update({'radius_error_max':radius_err,'baked_profile_error_max':baked_err,'radius_range':[min(rad),max(rad)],'vertex_count':len(n['V']),'side_vertex_count':count,'singular_refusal':singular,'models':{}})
 for key in ['native','central','bisector','cylinder']:
  if key not in d: continue
  a=d[key];errors=[];bands=[];neg=[];dotXT=[];cap=[];deg=0;winding=0;minarea=1e99
  for i in range(count):
   j=i//w;v=j/m;k=i%w;u=2*math.pi*(k/r if k<r else 0);X=[math.sin(u),0,math.cos(u)];s=predict(d,v)[1]/dep
   # apex reference is a one-sided directional cone limit only, and production candidate refuses singular.
   ref=unit([X[0],s,X[2]]);N=a['N'][i];errors.append(angle(N,ref));B=[]
   if j>0: B.append(unit([X[0],slopes[j-1],X[2]]))
   if j<m: B.append(unit([X[0],slopes[j],X[2]]))
   bands.append(max(angle(N,b) for b in B));T=a['T'][4*i:4*i+3];dotXT.append(abs(dot(unit(N),unit(T))))
  for i in range(count,len(a['V'])):
   y=a['V'][i][1];ref=[0,1 if y>0 else -1,0];cap.append(angle(a['N'][i],ref))
  for i in range(0,len(a['I']),3):
   ids=a['I'][i:i+3];p=[a['V'][v] for v in ids];cr=cross(sub(p[2],p[0]),sub(p[1],p[0]));area=math.hypot(*cr)/2
   if area<1e-10: deg+=1;continue
   minarea=min(minarea,area)
   nn=unit([sum(a['N'][v][k] for v in ids) for k in range(3)])
   winding+=dot(cr,nn)<0
  q={'side_max_angle':max(errors),'side_rms_angle':math.sqrt(sum(x*x for x in errors)/len(errors)),'side_gt_5':sum(x>5 for x in errors),'side_gt_15':sum(x>15 for x in errors),'band_max_angle':max(bands),'band_rms_angle':math.sqrt(sum(x*x for x in bands)/len(bands)),'cap_vertices':len(cap),'cap_max_angle':max(cap,default=0),'max_normal_tangent_dot':max(dotXT),'degenerate_triangles':deg,'opposed_triangles':winding,'min_area':minarea if minarea!=1e99 else None}
  if key in ['central','bisector']: q['preservation']=preserve(n,a)
  if key=='cylinder': q['side_position_diff']=max(maxdiff(x,y) for x,y in zip(n['V'][:count],a['V'][:count]));q['side_native_normal_diff_max']=max(angle(x,y) for x,y in zip(n['N'][:count],a['N'][:count]));q['side_candidate_normal_diff_max']={k:max(angle(x,y) for x,y in zip(d[k]['N'][:count],a['N'][:count])) for k in ['central','bisector'] if k in d}
  out['models'][key]=q
 return out
def parse(p): return json.loads(next(x for x in open(p) if x.startswith('{')))
if __name__=='__main__':
 print(json.dumps({k:report(d) for k,d in parse(sys.argv[1]).items()},separators=(',',':')))
