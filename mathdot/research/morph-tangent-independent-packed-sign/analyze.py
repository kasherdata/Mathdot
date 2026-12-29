"""Source-like RD pack model on actual native packed source words; no GPU instruction claim."""
import numpy as np,json,math,collections
F=np.float32
def dot(a,b):p=F(a*b);return F(F(p[0]+p[1])+p[2])
def normal(a):
 l=F(np.sqrt(dot(a,a)));return a/l if l!=0 else None
def decode(w):
 xx=F(F(F(w&65535)/F(65535))*F(2)-F(1));yy=F(F(F(w>>16)/F(65535))*F(2)-F(1))
 x=xx;y=F(F(abs(yy))*F(2)-F(1))
 v=np.array([x,y,F(F(1)-abs(x)-abs(y))],F);t=F(max(-v[2],0))
 v[:2]+=F(t*(-np.sign(v[:2])));n=normal(v)
 return n,int(np.sign(yy))
def encode(t,sgn,bias=False):
 q=t/F(F(abs(t[0])+abs(t[1]))+abs(t[2]))
 if q[2]>=0:o=q[:2].copy()
 else:o=F((F(1)-abs(q[[1,0]]))*np.where(q[:2]>=0,F(1),F(-1)))
 o=F(o*F(.5)+F(.5))
 if bias:o[1]=max(o[1],F(1/32767))
 pre=float(o[1])
 o[1]=F(o[1]*F(.5)+F(.5))
 if sgn<0:o[1]=F(1-o[1])
 if o[0]==0 and o[1]==1:o[0]=1
 v=np.clip((o*F(65535)).astype(np.int64),0,65535)
 return int(v[0]|(v[1]<<16)),pre
rows=json.loads(next(l for l in open('native.log') if l.startswith('[')))
c=collections.Counter();first=[];maxdecode=0.;control=[];inactive_changes=[];inactive_norm_changes=[];pre_values=[]
for r in rows:
 a,sgn=decode(r['base_word']);b,bs=decode(r['shape_word'])
 maxdecode=max(maxdecode,max(abs(a-np.array(r['base'][:3],F))),max(abs(b-np.array(r['shape'][:3],F))))
 if sgn!=r['base'][3] or bs!=r['shape'][3]:c['decode_sign_mismatch']+=1
 w=F(r['weight']);active=abs(w)>F(.0001)
 if not active:
  c['inactive']+=1
  if r['bake_word']!=r['base_word']:c['inactive_source_repack_changed']+=1;inactive_changes.append([r['name'],float(w),r['base_word'],r['bake_word']])
  if r['corrected_norm'] and r['corrected_norm'][0]!=r['bake_word']:c['inactive_normalize_changes_old_word']+=1;inactive_norm_changes.append([r['name'],float(w),r['bake_word'],r['corrected_norm'][0]])
 if not active:t=a
 elif r['relative']:t=F(a+b*w)
 else:t=F(a*F(1-w)+b*w)
 tn=normal(t)
 if tn is None:c['zero_mix']+=1;continue
 rd,pre=encode(tn,sgn);bias,_=encode(tn,sgn,True)
 s2=decode(rd)[1]
 if r['corrected'] and r['corrected_norm'] and r['corrected'][0]!=r['corrected_norm'][0]:c['native_l1_vs_l2_pack_difference']+=1
 if s2!=sgn:
  c['source_rd_pack_sign_flip']+=1;pre_values.append(pre)
  if active:c['active_rd_pack_sign_flip']+=1
  if decode(bias)[1]==sgn:c['bias_model_preserves']+=1
  if r['corrected_norm'] and bias==r['corrected_norm'][0]:c['bias_word_matches_native_corrected_norm']+=1
  if len(first)<6:first.append({"name":r['name'],"weight":float(w),"base_word":r['base_word'],"target_word":r['shape_word'],"expected_sign":sgn,"rd_encoded_word":rd,"rd_y":rd>>16,"pre_oct_y":pre,"rd_decode_sign":s2,"biased_word":bias,"native_corrected_sign":r['corrected'][1][3] if r['corrected'] else None,"source_like_mix":t.tolist()})
 if r['name'] in ['normalized90','relative_sign','relative_cancel','nonunit','relative_negative_clear']:
  def angle(a,b):return math.degrees(math.acos(min(1.,max(-1.,float(np.dot(np.array(a)/np.linalg.norm(a),np.array(b)/np.linalg.norm(b)))))))
  control.append((r['name'],float(w),r['mix_length'],r['bake'][3],r['corrected'][1][3] if r['corrected'] else None,angle(r['bake'][:3],r['corrected'][1][:3]) if r['corrected'] else None,r['base_word'],r['bake_word']))
print('rows',len(rows),'max source-like decoded component difference vs actual native',maxdecode,'counts',dict(c))
print('pre-oct y flip range',min(pre_values),max(pre_values),'threshold',1/65535)
print('inactive source repack changed',inactive_changes,'explicit normalize changed old',inactive_norm_changes)
print('first source-like RD pack boundary cases',json.dumps(first,indent=2))
for x in control:print('control',*x)
# Degenerate relative cancellation is recorded rather than asserting GPU normalize(0) behavior.
for r in rows:
 if r['name']=='relative_cancel' and r['weight']==-1:print('degenerate actual native bake',r['mix'],r['bake'],r['bake_word'],'no corrected pack')
