import json,math,numpy as np
np.seterr(all='ignore')
F=np.float32;H=np.float16
rows=json.load(open('fixture.json'))['rows']
for ftz in [False,True]:
 counts=[0]*5;diag=[0]*5;fails=[];maxrel=0;maxwr=0;ordmax=0;rawbad=0
 def h(x):
  x=H(x)
  return H(np.where(abs(x)<2**-14,0,x)) if ftz else x
 for i,row in enumerate(rows):
  orig=np.array(row['input']);v=h(orig);r,a,f,e=v[:4];hh,V,L=v[4:7],v[8:11],v[12:15];light,atten,coat,spec=v[16:20];acc=v[20];nl=L[2];nv=h(max(V[2],h(.0001)))
  converted=np.all(v.astype(float)==orig)
  ar=h(r*r);aspect=h(np.sqrt(h(h(1)-h(a*h(.9)))));ax,ay=h(ar/aspect),h(ar*aspect);a2=h(ax*ay)
  vv=F([h(ay*hh[0]),h(ax*hh[1]),h(a2*hh[2])]);w=h(F(a2)/np.sum(vv*vv,dtype=F));d=h(h(h(a2*w)*w)*h(1/np.pi))
  def length(q):return h(np.sqrt(h(np.sum(h(q*q),dtype=H))))
  lv=h(nl*length(h([h(ax*V[0]),h(ay*V[1]),nv])));ll=h(nv*length(h([h(ax*L[0]),h(ay*L[1]),nl])))
  g=min(h(h(.5)/h(lv+ll)),H(65504))
  raw=h(acc+h(h(h(h(h(h(h(h(e*nl)*d)*f)*g)*light)*atten)*coat)*spec)) if r>0 else acc
  rawbad+=not np.isfinite(raw)
  if not converted:status=4
  elif not (0<r<=1 and abs(a)<=1 and nl>0 and V[2]>0 and np.dot(F(hh),F(hh))>.5):status=0
  else:
   r,a=F(r),F(a);A=F(r*r);Asp=F(np.sqrt(F(1)-a*F(.9)));x,y=A/Asp,A*Asp
   q=F([F(hh[0])/x,F(hh[1])/y,F(hh[2])]);q=F(1)/np.sum(q*q,dtype=F);d1=F(q*q)/(F(np.pi)*x*y)
   a1=F(nl)*np.linalg.norm(F([x*F(V[0]),y*F(V[1]),F(nv)]));a2=F(nv)*np.linalg.norm(F([x*F(L[0]),y*F(L[1]),F(nl)]));g1=F(.5)/F(a1+a2)
   wide=F(acc)+F(e)*F(nl)*d1*F(f)*g1*F(light)*F(atten)*F(coat)*F(spec)
   if not np.isfinite(wide) or wide>65504 or wide<0:status=3
   elif r>=F(.125):status=2
   else:status=1
  (diag if row['diagnostic'] else counts)[status]+=1
  if row['diagnostic'] and status==4:continue
  if status!=row['status']:fails.append(('status',i,status,row['status']));continue
  if status==1:
   out=h(wide);rel=abs(float(out)-row['wanted'])/max(abs(row['wanted']),1e-6);wr=abs(float(wide)-row['wide'])/max(abs(row['wide']),1e-6)
   maxrel=max(maxrel,rel);maxwr=max(maxwr,wr)
   if rel>=.002 or wr>=.0001:fails.append(('promoted',i,rel,wr))
  if status==2:
   rel=abs(float(raw)-row['wide'])/max(row['wide'],1e-6);ordmax=max(ordmax,rel)
   if not np.isfinite(raw) or rel>=.015:fails.append(('ordinary',i,rel))
 print('ftz',ftz,'counts',counts,'diagnostic',diag,'rawbad',rawbad,'promoted_maxrel',maxrel,'wide_maxrel',maxwr,'ordinary_maxrel',ordmax,'fails',len(fails),fails[:6])
