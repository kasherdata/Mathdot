"""Actual sparse current-radiance rebuild. No old cache, no sort, no future angles.
Offline rounded cone metadata; all unclassified cells get actual four mapped shades.
"""
from coarse_guard import *
def packed(n,r,B):
    c,rad=coarse(n,r,B)
    xy=c[...,:2].astype(np.float16)
    dec=norm_xy(xy.astype(np.float32)).astype(np.float64)
    rad=rad+np.linalg.norm(c-dec,axis=-1)+3e-6
    half=rad.astype(np.float16);half=np.where(half.astype(float)<rad,np.nextafter(half,np.float16(np.inf)),half)
    return dec,half.astype(float),xy.nbytes+half.nbytes
def sparse(kind,mode,frames=(0,1,2,3,4)):
    src=maps(kind);a=.012 if kind<2 else .018;F0=np.array([.86,.48,.15] if kind<2 else [.72,.78,.87],np.float32);w=24 if kind<2 else 16
    n,r=support(src,2);C={B:packed(n,r,B) for B in [2,4]};prev=None
    for t in frames:
        L,V=pose(t,mode);x,y=fp(t,w);ref=query(src,L,V,a,F0,x,y,w,8)
        full=query(src,L,V,a,F0,x,y,w,4);out={"reference":ref,"uniform4":full};stats={}
        for B,(c,rad,byt) in C.items():
            u=upper(c,rad,L,V,a);keep=u<=.003
            update=np.repeat(np.repeat(~keep,B,0),B,1)
            ids=np.flatnonzero(update.ravel());arr=np.zeros(n.shape,dtype=np.float32)
            arr.reshape(-1,3)[ids]=refine(src,n,ids,L,V,a,F0)
            arr=arr.astype(np.float16).astype(np.float32)
            v=cache_val(arr,x,y,w,2);out[f"block{B}"]=v
            # output footprint integrals are positive; finite grid baseline uniform4 and
            # collapsed-to2 cache may differ at partial cells, measured independently below.
            stats[str(B)]={"block_checks":int(u.size),"updated_cells":len(ids),"actual_shades":4*len(ids),"kept_fraction":float(keep.mean()),"metadata_bytes":byt,"cache_RGB16F_bytes":int(r.size*6)}
        # exact identical fixed-grid 4-per-cell baseline at every cell with same half output.
        allids=np.arange(r.size);dense=refine(src,n,allids,L,V,a,F0).reshape(n.shape).astype(np.float16).astype(np.float32)
        out["collapsed4"]=cache_val(dense,x,y,w,2)
        for B,(c,rad,byt) in C.items():
            keep=upper(c,rad,L,V,a)<=.003
            ok=np.repeat(np.repeat(keep,B,0),B,1)
            stats[str(B)]["finite_missed_cells"]=int(np.sum(ok&(dense.max(-1)>.003+2e-6)))
            stats[str(B)]["max_omitted_half"]=float(dense[ok].max()) if ok.any() else 0
        row={"kind":kind,"mode":mode,"frame":t,"stats":stats,"metrics":{key:err(v,ref) for key,v in out.items()},"full_shades":4*r.size}
        if prev is not None:row["temporal"]={key:float(np.sqrt(np.mean(((tone(v)-tone(ref))-(tone(prev[key])-tone(prev["reference"])))**2))) for key,v in out.items()}
        if t==1 and kind==1:
            im=Image.new("RGB",(W*2,(H+22)*2),(18,18,18));d=ImageDraw.Draw(im)
            for j,key in enumerate(["collapsed4","block2","block4","reference"]):
                xx=j%2*W;yy=j//2*(H+22);d.text((xx+4,yy+4),key,fill="white");im.paste(picture(out[key]),(xx,yy+22))
            jpg(im,f"sparse-kind{kind}-{mode}-frame{t}.jpg")
        print(json.dumps(row),flush=True);prev=out
if __name__=="__main__":sparse(int(sys.argv[1]),sys.argv[2],tuple(map(int,sys.argv[3:])) or (0,1,2,3,4))
