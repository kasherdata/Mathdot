"""Actual unscaled 2x2 full-frame comparison."""
from native_dof_model import *
from portrait_compare import load
import sys
D=sys.argv[1]
data,meta=load(D,'strong');rgb=data['pinhole'];depth=data['depth'];alpha=data['subject_alpha'];focus=meta['focus_m'];radius=meta['focal_mm']*.001/(2*meta['fstop']);coc,coef=aperture_coc(depth,focus,meta['vertical_fov_deg'],rgb.shape[0],radius);b,cap=physical_matched(depth,focus,coef);native,_=native_circle(rgb,b,cap,3);ph,phcap,_=practical_far_physical_hold(depth,alpha,focus,coef,data['background_depth']);hold,_=native_circle(rgb,ph,phcap,3)
sub=data['subject_premult'];bg=data['background'];pin=layer_comp(sub,alpha,bg);p=rgb-(1-alpha[...,None])*bg;residual=np.max(np.abs(tone(pin)-tone(rgb)),axis=-1);use=((alpha>.995)|((alpha>.01)&(residual<.015)&(np.min(p,axis=-1)>=0)))&(np.min(p,axis=-1)>=-1e-6);pres=np.where(use[...,None],np.maximum(p,0),sub);layer=layer_comp(pres,alpha,data['background_dof'])
from PIL import ImageDraw
sheet=Image.new('RGB',(1280,1000),(16,16,16));draw=ImageDraw.Draw(sheet)
for i,(title,im) in enumerate([('Ordinary high circle, lens-matched',native),('Ordinary far-only high circle, subject hold',hold),('True hidden aperture background + sharp subject',layer),('Actual full Cycles finite-aperture reference',data['reference'])]):
 x=(i%2)*640;y=(i//2)*500;draw.text((x+6,y+4),title,fill='white');sheet.paste(Image.fromarray(display(im)),(x,y+20))
f=io.BytesIO();sheet.save(f,format='JPEG',quality=86,subsampling=0);raw=f.getvalue();print(json.dumps({'image':'strong-full-frame-1to1-comparison.jpg','base64':base64.b64encode(raw).decode(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'size':sheet.size}),flush=True)
