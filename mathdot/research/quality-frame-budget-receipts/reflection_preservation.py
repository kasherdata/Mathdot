"""Compare existing retained PC JPEGs to the same backend's full-ray JPEG, not physical truth.
Input folder: d3d12_native.jpg/full.jpg/quarter.jpg, vulkan_* likewise.
No rendering, image modification, or upload. These are downsampled compressed display captures."""
import argparse,json,pathlib,hashlib
import numpy as np
from PIL import Image
def data(path):
    raw=path.read_bytes()
    sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    return np.asarray(Image.open(path).convert("RGB"),dtype=np.float32),sha
def metrics(a,b,box):
    h,w=a.shape[:2];x0,y0,x1,y1=box
    d=a[int(y0*h):int(y1*h),int(x0*w):int(x1*w)]-b[int(y0*h):int(y1*h),int(x0*w):int(x1*w)]
    m=np.max(np.abs(d),axis=2)
    return {"MAE_code":float(np.mean(np.abs(d),dtype=np.float64)),"RMSE_code":float(np.sqrt(np.mean(d*d,dtype=np.float64))),"P95_max_channel_code":float(np.quantile(m,.95)),"pixels_over_10_pct":float(100*np.mean(m>10))}
def main():
    p=argparse.ArgumentParser();p.add_argument("folder");args=p.parse_args();root=pathlib.Path(args.folder)
    out={}
    boxes={"whole":[0,0,1,1],"floor":[0,.63,1,1],"sphere_band":[.40,.46,.72,.65]}
    for driver in ["d3d12","vulkan"]:
        full,sha=data(root/(driver+"_full.jpg"));out[driver]={"full_sha":sha,"size":[full.shape[1],full.shape[0]],"targets":{}}
        for mode in ["native","quarter"]:
            pic,psha=data(root/(driver+"_"+mode+".jpg"))
            if pic.shape!=full.shape:raise ValueError("different image dimensions")
            out[driver]["targets"][mode]={"sha":psha,"regions":{name:metrics(pic,full,box) for name,box in boxes.items()}}
    print(json.dumps(out,indent=2))
if __name__=="__main__":main()
