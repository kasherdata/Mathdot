from pathlib import Path
import argparse, collections, hashlib, json, math, random, statistics, struct
def generate(path, vertices, edges, masses, metadata):
    n=len(vertices)
    adj=[[] for _ in range(n)]
    for (i,j),w in edges.items():
        assert 0<=i<j<n and math.isfinite(w) and w>0
        adj[i].append((j,w));adj[j].append((i,w))
    row=[0];nbr=[];weights=[]
    for a in adj:
        a.sort()
        for j,w in a:nbr.append(j);weights.append(w)
        row.append(len(nbr))
    assert n>0 and all(math.isfinite(v) and v>0 for v in masses)
    b=struct.pack('<II',n,len(nbr))+struct.pack(f'<{n}d',*masses)+struct.pack(f'<{n+1}I',*row)+struct.pack(f'<{len(nbr)}I',*nbr)+struct.pack(f'<{len(nbr)}d',*weights)
    with path.open('xb') as f:f.write(b)
    return {**metadata,'vertices':n,'directed_edges':len(nbr),'median_degree':statistics.median(len(x) for x in adj),'max_degree':max(map(len,adj)),'mass_min':min(masses),'mass_max':max(masses),'weight_min':min(weights),'weight_max':max(weights),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def glb(p):
    with p.open('rb') as f:
        magic,version,length=struct.unpack('<4sII',f.read(12))
        if magic!=b'glTF' or version!=2 or length!=p.stat().st_size:raise ValueError('invalid GLB header')
        size,typ=struct.unpack('<II',f.read(8))
        if typ!=0x4e4f534a:raise ValueError('missing JSON chunk')
        d=json.loads(f.read(size));size,typ=struct.unpack('<II',f.read(8))
        if typ!=0x004e4942:raise ValueError('missing BIN chunk')
        raw=f.read(size)
    def accessor(i,kind):
        a=d['accessors'][i]
        if a.get('sparse') or a.get('normalized') or a['type']!=kind:raise ValueError('unsupported accessor')
        v=d['bufferViews'][a['bufferView']]
        if v.get('buffer',0)!=0:raise ValueError('external buffer')
        typ={5121:'B',5123:'H',5125:'I',5126:'f'}.get(a['componentType'])
        if not typ or (kind=='VEC3' and typ!='f'):raise ValueError('unsupported component')
        fmt='<'+typ*(3 if kind=='VEC3' else 1);step=struct.calcsize(fmt)
        stride=v.get('byteStride',step);base=v.get('byteOffset',0)+a.get('byteOffset',0);count=a['count']
        if stride<step or base<0 or base+(count-1)*stride+step>len(raw):raise ValueError('buffer bounds')
        return [struct.unpack_from(fmt,raw,base+k*stride) for k in range(count)]
    V=[];T=[]
    for mesh in d.get('meshes',[]):
        for prim in mesh['primitives']:
            if prim.get('mode',4)!=4 or 'KHR_draco_mesh_compression' in prim.get('extensions',{}):continue
            v=accessor(prim['attributes']['POSITION'],'VEC3')
            if any(not all(math.isfinite(x) for x in z) for z in v):raise ValueError('nonfinite coords')
            inds=([x[0] for x in accessor(prim['indices'],'SCALAR')] if 'indices' in prim else list(range(len(v))))
            if len(inds)%3 or any(not 0<=i<len(v) for i in inds):raise ValueError('invalid triangle indices')
            off=len(V);V.extend(v)
            T.extend(tuple(off+i for i in inds[k:k+3]) for k in range(0,len(inds),3))
    if not V or not T:raise ValueError('no triangles')
    return V,T
def graph_from_glb(path,out,weld=False):
    V,T=glb(path)
    raw_count=len(V)
    if weld:
        index={};welded=[];remap=[]
        for p in V:
            if p not in index:index[p]=len(welded);welded.append(p)
            remap.append(index[p])
        V=welded;T=[tuple(remap[i] for i in tri) for tri in T]
    adj=[set() for v in V];area=[0.0]*len(V);E={};degenerate=0
    def sub(a,b):return tuple(x-y for x,y in zip(a,b))
    def norm(v):return math.sqrt(sum(x*x for x in v))
    for i,j,k in T:
        if len({i,j,k})<3:degenerate+=1;continue
        a=sub(V[j],V[i]);b=sub(V[k],V[i]);cross=(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
        ar=norm(cross)*.5
        if not math.isfinite(ar) or ar<=1e-20:degenerate+=1;continue
        for v in (i,j,k):area[v]+=ar/3
        for a,b in ((i,j),(j,k),(k,i)):
            if a>b:a,b=b,a
            if (a,b) not in E:E[a,b]=norm(sub(V[b],V[a]))
            adj[a].add(b);adj[b].add(a)
    seen=set();largest=[];components=0
    for i in range(len(V)):
        if i in seen or not adj[i]:continue
        stack=[i];seen.add(i);comp=[]
        while stack:
            k=stack.pop();comp.append(k)
            for j in sorted(adj[k]):
                if j not in seen:seen.add(j);stack.append(j)
        components+=1
        if len(comp)>len(largest):largest=comp
    largest.sort()
    if len(largest)<16:raise ValueError('largest component too small')
    index={v:i for i,v in enumerate(largest)}
    selected={(index[a],index[b]):w for (a,b),w in E.items() if a in index and b in index}
    medianL=statistics.median(w for w in selected.values() if w>0);medianA=statistics.median(area[k] for k in largest)
    clamp=lambda v:max(.1,min(10.,v))
    weights={e:clamp(medianL/max(w,medianL*.01)) for e,w in selected.items()}
    masses=[clamp(area[k]/medianA) for k in largest]
    return generate(out,largest,weights,masses,{'kind':'game_welded_component' if weld else 'game_component','raw_vertices':raw_count,'all_vertices':len(V),'triangles':len(T),'degenerate_ignored':degenerate,'nonisolated_components':components,'largest_component_fraction':len(largest)/len(V)})
def grid(n,out,seed):
    rng=random.Random(seed);verts=list(range(n*n));m=[.5+1.5*rng.random() for i in verts];E={}
    for i in verts:
        x=i%n;y=i//n
        if x<n-1:E[i,i+1]=.25+1.5*rng.random()
        if y<n-1:E[i,i+n]=.25+1.5*rng.random()
        if x<n-1 and y<n-1 and rng.random()<.25:E[i,i+n+1]=.1+.9*rng.random()
    return generate(out,verts,E,m,{'kind':'synthetic_grid','width':n,'seed':seed})
def main():
    ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);ap.add_argument('glbs',nargs='*',type=Path);a=ap.parse_args()
    if not a.out.is_dir():raise ValueError('use fresh destination directory')
    results={}
    for i,p in enumerate(a.glbs):
        tag=f'game_{i+1}'
        results[tag]=graph_from_glb(p,a.out/(tag+'.csr'))
        tag=f'game_{i+1}_welded';results[tag]=graph_from_glb(p,a.out/(tag+'.csr'),True)
    for n in (64,128,256):
        tag=f'grid_{n}';results[tag]=grid(n,a.out/(tag+'.csr'),90231+n)
    with (a.out/'graph_summary.json').open('x',encoding='utf8') as f:json.dump(results,f,indent=2)
    print(json.dumps(results))
if __name__=='__main__':main()
