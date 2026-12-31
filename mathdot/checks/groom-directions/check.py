"""Independent SciPy direct-solve and baseline blending comparison via actual GDScript."""
import json, os, pathlib, subprocess, sys, tempfile
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
ROOT = pathlib.Path(__file__).resolve().parent

def sphere(level):
    t=(1+5**.5)/2
    v=np.array([(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)],float)
    f=np.array([(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)])
    v/=np.linalg.norm(v,axis=1)[:,None]
    for _ in range(level):
        mid={};new=[]
        verts=list(v)
        def m(a,b):
            key=tuple(sorted((a,b)))
            if key not in mid:
                p=v[a]+v[b];mid[key]=len(verts);verts.append(p/np.linalg.norm(p))
            return mid[key]
        for a,b,c in f:
            ab,bc,ca=m(a,b),m(b,c),m(c,a)
            new.extend(((a,ab,ca),(b,bc,ab),(c,ca,bc),(ab,bc,ca)))
        v=np.array(verts);f=np.array(new)
    return v,f

def torus(N=48,M=24):
    v=[]; f=[]
    for i in range(N):
        a=2*np.pi*i/N
        for j in range(M):
            b=2*np.pi*j/M
            v.append(((2+.7*np.cos(b))*np.cos(a),(2+.7*np.cos(b))*np.sin(a),.7*np.sin(b)))
    for i in range(N):
        for j in range(M):
            a=i*M+j;b=((i+1)%N)*M+j;c=((i+1)%N)*M+(j+1)%M;d=i*M+(j+1)%M
            f.extend(((a,b,d),(b,c,d)))
    return np.array(v),np.array(f)

def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)

def model(v,f,ids,guide):
    n=len(v); normal=np.zeros_like(v); fan={}; first={}; weight={}
    for a,b,c in f:
        cross=np.cross(v[b]-v[a],v[c]-v[a]);area=np.linalg.norm(cross)
        for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):
            normal[i]+=cross; first[i]=min(first.get(i,j),j)
            u,w=v[j]-v[i],v[k]-v[i]
            fan[i,j]=(k,np.arctan2(np.linalg.norm(np.cross(u,w)),u@w))
            e=tuple(sorted((i,j)));weight[e]=weight.get(e,0)+.5*((v[i]-v[k])@(v[j]-v[k]))/area
    normal=unit(normal)
    guide=unit(guide-normal[ids]*np.sum(guide*normal[ids],axis=1)[:,None])
    axis=unit(np.array([v[first[i]]-v[i] for i in range(n)])-normal*np.sum(np.array([v[first[i]]-v[i] for i in range(n)])*normal,axis=1)[:,None])
    y=np.cross(normal,axis); angles={}
    for i in range(n):
        a=first[i];b=a;total=0;seq=[]
        while True:
            seq.append((b,total));b,d=fan[i,b];total+=d
            if b==a: break
        for j,d in seq:angles[i,j]=2*np.pi*d/total
    edges=np.array(list(weight));a,b=edges.T
    w=np.maximum(np.array(list(weight.values())),1e-8)
    transport=np.exp(1j*np.array([angles[j,i]+np.pi-angles[i,j] for i,j in edges]))
    C=coo_matrix((np.r_[w,w,-w*transport,-w*np.conj(transport)],(np.r_[a,b,b,a],np.r_[a,b,a,b])),shape=(n,n)).tocsr()
    z=np.zeros(n,complex);z[ids]=np.sum(guide*axis[ids],axis=1)+1j*np.sum(guide*y[ids],axis=1);z[ids]/=abs(z[ids])
    free=np.setdiff1d(np.arange(n),ids);z[free]=spsolve(C[free][:,free],-C[free][:,ids]@z[ids]);z/=np.maximum(abs(z),1e-30)
    def project(d):return np.sum(d*axis,axis=1)+1j*np.sum(d*y,axis=1)
    def energy(q):return np.sum(w*abs(q[b]-transport*q[a])**2)
    def baseline(power):
        dist=np.linalg.norm(v[:,None]-v[ids],axis=-1)
        d=(1/(dist[...,None]**power+1e-9)*guide[None]).sum(axis=1)
        q=project(d);q/=np.maximum(abs(q),1e-30); return energy(q)
    return normal,project,z,energy,min(baseline(2),baseline(4))

def main():
    binary=str(pathlib.Path(sys.argv[1]).resolve())
    rng=np.random.default_rng(132)
    cases=[]
    for level in [2,3,4]:
        v,f=sphere(level);cases.append((f"sphere-{level}",v,f,6))
    v,f=sphere(4)
    # Curved body with six protrusions; independently generated surrogate.
    rad=np.ones(len(v))
    for direction,amplitude,width in [((1,.0,.4),1,.10),((-.9,0,.3),.65,.04),((.5,.5,-.7),.8,.05),((.5,-.5,-.7),.8,.05),((-.5,.5,-.7),.8,.05),((-.5,-.5,-.7),.8,.05)]:
        rad+=amplitude*np.exp(-(1-v@unit(np.array(direction)))/width)
    v=v*rad[:,None]*[1.25,.85,.85]
    cases.extend([("animal-6",v,f,6),("animal-20",v,f,20)])
    v,f=torus();cases.append(("torus",v,f,10))
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)
        env=os.environ.copy()
        for key in ("CACHE","DATA","CONFIG"):
            d=p/key;d.mkdir();env[f"XDG_{key}_HOME"]=str(d)
        for name,v,f,num in cases:
            # Match the engine's single-precision vertex and guide inputs.
            v=v.astype(np.float32).astype(float)
            ids=rng.choice(len(v),num,False)
            guide=np.tile([-1.0,.12,-.25],(num,1))+.2*rng.normal(size=(num,3))
            guide=guide.astype(np.float32).astype(float)
            normal,project,expected,energy,base=model(v,f,ids,guide)
            data={"vertices":v.tolist(),"triangles":f.ravel().tolist(),"strokes":ids.tolist(),"directions":guide.tolist()}
            (p/"input.json").write_text(json.dumps(data))
            run=subprocess.run([binary,"--headless","--path",str(ROOT),"--script","check.gd","--",str(p/"input.json"),str(p/"result.json")],env=env,text=True,capture_output=True)
            if run.returncode: raise RuntimeError((name,run.returncode,run.stdout,run.stderr,(p/"result.json").read_text() if (p/"result.json").exists() else ""))
            out=json.loads((p/"result.json").read_text());d=np.array(out.pop("directions"))
            q=project(d);q/=np.maximum(abs(q),1e-30)
            mismatch=np.degrees(np.max(abs(np.angle(q*np.conj(expected)))))
            err=np.max(abs(np.sum(d*normal,axis=1)));unit_error=np.max(abs(np.linalg.norm(d,axis=1)-1))
            ours=energy(q)
            print(name,len(v),"baseline",round(base,5),"engine",round(ours,5),"direct-solve max angle",round(mismatch,5),"normal/unit errors",err,unit_error,out,flush=True)
            stroke_target=unit(guide-normal[ids]*np.sum(guide*normal[ids],axis=1)[:,None])
            stroke_error=np.max(np.linalg.norm(d[ids]-stroke_target,axis=1))
            assert stroke_error<2e-4
            assert mismatch < .2 and err<2e-4 and unit_error<2e-4
            assert out["zero_vertices"]==0 and out["ambiguous_faces"]==0
            assert out["index_sum"]==out["euler_characteristic"]==(0 if name=="torus" else 2)
            assert ours<=base*1.001, (name,ours,base)
        # Vertex reference axis is selected deterministically by neighbor index.
        reordered=f[rng.permutation(len(f))]
        data["triangles"]=reordered.ravel().tolist()
        (p/"input.json").write_text(json.dumps(data))
        run=subprocess.run([binary,"--headless","--path",str(ROOT),"--script","check.gd","--",str(p/"input.json"),str(p/"result.json")],env=env,text=True,capture_output=True)
        assert run.returncode==0,(run.stdout,run.stderr)
        other=np.array(json.loads((p/"result.json").read_text())["directions"])
        print("Face order maximum vector difference",np.max(np.linalg.norm(other-d,axis=1)))
        assert np.max(np.linalg.norm(other-d,axis=1))<2e-4
        invalid=[
            ("boundary",{**data,"triangles":data["triangles"][:-3]}),
            ("duplicate stroke",{**data,"strokes":[int(ids[0]),int(ids[0])],"directions":[guide[0].tolist(),guide[1].tolist()]}),
            ("bad index",{**data,"triangles":[len(v)]+data["triangles"][1:]}),
            ("degenerate face",{**data,"triangles":[data["triangles"][0],data["triangles"][0]]+data["triangles"][2:]}),
            ("duplicate face",{**data,"triangles":data["triangles"]+data["triangles"][:3]}),
            ("disconnected",{**data,"vertices":data["vertices"]+(v+10).tolist(),"triangles":data["triangles"]+(reordered.ravel()+len(v)).tolist()}),
            ("zero direction",{**data,"directions":[[0,0,0]]+data["directions"][1:]}),
        ]
        for label,bad in invalid:
            (p/"input.json").write_text(json.dumps(bad))
            run=subprocess.run([binary,"--headless","--path",str(ROOT),"--script","check.gd","--",str(p/"input.json"),str(p/"result.json")],env=env,text=True,capture_output=True)
            result=json.loads((p/"result.json").read_text())
            assert run.returncode==1 and result["ok"]==False,(label,run.returncode,result)
            print("Rejected",label,result["error"])
if __name__=="__main__":main()
