# writes sky_table.bin: 26 sun heights x 2 parts x 6 azimuths x 16 elevations x RGB, then the sun's own colour for each height (32-bit floats)
from sky import *
Z=np.load('/tmp/m19/sky.npz');SE,psi=Z['SE'],Z['psi'];EL=np.radians(np.linspace(0,1,16)**2*90);AZ=np.linspace(0,np.pi,6)
B=parts(EL[None,None],AZ[None,:,None],SE[:,None,None],psi);T=np.stack([B[0]+B[2]/pr(B[3])[...,None],B[1]],1)
c=Tsun(np.full(26,Rg+.2),np.sin(SE));np.concatenate([np.degrees(SE),T.ravel(),c.ravel()]).astype('f4').tofile('/tmp/m19/g/sky_table.bin');print(T.shape,T.min(),T.max(),np.round(c[[9,11,15,25]],3))
