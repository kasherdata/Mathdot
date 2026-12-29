import numpy as np,json,math
rng=np.random.default_rng(76131)
cases=[]
def add(t,u,label,front=False,caller=False):
    t=np.array(t,dtype=np.float32);u=np.array(u,dtype=np.float32)
    if not (np.isfinite(t).all() and np.isfinite(u).all()):return
    cases.append({'id':len(cases),'family':label,'target':t.astype(float).tolist(),'up':u.astype(float).tolist(),'front':front,'caller':caller})
for front in [False,True]:
    for t in [[0,.8,.6],[.6,.8,0],[.5,.5,math.sqrt(.5)],[0,-.8,-.6]]:
        for u in [1.01e-5,1.5e-5,2e-5,1e-4,1.]:
            add(t,[0,u,0],'false_absolute_branch' if u<.001 else 'ordinary_control',front,True)
    for t,u in [([0,0,0],[0,1,0]),([0,0,1],[0,0,0]),([1e-8,0,0],[0,1,0]),([1,0,0],[0,1e-8,0]),([0,1,0],[0,1,0]),([0,-1,0],[0,1,0]),([1,0,0],[1,0,0]),([0,0,1],[0,0,1])]:
        add(t,u,'invalid_or_parallel',front,True)
    for e in [32,60,64,65,80,100,126,127,-16]:
        s=2.**e
        add([s,0,0],[0,1,0],'huge_or_small_target',front,True)
        add([0,0,1],[0,s,0],'huge_or_small_up',front,True)
        add([s*.5,s*.4,s*.7],[s*.4,-s*.9,s*.2],'huge_or_small_both',front,True)
for i in range(500):
    t=rng.normal(size=3);t/=np.linalg.norm(t)
    u=rng.normal(size=3);u/=np.linalg.norm(u)
    # ordinary vectors have same direction with varied magnitude but safely within native range
    add(t*2**rng.uniform(-8,8),u*2**rng.uniform(-8,8),'ordinary_random',bool(i%2))
    # deliberately preserve finite and up/target accepted nonzero threshold
    te=int(rng.choice([-16,-15,0,30,60,64,65,80,100,126]))
    ue=int(rng.choice([-16,-15,0,30,60,64,65,80,100,126]))
    add(t*2.**te,u*2.**ue,'scaled_random',bool(i%2))
for i in range(240):
    t=rng.normal(size=3);t/=np.linalg.norm(t)
    v=rng.normal(size=3);v-=t*np.dot(v,t);v/=np.linalg.norm(v)
    angle=2.**rng.uniform(-30,-4)
    u=(math.cos(angle)*t+math.sin(angle)*v)*(1 if i%3 else -1)
    te=int(rng.choice([-16,0,20,64,80]));ue=int(rng.choice([-16,0,20,64,80]))
    add(t*2.**te,u*2.**ue,'near_parallel',bool(i%2))
# Time-continuity controls: same target and up direction, only positive magnitude changes.
for front in [False,True]:
    for label,t in [('ramp_nonorth',[0,.8,.6]),('ramp_roll',[.6,.8,0])]:
        for scale in np.linspace(1.0001e-5,3e-5,64):
            add(t,[0,scale,0],label,front,False)
    for exponent in np.linspace(62,66,32):
        add([2.**exponent,0,0],[0,1,0],'ramp_target_overflow',front,False)
print(json.dumps(cases,separators=(',',':')))
