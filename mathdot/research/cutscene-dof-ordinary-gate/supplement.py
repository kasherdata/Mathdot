"""Supplemental stronger ordinary far-only physical hold and true isolated BG comparison."""
from native_dof_model import *
from portrait_compare import load
import sys,time
D=sys.argv[1]
for which in ['moderate','strong']:

 data,meta=load(D,which);rgb=data['pinhole'];depth=data['depth'];alpha=data['subject_alpha'];focus=meta['focus_m'];fstop=meta['fstop'];radius=meta['focal_mm']*.001/(2*fstop);coc,coef=aperture_coc(depth,focus,meta['vertical_fov_deg'],rgb.shape[0],radius);b,cap,params=practical_far_physical_hold(depth,alpha,focus,coef,data['background_depth']);out={};cost={}
 for shape in ['hex','circle']:
  q,c=(native_separable(rgb,b,cap,'hex',3) if shape=='hex' else native_circle(rgb,b,cap,3));out['practical far physical hold high '+shape]=q;cost[shape]=c
 sub=data['subject_premult'];bg=data['background'];pin=layer_comp(sub,alpha,bg);candidate_p=rgb-(1-alpha[...,None])*bg;residual=np.max(np.abs(tone(pin)-tone(rgb)),axis=-1);use=((alpha>.995)|((alpha>.01)&(residual<.015)&(np.min(candidate_p,axis=-1)>=0)))&(np.min(candidate_p,axis=-1)>=-1e-6);preserved=np.where(use[...,None],np.maximum(candidate_p,0),sub);pinpres=layer_comp(preserved,alpha,bg)
 if 'background_dof' in data:
  out['actual aperture bg + sharp subject']=layer_comp(sub,alpha,data['background_dof']);out['actual aperture bg + preserved subject']=layer_comp(preserved,alpha,data['background_dof'])
 masks=regions(alpha,face_rect=meta['face_rect'],hair_rect=meta['hair_rect']);row={'which':which,'far_physical_hold':params,'metrics':metrics(out,data['reference'],masks),'source_layer_composite_vs_actual_pinhole':metrics({'isolated layers':pin,'preserved layer':pinpres},rgb,masks),'face_detail':detail(out,data['reference'],rgb,masks['authored_face_roi']),'preserve_pixels':int(use.sum()),'cost':cost}
 print(json.dumps(row),flush=True)
 if which=='strong':
  for k in ['practical far physical hold high circle','actual aperture bg + preserved subject']:
   if k in out:output_jpeg(out[k],which+'-'+k.replace(' ','-').replace('+','plus')+'.jpg');time.sleep(.8)
