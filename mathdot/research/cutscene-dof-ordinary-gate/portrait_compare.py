"""Adapter for Rig's actual Blender portrait pack, no source asset reconstruction."""
import pathlib,json,argparse,hashlib,time
import numpy as np
from native_dof_model import evaluate,output_jpeg
def load(directory,which):
    d=pathlib.Path(directory);m=json.loads((d/"pack_metadata.json").read_text())
    if m["depth_convention_raw"] not in ("axis","ray") or "positive optical-axis" not in m["packed_depth"]:
        raise ValueError("Unvalidated axial depth")
    if m["source_alpha_inferred"]!="premultiplied":raise ValueError("Unexpected subject alpha mode for this receipt")
    path=d/"inputs.npz";a=dict(np.load(path,allow_pickle=False))
    data={"pinhole":a["pinhole"],"depth":a["depth"],"reference":a["reference_"+which],"subject_alpha":a["subject"][...,3],"subject_premult":a["subject"][...,:3],"background":a["background"],"background_depth":a["background_depth"]}
    # Optional true independent background/subject aperture render pack (separate geometry).
    opt=d/("layers_"+which+".npz")
    if opt.exists():
        extra=dict(np.load(opt,allow_pickle=False))
        for k in ["background_dof","subject_dof_premult","subject_dof_alpha"]:
            if k in extra:data[k]=extra[k]
    if which=="strong":
        actual_bg=d.parent/"bg_control"/"background_aperture_strong.npy"
        if actual_bg.exists():data["background_dof"]=np.load(actual_bg,allow_pickle=False)
    meta={"name":"authored-neutral-portrait-"+which,"focus_m":m["focus_axis_distance_m"],"focal_mm":m["lens_mm"],"fstop":m["apertures_fstop"][0 if which=="moderate" else 1],"vertical_fov_deg":m["vertical_fov_deg"],"depth_convention":"camera_axis_positive","color_convention":"scene_linear_rgb","near":.05,"far":100.,
          "face_rect":[278,142,366,266],"hair_rect":[233,73,407,185],"pack_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"actual_source_meta":m}
    return data,meta
def run(directory,which,images=False):
    data,meta=load(directory,which)
    row,out=evaluate(data,meta,False)
    row["source"]=meta
    print(json.dumps(row),flush=True)
    if images:
        # strongest ordinary per actual whole-frame RMS + focus-safe strongest;
        # additionally selected native high physical/hex/circle and complete actual reference.
        ordinary=[k for k in out if k.startswith(("physical","practical"))]
        best=min(ordinary,key=lambda k:row["metrics"][k]["all"]["tone_rms"])
        hold=min((k for k in ordinary if k.startswith("practical")),key=lambda k:row["metrics"][k]["all"]["tone_rms"])
        keys=["pinhole",best,hold,"physical matched high hex","physical matched high circle","known bg high circle + preserved subject","known bg high hex + preserved subject","actual aperture bg + preserved subject","actual aperture independent layers"]
        print(json.dumps({"best_ordinary":best,"best_practical":hold}),flush=True)
        for k in dict.fromkeys(keys):
            if k in out:output_jpeg(out[k],which+"-"+k.replace(" ","-").replace("+","plus")+".jpg");time.sleep(.3)
        output_jpeg(data["reference"],which+"-reference.jpg")
    return row
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("directory");p.add_argument("--which",choices=("moderate","strong"),required=True);p.add_argument("--images",action="store_true");a=p.parse_args();run(a.directory,a.which,a.images)
