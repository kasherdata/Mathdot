from probe import *
from PIL import Image
from io import BytesIO
from base64 import b64encode
def pixels(e,mode):
  uv=e[mode];rad=np.linalg.norm(uv,axis=-1);phi=np.arctan2(uv[...,1],uv[...,0]);r=rad/e['iris_r']
  # Original procedural texture, not a photograph.
  rip=.5+.24*np.sin(37*phi+8*r+.25*np.sin(17*phi))+.14*np.cos(81*phi-11*r)+.1*np.sin(13*phi+44*r)
  rings=np.clip(.45+.55*np.sin(11*r+.8*np.cos(7*phi)),0,1)
  iris=np.array([.12,.29,.21])[None,None,:]+rip[...,None]*np.array([.21,.28,.13])+rings[...,None]*np.array([.10,.07,.03])
  lim=np.clip((1-r)*18,0,1);iris=iris*lim[...,None]+np.array([.035,.045,.031])*(1-lim[...,None])
  iris=np.where((rad<2.1)[...,None],np.array([.008,.009,.007]),iris)
  sclera=np.stack([.61+.05*np.sin(e['yy']*.6),.56+.05*np.sin(e['yy']*.6),.52+.05*np.sin(e['yy']*.6)],axis=-1)
  # Thin ring around the corneal aperture is not intended as a physical scleral model.
  valid=e['valid_'+mode] if mode!='ref' else e['valid_ref']
  c=np.where((valid&(rad<=e['iris_r']))[...,None],iris,sclera)
  background=np.array([.065,.065,.065]);c=np.where(e['front'][...,None],c,background)
  # Same display-only catchlight in all variants, to show geometry comparison without specular bias.
  glow=np.exp(-((e['xx']+2.1)**2+(e['yy']-2.8)**2)/.19)*.65
  c=np.where(e['front'][...,None],np.clip(c+glow[...,None],0,1),c)
  return np.rint(np.clip(np.where(c<=.0031308,12.92*c,1.055*np.power(c,1/2.4)-.055),0,1)*255).astype(np.uint8)
def rendered():
  k=train();modes=['un','screen','one','exact','ref'];labels=['No refraction','Tuned screen offset','One interface','Two conics','Numeric reference']
  s=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="650" viewBox="0 0 1000 650"><rect width="1000" height="650" fill="#222"/>','<g fill="#eee" font-family="sans-serif"><text x="10" y="24" font-size="18">Authored synthetic eye: iris/pupil parallax with identical procedural texture</text><text x="10" y="44" font-size="13">Orthographic crops, same decorative catchlight. Not a full physically lit eye or clinical model.</text>']
  for j,l in enumerate(labels):s.append(f'<text x="{10+198*j}" y="67" font-size="13">{l}</text>')
  for i,ang in enumerate([0,45,60]):
    e=eye(EYES[0],ang,k)
    for j,m in enumerate(modes):
      a=pixels(e,m);b=BytesIO();Image.fromarray(a).quantize(colors=96).save(b,format='PNG');b64=b64encode(b.getvalue()).decode()
      s.append(f'<image x="{10+198*j}" y="{80+i*188}" width="169" height="169" style="image-rendering:pixelated" href="data:image/png;base64,{b64}"/>')
    s.append(f'<text x="10" y="{267+i*188}" font-size="13">View angle {ang}°</text>')
  s.append('</g></svg>');return ''.join(s)
if __name__=='__main__': print(rendered())
