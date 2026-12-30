import numpy as np
from PIL import Image
n=1024;x=(np.arange(n)+.5)/n
h=.025*np.exp(-((np.mod(5*x,1)-.5)/.17)**2);g=np.gradient(h,1/n)
Image.fromarray(np.tile((h/.025*255).round().astype(np.uint8),(n,1))).save('godot/height.png')
N=np.stack([-g,0*g,1+0*g],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True)
Image.fromarray(np.tile(((N*.5+.5)*255).round().astype(np.uint8),(n,1,1))).save('godot/normal.png')
