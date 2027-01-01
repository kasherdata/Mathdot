"""Original Unreal Editor API adapter. Importing this file does not touch a level.
Run export_level with a NEW output directory on a local licensed source project.
No source project mutation, cooked data extraction, or automatic asset approval.
"""
import hashlib
import json
import math
import struct
from pathlib import Path

SCHEMA = "mathdot-level-bridge/1"
MAX_INSTANCES = 2_000_000
MAX_DEPS = 20_000

def identity(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def path_of(obj):
    if obj is None:
        return None
    return str(obj.get_path_name())

def package_of(path):
    return path.split(".", 1)[0]

def class_of(obj):
    return str(obj.get_class().get_name())

def finite_vec(obj, names):
    v = [float(getattr(obj, name)) for name in names]
    if not all(math.isfinite(x) for x in v):
        raise ValueError("nonfinite transform or property")
    return v

def transform(t):
    if t is None:
        raise ValueError("missing transform")
    q = finite_vec(t.rotation, "xyzw")
    mag = math.sqrt(sum(x*x for x in q))
    if abs(mag-1) > 1e-4:
        raise ValueError("rotation is not a unit quaternion")
    q = [x/mag for x in q]
    # Stable sign for the two equivalent quaternion representatives.
    if next((x for x in (q[3], *q[:3]) if x != 0), 1) < 0:
        q = [-x for x in q]
    return {"translation_cm": finite_vec(t.translation, "xyz"),
            "quaternion_xyzw": q, "scale": finite_vec(t.scale3d, "xyz")}

def enum_or_value(v):
    if v is None or isinstance(v, (str, int, bool)):
        return v
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError("nonfinite property")
        return v
    if all(hasattr(v, n) for n in "rgba"):
        return finite_vec(v, "rgba")
    if all(hasattr(v, n) for n in "xyz"):
        return finite_vec(v, "xyz")
    if hasattr(v, "get_path_name"):
        return path_of(v)
    # Enumerations (e.g. LightUnits). Never eval or pickle arbitrary objects.
    return str(v)

def read_field(obj, name, missing, key):
    try:
        return enum_or_value(obj.get_editor_property(name))
    except Exception as e:
        missing.append({"object": key, "field": name, "reason": type(e).__name__})
        return None

def field_map(obj, keys, missing, key):
    return {n: read_field(obj, n, missing, key) for n in keys}

def is_type(u, obj, name):
    cls = getattr(u, name, None)
    return isinstance(obj, cls) if isinstance(cls, type) else False

def provenance(pkg, approvals):
    record = approvals.get(pkg, {})
    engine = pkg.startswith(("/Engine/", "/Script/"))
    epic = engine or record.get("origin") == "epic"
    allowed = (not engine and record.get("transfer_allowed") is True and
               isinstance(record.get("origin"), str) and bool(record["origin"].strip()) and
               isinstance(record.get("license"), str) and bool(record["license"].strip()) and
               record.get("license") != "unknown" and
               record.get("origin") not in ("unknown", "epic", "engine"))
    return {"package": pkg, "origin": record.get("origin","engine_or_epic" if epic else "unknown"),
            "license": record.get("license","unknown"), "epic_or_engine": epic,
            "approved_by_owner": bool(allowed), "evidence": record.get("evidence","")}

def dependency_closure(registry, opts, root):
    todo = [root]; done = set()
    while todo:
        p = todo.pop()
        if p in done:
            continue
        done.add(p)
        if len(done) > MAX_DEPS:
            raise ValueError("dependency closure exceeded limit")
        # Script packages are engine class metadata, not exportable content.
        if p.startswith("/Script/"):
            continue
        deps = registry.get_dependencies(p, opts)
        if deps is None:
            raise ValueError("registry returned unknown dependencies: " + p)
        todo.extend(sorted(str(d) for d in deps))
    return sorted(done)

def make_manifest(u, approvals=None):
    approvals = approvals or {}
    missing = []
    assets = {}
    objects = {}
    native_assets = {}
    def register(obj, kind):
        path = path_of(obj)
        if path is None:
            return None
        key = identity(path)
        if key not in assets:
            assets[key] = {"id":key, "object_path":path, "kind":kind,
                           "provenance":provenance(package_of(path), approvals),
                           "binary_status":"metadata_only", "lods":[]}
            native_assets[key] = obj
        return key
    actor_sub = u.get_editor_subsystem(u.EditorActorSubsystem)
    mesh_sub = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    actors = sorted(actor_sub.get_all_level_actors(), key=path_of)
    rows = []
    for a in actors:
        ap = path_of(a)
        row = {"id":identity(ap), "path":ap, "type":class_of(a),
               "label":str(a.get_actor_label()), "world":None, "components":[]}
        try:
            row["world"] = transform(a.get_actor_transform())
        except Exception as e:
            missing.append({"object":ap,"field":"actor transform","reason":str(e)})
        for c in sorted(a.get_components_by_class(u.ActorComponent), key=path_of):
            cp = path_of(c)
            cr = {"id":identity(cp),"path":cp,"type":class_of(c),"kind":"unsupported"}
            if is_type(u,c,"SceneComponent"):
                try:
                    cr["world"] = transform(c.get_world_transform())
                except Exception as e:
                    cr["world"] = None
                    missing.append({"object":cp,"field":"component transform","reason":str(e)})
            if is_type(u,c,"StaticMeshComponent") or is_type(u,c,"SkeletalMeshComponent"):
                static = is_type(u,c,"StaticMeshComponent")
                instanced = is_type(u,c,"InstancedStaticMeshComponent")
                cr["kind"] = "instances" if instanced else ("mesh" if static else "skeletal")
                prop = "static_mesh" if static else "skeletal_mesh_asset"
                try:
                    mesh = c.get_editor_property(prop)
                    aid = register(mesh,"static_mesh" if static else "skeletal_mesh")
                    cr["asset"] = aid
                    if aid is None:
                        missing.append({"object":cp,"field":prop,"reason":"no mesh"})
                    elif static and "lod_count" not in assets[aid]:
                        count = int(mesh_sub.get_lod_count(mesh))
                        if count <= 0:
                            raise ValueError("LOD count unavailable")
                        assets[aid]["lod_count"] = count
                        try:
                            assets[aid]["screen_sizes"] = [float(x) for x in mesh_sub.get_lod_screen_sizes(mesh)]
                        except Exception:
                            missing.append({"object":path_of(mesh),"field":"screen sizes","reason":"unavailable"})
                except Exception as e:
                    missing.append({"object":cp,"field":prop,"reason":str(e)})
                    cr.setdefault("asset",None)
                cr["materials"] = []
                try:
                    for i in range(c.get_num_materials()):
                        cr["materials"].append(register(c.get_material(i),"material"))
                except Exception as e:
                    missing.append({"object":cp,"field":"materials","reason":str(e)})
                cr["collision"] = field_map(c,["collision_profile_name","generate_overlap_events"],missing,cp)
                # Collision mesh/profile mapping is not encoded by ordinary glTF.
                missing.append({"object":cp,"field":"collision geometry","reason":"metadata only; shape reconstruction pending"})
                if not static:
                    cr["animation"] = field_map(c,["animation_mode","anim_class"],missing,cp)
                    try:
                        data = c.get_editor_property("animation_data")
                        cr["animation"]["single_asset"] = register(data.get_editor_property("anim_to_play"),"animation")
                    except Exception as e:
                        missing.append({"object":cp,"field":"single animation","reason":str(e)})
                    missing.append({"object":cp,"field":"animation blueprint/sequencer","reason":"not transferable in stage 1"})
                if instanced:
                    cr["instances"] = []
                    try:
                        n = int(c.get_instance_count())
                        if not 0 <= n <= MAX_INSTANCES:
                            raise ValueError("instance count out of bound")
                        cr["instance_count"] = n
                        for k in range(n):
                            try:
                                tr = transform(c.get_instance_transform(k,world_space=True))
                                cr["instances"].append({"index":k,"world":tr})
                            except Exception as e:
                                missing.append({"object":cp,"field":"instance:"+str(k),"reason":str(e)})
                    except Exception as e:
                        missing.append({"object":cp,"field":"instances","reason":str(e)})
                    missing.append({"object":cp,"field":"per-instance material data and foliage behavior","reason":"not exported"})
            elif is_type(u,c,"LightComponent"):
                cr["kind"]="light"
                cr["fields"]=field_map(c,["intensity","light_color","cast_shadows","use_temperature","temperature"],missing,cp)
                if is_type(u,c,"LocalLightComponent"):
                    cr["fields"].update(field_map(c,["intensity_units","attenuation_radius"],missing,cp))
                if is_type(u,c,"SpotLightComponent"):
                    cr["fields"].update(field_map(c,["inner_cone_angle","outer_cone_angle"],missing,cp))
            elif is_type(u,c,"CameraComponent"):
                cr["kind"]="camera"
                cr["fields"]=field_map(c,["field_of_view","aspect_ratio","projection_mode","ortho_width"],missing,cp)
                missing.append({"object":cp,"field":"post-process and filmback","reason":"base camera only"})
            elif is_type(u,c,"ExponentialHeightFogComponent"):
                cr["kind"]="fog"
                cr["fields"]=field_map(c,["fog_density","fog_height_falloff","fog_inscattering_color","start_distance","volumetric_fog"],missing,cp)
            elif class_of(c)=="SceneComponent":
                cr["kind"]="transform"
            else:
                missing.append({"object":cp,"field":"component","reason":"unsupported "+class_of(c)})
            if cr["id"] in objects:
                raise ValueError("duplicate component path "+cp)
            objects[cr["id"]] = cr
            row["components"].append(cr)
        if not row["components"]:
            missing.append({"object":ap,"field":"actor","reason":"no components returned; no transferable representation"})
        rows.append(row)
    if len({x["id"] for x in rows}) != len(rows):
        raise ValueError("duplicate actor path")
    # Report dependencies even in metadata-only mode. Missing registry data
    # is named and never taken as proof of an empty dependency set.
    try:
        registry=u.AssetRegistryHelpers.get_asset_registry()
        opts=u.AssetRegistryDependencyOptions(include_hard_package_references=True,include_soft_package_references=True,
                                               include_game_package_references=True,include_editor_only_package_references=True)
        for a in assets.values():
            try:
                if registry.is_loading_assets():
                    raise ValueError("asset registry not ready")
                a["dependencies"]=[provenance(d,approvals) for d in dependency_closure(registry,opts,a["provenance"]["package"])]
            except Exception as e:
                a["dependencies"]=None
                missing.append({"object":a["object_path"],"field":"dependency inventory","reason":str(e)})
    except Exception as e:
        for a in assets.values():
            a["dependencies"]=None
            missing.append({"object":a["object_path"],"field":"dependency inventory","reason":str(e)})
    manifest = {"schema":SCHEMA,"space":{"transform":"Unreal world TRS", "unit":"centimeter",
                "axis":"left-handed +X forward +Y right +Z up","quaternion":"xyzw",
                "asset_payload_space":"glTF meter right-handed; DO NOT convert twice"},
                "scope":"loaded editor actors only; unloaded world partition excluded",
                "actors":rows,"assets":sorted(assets.values(),key=lambda x:x["id"]),
                "omissions":missing}
    return manifest, native_assets

def verify_glb(p):
    with p.open("rb") as f:
        h=f.read(12)
        if len(h)!=12 or struct.unpack("<4sII",h)!=(b"glTF",2,p.stat().st_size):
            raise ValueError("invalid GLB header or length")
        chunk=f.read(8)
        if len(chunk)!=8:
            raise ValueError("missing GLB JSON chunk")
        n, typ=struct.unpack("<II",chunk)
        if typ!=0x4e4f534a or n>128*1024*1024 or n%4 or n>p.stat().st_size-20:
            raise ValueError("invalid GLB JSON chunk")
        payload=json.loads(f.read(n).decode("utf-8"))
        if payload.get("asset",{}).get("version")!="2.0":
            raise ValueError("unexpected glTF version")
        for item in payload.get("buffers",[])+payload.get("images",[]):
            if "uri" in item and not str(item["uri"]).startswith("data:"):
                raise ValueError("non-self-contained GLB")
        pos=f.tell()
        while pos<p.stat().st_size:
            chunk=f.read(8)
            if len(chunk)!=8:
                raise ValueError("truncated extra GLB chunk")
            n,_=struct.unpack("<II",chunk)
            if n%4 or n>p.stat().st_size-f.tell():
                raise ValueError("invalid extra GLB chunk")
            f.seek(n,1)
            pos=f.tell()
    digest=hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            digest.update(block)
    return {"bytes":p.stat().st_size,"sha256":digest.hexdigest()}

def approved_exports(u, manifest, native, output, approvals, bake_materials=False):
    registry=u.AssetRegistryHelpers.get_asset_registry()
    opts=u.AssetRegistryDependencyOptions(include_hard_package_references=True,include_soft_package_references=True,
                                          include_game_package_references=True,include_editor_only_package_references=True)
    for a in manifest["assets"]:
        if a["kind"] not in ("static_mesh","skeletal_mesh","animation"):
            continue
        try:
            if registry.is_loading_assets():
                raise ValueError("asset registry not ready")
            deps=dependency_closure(registry,opts,a["provenance"]["package"])
            a["dependencies"]=[provenance(d,approvals) for d in deps]
            deny=[d["package"] for d in a["dependencies"] if not d["package"].startswith("/Script/") and not d["approved_by_owner"]]
            if deny:
                raise ValueError("unapproved content: "+", ".join(deny))
            count=a.get("lod_count",1)
            if a["kind"]=="static_mesh" and "lod_count" not in a:
                raise ValueError("static LOD count unknown")
            for lod in range(count):
                relocation=Path("assets")/(a["id"]+"-lod"+str(lod)+".glb")
                dest=output/relocation
                options=u.GLTFExportOptions()
                options.set_editor_property("default_level_of_detail",lod)
                options.set_editor_property("export_uniform_scale",0.01)
                options.set_editor_property("bake_material_inputs",u.GLTFMaterialBakeMode.USE_MESH_DATA if bake_materials else u.GLTFMaterialBakeMode.DISABLED)
                if bake_materials:
                    options.set_editor_property("use_importer_material_mapping",False)
                    options.set_editor_property("adjust_normalmaps",True)
                try:
                    msgs=u.GLTFExporter.export_to_gltf(native[a["id"]],str(dest),options,set())
                    if msgs is None or msgs is False:
                        raise ValueError("GLTF exporter failed")
                    errors=[str(x) for x in msgs.errors]
                    warnings=[str(x) for x in msgs.warnings]
                    if errors:
                        raise ValueError("; ".join(errors))
                    receipt=verify_glb(dest)
                    row={"requested_lod":lod,"path":str(relocation.as_posix()),
                         **receipt,"warnings":warnings,"verified_lod_geometry":False,
                         "material_bake_requested":bool(bake_materials)}
                    a["lods"].append(row)
                    if bake_materials:
                        try:
                            from pbr_receipt import extract_pbr
                            row["pbr_receipt"]=extract_pbr(dest,output/"textures")
                            for loss in row["pbr_receipt"]["losses"]:
                                manifest["omissions"].append({"object":a["object_path"],"field":"PBR:"+str(lod),"reason":loss})
                            if not row["pbr_receipt"]["materials"] and a["kind"] in ("static_mesh","skeletal_mesh"):
                                manifest["omissions"].append({"object":a["object_path"],"field":"PBR:"+str(lod),"reason":"no material records in GLB"})
                        except Exception as ex:
                            manifest["omissions"].append({"object":a["object_path"],"field":"PBR:"+str(lod),"reason":str(ex)})
                except Exception as e:
                    if dest.is_file():
                        dest.unlink()  # partial file in newly-created local output only
                    manifest["omissions"].append({"object":a["object_path"],"field":"LOD:"+str(lod),"reason":str(e)})
            a["binary_status"]="exported_unverified_lod" if len(a["lods"])==count else "partial_or_failed"
        except Exception as e:
            a["binary_status"]="refused"
            manifest["omissions"].append({"object":a["object_path"],"field":"binary","reason":str(e)})

def export_level(output_directory, approvals=None, export_binaries=False, api=None, bake_materials=False):
    """No network, no upload, no mutation. Explicit new local directory required."""
    if api is None:
        import unreal as api
    approvals=approvals or {}
    if bake_materials and not export_binaries:
        raise ValueError("material baking requires explicitly requested binary export")
    out=Path(output_directory).expanduser().resolve()
    out.mkdir(parents=True,exist_ok=False)
    (out/"assets").mkdir()
    manifest,native=make_manifest(api,approvals)
    if export_binaries:
        approved_exports(api,manifest,native,out,approvals,bake_materials)
    # Every missing payload is explicitly named, including material/texture stage 2.
    for a in manifest["assets"]:
        if not a["lods"]:
            manifest["omissions"].append({"object":a["object_path"],"field":"payload","reason":a["binary_status"]})
    if bake_materials:
        manifest["material_bake_requested"]=True
        manifest["omissions"].append({"object":"material graph","field":"scope","reason":"mesh asset GLB bake only; component overrides, dynamic/time/world-specific graph inputs, height and graph equivalence unverified"})
    manifest["counts"]={"actors":len(manifest["actors"]),"components":sum(len(a["components"]) for a in manifest["actors"]),
                        "instances":sum(len(c.get("instances",[])) for a in manifest["actors"] for c in a["components"]),
                        "assets":len(manifest["assets"]),"omissions":len(manifest["omissions"])}
    tmp=out/"manifest.tmp"
    tmp.write_text(json.dumps(manifest,indent=2,sort_keys=True,allow_nan=False),encoding="utf-8")
    tmp.replace(out/"manifest.json")
    return manifest
