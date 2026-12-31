#!/usr/bin/env python3
"""Optional high-quality detail tier: actual staged shaded-ray variance, not history guessing."""
from experiment import *
def full16_moments(t):
    acc=np.zeros((H,W,3),np.float32);mt=np.zeros_like(acc);mt2=np.zeros_like(acc)
    for y in (np.arange(4,dtype=np.float32)+.5)/4-.5:
        for x in (np.arange(4,dtype=np.float32)+.5)/4-.5:
            c=ray_cast(X+x,Y+y,t);acc+=c;q=tm(c);mt+=q;mt2+=q*q
    return acc/16,np.sqrt(np.maximum(mt2/16-(mt/16)**2,0).mean(-1))
def full32(t):
    # 32 samples: each 4x4 cell contributes two opposed diagonal centers, not 8x4 anisotropic.
    a=np.zeros((H,W,3),np.float32)
    for j in range(4):
        for i in range(4):
            for s in [-1,1]:
                dx=s/16;dy=s/16*(1 if (i+j)%2==0 else -1)
                a+=ray_cast(X+(i+.5)/4-.5+dx,Y+(j+.5)/4-.5+dy,t)
    return a/32
def run_hq(times=(10,11,12,13)):
    last={};pictures={}
    for t in times:
        start=time.perf_counter()
        s16,sd=full16_moments(t)
        high,_=authored_guide(t)
        # Data-dependent actual sample variance, no reference consulted; geometry guard protects missed wires.
        risk=np.any(hood((sd>.018)|high),axis=0)
        extra=sample_grid(t,8,8,risk)
        # Both individually uniform strata: combine actual 16+64 samples with equal per-ray weight.
        highq=s16.copy();highq[risk]=(16*s16[risk]+64*extra)/80
        s32=full32(t);s64=sample_grid(t,8,8);ref=sample_grid(t,12,12)
        methods={'full16':s16,'full32':s32,'adaptive80':highq,'full64':s64,'reference144':ref}
        scores={}
        for k,a in methods.items():scores[k],last[k]=metrics(a,ref,last.get(k),risk)
        rec={'frame':t,'scores':scores,'risk_fraction':float(risk.mean()),'rays':float(16+64*risk.mean()),'sparse_dense_max':float(np.max(abs(extra-s64[risk]),initial=0)),'cpu_model_seconds':time.perf_counter()-start}
        print(json.dumps({'hq_record':rec}),flush=True)
        if t in [times[0],times[-1]]:
            lab=['16 rays','32 rays','Adaptive 16+64','64 rays','Reference144']
            img=montage(list(methods.values()),lab,2,(54,27,137,103))
            print(json.dumps({'image':f'hq-{t:02}-detail.jpg',**encode(img,94)}),flush=True)
        pictures[t]=[methods[k][39:91,67:123].copy() for k in methods]
    labels=['16','32','adaptive80','64','ref144'];w=112;h=104
    sheet=Image.new('RGB',(80+w*len(times),24+h*len(labels)),'#151515');d=ImageDraw.Draw(sheet)
    for j,t in enumerate(times):d.text((80+j*w+4,5),f'frame {t}',fill='white')
    for i,label in enumerate(labels):
        d.text((4,24+i*h+3),label,fill='white')
        for j,t in enumerate(times):
            a=pictures[t][i];im=Image.fromarray((np.clip(display(a),0,1)*255+.5).astype('u1')).resize((w,h),Image.Resampling.NEAREST)
            sheet.paste(im,(80+j*w,24+i*h))
    print(json.dumps({'image':'hq-temporal-strip.jpg',**encode(sheet,92)}),flush=True)
if __name__=='__main__':run_hq()
