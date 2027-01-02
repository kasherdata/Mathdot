"""Audit real ACTIVE-axis Vulkan diagnostic output; no GPU emulation or schema-only input accepted."""
import argparse
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys

SHADER='1a282d831baef584187d0e178ef681fa65352a3b651374dfffae815219cf5d1a'
MANIFEST='22b83fccc5bee9ba0ae632e55af96e87923e35860479759c108a1be82b7a4acb'
BASE=(0,2,4,6)
POS=2e-6
VEL=2e-4
REACTION=5e-7

def require(test,message):
    if not test: raise ValueError(message)

def exact(a):
    return F(float(a))

def axis(n):
    indices=[i for i,v in enumerate(n) if v]
    return indices[0] if len(indices)==1 and abs(n[indices[0]])==1 else None

# All values are exact rational representations of uploaded binary32.
# The global gap is min over all cube rest points and the full travel ball.
def global_axis_certificate(w,ax,h,travel):
    lower=min(F(0),w[ax]*h)
    margin=lower-travel-w[3]
    scale=abs(lower)+travel+abs(w[3])
    return margin > F(1,2**18)*scale,margin

def nonlattice_plan(exp):
    params=bytes.fromhex(exp['params_hex'])
    h=exact(struct.unpack_from('<f',params,12)[0])
    travel=exact(struct.unpack_from('<f',params,44)[0])
    count=struct.unpack_from('<I',params,72)[0]
    found=[]
    for j in range(count):
        w=tuple(map(exact,struct.unpack_from('<4f',params,96+j*16)))
        ax=axis(w[:3])
        if ax is None:continue
        index=w[3]/(h/32)
        if index.denominator!=1 or abs(index)>131072:
            ok,margin=global_axis_certificate(w,ax,h,travel)
            found.append((j,ok,margin))
    return found

def audit_positive(exp,raw,maxima):
    values=struct.unpack('<96f',raw)
    require(all(math.isfinite(v) for v in values),'nonfinite positive raw')
    params=bytes.fromhex(exp['params_hex']);nodes=bytes.fromhex(exp['inputs_hex'])
    fs=struct.unpack('<16f',params[:64]);counts=struct.unpack('<4I',params[64:80])
    dt,lag,drag,h=fs[:4]
    holder_lo=tuple(map(exact,fs[8:11]));holder_hi=tuple(map(exact,fs[12:15]))
    travel=exact(fs[11]);quantum=exact(h)/32
    require(h in (1/64,1/32,1/16),'nonbinary admitted h')
    def lattice(a):
        q=a/quantum
        return q.denominator==1 and abs(q)<=131072
    require(all(lattice(v) for v in (*holder_lo[:2],*holder_hi[:2])),'nonlattice holder')
    walls=[]
    for j in range(counts[2]):
        w=tuple(map(exact,struct.unpack('<4f',params[96+j*16:112+j*16])))
        ax=axis(w[:3])
        skip=ax is not None and not lattice(w[3])
        if skip:
            ok,margin=global_axis_certificate(w,ax,exact(h),travel)
            require(ok and margin>0,'nonlattice axis not globally inactive')
        walls.append((w[:3],w[3],ax,skip))
    contacts=0
    for i,ref in enumerate(exp['cpu_expected']):
        raw_x,raw_v,reaction=values[12*i:12*i+4],values[12*i+4:12*i+8],values[12*i+8:12*i+12]
        require(raw_x[3]==raw_v[3]==reaction[0]==reaction[1]==reaction[3]==0,'padding/reaction')
        errors=(max(abs(a-b) for a,b in zip(raw_x[:3],ref['x'])),max(abs(a-b) for a,b in zip(raw_v[:3],ref['v'])),abs(reaction[2]-ref['reaction_z']))
        for k,e,t in zip(('position','velocity','reaction'),errors,(POS,VEL,REACTION)):
            require(e<=t,k+' tolerance');maxima[k]=max(maxima[k],e)
        x=tuple(map(exact,raw_x[:3]));v=tuple(map(exact,raw_v[:3]))
        rest=tuple(exact(h)*int(bool(i&(4>>a))) for a in range(3))
        q=[rest[a]+x[a] for a in range(3)]
        lo=[None,None,None];hi=[None,None,None]
        def lower(a,val):lo[a]=val if lo[a] is None else max(lo[a],val)
        def upper(a,val):hi[a]=val if hi[a] is None else min(hi[a],val)
        if i in BASE:
            require(x[2]==v[2]==0,'hard normal')
            for a in range(2):
                lower(a,holder_lo[a]-rest[a]);upper(a,holder_hi[a]-rest[a])
            lo[2]=hi[2]=F(0)
        else:
            require(reaction[2]==0,'upper reaction')
            lower(2,-rest[2])
            require(all(holder_lo[a]<q[a]<holder_hi[a] for a in range(2)),'upper footprint strict guard')
        require(sum(a*a for a in x)<travel*travel,'travel strict guard')
        for n,b,ax,skip in walls:
            d=sum(n[a]*q[a] for a in range(3))-b
            require(d>=0 if ax is not None and not skip else d>0,'physical plane')
            if d==0: require(sum(n[a]*v[a] for a in range(3))>=0,'inward plane velocity')
            if ax is not None and not skip:
                if n[ax]>0:lower(ax,b-rest[ax])
                else:upper(ax,-b-rest[ax])
        for a in range(3):
            if lo[a] is not None:
                require(x[a]>=lo[a],'axis lower')
                if x[a]==lo[a]:require(v[a]>=0,'axis lower inward velocity')
            if hi[a] is not None:
                require(x[a]<=hi[a],'axis upper')
                if x[a]==hi[a]:require(v[a]<=0,'axis upper inward velocity')
            if not (i in BASE and a==2) and exact(ref['x'][a]) in (lo[a],hi[a]):
                require(x[a]==exact(ref['x'][a]),'exact CPU contact boundary')
                contacts+=1
        if i not in BASE:
            qin=struct.unpack('<20f',nodes[80*i:80*(i+1)])
            old_x=qin[:3];old_v=qin[4:7];force=qin[8:11];pull=qin[12:15];inverse_mass=qin[15];packed=qin[18]
            H=math.floor(packed);reach=(packed-H)*.128
            if reach>0:H+=10000*min((sum(a*a for a in old_x)/(reach*reach))**2,20)
            for a in range(3):
                vstar=(old_v[a]+dt*(force[a]*inverse_mass+pull[a])-dt*H*old_x[a])/(1+dt*drag+dt*(dt+lag)*H)
                target=old_x[a]+dt*vstar
                clipped=min(max(target,float(lo[a]) if lo[a] is not None else -math.inf),float(hi[a]) if hi[a] is not None else math.inf)
                vel=vstar if clipped==target else (clipped-old_x[a])/dt
                if (lo[a] is not None and exact(clipped)==lo[a] and vel<0) or (hi[a] is not None and exact(clipped)==hi[a] and vel>0):vel=0
                ep=abs(raw_x[a]-clipped);ev=abs(raw_v[a]-vel)
                require(ep<=POS and ev<=VEL,'upper scalar interval optimum')
                maxima['upper_position']=max(maxima['upper_position'],ep)
                maxima['upper_velocity']=max(maxima['upper_velocity'],ev)
    return contacts

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('actual',type=Path)
    p.add_argument('--fixtures',type=Path,default=Path(__file__).resolve().parent.parent/'fixtures.json')
    p.add_argument('--require-software',action='store_true')
    args=p.parse_args()
    fixture_bytes=args.fixtures.read_bytes()
    require(hashlib.sha256(fixture_bytes).hexdigest()==MANIFEST,'fixture SHA')
    m=json.loads(fixture_bytes);r=json.load(open(args.actual))
    require(r.get('mode')=='actual_vulkan' and r.get('passed') is True and r.get('errors')==[],'not successful actual Vulkan result')
    require(r.get('dispatches')==51 and r.get('verified_accept')==34 and r.get('verified_refuse')==17 and r.get('verified_cpu_active_cases')==5,'incomplete dispatch counts')
    require(r.get('driver')=='vulkan' and r.get('renderer')=='forward_plus' and r.get('display','').lower()!='headless' and r.get('device_name'),'actual Vulkan identity')
    if args.require_software:require(re.search(r'\b(llvmpipe|lavapipe)\b',r['device_name'],re.I),'not selected software Vulkan')
    require(r.get('fixture_sha256')==MANIFEST and r.get('shader_sha256')==SHADER,'source pins')
    require(r.get('godot_spirv_bytes',0)>0 and re.fullmatch(r'[0-9a-f]{64}',r.get('godot_spirv_sha256','')),'actual Godot SPIR-V')
    rows=r['cases'];expected=m['fixtures']
    require(len(rows)==len(expected)==51,'case count')
    maxima=dict(position=0.,velocity=0.,reaction=0.,upper_position=0.,upper_velocity=0.)
    contacts=0;active_cases=0;accept=0;refuse=0
    certificates={}
    for row,exp in zip(rows,expected):
        label=exp['label']
        plan=nonlattice_plan(exp)
        if plan:
            certificates[exp['generation']]=[(j,ok,str(margin)) for j,ok,margin in plan]
            require(all(ok for _,ok,_ in plan) if exp['expected_status']==0 else exp['expected_status']==2,'unexpected certificate/status '+label)
        require(row['label']==label and row['generation']==exp['generation'] and row['dispatched'] is True and row['passed'] is True,'case identity/dispatch '+label)
        raw_status=bytes.fromhex(row['actual_status_hex']);raw=bytes.fromhex(row['actual_output_hex'])
        require(len(raw_status)==16 and len(raw)==384,'readback length '+label)
        code,node,stage,generation=struct.unpack('<4I',raw_status)
        require([code,node,stage,generation]==row['actual_status'] and code==exp['expected_status'] and generation==exp['generation'],'raw status '+label)
        if code:
            require(row.get('output_byte_identical') is True and raw==bytes.fromhex(exp['initial_output_hex']),'transactional refusal '+label)
            allowed={1:[0],2:[0,1],3:[0,1],4:[1],5:[1],6:[3],7:[2],8:[2],9:[2]}
            require(stage in allowed[code] and (node==0xffffffff or node<8),'refusal node/stage '+label)
            refuse+=1
        else:
            require(node==0xffffffff and stage==4,'actual success '+label)
            require(row['cpu_active_count']==exp['cpu_active_count'] and row['cpu_velocity_active_count']==exp['cpu_velocity_active_count'],'CPU metadata '+label)
            require(row['global_nonlattice_axis_count']==len(plan),'runner certificate count '+label)
            count=audit_positive(exp,raw,maxima)
            require(row['exact_cpu_contact_coordinates']==count,'runner/audit active count '+label)
            contacts+=count;active_cases+=int(exp['cpu_active_count']>0);accept+=1
    require((accept,refuse,active_cases)==(34,17,5),'audit counts')
    require({k:[(j,ok) for j,ok,_ in v] for k,v in certificates.items()}=={28:[(0,True)],47:[(0,False)],48:[(0,False)]},'exact global certificate fixture coverage')
    print(json.dumps(dict(mode='actual_vulkan_independent_raw_audit',passed=True,dispatches=51,verified_accept=accept,verified_refuse=refuse,verified_cpu_active_cases=active_cases,exact_contact_coordinates=contacts,max_errors=maxima,global_nonlattice_axis_certificates=certificates,shader_sha256=SHADER,fixture_sha256=MANIFEST,device_name=r['device_name']),indent=2,sort_keys=True))

if __name__=='__main__':
    try: main()
    except (ValueError,KeyError,TypeError,AssertionError) as e:
        print('raw audit refused:',str(e),file=sys.stderr)
        sys.exit(1)
