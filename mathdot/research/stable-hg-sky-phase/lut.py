"""Offline authored fixed g, cap radius LUT. Ideal filtering and fraction stress."""
from cap import *
F=np.float32
def mapped(delta,alpha,d,kind):
    if kind=='linear':return delta/PI
    if kind=='center_log':return np.arcsinh(delta/d)/np.arcsinh(PI/d)
    lo=np.arcsinh(-alpha/d);hi=np.arcsinh((PI-alpha)/d)
    return (np.arcsinh((delta-alpha)/d)-lo)/(hi-lo)
def inverse(x,alpha,d,kind):
    if kind=='linear':return x*PI
    if kind=='center_log':return d*np.sinh(x*np.arcsinh(PI/d))
    lo=np.arcsinh(-alpha/d);hi=np.arcsinh((PI-alpha)/d)
    return alpha+d*np.sinh(lo+x*(hi-lo))
def eval_lut(a,alpha,N,kind,delta,store='f32',frac_bits=None):
    ds=inverse(np.linspace(0,1,N),alpha,1-a,kind)
    ds=np.clip(ds,0,PI);ds[0]=0;ds[-1]=PI
    m=np.array([cap_mass(a,float(d),alpha,32) for d in ds])
    vals=np.log(m);offset=0.;span=1.
    if store=='f16':vals=vals.astype(np.float16).astype(float)
    elif store=='u16':
        offset=float(vals.min());span=float(vals.max()-offset)
        vals=np.round((vals-offset)/span*65535)/65535*span+offset
    elif store=='f32':vals=vals.astype(F).astype(float)
    x=mapped(delta,alpha,1-a,kind)*(N-1)
    i=np.minimum(np.floor(x).astype(int),N-2);frac=x-i
    if frac_bits:frac=np.round(frac*((1<<frac_bits)-1))/((1<<frac_bits)-1)
    return np.exp(vals[i]*(1-frac)+vals[i+1]*frac)
def main():
    results={}
    for a,alpha in [(0.8,.00465),(.99,.00465),(.9999,.00465),(.999999,.00465),(float(np.nextafter(F(1),F(0))),.00465),(.9999,.0001),(.9999,.1)]:
        N=1600;delta=np.concatenate([rng.uniform(0,PI,N//4),rng.uniform(0,alpha*2,N//4),np.clip(alpha+(1-a)*np.sign(rng.uniform(-1,1,N//4))*np.exp(rng.uniform(-6,6,N//4)),0,PI),np.exp(rng.uniform(np.log(1e-9),np.log(PI),N//4))])
        ref=np.array([cap_mass(a,float(d),alpha,128) for d in delta])
        row={}
        for n in [128,256,512]:
            for kind in ['linear','center_log','edge_log']:
                est=eval_lut(a,alpha,n,kind,delta)
                err=np.abs(est-ref)/ref
                row[f'{n}_{kind}']={'rms':float(np.sqrt(np.mean(err*err))),'max':float(err.max()),'gt_1pct':int(np.sum(err>.01))}
        for store,bits in [('f16',None),('u16',None),('u16',8),('u16',4)]:
            est=eval_lut(a,alpha,512,'edge_log',delta,store,bits);err=np.abs(est-ref)/ref
            row[f'512_edge_log_{store}_{bits}']={'rms':float(np.sqrt(np.mean(err*err))),'max':float(err.max()),'gt_1pct':int(np.sum(err>.01))}
        results[f'{a}_{alpha}']=row
        print(a,alpha,{k:row[k] for k in ['512_linear','512_center_log','512_edge_log','512_edge_log_f16_None','512_edge_log_u16_None','512_edge_log_u16_8','512_edge_log_u16_4']})
    Path('lut-results.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':main()
