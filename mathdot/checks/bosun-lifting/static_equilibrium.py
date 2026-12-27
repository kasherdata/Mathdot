"""Independent synthetic toy blocks only; no real structural engineering use."""
import json, math, random, statistics as st, time, platform
from collections import deque
import numpy as np
from scipy import __version__ as scipy_version
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

UNIT=1000
SEEDS=[20261227,31,97]
# blocks tuple center-x, center-y, center-z, halfwidth-x, halfwidth-y, mass.
# Contacts tuple upper, lower(-1 ground), xmin,xmax,ymin,ymax,z. Integer geometry.
def chain(offsets, masses=None, halfwidths=None):
    n=len(offsets)
    masses=masses or [1]*n
    halfwidths=halfwidths or [(500,500)]*n
    B=[(x,y,i*UNIT+500,*halfwidths[i],masses[i]) for i,(x,y) in enumerate(offsets)]
    C=[]
    for i,(x,y,z,a,b,m) in enumerate(B):
        l,r,d,t=x-a,x+a,y-b,y+b
        if i:
            X,Y,Z,A,Bb,M=B[i-1]
            l,r,d,t=max(l,X-A),min(r,X+A),max(d,Y-Bb),min(t,Y+Bb)
        if l<=r and d<=t: C.append((i,i-1,l,r,d,t,i*UNIT))
    return B,C

def analytic(B,C):
    # Exact integer gravity-only single-support chain oracle; every prefix must support
    # the total mass above its interface. Degenerate boundary counted mathematically feasible.
    by={u:(l,r,d,t) for u,lo,l,r,d,t,z in C}
    if len(by)!=len(B): return False
    M=X=Y=0
    for i in range(len(B)-1,-1,-1):
        x,y,z,a,b,m=B[i]; M+=m; X+=m*x;Y+=m*y
        l,r,d,t=by[i]
        if not (l*M<=X<=r*M and d*M<=Y<=t*M): return False
    return True

def connected(B,C):
    # Undirected touching support connectivity, a cheap traversal from ground.
    graph=[[] for _ in range(len(B)+1)]; floor=len(B)
    for u,lo,*_ in C:
        v=floor if lo<0 else lo
        graph[u].append(v);graph[v].append(u)
    seen={floor}; q=deque([floor])
    while q:
        for v in graph[q.popleft()]:
            if v not in seen: seen.add(v);q.append(v)
    return len(seen)==len(B)+1

def lp(B,C,rays=4,mu=.5,load=None,limit=1.0):
    n=len(B)
    if not C: return 'infeasible',None,0.,0
    blocks=np.asarray(B,dtype=float)
    cc=np.asarray(C,dtype=np.int64); m=len(C)
    # Four contact corners, K conservative rays on circular friction cone.
    # A force variable affects both adjacent rigid blocks with opposite signs.
    dx=np.cos(np.arange(rays)*2*np.pi/rays)*mu
    dy=np.sin(np.arange(rays)*2*np.pi/rays)*mu
    f=np.stack([dx,dy,np.ones(rays)],axis=1)
    f[np.abs(f)<1e-14]=0
    x=np.stack([cc[:,2],cc[:,2],cc[:,3],cc[:,3]],axis=1)
    y=np.stack([cc[:,4],cc[:,5],cc[:,4],cc[:,5]],axis=1)
    z=np.repeat(cc[:,6,None],4,axis=1)
    points=np.repeat(np.stack([x,y,z],axis=2).reshape(-1,3)/UNIT,rays,axis=0)
    forces=np.tile(f,(m*4,1)); num=len(points)
    top=np.repeat(cc[:,0],4*rays); low=np.repeat(cc[:,1],4*rays); valid=low>=0
    col=np.arange(num)[:,None]+np.zeros((1,6),dtype=int)
    rows=[]; columns=[]; vals=[]
    for ids,pt,F,sign,q in ((top,points,forces,1,col),(low[valid],points[valid],forces[valid],-1,col[valid])):
        lever=pt-blocks[ids,:3]/UNIT
        vals.append(sign*np.concatenate([F,np.cross(lever,F)],axis=1).ravel())
        rows.append((ids[:,None]*6+np.arange(6)).ravel());columns.append(q.ravel())
    A=coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(columns))),shape=(n*6,num)).tocsc()
    A.eliminate_zeros()
    b=np.zeros(6*n); b[2::6]=blocks[:,5]
    if load:
        for i,fx,fy,fz in load: b[6*i:6*i+3]-=[fx,fy,fz]
    t=time.perf_counter()
    ans=linprog(np.zeros(num),A_eq=A,b_eq=b,bounds=(0,None),method='highs',
                options={'time_limit':limit,'primal_feasibility_tolerance':1e-8,'dual_feasibility_tolerance':1e-8})
    dt=time.perf_counter()-t
    if ans.status==0:
        residual=float(np.max(np.abs(A@ans.x-b)))
        if residual>1e-6 or np.min(ans.x)<-1e-7: return 'suspect',residual,dt,A.nnz
        return 'feasible',residual,dt,A.nnz
    return ('infeasible' if ans.status==2 else 'unknown-'+str(ans.status)),None,dt,A.nnz

def fixtures():
    cases=[
      ('centered',[(0,0),(0,0),(0,0)],[1,1,1],True),
      ('top x edge',[(0,0),(0,0),(500,0)],[1,1,1],True),
      ('top x beyond',[(0,0),(0,0),(501,0)],[1,1,1],False),
      ('top y edge',[(0,0),(0,0),(0,500)],[1,1,1],True),
      ('top y beyond',[(0,0),(0,0),(0,501)],[1,1,1],False),
      ('diagonal corner',[(0,0),(0,0),(500,500)],[1,1,1],True),
      ('diagonal beyond',[(0,0),(0,0),(501,500)],[1,1,1],False),
      ('max stagger boundary',[(0,0),(250,0),(750,0)],[1,1,1],True),
      ('max stagger beyond',[(0,0),(251,0),(752,0)],[1,1,1],False),
      ('no contact',[(0,0),(1001,0)],[1,1],False),
      ('heavy top',[(0,0),(250,0),(750,0)],[1,1,4],False),
    ]
    for label,xy,ms,want in cases:
        B,C=chain(xy,ms); result=lp(B,C)
        assert analytic(B,C)==want,(label,analytic(B,C))
        assert result[0]==('feasible' if want else 'infeasible'),(label,result)
        yield dict(label=label,truth=want,connected=connected(B,C),lp=result[0],residual=result[1])
    # Uneven but horizontal contact support geometry with one or two pillars and a decorative tabletop.
    # Independent truth: tabletop COM must be within convex hull of its contact rectangles;
    # pillar base contains those exact contacts, so each vertical reaction has a feasible ground reaction.
    for label,cx,pillars,want in [('two supports',0,[-1500,1500],True),('one centered support',0,[0],True),
                                  ('one offset support',2500,[1500],False),('one offset no overlap',4000,[0],False)]:
        B=[(x,0,500,500,500,1) for x in pillars]+[(cx,0,1500,2500,500,5)]
        top=len(B)-1; C=[(i,-1,x-500,x+500,-500,500,0) for i,x in enumerate(pillars)]
        for i,x in enumerate(pillars):
            l=max(x-500,cx-2500);r=min(x+500,cx+2500)
            if l<=r:C.append((top,i,l,r,-500,500,1000))
        intervals=[(l,r) for u,lo,l,r,*_ in C if u==top]
        truth=bool(intervals) and min(l for l,r in intervals)<=cx<=max(r for l,r in intervals)
        assert truth==want
        a=lp(B,C)
        assert a[0]==('feasible' if want else 'infeasible'),(label,a)
        yield dict(label=label,truth=want,connected=connected(B,C),lp=a[0],residual=a[1])

def random_corpus():
    counts={'truth_feasible':0,'truth_infeasible':0,'connectivity_false_feasible':0,'connectivity_false_infeasible':0,
      'lp_match':0,'lp_mismatch':0,'lp_unknown':0,'max_eq_residual':0.,'per_seed':[]}
    for seed in SEEDS:
        rng=random.Random(seed);score=[0,0,0,0]
        for i in range(80):
            n=rng.randint(2,12); xy=[(0,0)]
            step=[25,100,500,1100][i%4]
            for _ in range(1,n): xy.append(tuple(x+rng.randint(-step,step) for x in xy[-1]))
            ms=[rng.randint(1,4) for _ in range(n)]
            widths=[(rng.randint(425,675),rng.randint(425,675)) for _ in range(n)]
            B,C=chain(xy,ms,widths); truth=analytic(B,C); reach=connected(B,C); a=lp(B,C)
            counts['truth_feasible' if truth else 'truth_infeasible']+=1
            if reach and not truth: counts['connectivity_false_feasible']+=1;score[0]+=1
            if not reach and truth: counts['connectivity_false_infeasible']+=1
            if a[0] not in ('feasible','infeasible'):counts['lp_unknown']+=1;score[3]+=1
            elif (a[0]=='feasible')==truth:counts['lp_match']+=1;score[1]+=1
            else:counts['lp_mismatch']+=1;score[2]+=1
            if a[1] is not None:counts['max_eq_residual']=max(counts['max_eq_residual'],a[1])
        counts['per_seed'].append(dict(seed=seed,connectivity_false_feasible=score[0],matches=score[1],mismatch=score[2],unknown=score[3]))
    return counts

def assembled(n,seed):
    # Separate benign decorative stacks of ten, all supported; avoid unrealistically tall blocks.
    rng=random.Random(seed); B=[];C=[];parts=[]
    for j in range(n//10):
        x0=(j%25)*3000;y0=(j//25)*3000
        xy=[(x0,y0)]+[(x0+rng.randint(-25,25),y0+rng.randint(-25,25)) for _ in range(9)]
        masses=[rng.randint(1,4) for _ in range(10)]
        b,c=chain(xy,masses);k=len(B)
        parts.append((b,c)); B.extend(b);C.extend((u+k,l+k if l>=0 else -1,*p) for u,l,*p in c)
    return B,C,parts

def measure():
    out=[]
    for n in (50,500,5000):
        B,C,parts=assembled(n,32797)
        assert all(analytic(b,c) for b,c in parts)
        timings={'connectivity':[],'analytic_components':[],'lp_total':[],'lp_solve':[],'lp_status':[]}
        # 20 lightweight traversals; 3 solves at 50/500, 1 bounded solve at 5000.
        for _ in range(20):
            t=time.perf_counter();assert connected(B,C);timings['connectivity'].append((time.perf_counter()-t)*1000)
            t=time.perf_counter();assert all(analytic(b,c) for b,c in parts);timings['analytic_components'].append((time.perf_counter()-t)*1000)
        for _ in range(1 if n==5000 else 3):
            t=time.perf_counter();a=lp(B,C,limit=1.0);timings['lp_total'].append((time.perf_counter()-t)*1000)
            timings['lp_status'].append(a[0]);timings['lp_solve'].append(a[2]*1000)
        out.append(dict(blocks=n,contacts=len(C),variables=len(C)*16,nonzeros=a[3],
           connectivity_ms=round(st.median(timings['connectivity']),4),analytic_ms=round(st.median(timings['analytic_components']),4),
           lp_total_ms=round(st.median(timings['lp_total']),3),lp_solve_ms=round(st.median(timings['lp_solve']),3),status=timings['lp_status'],
           max_residual=a[1]))
    return out

if __name__=='__main__':
    report={'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy_version,
            'fixtures':list(fixtures()),'random':random_corpus()}
    B,C=chain([(0,0)],halfwidths=[(3000,3000)])
    load=[(0,.32,.32,0)]
    a4=lp(B,C,rays=4,load=load);a8=lp(B,C,rays=8,load=load)
    assert .5>math.hypot(.32,.32)
    assert a4[0]=='infeasible' and a8[0]=='feasible',(a4,a8)
    report['friction_cone_control']={'mu':.5,'tangential_magnitude':math.hypot(.32,.32),'rays4':a4[0],'rays8':a8[0],'rays8_residual':a8[1]}
    report['timings']=measure()
    print(json.dumps(report,indent=2))
    assert report['random']['lp_mismatch']==report['random']['lp_unknown']==0
