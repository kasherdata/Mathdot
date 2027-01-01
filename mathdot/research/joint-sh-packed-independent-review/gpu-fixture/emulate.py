"""Frozen packed maps, manual shared taps and quantized-weight proxy, no GPU."""
import json,numpy as np,math
from pathlib import Path
F=np.float32
f=json.loads(Path('fixture.json').read_text());N=f['size'];M=f['mips']
def unpack(s):
    arr=np.frombuffer(bytes.fromhex(s),dtype='<f2').astype(float);off=0;out=[]
    for l in range(M):
        sz=N>>l;num=sz*sz*4;out.append(arr[off:off+num].reshape(sz,sz,4));off+=num
    assert off==len(arr);return out
maps=[[unpack(s) for s in a] for a in f['maps']]
def weights(uv,lod,bits):
    uv=np.array(uv,F);lod=F(lod);lo=int(np.floor(lod));hi=min(lo+1,M-1);a=F(lod-F(lo))
    if bits:a=F(round(float(a)*((1<<bits)-1))/((1<<bits)-1))
    out={}
    for lev,lw in [(lo,F(1)-a),(hi,a)]:
        sz=N>>lev;p=uv*F(sz)-F(.5);ij=np.floor(p).astype(int);frac=p-ij.astype(F)
        if bits:frac=F(np.round(frac*((1<<bits)-1))/((1<<bits)-1))
        for y in [0,1]:
            for x in [0,1]:
                pos=(int((ij[0]+x)%sz),int((ij[1]+y)%sz),lev);w=F(F(F(lw)*(frac[0] if x else F(1)-frac[0]))*(frac[1] if y else F(1)-frac[1]))
                if w>0:out[pos]=F(out.get(pos,F(0))+w)
    return out
def aggregate(layer,w):
    return np.array([sum(float(wt)*maps[j][layer][lev][y,x] for (x,y,lev),wt in w.items()) for j in range(4)])
def raw(q,data):
    L=np.array(q['L'],F).astype(float);m=f['metadata'][q['layer']];v1=np.array(m['v1'],F);U0=np.array(m['U0'],F);U1=np.array(m['U1'],F)
    p,z0,z1,R=data[2];V=data[:2].reshape(-1);J=p*v1+z0*U0+z1*U1
    pred=q['L0']*(q['d0']+q['delta']*p)+np.dot(L,q['d0']*V+q['delta']*J)
    ep=np.full(8,2**-12);ep[5]=2**-11
    total=abs(q['d0'])*np.dot(abs(L),ep);joint=abs(q['delta'])*np.linalg.norm(np.r_[q['L0'],L])*R
    mag=abs(q['L0'])*(abs(q['d0'])+abs(q['delta']*p))+abs(q['d0'])*np.dot(abs(L),abs(V))+abs(q['delta'])*np.dot(abs(L),abs(p*v1)+abs(z0*U0)+abs(z1*U1))
    return pred,total*(1+4e-6)+joint*(1+4e-6)+4e-6*mag+2e-6
stat={};maxerr={0:0.,8:0.,4:0.};maxstatic=0.;maxwrong=0.
for q in f['queries']:
    fam=q['family'];li=q['layer'];refdict={(t['x'],t['y'],t['mip']):float(F(t['raw'])) for t in q['taps']}
    for bits in [0,8,4]:
        w=weights(q['uv'],q['lod'],bits);assert set(w)<=set(refdict) and abs(sum(w.values())-1)<2e-6
        if bits==0:assert all(abs(float(w[(t['x'],t['y'],t['mip'])])-t['weight'])<1e-6 for t in q['taps'])
        data=aggregate(li,w);pred,bound=raw(q,data);ref=sum(float(wt)*refdict[k] for k,wt in w.items())
        bound+=abs(sum(w.values())-1)*abs(q['d0']*q['L0'])
        err=abs(pred-ref);assert err<=bound+1e-6
        maxerr[bits]=max(maxerr[bits],err)
        if not q['mismatch']:stat.setdefault(fam,{}).setdefault(bits,0);stat[fam][bits]+=int(bound<=.001)
        if q['static']:maxstatic=max(maxstatic,abs(data[3,0]-ref));assert abs(data[3,0]-ref)<.001
        if q['mismatch']:
            wrong=aggregate(li,weights([q['uv'][0]+1/N,q['uv'][1]],q['lod'],bits));data[2]=wrong[2];p,_=raw(q,data);maxwrong=max(maxwrong,abs(p-ref))
print('accepted by common fraction proxy',stat,'max error',maxerr,'max static',maxstatic,'max shifted wrong',maxwrong)
assert stat['fixed_classes'][0]>=38 and stat['root_stripe'][0]>=35 and stat['correlated_random'][0]<25 and maxwrong>.001
