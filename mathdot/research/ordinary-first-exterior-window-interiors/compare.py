"""Compare fixed author room-box projection against actual independent rectangle renderer.
No native rendering. Actual source textures/flat photos and scene lighting supplied by Rig.
This script uses Rig scene only for original geometry/exterior supersample reference.
Run with scene.py and out folder as arguments. No writes unless --images.
"""
from room_box import *
import sys, pathlib, hashlib, json, io, base64
from PIL import Image
def srgb(a):
    a=np.clip(a,0,1);return np.where(a<=.0031308,12.92*a,1.055*a**(1/2.4)-.055)
def compare(a,b,m=None):
    if m is not None:a=a[m];b=b[m]
    d=srgb(a)-srgb(b);linear=a-b
    return dict(n=int(a.shape[0] if m is not None else np.prod(a.shape[:-1])),
      linear_rms=float(np.sqrt(np.mean(linear**2))),display_rms_codes=float(np.sqrt(np.mean(d*d))*255),
      display_max_codes=float(np.max(np.abs(d))*255),fraction_any_gt8=float(np.mean(np.max(np.abs(d),axis=-1)*255>8)))
def frame_candidate(G,ids,x,z,D,tex,flat):
    mask=ids>=0;points=np.stack([x,np.zeros_like(x),z],-1)
    cand=G.copy()
    out,good,_,_=sample_rooms(tex,ids[mask],points[mask],D[mask])
    assert good.all()
    cand[mask]=out;hyb=cand.copy();hyb[ids==2]=flat[ids==2]
    return cand,hyb
def run(scene_path,out_path,with_images=False):
    # Load original independently authored scene functions without any generated file writes.
    src=scene_path.read_text();src=src.split("np.savez_compressed(OUT/'textures.npz'")[0]
    src=src.replace("OUT=Path(sys.argv[1]); OUT.mkdir(parents=True,exist_ok=True)","OUT=None")
    mod={};exec(compile(src,str(scene_path),'exec'),mod)
    data=np.load(out_path/'textures.npz');tex=data['faces'];photos=data['photos']
    assert np.max(abs(tex-mod['faces']))==0
    assert np.max(abs(photos-mod['photos']))==0
    summary={'numeric':numeric_checks(),'views':[]}
    for k,pos in enumerate(mod['positions']):
        a=np.load(out_path/f'camera{k}.npz');G=a['exterior'];ids=a['ids'];candidate,hybrid=frame_candidate(G,ids,a['x'],a['z'],a['direction'],tex,a['flat'])
        row={'view':k,'camera':pos,'input_sha256':hashlib.sha256((out_path/f'camera{k}.npz').read_bytes()).hexdigest(),'center_samples':{}}
        for name,image in [('blank',a['blank']),('ordinary_photo',a['flat']),('box_all',candidate),('box_eligible_flat_refusal',hybrid)]:
            row['center_samples'][name]={str(r):compare(image,a['ref'],ids==r) for r in range(3)}
            row['center_samples'][name]['all_aperture']=compare(image,a['ref'],ids>=0)
        # Same four supersamples as independent actual source and same scene exterior.
        totals=np.zeros((5,mod['H'],mod['W'],3),float);coverage=np.zeros((mod['H'],mod['W'],3),int)
        for dx,dy in [(.25,.25),(.75,.25),(.25,.75),(.75,.75)]:
            ref,flat,blank,G,ids,x,z,P,D=mod['render'](pos,dx,dy)
            cand,hyb=frame_candidate(G,ids,x,z,D,tex,flat)
            totals+=.25*np.asarray([ref,flat,blank,cand,hyb])
            for r in range(3):coverage[...,r]+=(ids==r)
        ref,flat,blank,cand,hyb=totals
        row['display_supersampled']={}
        for name,img in [('blank',blank),('ordinary_photo',flat),('box_all',cand),('box_eligible_flat_refusal',hyb)]:
            row['display_supersampled'][name]={str(r):compare(img,ref,coverage[...,r]==4) for r in range(3)}
            row['display_supersampled'][name]['full_frame']=compare(img,ref)
            row['display_supersampled'][name]['all_aperture']=compare(img,ref,np.sum(coverage,axis=-1)==4)
        # Match original display file exact bytes from same model.
        row['source_render_png_code_max']={}
        for name,img in [('ref',ref),('flat',flat),('blank',blank)]:
            orig=np.asarray(Image.open(out_path/f'{name}{k}.png').convert('RGB'),int)
            curr=np.rint(srgb(img)*255).astype(int)
            row['source_render_png_code_max'][name]=int(np.max(abs(curr-orig)))
        summary['views'].append(row)
        if with_images:
            # Unzoomed image stack (not enlarged cropped acceptance). JPEG only for human comparison.
            for name,img in [('box',cand),('hybrid',hyb)]:
                b=io.BytesIO();Image.fromarray(np.rint(srgb(img)*255).astype(np.uint8)).save(b,format='JPEG',quality=93)
                print('IMG',name+k.__str__(),base64.b64encode(b.getvalue()).decode())
    print('RESULT',json.dumps(summary))
if __name__=="__main__":run(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]),'--images' in sys.argv)
