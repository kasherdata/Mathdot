import numpy as np,json
D=json.load(open('fixture.json'));N=json.load(open('native.json'))
rows={r['name']:r for r in D['rows']};P=np.array(D['p']);source_w=np.array(D['weights']);source_b=np.array(D['joints'])
ids=np.arange(len(P));w0=np.zeros((len(P),3))
for i in range(4):np.add.at(w0,(ids,source_b[:,i]),source_w[:,i])
def pose_points(J,IBM,p,w):
    v=np.column_stack([p,np.ones(len(p))])
    tr=J@IBM
    out=np.einsum('pbik,vk,vb->pvi',tr,v,w)
    return out[:,:,:3]
def rms(x):return np.sqrt(np.mean(np.sum(x*x,axis=-1)))
def maxnorm(x):return np.max(np.linalg.norm(x,axis=-1))
def xt(T):
    m=np.eye(4);m[:3,3]=T;return m
stats=[];fail=0;sum_bad=0;wmax=0.;max_native_double=0;shape_errors=[]
for r in N['rows']:
    if 'error' in r:print('IMPORT_FAIL',r);fail+=1;continue
    m=rows[r['name']];T=np.array(m['offset']);local=(m['kind']=='signed' or m['variant']=='local')
    p=np.array(r['vertices']);idx=np.array(r['ids']);bb=np.array(r['bones']);ww=np.array(r['weights'])
    if sorted(idx.tolist())!=list(range(len(P))):print('BAD ID',r['name'],idx);fail+=1;continue
    order=np.argsort(idx);p=p[order];bb=bb[order];ww=ww[order]
    # Bind indices map back to authored Bone0..2.
    bind_index=np.array([int(x[-1]) for x in r['bind_names']]);assert sorted(bind_index.tolist())==[0,1,2]
    bbo=bind_index[bb];w=np.zeros((len(P),3))
    for k in range(4):np.add.at(w,(ids,bbo[:,k]),ww[:,k])
    q=np.rint(w*65535).astype(int);wx=q/65535.;wx/=wx.sum(1,keepdims=True);sum_bad+=np.count_nonzero(q.sum(1)!=65535);wmax=max(wmax,np.max(abs(w-w0)))
    sort=np.argsort(bind_index)
    J=np.array(r['poses'])[:,sort];IBM=np.array(r['bind'])[sort]
    rest=np.array(r['rest'])[sort];initial=np.array(r['initial'])[sort]
    LP=np.array(r['local_poses'])[:,sort]
    native=np.array(r['native_points'])[:,order]
    # Authored local target with actual original reference weights and known authored transforms.
    Jref=np.array(m['reference']);IBref=np.array(m['ibm']);restref=np.array(m['rest'])
    ref=pose_points(Jref,IBref,P,w0)
    ref_native_weight=pose_points(Jref,IBref,P,w)
    # Independent float64 evaluate actual globally-composed native inputs.
    direct=pose_points(J,IBM,p,w)
    exact_direct=pose_points(J,IBM,p,wx)
    max_native_double=max(max_native_double,maxnorm(native-direct))
    if local:
        relative=native;dd=direct;post=exact_direct;dd_exact=exact_direct
        rebaseJ=J;rebaseIBM=IBM;rr=rest;ii=initial;rp=p
        # Native scene placement is separate; do not apply far coordinate in arithmetic.
        place=np.array(r['skeleton_global'])[:3,3]
        if np.max(abs(place-T))>1e-6:print('placement mismatch',r['name'],place,T);fail+=1
    else:
        relative=native-T
        dd=direct-T;dd_exact=exact_direct-T
        rebaseJ=xt(-T)@J;rebaseIBM=IBM@xt(T);rr=xt(-T)@rest;ii=xt(-T)@initial;rp=p-T
        # Strong post-import binary64 rebase: recover hierarchy precision before multiplying rounded native local joints.
        rebuilt=LP.copy();rebuilt[:,0]=xt(-T)@LP[:,0]
        for j in range(1,3):rebuilt[:,j]=rebuilt[:,j-1]@LP[:,j]
        post=pose_points(rebuilt,rebaseIBM,rp,wx)
        assert maxnorm(dd_exact-pose_points(rebaseJ,rebaseIBM,rp,wx))<1e-6
    native_err=rms(relative-ref);direct_err=rms(dd-ref);post_err=rms(post-ref)
    # Rest and pose matrix discrepancy isolated from packed weight discrepancy.
    resterr=np.max(abs(rr-restref));poseerr=np.max(abs(rebaseJ-Jref));iberr=np.max(abs(rebaseIBM-IBref))
    initerr=np.max(abs(ii-restref));verr=maxnorm(rp-P)
    roottrack=any('Bone0' in tr[0] and tr[1]==1 for tr in r['tracks'])
    a={'name':r['name'],'remove':r['remove'],'kind':m['kind'],'variant':m['variant'],'pattern':m.get('pattern',-1),'mode':m.get('mode','far'),'offset':T[0],'native':native_err,'max':maxnorm(relative-ref),'double':direct_err,'exact_double':rms(dd_exact-ref),'post':post_err,'rest':resterr,'initial':initerr,'pose':poseerr,'ibm':iberr,'vertex':verr,'weight':maxnorm(ref_native_weight-ref),'roottrack':roottrack,'tracks':r['tracks']}
    stats.append(a)
print('native import runs',len(stats),'fail',fail,'packed sum deficits rows',sum_bad,'max source weight difference',wmax,'max native-vs-double absolute discrepancy',max_native_double)
for f in range(6):
 for mode in ['rotation','scale','both']:
    for remove in [True,False]:
        a=[r for r in stats if r['kind']=='signed' and r['pattern']==f and r['mode']==mode and r['remove']==remove]
        print('signed',f,mode,remove,[(r['variant'],round(r['native']*1000,6),round(r['max']*1000,6),round(r['pose'],8),round(r['initial'],8),len(r['tracks'])) for r in a])
for r in stats:
    if r['kind']=='far':
        print('far',r['offset'],r['variant'],'remove',r['remove'],'native/raw-float-double/exact-code-double/post RMS mm',r['native']*1000,r['double']*1000,r['exact_double']*1000,r['post']*1000,'max mm',r['max']*1000,'vertex mm',r['vertex']*1000,'rest/pose/IBM max',r['rest'],r['pose'],r['ibm'],'root track',r['roottrack'],'tracks',r['tracks'])
json.dump(stats,open('results.json','w'),separators=(',',':'),default=lambda x:x.item())
