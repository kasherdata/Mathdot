import sys,struct;sys.path.insert(0,'/tmp/m18')
from mip import chain,load,q8,enc,np,sep,up,fit,lanc,box
from PIL import Image
# mip0 usual, mips box (as Godot does) or fitted; and a 4x smaller texture made both ways from the same master
def save(nm,M):open('/tmp/m18/g/%s.bin'%nm,'wb').write(b''.join((np.dstack([np.round(enc(np.clip(m,0,1))*255),np.full(m.shape[:2],255)])).astype(np.uint8).tobytes() for m in M))
def full(M,G,kind):
    from mip import blur
    n=M[-1].shape[0]//2;N=G.shape[0]
    while n>=1:
        f=N//n;b=sep(box(n,f),G)
        if kind=='fit' and n>=4:b=fit(up(n,f),sep(blur(N,f),G),b)
        M.append(q8(b));n//=2
    return M
for t in('brick','gravel','grass'):
    G=load('/tmp/m18/tex/%s.png'%t);save(t+'_box',full([G],G,'box'));save(t+'_fit',full([G],G,'fit'))
    f=4;n=G.shape[0]//f;b=sep(box(n,f),G);o=fit(up(n,f),G,np.clip(sep(lanc(n,f),G),0,1));save(t+'_s_box',[q8(b)]);save(t+'_s_fit',[q8(o)])
