"""Mock documented API shape only. No Unreal process or private assets."""
import hashlib
import json
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"export"))
from export_level import export_level, transform, provenance, dependency_closure, verify_glb

def vec(x=0,y=0,z=0): return NS(x=x,y=y,z=z)
def tr(x=0,y=0,z=0,q=(0,0,0,1),s=(1,1,1)):
    return NS(translation=vec(x,y,z),rotation=NS(**dict(zip("xyzw",q))),scale3d=vec(*s))
class Obj:
    def __init__(self,p,**fields): self.path=p; self.fields=fields
    def get_path_name(self): return self.path
    def get_class(self): return NS(get_name=lambda:type(self).__name__)
    def get_editor_property(self,n): return self.fields[n]
class ActorComponent(Obj): pass
class SceneComponent(ActorComponent):
    def get_world_transform(self): return self.fields["world"]
class StaticMeshComponent(SceneComponent):
    def get_num_materials(self): return 1
    def get_material(self,i): return self.fields["material"]
class InstancedStaticMeshComponent(StaticMeshComponent):
    def get_instance_count(self): return len(self.fields["instances"])
    def get_instance_transform(self,i,world_space=False):
        assert world_space
        return self.fields["instances"][i]
class SkeletalMeshComponent(StaticMeshComponent): pass
class CameraComponent(SceneComponent): pass
class LightComponent(SceneComponent): pass
class LocalLightComponent(LightComponent): pass
class SpotLightComponent(LocalLightComponent): pass
class ExponentialHeightFogComponent(SceneComponent): pass
class Actor(Obj):
    def get_actor_label(self): return self.path.rsplit(".",1)[-1]
    def get_actor_transform(self): return self.fields["world"]
    def get_components_by_class(self,cls): return self.fields["components"]
class EditorActorSubsystem: pass
class StaticMeshEditorSubsystem: pass
class MeshUtils:
    def get_lod_count(self,mesh): return 3
    def get_lod_screen_sizes(self,mesh): return [1.0,.5,.2]
class Registry:
    def __init__(self,deps,loading=False): self.deps=deps; self.loading=loading
    def is_loading_assets(self): return self.loading
    def get_dependencies(self,p,opts): return self.deps.get(p)
class Options:
    def __init__(self): self.fields={}
    def set_editor_property(self,k,v): self.fields[k]=v
def glb_bytes(obj):
    data=json.dumps(obj,separators=(",",":")).encode()
    data+=b" "*((-len(data))%4)
    return struct.pack("<4sII",b"glTF",2,20+len(data))+struct.pack("<II",len(data),0x4e4f534a)+data
def make_fixture(count=1800,groups=2):
    mesh=Obj("/Game/Original/Stone.Stone")
    material=Obj("/Game/Original/Slates.Slates")
    act=[]
    def add(name,component,world=None): act.append(Actor("/Game/Fixture."+name,world=world or tr(),components=[component]))
    for i in range(count):
        p="/Game/Fixture.A%04d"%i
        add("A%04d"%i,StaticMeshComponent(p+":mesh",world=tr(i*25, i%20*75, 0),
            static_mesh=mesh,material=material,collision_profile_name="BlockAll",generate_overlap_events=False))
    for i in range(groups):
        add("G%d"%i,InstancedStaticMeshComponent("/Game/Fixture.G%d:mesh"%i,
            world=tr(1000,1000),static_mesh=mesh,material=material,collision_profile_name="NoCollision",
            generate_overlap_events=False,instances=[tr(1000+j*20,i*50,100) for j in range(100)]))
    add("Camera",CameraComponent("/Game/Fixture.Camera:c",world=tr(1000,2000,300),field_of_view=90.0,
        aspect_ratio=16/9,projection_mode="Perspective",ortho_width=512))
    add("Lamp",SpotLightComponent("/Game/Fixture.Lamp:c",world=tr(100,-100,200),intensity=2000,
        light_color=NS(r=255,g=230,b=200,a=255),cast_shadows=True,use_temperature=True,temperature=3000,
        intensity_units="Lumens",attenuation_radius=1000,inner_cone_angle=20,outer_cone_angle=40))
    add("Fog",ExponentialHeightFogComponent("/Game/Fixture.Fog:c",world=tr(),fog_density=.02,
        fog_height_falloff=.1,fog_inscattering_color=NS(r=.3,g=.4,b=.5,a=1),start_distance=0,volumetric_fog=True))
    add("Unknown",ActorComponent("/Game/Fixture.Unknown:c"))
    deps={"/Game/Original/Stone":["/Game/Original/Slates","/Script/Engine"],
          "/Game/Original/Slates":["/Game/Original/Texture"],
          "/Game/Original/Texture":[]}
    return act, Registry(deps)
def api(actors,registry, *, bad_export=False):
    exports=[]
    class Exporter:
        @staticmethod
        def export_to_gltf(obj,dest,options,selected):
            exports.append((obj.path,options.fields.copy()))
            data=b"broken" if bad_export else glb_bytes({"asset":{"version":"2.0"},"scenes":[{"nodes":[]}],"scene":0})
            Path(dest).write_bytes(data)
            return NS(errors=[],warnings=["mock only"])
    types={k:v for k,v in globals().items() if isinstance(v,type)}
    return NS(**types,get_editor_subsystem=lambda kind:NS(get_all_level_actors=lambda:actors) if kind==EditorActorSubsystem else MeshUtils(),
              AssetRegistryHelpers=NS(get_asset_registry=lambda:registry),
              AssetRegistryDependencyOptions=lambda **kw:kw,GLTFExportOptions=Options,GLTFExporter=Exporter,
              GLTFMaterialBakeMode=NS(DISABLED=0),exports=exports)
def approvals():
    return {"/Game/Original/"+p:{"origin":"original","license":"CC0","transfer_allowed":True,"evidence":"synthetic fixture"}
            for p in ("Stone","Slates","Texture")}
class ExportTests(unittest.TestCase):
    def test_2000_placements_order_determinism_and_metadata(self):
        a,r=make_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            u=api(a,r); m=export_level(Path(tmp)/"first",api=u)
            self.assertEqual(m["counts"]["actors"],1806)
            self.assertEqual(m["counts"]["instances"],200)
            placements=[c for x in m["actors"] for c in x["components"] if c["kind"]=="mesh"]
            self.assertEqual(len(placements)+m["counts"]["instances"],2000)
            self.assertEqual(len({c["asset"] for c in placements}),1)
            self.assertEqual(m["counts"]["assets"],2)
            self.assertEqual(len(u.exports),0)
            self.assertEqual(len(list((Path(tmp)/"first/assets").iterdir())),0)
            self.assertTrue(any(x["field"]=="component" and "Unknown" in x["object"] for x in m["omissions"]))
            n=export_level(Path(tmp)/"second",api=api(list(reversed(a)),r))
            self.assertEqual(m,n)
            self.assertEqual((Path(tmp)/"first/manifest.json").read_bytes(),(Path(tmp)/"second/manifest.json").read_bytes())
    def test_order_independent_ids_transforms(self):
        self.assertEqual(transform(tr(100,200,300,q=(0,0,0,-1),s=(-1,2,3)))["quaternion_xyzw"],[0,0,0,1])
        self.assertEqual(transform(tr(100,200,300,s=(-1,2,3)))["scale"],[-1,2,3])
        with self.assertRaises(ValueError): transform(tr(math.nan,0,0))
        with self.assertRaises(ValueError): transform(tr(q=(0,0,0,0)))
    def test_positive_explicit_export(self):
        a,r=make_fixture(2,0)
        with tempfile.TemporaryDirectory() as tmp:
            u=api(a,r); m=export_level(Path(tmp)/"ok",approvals(),True,u)
            mesh=next(x for x in m["assets"] if x["kind"]=="static_mesh")
            self.assertEqual(mesh["binary_status"],"exported_unverified_lod")
            self.assertEqual([x["requested_lod"] for x in mesh["lods"]],[0,1,2])
            self.assertEqual(len(u.exports),3)
            for x in mesh["lods"]:
                self.assertFalse(x["verified_lod_geometry"])
                self.assertEqual(verify_glb(Path(tmp)/"ok"/x["path"])["sha256"],x["sha256"])
    def test_unknown_dependency_and_engine_content_denied(self):
        a,r=make_fixture(1,0)
        with tempfile.TemporaryDirectory() as tmp:
            p=approvals(); del p["/Game/Original/Texture"]
            u=api(a,r); m=export_level(Path(tmp)/"unknown",p,True,u)
            self.assertEqual(len(u.exports),0)
            self.assertEqual(next(x for x in m["assets"] if x["kind"]=="static_mesh")["binary_status"],"refused")
            r.deps["/Game/Original/Texture"]=["/Engine/Unlicensed"];r.deps["/Engine/Unlicensed"]=[]
            p=approvals();p["/Engine/Unlicensed"]={"origin":"original","license":"CC0","transfer_allowed":True}
            u=api(a,r);m=export_level(Path(tmp)/"engine",p,True,u)
            self.assertEqual(len(u.exports),0)
            self.assertTrue(any("unapproved content" in x["reason"] for x in m["omissions"]))
    def test_unknown_registry_fail_closed(self):
        a,r=make_fixture(1,0); del r.deps["/Game/Original/Texture"]
        with tempfile.TemporaryDirectory() as tmp:
            u=api(a,r); m=export_level(Path(tmp)/"missing",approvals(),True,u)
            self.assertEqual(len(u.exports),0)
            self.assertTrue(any("unknown dependencies" in x["reason"] for x in m["omissions"]))
    def test_partial_bad_payload_removed(self):
        a,r=make_fixture(1,0)
        with tempfile.TemporaryDirectory() as tmp:
            u=api(a,r,bad_export=True);m=export_level(Path(tmp)/"bad",approvals(),True,u)
            self.assertEqual(len(u.exports),3)
            self.assertEqual(list((Path(tmp)/"bad/assets").iterdir()),[])
            self.assertEqual(next(x for x in m["assets"] if x["kind"]=="static_mesh")["binary_status"],"partial_or_failed")
    def test_external_uri_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.glb";p.write_bytes(glb_bytes({"asset":{"version":"2.0"},"buffers":[{"uri":"../data.bin"}]}))
            with self.assertRaises(ValueError): verify_glb(p)
    def test_refuse_existing_output(self):
        a,r=make_fixture(1,0)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"exists";p.mkdir();(p/"untouched").write_text("safe")
            with self.assertRaises(FileExistsError):export_level(p,api=api(a,r))
            self.assertEqual((p/"untouched").read_text(),"safe")
    def test_failed_instance_named(self):
        a,r=make_fixture(0,1)
        inst=a[0].fields["components"][0];inst.fields["instances"][8]=None
        with tempfile.TemporaryDirectory() as tmp:
            m=export_level(Path(tmp)/"broken",api=api(a,r))
            self.assertEqual(m["counts"]["instances"],99)
            self.assertTrue(any(x["field"]=="instance:8" for x in m["omissions"]))
    def test_cycle_dependency_and_duplicate_actor_refusal(self):
        a,r=make_fixture(1,0)
        r.deps["/Game/Original/Texture"]=["/Game/Original/Stone"]
        self.assertEqual(len(dependency_closure(r,{}, "/Game/Original/Stone")),4)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):export_level(Path(tmp)/"dup",api=api(a+a,r))
if __name__=="__main__":unittest.main(verbosity=2)
