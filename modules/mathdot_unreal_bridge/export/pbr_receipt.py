"""Bounded, local extraction of ordinary PBR maps from a self-contained GLB.
No renderer, image decoder, network, source paths, or automatic external files.
"""
import hashlib
import json
import struct
from pathlib import Path

MAX_JSON = 32 * 1024 * 1024
MAX_IMAGE = 64 * 1024 * 1024
MAX_TOTAL = 1024 * 1024 * 1024
MAX_IMAGE_COUNT = 10000
ROLE = {
 "base_color": ("baseColorTexture", "srgb_rgb_linear_alpha"),
 "roughness": ("metallicRoughnessTexture", "linear_G"),
 "metallic": ("metallicRoughnessTexture", "linear_B"),
 "normal": ("normalTexture", "linear_rgb_tangent_positive_y"),
 "occlusion": ("occlusionTexture", "linear_R"),
 "emission": ("emissiveTexture", "srgb_rgb"),
}

def _bounded_int(v, label, maximum):
    if type(v) is not int or not 0 <= v <= maximum:
        raise ValueError("invalid "+label)
    return v

def _index(seq, index, label):
    return seq[_bounded_int(index,label,len(seq)-1)]

def _constant(s):
    raise ValueError("nonfinite glTF JSON number: "+s)

def glb_payload(f):
    f.seek(0,2); length=f.tell(); f.seek(0)
    if length<20 or struct.unpack("<4sII",f.read(12))!=(b"glTF",2,length):
        raise ValueError("invalid glTF header")
    n,typ=struct.unpack("<II",f.read(8))
    if typ!=0x4e4f534a or n%4 or n>MAX_JSON or n>length-20:
        raise ValueError("invalid JSON chunk")
    d=json.loads(f.read(n).decode("utf8"),parse_constant=_constant)
    if d.get("asset",{}).get("version")!="2.0":
        raise ValueError("not glTF 2")
    binary=None
    while f.tell()<length:
        header=f.read(8)
        if len(header)!=8:
            raise ValueError("truncated GLB chunk")
        n,typ=struct.unpack("<II",header)
        if n%4 or n>length-f.tell():
            raise ValueError("invalid chunk length")
        if typ==0x004e4942:
            if binary is not None:
                raise ValueError("duplicate BIN")
            binary=(f.tell(),n)
        f.seek(n,1)
    return d,binary

def _png_size(blob):
    if len(blob)<33 or blob[:8]!=b"\x89PNG\r\n\x1a\n" or blob[8:16]!=b"\0\0\0\rIHDR":
        raise ValueError("invalid PNG signature/IHDR")
    w,h=struct.unpack(">II",blob[16:24])
    if not 1<=w<=32768 or not 1<=h<=32768:
        raise ValueError("PNG dimensions out of range")
    return [w,h]

def extract_pbr(glb_path, texture_dir):
    """Return per-material PBR roles and named losses; bytes copied unchanged.
    Caller must already have licensed/authorized source export, and supply a
    dedicated output directory for hash-named images only.
    """
    texture_dir=Path(texture_dir)
    texture_dir.mkdir(parents=True,exist_ok=True)
    with open(glb_path,"rb") as f:
        d,binary=glb_payload(f)
        images=d.get("images",[])
        if len(images)>MAX_IMAGE_COUNT:
            raise ValueError("image count exceeds bound")
        image_receipts={}; total=0; losses=[]
        for i,img in enumerate(images):
            try:
                if "uri" in img:
                    raise ValueError("URI images not extracted; embedded BIN bufferViews only")
                if binary is None:
                    raise ValueError("missing BIN")
                views=d.get("bufferViews",[])
                view=_index(views,img.get("bufferView"),"image bufferView")
                if view.get("byteStride") is not None:
                    raise ValueError("image bufferView with stride")
                if view.get("buffer")!=0 or len(d.get("buffers",[]))!=1:
                    raise ValueError("image requires single internal GLB buffer")
                buf=d["buffers"][0]
                if "uri" in buf:
                    raise ValueError("external or URI buffer unsupported")
                declared=_bounded_int(buf.get("byteLength"),"buffer length",binary[1])
                if binary[1]-declared>3:
                    raise ValueError("excess BIN padding")
                off=_bounded_int(view.get("byteOffset",0),"image offset",declared)
                size=_bounded_int(view.get("byteLength"),"image length",MAX_IMAGE)
                if not size or size>declared-off or total+size>MAX_TOTAL:
                    raise ValueError("image outside bounded BIN payload")
                mime=img.get("mimeType")
                if mime not in ("image/png","image/jpeg"):
                    raise ValueError("unsupported image MIME")
                f.seek(binary[0]+off); blob=f.read(size)
                total+=size
                if len(blob)!=size:
                    raise ValueError("truncated image")
                if mime=="image/png":
                    dims=_png_size(blob); ext=".png"
                else:
                    if not blob.startswith(b"\xff\xd8") or not blob.endswith(b"\xff\xd9"):
                        raise ValueError("invalid JPEG signature")
                    dims=None; ext=".jpg"
                sha=hashlib.sha256(blob).hexdigest()
                path=texture_dir/(sha+ext)
                if path.exists():
                    if path.is_symlink() or not path.is_file() or path.stat().st_size!=size or path.read_bytes()!=blob:
                        raise ValueError("hash path collision or unexpected existing file")
                else:
                    # Dedicated output under a newly created export tree.
                    with path.open("xb") as out:
                        out.write(blob)
                image_receipts[i]={"file":path.name,"sha256":sha,"bytes":size,"mime":mime,"dimensions":dims}
            except (ValueError,IndexError,KeyError,TypeError,OSError) as e:
                losses.append({"image":i,"reason":str(e)})
        materials=[]
        for i,mat in enumerate(d.get("materials",[])):
            pbr=mat.get("pbrMetallicRoughness",{})
            rec={"material_index":i,"name":str(mat.get("name","")),
                 "base_color_factor":pbr.get("baseColorFactor",[1,1,1,1]),
                 "roughness_factor":pbr.get("roughnessFactor",1),
                 "metallic_factor":pbr.get("metallicFactor",1),
                 "emissive_factor":mat.get("emissiveFactor",[0,0,0]),
                 "alpha_mode":mat.get("alphaMode","OPAQUE"),"alpha_cutoff":mat.get("alphaCutoff",.5),
                 "double_sided":mat.get("doubleSided",False),"roles":{},
                 "height":{"status":"not_in_standard_gltf","reason":"requires separately authored/approved height map"},
                 "extensions":sorted(mat.get("extensions",{}))}
            if rec["extensions"]:
                losses.append({"material":i,"reason":"material extensions not mapped by ordinary PBR receipt: "+", ".join(rec["extensions"])})
            for role,(key,encoding) in ROLE.items():
                source=pbr if role in ("base_color","roughness","metallic") else mat
                info=source.get(key)
                if info is None:
                    rec["roles"][role]={"status":"no_texture","encoding":encoding}
                    continue
                try:
                    t=_index(d.get("textures",[]),info.get("index"),"texture index")
                    src=t.get("source")
                    if type(src) is not int or src not in image_receipts:
                        raise ValueError("no extracted source image")
                    sampler=t.get("sampler")
                    state={} if sampler is None else _index(d.get("samplers",[]),sampler,"sampler index")
                    ext=info.get("extensions",{})
                    uvtransform=ext.get("KHR_texture_transform")
                    coord=info.get("texCoord",0)
                    binding={"status":"texture","encoding":encoding,"image":image_receipts[src],
                             "texcoord":coord,"sampler":state,"uv_transform":uvtransform,
                             "unknown_texture_extensions":sorted(set(ext)-{"KHR_texture_transform"}),
                             "unknown_texture_source_extensions":sorted(t.get("extensions",{}))}
                    if role=="normal": binding["scale"]=info.get("scale",1)
                    if role=="occlusion": binding["strength"]=info.get("strength",1)
                    rec["roles"][role]=binding
                    if binding["unknown_texture_extensions"] or binding["unknown_texture_source_extensions"]:
                        losses.append({"material":i,"role":role,"reason":"unknown texture extension(s)"})
                except (ValueError,IndexError,KeyError,TypeError) as e:
                    rec["roles"][role]={"status":"unavailable","encoding":encoding}
                    losses.append({"material":i,"role":role,"reason":str(e)})
            materials.append(rec)
        return {"materials":materials,"unique_images":len({x["sha256"] for x in image_receipts.values()}),
                "image_bytes_examined":total,"extensions_used":d.get("extensionsUsed",[]),
                "extensions_required":d.get("extensionsRequired",[]),"losses":losses,
                "limit":"ordinary mesh-level GLB maps only; no proof of source material graph equivalence"}
