from profiles import *
from normal import *
def image():
 sc=domain('ear',.4);p=ports(sc,2);T=local_amp(sc,p);pn=normal_ports(sc,2);K=response_norm(sc,pn);nodes=normtree(pn);mass,dev=stat_tree(K,nodes);rows,st=compressnorm(K,nodes,mass,dev,.025)
 params=np.array([[[.16779463,.1306195,.11932046],[.11163067,.12237181,.14718724]],[[.08000044,.08000037,.12415145],[.08000044,.08000044,.08000044]]])
 # geometry panel: projected thickness in mm and actual mid surface.
 W,H=len(p['x']) if 'x' in p else p['shape'][1],p['shape'][2]
 nx=p['shape'][1];ny=p['shape'][2];scale=8;img=Image.new('RGB',(4*nx*scale,3*(ny*scale+24)),(18,19,20));dr=ImageDraw.Draw(img)
 for j,case in enumerate(['front','back','pattern']):
  L,q,I=grouped(sc,p,case);Ln,_,_=groupednorm(sc,pn,case);u,_=full(sc,q);ref=projected(sc,p,u);baseline=predict(sc,p,T,L,params,'burley','blur-first');v,b=evalnorm(rows,nodes,Ln,True,K.sum(2).T)
  # Show front-visible sheet (even with back illumination). Exposure selected from reference only.
  ref2=map3(p,ref)[1];base2=map3(p,baseline)[1];cv2=map3(p,v)[1]
  direct=map3(p,L)[1];panels=[('Incident',direct),('Full diffusion',ref2),('Thickness Burley',base2),('Compressed',cv2)]
  exposure=np.quantile(ref2[ref2>0],.97)*.45
  for i,(name,a) in enumerate(panels):
   if i==0:A=a
   else:A=a/(a+max(exposure,1e-12))
   A=np.clip(A,0,1)**(1/2.2);A=np.uint8(A.transpose(1,0,2)[::-1]*255);im=Image.fromarray(A).resize((nx*scale,ny*scale),Image.Resampling.NEAREST)
   xx=i*nx*scale;yy=j*(ny*scale+24);img.paste(im,(xx,yy+24));dr.text((xx+3,yy+3),f'{case}: {name}',fill='white')
  print('visual',case,'front visible baseline relative L2',err(base2,ref2),'compressed',err(cv2,ref2),'ref max',ref2.max(),flush=True)
 # Source geometry invalid after deformation: simple same projected source coordinate model, exact old full vs new.
 po=domain('posed',.4);p2=normal_ports(po,2);newL,q,I=groupednorm(po,p2,'back');u,it=full(po,q);target=projected(po,p2,u)
 lookup={tuple(a):i for i,a in enumerate(pn['source_ij'])};oldL=np.zeros((pn['source_M'],3));unknown=0
 for j,a in enumerate(p2['source_ij']):
  if tuple(a) in lookup:oldL[lookup[tuple(a)]]=newL[j]
  elif np.any(newL[j]>0):unknown+=1
 old=np.einsum('cij,jc->ic',K,oldL);print('pose stale old operator relative L2 projected',err(map3(p,old),map3(p2,target)),'unknown illuminated source groups',unknown,'total new groups',p2['source_M'],flush=True)
 b=io.BytesIO();img.quantize(colors=160).save(b,format='PNG',optimize=True);print('IMAGE '+base64.b64encode(b.getvalue()).decode(),flush=True)
if __name__=='__main__':image()
