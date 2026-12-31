# real geometry: every triangle split to about one pixel, moved by heights
import bpy,bmesh,numpy as np
from scipy.fft import fft2,ifft2,fftfreq
def height(img,cut=6):
    w,h=img.size; a=np.empty(w*h*4,'f'); img.pixels.foreach_get(a); n=a.reshape(h,w,4)[...,:3]*2-1; z=np.maximum(n[...,2],.25); p=-n[...,0]/z; q=-n[...,1]/z
    fx=fftfreq(w)[None]*2j*np.pi; fy=fftfreq(h)[:,None]*2j*np.pi; d=(fx*np.conj(fx)+fy*np.conj(fy)).real; d[0,0]=1
    H=(np.conj(fx)*fft2(p-p.mean())+np.conj(fy)*fft2(q-q.mean()))/d; r=np.hypot(fftfreq(w)[None],fftfreq(h)[:,None])*max(w,h); H*=1-np.exp(-(r/cut)**2); H=ifft2(H).real # keep detail finer than about 1/6 of the texture
    return H.astype('f')
def apply(s,rate=1.0):
    s.cycles.dicing_rate=rate; s.cycles.offscreen_dicing_scale=16; s.cycles.max_subdivisions=11; s.cycles.dicing_camera=s.camera
    for o in [o for o in s.objects if o.type=='MESH' and not o.name.startswith('Sphere')]:
        me=o.data; char=o.name.split('_')[0] in('Soldier','Michelle','Xbot','BarramundiFish','Corset')
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4); uvl=bm.loops.layers.uv.active; A={};U={}
        for f in bm.faces:
            t=[l[uvl].uv for l in f.loops]; u=abs(sum(t[i].x*t[(i+1)%len(t)].y-t[(i+1)%len(t)].x*t[i].y for i in range(len(t))))/2; A[f.material_index]=A.get(f.material_index,0)+f.calc_area(); U[f.material_index]=U.get(f.material_index,0)+u
        bm.to_mesh(me); bm.free()
        if me.attributes.get('custom_normal'): me.attributes.remove(me.attributes['custom_normal'])
        for i,m in enumerate(me.materials):
            nt=m.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED']; 
            if not b or m.name in('Material_0','Material_1','Material_3') or i not in A: continue
            b=b[0]; L=b.inputs['Normal'].links
            if not L: continue
            nm=L[0].from_node
            if nm.type!='NORMAL_MAP' or not nm.inputs['Color'].links: continue
            tn=nm.inputs['Color'].links[0].from_node; ti=tn.image if tn.type=='TEX_IMAGE' else None
            if ti is None: continue
            t=nt.nodes.new('ShaderNodeTexImage'); D=nt.nodes.new('ShaderNodeDisplacement')
            if tn.inputs[0].links: nt.links.new(tn.inputs[0].links[0].from_socket,t.inputs[0])
            if m.name=='Cobble': t.image=bpy.data.images.load('/tmp/w/tx/cob_h.exr'); t.image.colorspace_settings.name='Non-Color'; D.inputs['Scale'].default_value=.03; D.inputs['Midlevel'].default_value=1
            else:
                atlas=char or m.name in('Material_4','Material_23','Material_20','Material_21') or o.name.split('_')[0] in('Lantern','BoomBox'); H=height(ti,40 if atlas else 6); per=np.sqrt(A[i]/max(U[i],1e-9))/ti.size[0]; lim=(.006 if atlas else .03)/per; H=np.tanh(H/lim)*lim; q=np.ones((*H.shape,4),'f'); q[...,:3]=H[...,None]; g=bpy.data.images.new('h_'+m.name,ti.size[0],ti.size[1],float_buffer=True); g.colorspace_settings.name='Non-Color'; g.pixels.foreach_set(q.ravel()); g.pack(); t.image=g; D.inputs['Scale'].default_value=per; D.inputs['Midlevel'].default_value=0
                print('HEIGHT',o.name,m.name,'mm 1..99%%: %.1f %.1f'%tuple(np.percentile(H,[1,99])*per*1000))
            out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]; nt.links.new(t.outputs[0],D.inputs['Height']); nt.links.new(D.outputs[0],out.inputs['Displacement']); m.displacement_method='BOTH'
            nt.links.remove(L[0])
        for p in me.polygons: p.use_smooth=True if char else p.use_smooth
        d=o.modifiers.new('s','SUBSURF'); d.subdivision_type='CATMULL_CLARK' if char else 'SIMPLE'; d.levels=0; d.render_levels=1; d.use_adaptive_subdivision=True; d.adaptive_space='PIXEL'; d.adaptive_pixel_size=1.0
