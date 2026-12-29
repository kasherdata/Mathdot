from probe import *
from pathlib import Path
base=Path(__file__).parent
ENV={k:v['vertices'] for k,v in json.loads((base/'bounds-results.json').read_text())['envelope128'].items()}
COEFF=json.loads((base/'poly-results.json').read_text())['coeff4']
def energy_mix(m,v):
    a,b,w=mixweight(m,'ls')
    return (1-w)*E_integer(int(a),v)+w*E_integer(int(b),v)
def energy_upper(m,v,method):
    a,b,w=mixweight(m,'ls')
    def val(k):
        if method=='table':return np.interp(v,np.linspace(0,1,129),np.asarray(ENV[str(int(k))]))
        return np.polynomial.polynomial.polyval(np.sqrt(v),COEFF[str(int(k))])
    return (1-w)*val(a)+w*val(b)
def integrate_layer():
    vs=np.unique(np.concatenate([np.linspace(1e-5,1,129),np.geomspace(1e-5,.08,48)]));a,w=np.polynomial.legendre.leggauss(256);l=(a+1)/2;w=w/2
    rows=[]
    for m in [1.,1.38,2.51,4.53,6.46,8.]:
        ev=energy_mix(m,vs);el=energy_mix(m,l);a,b,mw=mixweight(m,'ls')
        global_upper=(1-mw)*max(ENV[str(int(a))])+mw*max(ENV[str(int(b))]);pmax=max(float(np.max(energy_upper(m,vs,'poly'))),global_upper)
        for requested in [.2,.45,.9]:
            # Use the same capped tint amplitude in all models (max RGB).
            s=min(requested,.99/max(pmax,1e-12))
            naive=1+s*ev;exact=s*ev+np.sum(w[None,:]*2*l[None,:]*np.minimum(1-s*ev[:,None],1-s*el[None,:]),axis=-1)
            metrics={}
            for mode in ['table','poly']:
                e1=energy_upper(m,vs,mode);e2=energy_upper(m,l,mode)
                layer=np.maximum(0,np.minimum(1-s*e1[:,None],1-s*e2[None,:]))
                total=s*ev+np.sum(w[None,:]*2*l[None,:]*layer,axis=-1)
                metrics[mode]=dict(max=float(np.max(total)),min=float(np.min(total)),mean_delta=float(np.mean(exact-total)),max_delta=float(np.max(exact-total)),over=int(np.sum(total>1+1e-10)))
            rows.append(dict(m=m,requested=requested,capped=s,naive_max=float(np.max(naive)),exact_max=float(np.max(exact)),metrics=metrics))
    return rows
if __name__=='__main__':print(json.dumps(integrate_layer(),separators=(',',':')))
