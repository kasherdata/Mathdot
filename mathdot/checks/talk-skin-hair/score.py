import sys
from lib import *
a,b=exr('out/m_strands.exr'),exr('out/m_cards.exr'); face=(np.minimum(a,b)[...,0]>.9); hair=(np.maximum(a,b)[...,1]>.5)&~face; eye=np.minimum(a,b)[...,2]>.9
from scipy.ndimage import binary_erosion,gaussian_filter as gf
face=binary_erosion(face,iterations=3); face[700:]=False; hair[:, :290]=False
np.savez('masks.npz',face=face,hair=hair,eye=eye)
def sc(x,y,m,blur=0):
    X,Y=[tone(q).astype('f') for q in(x,y)]
    if blur: X,Y=[gf(q,(blur,blur,0)) for q in(X,Y)]
    d=np.abs(X-Y).max(-1)[m]; return '%5.1f %5.1f%%'%(d.mean(),100*(d>20).mean())
if __name__=='__main__':
    ref=exr('out/'+sys.argv[1]+'.exr'); print('pixels',face.sum(),hair.sum(),eye.sum())
    for q in sys.argv[2:]:
        x=exr('out/'+q+'.exr')*(1 if q[0]=='c' else 10); print('%-14s face %s  hair %s  eyes %s'%(q,sc(x,ref,face,1),sc(x,ref,hair,1),sc(x,ref,eye,1)))
