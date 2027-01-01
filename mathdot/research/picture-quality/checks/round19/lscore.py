from show import *
import glob
for c in('spot_.25_12','spot_.1_12','spot_.25_6','spot_.25_30','omni_.25_12'):
    u=L(c+'_u');t=L(c+'_t');m=u>.15*np.percentile(u,99);
    if c[0]=='s':
        from scipy.ndimage import binary_erosion;m=binary_erosion(m,iterations=22)
    s=lambda n:np.clip(L(n)[m]/u[m],0,1.2);T=s(c+'_t');e=T<.97
    print(c,'lit pixels',m.sum(),'in shadow',e.sum(),{q:'%.1f dB'%(-20*np.log10(np.sqrt(np.mean((s(c+'_'+q)-T)**2)))) for q in('old2','new2','old5','new5')})
