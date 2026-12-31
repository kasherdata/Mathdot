from PIL import Image;import numpy as np
from scipy import ndimage as N
L=lambda n:np.asarray(Image.open(f'pop/{n}.png').convert('RGB')).astype(float)
g=lambda a:a@[.3,.59,.11]
ev=g(L('m2'));us=g(L('m0'))
bl=lambda a:N.gaussian_filter(a,6)
print('usual vs everywhere: visible px',round((abs(ev-us)>12).mean()*100,1),'%')
for R in(4,6,8,12):
  for f in('0.25',2,4):
    a=g(L(f'{R}_{f}_0'));b=g(L(f'{R}_{f}_1'));d=abs(a-b)
    big=N.label(N.binary_opening(d>20,np.ones((2,2))))[1]
    print(R,f,'px changed >12: %d'%(d>12).sum(),' spots over 20: %d'%big,' max blurred %.1f'%abs(bl(a)-bl(b)).max(),' differs from everywhere %.1f%%'%((abs(ev-a)>12).mean()*100))
