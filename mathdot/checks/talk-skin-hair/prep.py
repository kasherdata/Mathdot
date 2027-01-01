# builds one character for both programs: scene.glb (engine), scene.blend + strands.npz (Cycles)
import bpy,glob,bmesh,numpy as np,os,sys,time
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, zoom
from scipy.spatial import cKDTree
A='Female_Adult_15';F='f018';D='/tmp/dl/mh/microsoft_Microsoft-Rocketbox/Assets/Avatars/Adults/'+A;W='/tmp/w/'
rng=np.random.default_rng(1)
SK=np.array([(125,238),(158,205),(200,212),(205,180),(240,130),(290,100),(330,92),(380,98),(430,130),(468,185),(475,212),(497,205),(532,245),(560,275),(600,275),(660,290),(660,400),(470,440),(390,538),(270,538),(190,440),(0,375),(0,290),(60,275),(120,262)],float)/660
def inside(P,u,v):
    r=np.zeros(np.shape(u),bool); n=len(P)
    for i in range(n):
        (x1,y1),(x2,y2)=P[i],P[(i+1)%n]; r^=((y1>v)!=(y2>v))&(u<(x2-x1)*(v-y1)/(y2-y1+1e-12)+x1)
    return r
im=lambda n:np.asarray(Image.open(D+'/Textures/%s_%s.tga'%(F,n)))
# --- textures
hc,hs,oc,bc,bs=im('head_color')[...,:3],im('head_specular')[...,:3],im('opacity_color'),im('body_color')[...,:3],im('body_specular')[...,:3]
Image.fromarray(hc).save(W+'head_c.png'); Image.fromarray(oc).save(W+'card_c.png'); Image.fromarray(bc).save(W+'body_c.png')
Image.open(D+'/Textures/%s_head_normal.tga'%F).convert('RGB').save(W+'head_n.png'); Image.open(D+'/Textures/%s_body_normal.tga'%F).convert('RGB').save(W+'body_n.png')
s=hs.mean(-1)/255.; r=np.clip(.62-.9*gf(s,1.5),.4,.62); lum=hc.mean(-1)/255.; cav=np.clip(1+3*(lum-gf(lum,3)),.4,1) # rougher cheeks, wetter lips; pores are darker
Image.fromarray((np.dstack([cav,r,np.zeros_like(r)])*255).astype('u1')).save(W+'head_orm.png')
# --- mesh
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=D+'/Export/%s.fbx'%A)
o=[x for x in bpy.data.objects if x.type=='MESH'][0]; me=o.data; M=o.matrix_world.copy(); o.parent=None; o.matrix_world.identity()
for m in list(o.modifiers): o.modifiers.remove(m)
me.transform(M); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); uv=bm.loops.layers.uv.active
bm.faces.ensure_lookup_table(); seen=set(); eyes=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f]; seen.add(f.index); c=[]
    while st:
        g=st.pop(); c.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    if len(c)==126: eyes.append(c)
for c in eyes:
    P=np.array([v.co[:] for f in c for v in f.verts]); print('eye',P.min(0),P.max(0))
eset={f.index for c in eyes for f in c}
names=['cloth','skin','hair','cards','lash','inner','eyepaint','pearl']; slot={}
for f in bm.faces:
    u=np.mean([l[uv].uv[:] for l in f.loops],0); x,y=u[0]%1,1-u[1]%1; m=f.material_index
    if f.index in eset: k='eyepaint'
    elif m==0: k='cloth'
    elif m==2: k='lash' if x>.92 else 'cards'
    elif x<.075 and y<.035: k='pearl'
    elif inside(SK,x,y): k='skin'
    elif x<.21 and y>.6: k='inner'
    else: k='hair'
    slot[f.index]=names.index(k)
for f in bm.faces: f.material_index=slot[f.index]; f.smooth=True
mi=[f.material_index for f in bm.faces]; bm.to_mesh(me); bm.free(); me.materials.clear()
print({n:sum(1 for v in slot.values() if v==i) for i,n in enumerate(names)})
def mat(n,c,nrm=None,orm=None,alpha=False):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; b=[q for q in t.nodes if q.type=='BSDF_PRINCIPLED'][0]
    def img(p,nc=False):
        i=t.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(W+p,check_existing=True)
        if nc: i.image.colorspace_settings.name='Non-Color'
        return i
    a=img(c); t.links.new(a.outputs[0],b.inputs['Base Color'])
    if alpha: t.links.new(a.outputs[1],b.inputs['Alpha'])
    if nrm: q=t.nodes.new('ShaderNodeNormalMap'); t.links.new(img(nrm,1).outputs[0],q.inputs['Color']); t.links.new(q.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=.6
    if orm: q=t.nodes.new('ShaderNodeSeparateColor'); t.links.new(img(orm,1).outputs[0],q.inputs[0]); t.links.new(q.outputs[1],b.inputs['Roughness'])
    return m
for n in names:
    me.materials.append(mat(n,*{'cloth':('body_c.png','body_n.png'),'cards':('card_c.png',None,None,True),'lash':('card_c.png',None,None,True)}.get(n,('head_c.png','head_n.png','head_orm.png') if n=='skin' else ('head_c.png','head_n.png'))))
me.polygons.foreach_set('material_index',mi); me.update(); me.validate(); me.normals_split_custom_set_from_vertices([v.normal for v in me.vertices]) if False else None
bpy.context.view_layer.objects.active=o; o.select_set(True)
sm=o.modifiers.new('s','SUBSURF'); sm.levels=sm.render_levels=1; sm.uv_smooth='PRESERVE_CORNERS'; bpy.ops.object.modifier_apply(modifier='s'); me=o.data
for a in [x for x in bpy.data.objects if x!=o]: bpy.data.objects.remove(a)
print('faces',len(me.polygons)); o.name='body'
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
for x in list(bpy.data.objects):
    n=x.data.materials[x.data.polygons[0].material_index].name; x.name=n; x.data.name=n
    keep=x.data.materials[n]; idx=0; x.data.materials.clear(); x.data.materials.append(keep); x.data.polygons.foreach_set('material_index',[0]*len(x.data.polygons)); print(n,len(x.data.polygons),x.data.uv_layers.active.name)
bpy.ops.wm.save_as_mainfile(filepath=W+'char.blend')
bpy.ops.export_scene.gltf(filepath=W+'char.glb',export_format='GLB',use_selection=False,export_tangents=True,export_image_format='AUTO',export_animations=False)
# --- strands: follow the painted hair over the surface
def field(rgb,mask=None):
    g=rgb.astype('f').mean(-1); g=g-gf(g,8); gx=np.gradient(gf(g,1.),axis=1); gy=np.gradient(gf(g,1.),axis=0); S=9
    xx,yy,xy=gf(gx*gx,S),gf(gy*gy,S),gf(gx*gy,S); th=.5*np.arctan2(2*xy,xx-yy)+np.pi/2; return th # along the strands
fh,fc=field(hc),field(oc[...,:3]); ch=np.stack([gf(hc[...,i].astype('f'),5) for i in range(3)],-1); cc=np.stack([gf(oc[...,i].astype('f'),5) for i in range(3)],-1)
Ps,Ns,Ds,Cs,Ar=[],[],[],[],[]
for n,fi,co,N in (('hair',fh,ch,110000),('cards',fc,cc,60000),('skin',fh,ch,60000)):
    x=bpy.data.objects[n]; me=x.data; me.calc_loop_triangles(); T=np.array([t.loops[:] for t in me.loop_triangles]); V=np.array([v.co[:] for v in me.vertices]); vi=np.array([l.vertex_index for l in me.loops]); U=np.array([l.uv[:] for l in me.uv_layers.active.data]); VN=np.array([v.normal[:] for v in me.vertices])
    p=V[vi[T]]; u=U[T]; u=np.stack([u[...,0],1-u[...,1]],-1); ar=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2; i=rng.choice(len(T),N,p=ar/ar.sum()); b=rng.random((N,2)); b=np.where((b.sum(1)>1)[:,None],1-b,b); w=np.stack([1-b.sum(1),b[:,0],b[:,1]],1)
    q=(p[i]*w[...,None]).sum(1); t=(u[i]*w[...,None]).sum(1); nn=(VN[vi[T[i]]]*w[...,None]).sum(1); nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9
    px=np.clip((t%1*2048).astype(int),0,2047); th=fi[px[:,1],px[:,0]]; d2=np.stack([np.cos(th),np.sin(th)],1)
    E=np.stack([p[i,1]-p[i,0],p[i,2]-p[i,0]],2); J=np.stack([u[i,1]-u[i,0],u[i,2]-u[i,0]],2); J+=np.eye(2)*1e-12; dt=np.linalg.det(J); ok=np.abs(dt)>1e-12; J[~ok]=np.eye(2)
    d=np.einsum('nij,njk,nk->ni',E,np.linalg.inv(J),d2); d/=np.linalg.norm(d,axis=1)[:,None]+1e-12
    if n=='cards': ok&=oc[px[:,1],px[:,0],3]>120
    if n=='skin': # painted hair at the hairline
        c=co[px[:,1],px[:,0]]; ok&=(cKDTree(Ps[0]).query(q)[0]<.03)&(c.mean(1)<np.where(t[:,1]<.2,150,122))&(q[:,2]>1.6)&(q[:,2]-1.655>-.6*(q[:,1]+.045))
    Ps.append(q[ok]);Ns.append(nn[ok]);Ds.append(d[ok]);Cs.append(co[px[ok,1],px[ok,0]]/255);Ar.append(np.full(ok.sum(),{'hair':0,'cards':1,'skin':2}[n])); print(n,ok.sum(),ar.sum())
P,N,Dd,C,K=map(np.concatenate,(Ps,Ns,Ds,Cs,Ar)); flow=np.array([0,.7,-1.]); flow=flow-(N@flow)[:,None]*N; Dd*=np.sign((Dd*flow).sum(1)+1e-9)[:,None]
kt=cKDTree(P)
for _ in range(3): # calm the field
    j=kt.query(P,24)[1]; q=Dd[j]; q=q*np.sign((q*Dd[:,None]).sum(-1))[...,None]; Dd=q.mean(1); Dd-=(Dd*N).sum(1)[:,None]*N; Dd/=np.linalg.norm(Dd,axis=1)[:,None]+1e-9; Dd*=np.sign((Dd*flow).sum(1)+1e-9)[:,None]
np.savez(W+'field.npz',P=P,N=N,D=Dd,C=C,K=K)
for n in ('hair','cards'): # the way of the strands, one per vertex
    me=bpy.data.objects[n].data; V=np.array([v.co[:] for v in me.vertices]); kk=(K==(0 if n=='hair' else 1)); t2=cKDTree(P[kk]); q=Dd[kk][t2.query(V,30)[1]].mean(1); q/=np.linalg.norm(q,axis=1)[:,None]; q=np.stack([q[:,0],q[:,2],-q[:,1]],1)*.5+.5
    for c_ in list(me.color_attributes): me.color_attributes.remove(c_)
    ca=me.color_attributes.new('way','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',np.concatenate([q,np.ones((len(q),1))],1).astype('f').ravel()); me.color_attributes.active_color=ca
bpy.ops.export_scene.gltf(filepath=W+'char.glb',export_format='GLB',export_tangents=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_animations=False)
