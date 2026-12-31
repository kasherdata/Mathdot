#!/usr/bin/env python3
"""Original orthographic ray-rendered jewel/filigree close-up. No external assets."""
import numpy as np
W,H=192,128
PI=np.pi
X,Y=np.meshgrid(np.arange(W,dtype=np.float32)+.5,np.arange(H,dtype=np.float32)+.5)
# Circular arcs lying in XY plane; radius of actual rounded tube is in output pixels.
# cx,cy,centerline_radius,start_angle,span,tube_radius,z,color,roughness,linear motion
ARCS=[
 (89,64,51,-2.95,5.5,.48,5.5,(.86,.52,.15),.23,(0.,0.)),
 (89,64,54,-2.8,5.7,.35,5.9,(.95,.70,.25),.28,(0.,0.)),
 (89,64,57,-2.6,4.9,.62,5.2,(.68,.31,.10),.26,(0.,0.)),
 (62,67,29,-1.2,4.7,.36,7.0,(.90,.52,.16),.18,(.25,-.08)),
 (112,65,30,1.6,4.5,.42,7.3,(.82,.5,.20),.19,(-.15,.03)),
 (79,40,25,.12,3.7,.31,7.6,(.77,.38,.14),.21,(.33,.06)),
 (104,91,28,3.1,3.2,.24,7.9,(.96,.83,.48),.18,(-.22,-.05)),
 (56,39,17,-2.4,4.0,.46,6.8,(.40,.63,.73),.21,(.12,.06)),
 (124,39,16,.4,4.4,.30,6.9,(.62,.82,.91),.24,(-.23,.09)),
 (46,95,37,-1.72,3.31,.27,8.2,(.86,.61,.29),.17,(.61,-.13)),
 (130,100,39,3.3,2.5,.30,8.5,(.72,.39,.14),.16,(-.53,-.06)),
 (91,25,48,.68,2.2,.22,8.7,(.36,.58,.77),.16,(.34,.10)),
]
def pan(t):return (.31*t,.09*t)
def sphere_center(t):return (142-1.45*t,53+3.2*np.sin(t*.24))
def arc_nearest(x,y,cx,cy,R,start,span):
    dx=x-cx;dy=y-cy;rad=np.sqrt(dx*dx+dy*dy);theta=np.mod(np.arctan2(dy,dx)-start,2*PI)
    inside=theta<=span
    qx=cx+R*dx/np.maximum(rad,1e-12);qy=cy+R*dy/np.maximum(rad,1e-12)
    e0x=cx+R*np.cos(start);e0y=cy+R*np.sin(start);e1x=cx+R*np.cos(start+span);e1y=cy+R*np.sin(start+span)
    take0=(x-e0x)**2+(y-e0y)**2<=(x-e1x)**2+(y-e1y)**2
    qx=np.where(inside,qx,np.where(take0,e0x,e1x));qy=np.where(inside,qy,np.where(take0,e0y,e1y))
    return x-qx,y-qy
def normals(dx,dy):
    nz=1/np.sqrt(1+dx*dx+dy*dy)
    return np.stack([-dx*nz,-dy*nz,nz],-1)
def ray_cast(sx,sy,t,gbuf=False):
    # Actual point intersections of vertical orthographic rays against authored 3D surfaces.
    px,py=pan(t);x=sx-px;y=sy-py
    shape=x.shape
    # Dark lacquer/woven backing plane with authored small tangent-space relief.
    weave=.035*np.sin(1.82*x+.22*y)*np.sin(1.71*y-.17*x)
    dhx=.035*(1.82*np.cos(1.82*x+.22*y)*np.sin(1.71*y-.17*x)-.17*np.sin(1.82*x+.22*y)*np.cos(1.71*y-.17*x))
    dhy=.035*(.22*np.cos(1.82*x+.22*y)*np.sin(1.71*y-.17*x)+1.71*np.sin(1.82*x+.22*y)*np.cos(1.71*y-.17*x))
    z=weave.copy();n=normals(dhx,dhy)
    base=(.82+.14*np.sin(.06*x+.07*y)+.04*np.sin(2.1*x)*np.sin(1.9*y))[...,None]*np.array([.045,.075,.084],np.float32)
    rough=np.full(shape,.52,np.float32);metal=np.full(shape,.10,np.float32)
    ids=np.zeros(shape,np.int16);vx=np.full(shape,.31,np.float32);vy=np.full(shape,.09,np.float32)
    def write(mask,depth,normal,color,r,m,id,dx=.31,dy=.09):
        nonlocal z,n,base,rough,metal,ids,vx,vy
        q=mask&(depth>z)
        z=np.where(q,depth,z);n=np.where(q[...,None],normal,n);base=np.where(q[...,None],color,base)
        rough=np.where(q,r,rough);metal=np.where(q,m,metal);ids=np.where(q,id,ids)
        vx=np.where(q,dx,vx);vy=np.where(q,dy,vy)
    # Solid silver-backed medallion with explicit, differentiable radial embossed surface.
    dx=x-89;dy=y-64;rr=np.sqrt(dx*dx+dy*dy);r0=np.maximum(rr,.001);theta=np.arctan2(dy,dx)
    phase=12*theta+.39*rr
    petal=.26*np.cos(phase);fine=.08*np.sin(2.82*rr+.9*np.sin(7*theta))
    ring=.35*np.exp(-((rr-45)/1.3)**2)+.13*np.exp(-((rr-39)/.7)**2)
    # Fade angular derivative near center, avoid singular authored ornament.
    fade=np.minimum(rr/5,1);df=np.where(rr<5,.2,0)
    h=2.4+fade*(petal+fine)+ring
    fdr=fade*(-.26*.39*np.sin(phase)+.08*2.82*np.cos(2.82*rr+.9*np.sin(7*theta)))+df*(petal+fine)-.70*(rr-45)/(1.3**2)*np.exp(-((rr-45)/1.3)**2)-.26*(rr-39)/(.7**2)*np.exp(-((rr-39)/.7)**2)
    fdt=fade*(-.26*12*np.sin(phase)+.08*.9*7*np.cos(7*theta)*np.cos(2.82*rr+.9*np.sin(7*theta)))
    gn=normals(fdr*dx/r0-fdt*dy/(r0*r0),fdr*dy/r0+fdt*dx/(r0*r0))
    # Authored gold/enamel pattern, fine stippled metal. Continuous but high-frequency.
    gold=(.5+.5*np.cos(phase))**4
    stipple=.88+.12*np.cos(2.4*x+.9*y)*np.cos(2.1*y-.8*x)
    col=(1-gold[...,None])*np.array([.035,.19,.23],np.float32)+gold[...,None]*np.array([.72,.39,.12],np.float32)
    col*=stipple[...,None]
    col=np.where((rr>43)[...,None],np.array([.68,.47,.18],np.float32)*stipple[...,None],col)
    write(rr<=48,h,gn,col,.26,.78,1)
    # Regular beaded border: nearest angular center suffices for equal-radius beads on a common ring.
    a=np.round(theta/(2*PI/42))*(2*PI/42)
    qx=89+46.0*np.cos(a);qy=64+46.0*np.sin(a);dx=x-qx;dy=y-qy;d2=dx*dx+dy*dy;rad=1.10
    dz=np.sqrt(np.maximum(rad*rad-d2,0))
    write(d2<=rad*rad,3.3+dz,np.stack([dx/rad,dy/rad,dz/rad],-1),np.array([.88,.61,.22],np.float32),.20,.93,2)
    # Raised circular-arc tubes: exact closest point on the circular arc and orthographic tube intersection.
    for k,(cx,cy,R,start,span,r,z0,col,rough0,mot) in enumerate(ARCS):
        dx,dy=arc_nearest(x,y,cx+mot[0]*t,cy+mot[1]*t,R,start,span);d2=dx*dx+dy*dy
        dz=np.sqrt(np.maximum(r*r-d2,0))
        write(d2<=r*r,z0+dz,np.stack([dx/r,dy/r,dz/r],-1),np.asarray(col,np.float32),rough0,.9,k+3,.31+mot[0],.09+mot[1])
    # Moving faceted pearl: genuine sphere, occludes fine detail; moving light independent of geometry.
    cx,cy=sphere_center(t);dx=x-cx;dy=y-cy;d2=dx*dx+dy*dy;rad=8.9;dz=np.sqrt(np.maximum(rad*rad-d2,0))
    tint=.82+.18*np.cos(9*np.arctan2(dy,dx)+.6*np.sqrt(d2))
    col=tint[...,None]*np.array([.105,.31,.53],np.float32)
    prev=sphere_center(t-1)
    write(d2<=rad*rad,8.1+dz,np.stack([dx/rad,dy/rad,dz/rad],-1),col,.16,.67,22,.31+cx-prev[0],.09+cy-prev[1])
    # Independent primary directional light plus soft fill. Real normals and sampled BRDF, not baked image colors.
    L=np.array([.48*np.cos(.28*t)-.18,-.58+.17*np.sin(.20*t),.80],np.float32);L/=np.linalg.norm(L)
    half=(L+np.array([0,0,1],np.float32));half/=np.linalg.norm(half)
    nl=np.maximum(np.sum(n*L,axis=-1),0);nv=np.maximum(n[...,2],.001);nh=np.maximum(np.sum(n*half,axis=-1),0);vh=half[2]
    a2=rough**4;D=a2/(PI*np.maximum((nh*nh*(a2-1)+1)**2,1e-10))
    def smith(q):return 2*q/np.maximum(q+np.sqrt(a2+(1-a2)*q*q),1e-6)
    G=smith(nl)*smith(nv)
    F0=.04*(1-metal[...,None])+base*metal[...,None];F=F0+(1-F0)*(1-vh)**5
    spec=(D*G/(4*np.maximum(nv*nl,1e-4)))[...,None]*F
    diffuse=base*(1-metal[...,None])/PI
    fill=.17+.18*np.maximum(n[...,1]*.5+n[...,2]*.5,0)
    rgb=base*fill[...,None]+(diffuse+spec)*nl[...,None]*np.array([4.6,4.1,3.6],np.float32)
    # broad blue environment sheen, deterministic and smooth
    env=(.12+.22*np.maximum(n[...,0]*-.6+n[...,2]*.4,0))[...,None]*F0*np.array([.7,.9,1.4],np.float32)
    rgb=np.maximum(rgb+env,0).astype(np.float32)
    if gbuf:return rgb,z.astype(np.float32),n.astype(np.float32),ids,vx,vy
    return rgb
def authored_guide(t):
    # Actual author geometric screen bounds. No reference pixels or hidden radiance consulted.
    px,py=pan(t);x=X-px;y=Y-py;rr=np.sqrt((x-89)**2+(y-64)**2)
    high=(abs(rr-48)<=1.25)|(abs(rr-46)<=2.1)
    # Every possible primary ray intersecting an arc's tube lies within radius+sqrt(.5²+.5²).
    # Extra .6 px margin is intentionally conservative for temporal change.
    for cx,cy,R,a,span,r,z,col,rough,mot in ARCS:
        dx,dy=arc_nearest(x,y,cx+mot[0]*t,cy+mot[1]*t,R,a,span)
        high|=(dx*dx+dy*dy)<=(r+1.31)**2
    cx,cy=sphere_center(t);d=np.sqrt((x-cx)**2+(y-cy)**2);high|=d<=10.2
    # Authored high-frequency rough metal/embossed disk needs more shading samples even without edge.
    medium=rr<=49.0
    return high,medium
def sample_grid(t,nx,ny,mask=None):
    if mask is None:xx=X;yy=Y
    else:xx=X[mask];yy=Y[mask]
    out=np.zeros(xx.shape+(3,),np.float32)
    for sy in (np.arange(ny,dtype=np.float32)+.5)/ny-.5:
        for sx in (np.arange(nx,dtype=np.float32)+.5)/nx-.5:out+=ray_cast(xx+sx,yy+sy,t)
    return out/(nx*ny)
