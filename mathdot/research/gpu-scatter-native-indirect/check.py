"""Deterministic source-derived capacity and orthographic visibility proxy.
No engine, GPU, occlusion shader, or ray-traced visibility.
"""
import json
import numpy as np
N=1000
spacing=.25
idx=np.arange(N*N,dtype=np.int32)
x=(idx%N+.5)*spacing
z=(idx//N+.5)*spacing
kind=(idx*37+(idx//N)*11)%50
r=.10  # candidate bounding sphere horizontal radius
# Roof projections; all are explicitly opaque and above scatter. This is a
# 2-D overhead model, not general perspective or arbitrary occluder culling.
roofs=np.array([(65,95,60,91),(102,144,82,114),(157,189,139,181),
                (25,49,126,153),(100,128,153,180),(174,212,42,68)])
cams=[(70,70),(90,85),(110,100),(130,115),(150,130),(170,145),(190,160),(205,175)]
def inside_rect(x,z,rect,margin=0.):
    x0,x1,z0,z1=rect
    return (x>=x0+margin)&(x<=x1-margin)&(z>=z0+margin)&(z<=z1-margin)
def camera_extent(c):
    return (c[0]-40,c[0]+40,c[1]-30,c[1]+30)
def frustum(x,z,view):
    return inside_rect(x,z,view,-r)
occluded=np.zeros(len(idx),bool)
for rf in roofs: occluded|=inside_rect(x,z,rf,r)
# For each tile width, real ordinary whole-tile conservative bounds are expanded
# by object radius; tiles fully under one roof may be removed. Tile+kind group
# occupancy counts exactly, not "50 per every possible empty tile".
tiles={}
for w in (4,8,16,32):
    tx=np.floor(x/w).astype(np.int32); tz=np.floor(z/w).astype(np.int32)
    nx=int(np.ceil(N*spacing/w))
    tileid=tx+nx*tz
    gx=np.arange(nx*nx)%nx*w; gz=np.arange(nx*nx)//nx*w
    xmin=gx-r; xmax=np.minimum(gx+w,N*spacing)+r
    zmin=gz-r; zmax=np.minimum(gz+w,N*spacing)+r
    hidden=np.zeros(nx*nx,bool)
    for a,b,c,d in roofs:
        hidden|=(xmin>=a)&(xmax<=b)&(zmin>=c)&(zmax<=d)
    groups=np.bincount(tileid*50+kind,minlength=nx*nx*50).reshape((-1,50))>0
    tiles[w]=(tileid,xmin,xmax,zmin,zmax,hidden,groups)
frames=[]
for cam in cams:
    view=camera_extent(cam); a,b,c,d=view
    inview=frustum(x,z,view)
    visible=inview&~occluded
    # Per-instance LOD proxy: radial distance bands from projected camera centre.
    # Same fixed mesh triangle counts for all 50 kinds, only for arithmetic.
    dist=np.hypot(x-cam[0],z-cam[1])
    lod=np.where(dist<14,0,np.where(dist<28,1,2))
    tris=np.array([120,40,12])
    ref=np.count_nonzero(visible)
    out={"camera":cam,"reference_visible":int(ref),"reference_in_frustum":int(inview.sum()),
         "indirect_nonempty_kind_lod_buckets":int(np.unique(kind[visible]*3+lod[visible]).size),
         "reference_triangle_instances":int(tris[lod[visible]].sum()),"ordinary_tiles":{}}
    for w,(ti,xmin,xmax,zmin,zmax,hidden,groups) in tiles.items():
        draw=(xmin<=b)&(xmax>=a)&(zmin<=d)&(zmax>=c)&~hidden
        submitted=draw[ti]
        assert np.all(submitted[visible]),"ordinary tile baseline wrongly drops a conservatively visible object"
        # Conservative highest geometric detail needed anywhere in tile, even
        # if nearer edge is occluded. This is a constructed baseline rule, not
        # assertion of actual Godot automatic LOD selection.
        dx=np.maximum(0,np.maximum(xmin-cam[0],cam[0]-xmax))
        dz=np.maximum(0,np.maximum(zmin-cam[1],cam[1]-zmax))
        tdist=np.hypot(dx,dz)
        tlod=np.where(tdist<14,0,np.where(tdist<28,1,2))
        assert np.all(tlod[ti[visible]]<=lod[visible])
        out["ordinary_tiles"][str(w)]={"submitted_instances":int(submitted.sum()),
            "extra_submitted_vs_reference":int(submitted.sum()-ref),
            "nonempty_tile_kind_buckets":int(groups[draw].sum()),
            "triangle_instances":int(tris[tlod[ti[submitted]]].sum())}
    # Offscreen shadows: one-metre caster and 15-degree sun gives horizontal
    # reach 3.732m. Count just segment endpoints reaching a visible receiver
    # (concrete counterexample subset, not complete shadow-frustum visibility).
    L=1./np.tan(np.deg2rad(15))
    endx=x+L; endz=z
    endpoint_visible=inside_rect(endx,endz,view,r)
    for rf in roofs: endpoint_visible &= ~inside_rect(endx,endz,rf,-r)
    # No roof covers caster itself, so this demonstrates off-camera casters.
    lost=(~inview)&~occluded&endpoint_visible
    out["camera_only_cull_offscreen_shadow_endpoint_counterexamples"]=int(lost.sum())
    frames.append(out)
memory={}
for floats in (12,16,20):
    stride=4*floats
    src=N*N*stride
    # Three explicitly allocated fixed-mesh LOD buckets per kind, each
    # reserving capacity for all members of that kind (worst-case all one LOD).
    output=3*src
    memory[str(floats)]={"source_transform_payload_bytes":src,
        "three_indirect_lod_output_capacities_bytes":output,
        "source_plus_three_outputs_bytes":src+output,
        "source_plus_double_buffered_outputs_bytes":src+2*output}
result={"scope":"calculated orthographic roof proxy + source buffer capacities, no GPU or actual scene test",
        "objects":int(idx.size),"kinds":int(np.unique(kind).size),"world_m":250,
        "frame_results":frames,"memory":memory,
        "one_surface_commands_bytes_per_150_lod_kind_buckets":150*5*4,
        "three_surface_commands_bytes_per_150_lod_kind_buckets":150*5*4*3,
        "rt_shadow_control_height_m":1,"sun_elevation_deg":15}
print(json.dumps(result,indent=2))
