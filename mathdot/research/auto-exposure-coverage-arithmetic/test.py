import numpy as np,json
rng=np.random.default_rng(9072026)
def dims_floor(h,w):return max(h//8,1),max(w//8,1)
def dims_ceil(h,w):return max((h+7)//8,1),max((w+7)//8,1)
def frac(n):
    # Existing floor-allocated arithmetic support; no out-of-allocation group examined.
    ns=[n]
    while ns[-1]>1:ns.append(max(ns[-1]//8,1))
    a=np.ones(ns[-1],dtype=np.float64)
    for o,i in zip(ns[:0:-1],ns[-2::-1]):
        b=np.zeros(i)
        for j in range(o):
            lo=8*j;hi=min(8*(j+1),i);b[lo:hi]=a[j]/(hi-lo)
        a=b
    return a
def raster_bounds(n,d,corrected=False):
    i=np.arange(d,dtype=np.int64)
    lo=i*n//d if corrected else (2*i+1)*n//(2*d)
    hi=np.maximum((i+1)*n//d,lo+1)
    return lo,hi
def rweights(h,w,corrected=False):
    wh=[(h,w)]
    while wh[-1]!=(1,1):wh.append(dims_floor(*wh[-1]))
    a=np.ones(wh[-1],dtype=np.float64)
    for (oh,ow),(ih,iw) in zip(wh[:0:-1],wh[-2::-1]):
        ly,hy=raster_bounds(ih,oh,corrected);lx,hx=raster_bounds(iw,ow,corrected)
        b=np.zeros((ih,iw),dtype=np.float64)
        for y in range(oh):
         for x in range(ow):
          b[ly[y]:hy[y],lx[x]:hx[x]]=a[y,x]/((hy[y]-ly[y])*(hx[x]-lx[x]))
        a=b
    return a
def tiles(a,ceil=False):
    h,w=a.shape; dh,dw=(dims_ceil if ceil else dims_floor)(h,w)
    ar=np.zeros((dh*8,dw*8),dtype=np.float32)
    ar[:min(h,dh*8),:min(w,dw*8)]=a[:dh*8,:dw*8]
    ar=ar.reshape(dh,8,dw,8).transpose(0,2,1,3).reshape(dh,dw,64)
    # exact same pairwise tree association as GPU shared array
    for n in [32,16,8,4,2,1]:ar=ar[...,:n]+ar[...,n:2*n]
    return ar[...,0]
def current(a):
    while True:
        h,w=a.shape;dh,dw=dims_floor(h,w)
        xx=np.minimum(8,w-8*np.arange(dw));yy=np.minimum(8,h-8*np.arange(dh))
        a=tiles(a)/((yy[:,None]*xx[None,:]).astype(np.float32))
        if a.shape==(1,1):return float(a[0,0])
def corrected(a):
    n=a.size
    while True:
        a=tiles(a,True)
        if a.shape==(1,1):return float(a[0,0])/n
def corrected_norm(a):
    # early reciprocal original pixel count avoids raw sum overflow for finite reasonable positive input.
    n=a.size;a=np.float32(a/np.float32(n))
    while True:
        a=tiles(a,True)
        if a.shape==(1,1):return float(a[0,0])
def raster_first(rgb,corrected=False):
    h,w,_=rgb.shape;dh,dw=dims_floor(h,w)
    lo_y,hi_y=raster_bounds(h,dh,corrected);lo_x,hi_x=raster_bounds(w,dw,corrected)
    integ=np.pad(np.cumsum(np.cumsum(rgb,dtype=np.float64,axis=0),dtype=np.float64,axis=1),((1,0),(1,0),(0,0)))
    v=integ[hi_y[:,None],hi_x]-integ[lo_y[:,None],hi_x]-integ[hi_y[:,None],lo_x]+integ[lo_y[:,None],lo_x]
    return v/((hi_y-lo_y)[:,None,None]*(hi_x-lo_x)[None,:,None])
def filmic(x):
    A=.88;B=.6;C=.1;D=.2;E=.01;F=.3
    return ((x*(A*x+C*B)+D*E)/(x*(A*x+B)+D*F))-E/F
def stats(x):
    z=np.asarray(x,dtype=float)
    return {'mean':float(z.mean()),'p95':float(np.quantile(z,.95)),'max':float(z.max())}
cases={}; errors={m:[] for m in ['current_compute','exact_sum','normalized_sum','raster_subset_gray','raster_fixed_partition_gray','raster_color_metric']}; tm={m:[] for m in errors}
sizes=[(64,64),(65,65),(360,640),(480,640),(600,800),(720,1280),(768,1366),(900,1600),(1080,1920),(1440,2560),(2160,3840)]
for h,w in sizes:
    xa=frac(w);ya=frac(h)
    wc=ya[:,None]*xa[None,:]; wr=rweights(h,w); wf=rweights(h,w,True)
    # floor partition corrected averaging still ignores exact leaf sizes, records residual.
    d={'support_compute':int(np.count_nonzero(wc)),'support_raster':int(np.count_nonzero(wr)),
       'support_compute_fraction':float(np.count_nonzero(wc)/(h*w)),
       'support_raster_fraction':float(np.count_nonzero(wr)/(h*w)),
       'correct_partition_raster_max_weight_ratio':float(wf.max()*h*w),
       'correct_partition_raster_min_weight_ratio':float(wf.min()*h*w),
       'cases':{}}
    x=(np.arange(w)+.5)/w;y=(np.arange(h)+.5)/h
    # analytic scene radiance, unrelated to any real game assets
    scenes={
       'flat':np.full((h,w),.5,np.float32),
       'horiz_gradient':np.broadcast_to(.08+3*x,(h,w)),
       'vert_gradient':np.broadcast_to((.08+3*y)[:,None],(h,w)),
       'right_bright':np.broadcast_to(.2+5*(x>.80),(h,w)),
       'bottom_bright':np.broadcast_to((.2+5*(y>.8))[:,None],(h,w)),
       'left_bright':np.broadcast_to(.2+5*(x<.2),(h,w)),
       'center_window':.2+7*((abs(x-.5)<.08)&(abs(y[:,None]-.5)<.12)),
       'sun_corner':.12+30*(np.square(x-.9)+np.square(y[:,None]-.9)<.003),
       'fine_texture':.2+1.5*(np.sin(x*83*np.pi)[None,:]*np.sin(y*59*np.pi)[:,None])**2,
       'hdr_log_field':np.exp(rng.uniform(-7,7,(h,w))).astype(np.float32)}
    for name,img in scenes.items():
        a=np.asarray(img,dtype=np.float32); mean=float(a.astype(np.float64).mean())
        old=current(a); cs=corrected(a); ns=corrected_norm(a)
        # arithmetic consistency independent of implementation reduction
        assert abs(old-(a*wc).sum())<2e-5*max(1,mean)
        vals={'current_compute':old,'exact_sum':cs,'normalized_sum':ns,
              'raster_subset_gray':float((a*wr).sum()),'raster_fixed_partition_gray':float((a*wf).sum())}
        vals['exact']=mean; d['cases'][name]=vals
        for method,v in vals.items():
         if method=='exact':continue
         errors[method].append(abs(np.log2(v/mean)))
         # steady exposure: choose fixed meter 0.18, filmic white normalization 4.
         tm[method].append(float(abs(filmic(.5*.18/v)-filmic(.5*.18/mean))/filmic(4.)))
    # RGB backend metric isolated: max after first group average vs avg per-pixel max (same support and partitions)
    # stripes of pure RGB equivalent max but varying chromaticity, baseline uses exact matching cell support.
    k=(np.arange(w)//2)%3
    rgb=np.broadcast_to(np.eye(3,dtype=np.float32)[k][None,:,:],(h,w,3))
    r0=raster_first(rgb); 
    wh=rweights(*r0.shape[:2])
    actual_raster=float((r0.max(axis=2)*wh).sum())
    exact_on_same=float((rgb.max(axis=2)*wr).sum())
    d['raster_color_metric']={'mean_max':exact_on_same,'max_cell_mean':actual_raster}
    errors['raster_color_metric'].append(abs(np.log2(actual_raster/exact_on_same)))
    tm['raster_color_metric'].append(float(abs(filmic(.5*.18/actual_raster)-filmic(.5*.18/exact_on_same))/filmic(4.)))
    cases[str(w)+'x'+str(h)]=d
# Fixed image mass, rolling bright patch should not alter global target; actual legacy source coverage differs.
w,h=1920,1080;x=(np.arange(w)+.5)/w
wrx=frac(w);rwx=rweights(h,w).sum(axis=0)
a=.2+5*(x>.8); mean=float(a.mean())
old=[];ras=[];ref=[]
for i in range(121):
    moved=np.roll(a,int(i*w/120));old.append(float(moved@wrx));ras.append(float(moved@rwx));ref.append(mean)
# Actual smoothing step=adjust_speed*dt, choose 2/sec 60hz; ordinary range no clamp differences.
def trace(target,mode):
    out=[];v=mean
    for t in target:
        if mode=='raster':v=v+(np.clip(t,.05,10)-v)*np.clip(2/60,0,1)
        else:v=np.clip(v+(t-v)*(2/60),.05,10)
        out.append(v)
    return out
tr={k:trace(v,k) for k,v in [('compute',old),('raster',ras),('reference',ref)]}
temporal={m:{'raw_min':min(v),'raw_max':max(v),'adapted_min':min(tr[m]),'adapted_max':max(tr[m]),'max_abs_ev':float(max(abs(np.log2(np.array(tr[m])/mean))))} for m,v in [('compute',old),('raster',ras),('reference',ref)]}
out={'cases':cases,'abs_ev':{m:stats(v) for m,v in errors.items()},'filmic_gray_absolute_delta':{m:stats(v) for m,v in tm.items()},'translation_temporal':temporal,'frame_count':121}
print(json.dumps(out,indent=2))