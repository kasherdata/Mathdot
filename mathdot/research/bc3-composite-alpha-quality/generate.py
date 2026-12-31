import numpy as np
from pathlib import Path
rng=np.random.default_rng(0x91e44b57);W,H=32,24
y,x=np.meshgrid(np.arange(H)/H,np.arange(W)/W,indexing='ij')
u=2*np.pi*x;v=2*np.pi*y
out=[]
for f in range(8):
    n=rng.uniform(-1,1,(H,W));c=np.zeros((H,W,4))
    if f==0: # colored wispy fog
        a=np.clip(.36+.35*np.sin(3*u+v)*np.cos(v*2)+.1*n,0,1);rgb=np.stack([.62+.08*n,.55+.1*n,.48+.08*n],-1)
    elif f==1: # stylized foliage alpha-soft silhouette and colored veins
        a=np.clip((np.cos(2*u)+np.sin(3*v)+.1*n)*1.5+.35,0,1);rgb=np.stack([.22+.08*np.sin(u*4),.65+.15*np.cos(v*4),.19+.06*n],-1)
    elif f==2: # colored translucent fabric/glass
        a=np.clip(.45+.35*np.sin(u*3+v*2),0,1);rgb=np.stack([.5+.42*np.sin(u*2),.45+.35*np.cos(v*2),.4+.25*np.sin(u+v)],-1)
    elif f==3: # soft opaque glyph features
        a=np.clip((np.sin(5*u+v)*np.cos(4*v)-.15)*4+.5,0,1);rgb=np.stack([.85+.05*n,.80+.06*n,.32+.05*np.sin(u)],-1)
    elif f==4: # antialiased sprite multicolored edges
        a=np.clip((np.sin(2*u+v)+np.sin(3*v)-.1)*3+.5,0,1);rgb=np.stack([.5+.45*np.sin(5*u),.5+.4*np.sin(v*3+u),.5+.35*np.cos(u*4-v)],-1)
    elif f==5: # bright color glow, soft radial opacity
        a=np.clip(.8*np.exp(-4*((np.sin(u*.5))**2+(np.sin(v*.5))**2))+.1*n,0,1);rgb=np.stack([.98+.02*n,.5+.35*np.cos(u),.24+.18*np.sin(v)],-1)
    elif f==6: # constant semitransparency with colored detail
        a=np.full((H,W),.38);rgb=rng.uniform(0,1,(H,W,3))
    else: # constant-color alpha variation, saturated endpoints
        a=np.clip(.5+.6*np.sin(u*2+v)+.05*n,0,1);rgb=np.broadcast_to(np.array([.32,.71,.89]),(H,W,3))
    c[:,:,:3]=rgb;c[:,:,3]=a
    # Transparent pixels have random invisible source colors, deliberate ordinary fix-alpha-edges control.
    c[a==0,:3]=rng.uniform(0,1,(np.sum(a==0),3))
    out.append(np.clip(np.rint(c*255),0,255).astype('uint8'))
Path('original.rgba').write_bytes(np.stack(out).tobytes())
