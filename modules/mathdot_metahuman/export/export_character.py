"""Public Unreal Editor Python export adapter. No Unreal source imports.

Run from UE Python console, after loading this file, export_character(config, folder).
Pass explicit asset paths and local sidecars rather than scanning a private project.
"""
import hashlib
import json
import pathlib
import shutil
import re

CLASSES = {"head": "SkeletalMesh", "body": "SkeletalMesh", "clothes": "SkeletalMesh",
           "hair_cards": "SkeletalMesh", "textures": "Texture2D", "hair_strands": "GroomAsset",
           "materials": "MaterialInterface", "dna": None}
CARD_ROLES = ("hair", "brows", "lashes", "beard", "fuzz")


def public_property(obj, name):
    try:
        return obj.get_editor_property(name)
    except Exception:
        return None


def asset_id(obj):
    return str(obj.get_path_name()) if obj is not None else None


def identifier(text):
    clean = re.sub(r"[^A-Za-z0-9._-]", "_", str(text))[:80].strip(".")
    return clean or "asset"


def file_info(dest, directory):
    return {"path": dest.relative_to(directory).as_posix(), "bytes": dest.stat().st_size,
            "sha256": hashlib.sha256(dest.read_bytes()).hexdigest()}


def export_character(config, directory, ue=None):
    """Export into a *new* empty directory; report unsupported or absent data."""
    if ue is None:
        import unreal as ue
    directory = pathlib.Path(directory)
    if directory.exists():
        raise FileExistsError(str(directory))
    if not isinstance(config, dict):
        raise TypeError("config must be a dictionary")
    directory.mkdir(parents=True)
    records = []
    covered = set()
    explicit_none = set(config.get("not_present", []))
    def add(role, source, status, **fields):
        records.append(dict(role=role, source=source, status=status, **fields))
    def manual(role, source, reason, steps):
        add(role, source, "manual", reason=reason, steps=steps)
    def export_task(obj, path, exporter, options=None):
        path.parent.mkdir(exist_ok=True)
        task = ue.AssetExportTask()
        for name, value in dict(object=obj, filename=str(path), automated=True,
                                prompt=False, replace_identical=False, exporter=exporter).items():
            task.set_editor_property(name, value)
        if options is not None:
            task.set_editor_property("options", options)
        ok = ue.Exporter.run_asset_export_task(task)
        if not ok or not path.is_file() or not path.stat().st_size:
            raise RuntimeError("Exporter did not produce a nonempty file; inspect UE Output Log")
        return file_info(path, directory)
    for role in ("head", "body", "clothes", "hair_cards", "textures", "materials", "hair_strands", "dna"):
        paths = config.get(role, [])
        if isinstance(paths, str):
            paths = [paths]
        for entry in paths:
            item = entry if isinstance(entry, dict) else {"source": entry}
            source = str(item["source"])
            purpose = item.get("purpose", role)
            covered.add(purpose)
            suffix = hashlib.sha256((role + source).encode()).hexdigest()[:12]
            destname = identifier(pathlib.PurePosixPath(source.replace("\\", "/")).name) + "-" + suffix
            try:
                if role in ("dna", "hair_strands") and item.get("sidecar"):
                    local = pathlib.Path(item["sidecar"])
                    extension = ".dna" if role == "dna" else ".abc"
                    if local.suffix.lower() != extension or not local.is_file():
                        raise ValueError("wrong or missing explicitly selected sidecar")
                    target = directory / role / (destname + extension)
                    target.parent.mkdir(exist_ok=True)
                    shutil.copyfile(local, target)
                    add(role, source, "copied", purpose=purpose, file=file_info(target,directory),
                        note="Explicit user-provided file copied; content not parsed here.")
                    continue
                if role == "dna":
                    manual(role, source,"No verified public DNA export function in this adapter",
                           "Use MetaHuman creator/DCC pipeline to export the actual DNA sidecar and assign it in config.")
                    continue
                obj = ue.load_asset(source)
                if obj is None:
                    raise ValueError("Asset not found")
                if role == "hair_strands":
                    manual(role, source,"Groom curve extraction/export not verified in public Python",
                           "Export original groom to Alembic via supported MetaHuman DCC groom exporter and specify sidecar.")
                    continue
                if role == "materials":
                    manual(role,source,"Material graph cannot be represented faithfully as a static export",
                           "Record material slot and parameter/texture semantics; bake unsupported procedural inputs.")
                    continue
                if role == "textures":
                    srgb = public_property(obj,"srgb")
                    compression = public_property(obj,"compression_settings")
                    target = directory / role / (destname+".png")
                    fi = export_task(obj,target,ue.TextureExporterPNG())
                    add(role,source,"exported",purpose=purpose,file=fi,srgb=srgb if type(srgb) is bool else None,
                        compression=str(compression),semantic=item.get("semantic"),
                        note="PNG precision/color conversion not verified; use lossless source sidecar for HDR/packed data.")
                    continue
                if not isinstance(obj,ue.SkeletalMesh):
                    raise TypeError("Expected a SkeletalMesh")
                opt = ue.FbxExportOption()
                for key, value in {"level_of_detail":True,"export_morph_targets":True,"export_source_mesh":False}.items():
                    opt.set_editor_property(key,value)
                lods = None
                try:
                    lods = int(ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem).get_lod_count(obj))
                except Exception:
                    pass
                slots = []
                for index, mat in enumerate(public_property(obj,"materials") or []):
                    slots.append({"index":index,"slot":str(public_property(mat,"material_slot_name")),
                                  "material":asset_id(public_property(mat,"material_interface"))})
                fi = export_task(obj,directory/role/(destname+".fbx"),ue.SkeletalMeshExporterFBX(),opt)
                add(role,source,"exported",purpose=purpose,file=fi,lod_count=lods,materials=slots,
                    flags={"level_of_detail":True,"export_morph_targets":True,"export_source_mesh":False},
                    verification="FBX output exists; LOD, morph, bind-weight round-trip still requires destination validation.")
                if lods is None:
                    manual(role,source,"LOD count unavailable","Check skeletal mesh LOD count in editor, compare imported LODs.")
                for slot in slots:
                    if slot["material"] and slot["material"] not in [str(x.get("source")) if isinstance(x,dict) else str(x) for x in config.get("materials",[])]:
                        manual("materials",slot["material"],"Material referenced but not explicitly assigned in config",
                               "Assign material and texture semantics to the material list.")
            except Exception as exc:
                manual(role,source,str(exc),"Inspect selected asset and UE Output Log; provide original file manually.")
        if not paths:
            if role in explicit_none:
                add(role,None,"not_present",reason="Explicitly declared absent")
            else:
                manual(role,None,"No asset selected","Inventory the character and record its assets or declare this role not present.")
    for role in CARD_ROLES:
        if role not in covered:
            add(role,None,"not_present" if role in explicit_none else "manual",
                reason="Explicit absence" if role in explicit_none else "Groom/card role not assigned")
    manifest = {"schema":"mathdot.character.export.v1","unit":"centimeter_source_fbx_convention",
                "character":str(config.get("character","character")),"complete":False,
                "records":records,"note":"Export is not an import validation. All payloads need consistency and license checks."}
    (directory/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True),encoding="utf8")
    return manifest

