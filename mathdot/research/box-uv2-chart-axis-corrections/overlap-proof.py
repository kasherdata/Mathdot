import json,sys
d=json.load(open(sys.argv[1]));out={}
for model in ['native','front','bottom','both']:
 z={'max_area_delta':0,'max_inside_overlap':0,'cases':0,'pairs':0,'max_pair':None,'sign_uniform':True}
 for k,x in d.items():
  m=x['models'][model];B=m['uv_bounds'];hint=m['hint'];hit=False
  for a,A in B.items():
   q=m['faces'][a]
   z['max_area_delta']=max(z['max_area_delta'],abs((A[2]-A[0])*(A[3]-A[1])-q['uv_area_px']))
   z['sign_uniform']&=q['negative_sign'] in [0,q['tris']]
   for b,C in B.items():
    if a>=b:continue
    dx=min(A[2],C[2],hint[0])-max(A[0],C[0],0);dy=min(A[3],C[3],hint[1])-max(A[1],C[1],0)
    if dx>1e-4 and dy>1e-4:
     hit=True;z['pairs']+=1
     if dx*dy>z['max_inside_overlap']:z['max_inside_overlap']=dx*dy;z['max_pair']=[k,a,b]
  z['cases']+=hit
 out[model]=z
 print('',end='')
print(json.dumps(out,indent=2))
